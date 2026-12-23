"""Append-only SQLite persistence for Knife execution facts.

The ledger stores raw observations once. Engine hand-off messages reference ledger
events and never duplicate editable observation payloads.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _event_hash(event_id: str, previous_hash: str, payload_json: str) -> str:
    material = "\n".join((event_id, previous_hash, payload_json)).encode("utf-8")
    return hashlib.sha256(material).hexdigest()


class KnifeLedgerStore:
    """Durable append-only ledger; callers must provide an explicit database path."""

    def __init__(self, database_path: str | Path):
        if database_path is None or not str(database_path).strip():
            raise ValueError("database_path must be explicit; no in-memory fallback is allowed")
        self.database_path = str(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=30, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA synchronous=FULL")
        return connection

    def _initialize(self) -> None:
        with self._connect() as db:
            # Avoid issuing a journal-mode transition on every worker startup. Repeated
            # concurrent PRAGMA journal_mode=WAL calls can race during process startup.
            mode = db.execute("PRAGMA journal_mode").fetchone()[0]
            if str(mode).lower() != "wal":
                db.execute("PRAGMA journal_mode=WAL")
            db.execute("""
                CREATE TABLE IF NOT EXISTS knife_ledger_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    case_id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    action_result_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL,
                    UNIQUE(case_id, run_id, action_result_id)
                )
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS knife_ledger_no_update
                BEFORE UPDATE ON knife_ledger_events
                BEGIN SELECT RAISE(ABORT, 'Knife ledger is append-only'); END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS knife_ledger_no_delete
                BEFORE DELETE ON knife_ledger_events
                BEGIN SELECT RAISE(ABORT, 'Knife ledger is append-only'); END
            """)

    def append_execution_fact(self, result_record: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(result_record, dict) or result_record.get("record_type") != "KnifeExecutionFactRecord":
            raise ValueError("result_record must be a KnifeExecutionFactRecord")
        for field in ("case_id", "run_id", "action_result_id", "action_id", "observations"):
            if result_record.get(field) in (None, "", []):
                raise ValueError(f"result_record.{field} is required")
        if not isinstance(result_record["observations"], list) or not result_record["observations"]:
            raise ValueError("result_record.observations must be a non-empty list")
        payload = copy.deepcopy(result_record)
        payload_json = _canonical(payload)
        event_id = "KLE-" + uuid.uuid4().hex
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT event_hash FROM knife_ledger_events ORDER BY sequence DESC LIMIT 1"
            ).fetchone()
            previous_hash = previous["event_hash"] if previous else "GENESIS"
            digest = _event_hash(event_id, previous_hash, payload_json)
            cursor = db.execute(
                """INSERT INTO knife_ledger_events
                   (event_id, case_id, run_id, action_result_id, payload_json, previous_hash, event_hash)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (event_id, payload["case_id"], payload["run_id"], payload["action_result_id"],
                 payload_json, previous_hash, digest),
            )
            sequence = cursor.lastrowid
            db.commit()
        return {
            "status": "persisted",
            "ledger_event_id": event_id,
            "event_hash": digest,
            "sequence": sequence,
        }

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT sequence, event_id, case_id, run_id, action_result_id, payload_json, "
                "previous_hash, event_hash FROM knife_ledger_events WHERE event_id=?",
                (event_id,),
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["payload"] = json.loads(result.pop("payload_json"))
        return result

    def get_verified_event(
        self, event_id: str, *, expected_hash: str | None = None,
        expected_sequence: int | None = None
    ) -> dict[str, Any] | None:
        """Read one event and verify its complete chain in one SQLite read snapshot.

        The expected hash/sequence are identity constraints, never payload sources.
        Raw observations are returned only from the authoritative ledger row.
        """
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event_id must be non-empty text")
        if expected_hash is not None and (
            not isinstance(expected_hash, str) or len(expected_hash) != 64
            or any(ch not in "0123456789abcdef" for ch in expected_hash)
        ):
            raise ValueError("expected_hash must be a lowercase SHA-256 digest")
        if expected_sequence is not None and (
            not isinstance(expected_sequence, int) or isinstance(expected_sequence, bool)
            or expected_sequence < 1
        ):
            raise ValueError("expected_sequence must be a positive integer")

        with self._connect() as db:
            db.execute("BEGIN")
            rows = db.execute(
                "SELECT sequence, event_id, case_id, run_id, action_result_id, payload_json, "
                "previous_hash, event_hash FROM knife_ledger_events ORDER BY sequence"
            ).fetchall()
            previous_hash = "GENESIS"
            target = None
            for row in rows:
                expected_event_hash = _event_hash(row["event_id"], previous_hash, row["payload_json"])
                if row["previous_hash"] != previous_hash or row["event_hash"] != expected_event_hash:
                    db.rollback()
                    raise RuntimeError(
                        f"ledger hash-chain integrity failure at event {row['event_id']}"
                    )
                previous_hash = row["event_hash"]
                if row["event_id"] == event_id:
                    target = dict(row)
            if target is None:
                db.commit()
                return None
            if expected_hash is not None and target["event_hash"] != expected_hash:
                db.rollback()
                raise RuntimeError("ledger event hash does not match expected identity")
            if expected_sequence is not None and target["sequence"] != expected_sequence:
                db.rollback()
                raise RuntimeError("ledger event sequence does not match expected identity")
            target["payload"] = json.loads(target.pop("payload_json"))
            db.commit()
            return target

    def verify_event(self, event_id: str, expected_record: dict[str, Any]) -> dict[str, Any]:
        # Fetch the target and validate the complete chain in one read snapshot.
        event = self.get_verified_event(event_id)
        if event is None:
            return {"status": "error", "errors": ["ledger_event_id does not exist in the authoritative Knife ledger"]}
        if event["payload"] != expected_record:
            return {"status": "error", "errors": ["ledger event payload does not match the supplied result record"]}
        return {"status": "valid", "event": event}

    def verify_chain(self) -> dict[str, Any]:
        previous_hash = "GENESIS"
        count = 0
        with self._connect() as db:
            # A read transaction pins one consistent WAL snapshot while writers continue.
            db.execute("BEGIN")
            rows = db.execute(
                "SELECT event_id, payload_json, previous_hash, event_hash FROM knife_ledger_events ORDER BY sequence"
            ).fetchall()
            for row in rows:
                expected = _event_hash(row["event_id"], previous_hash, row["payload_json"])
                if row["previous_hash"] != previous_hash or row["event_hash"] != expected:
                    db.rollback()
                    return {"status": "error", "errors": [f"ledger hash-chain integrity failure at event {row['event_id']}"]}
                previous_hash = row["event_hash"]
                count += 1
            db.commit()
        return {"status": "valid", "event_count": count, "head_hash": previous_hash}
