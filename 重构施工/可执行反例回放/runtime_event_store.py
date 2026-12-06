"""Durable, validated append-only store for normalized runtime event streams.

Events are stored in the exact envelope consumed by runtime_trace.validate_runtime_events.
A batch is the atomic unit because D7 requires state_re_evaluated to be immediately
followed by its candidate snapshot when the semantic projection changes.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from runtime_trace import validate_runtime_events


class RuntimeEventStoreError(ValueError):
    pass


class RuntimeEventIdempotencyConflict(RuntimeEventStoreError):
    pass


class RuntimeEventRejected(RuntimeEventStoreError):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("runtime event batch rejected: " + "; ".join(errors))


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


class SQLiteRuntimeEventStore:
    GENESIS = "0" * 64

    def __init__(self, database_path: str | Path) -> None:
        self.path = str(database_path)
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS runtime_event_batch (
                    batch_id TEXT PRIMARY KEY,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    request_digest TEXT NOT NULL,
                    first_sequence INTEGER NOT NULL,
                    last_sequence INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS runtime_event (
                    event_id TEXT PRIMARY KEY,
                    sequence INTEGER NOT NULL UNIQUE,
                    batch_id TEXT NOT NULL,
                    event_json TEXT NOT NULL,
                    previous_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL UNIQUE,
                    FOREIGN KEY(batch_id) REFERENCES runtime_event_batch(batch_id)
                );
                CREATE TRIGGER IF NOT EXISTS runtime_event_no_update
                    BEFORE UPDATE ON runtime_event
                    BEGIN SELECT RAISE(ABORT, 'runtime events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS runtime_event_no_delete
                    BEFORE DELETE ON runtime_event
                    BEGIN SELECT RAISE(ABORT, 'runtime events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS runtime_event_batch_no_update
                    BEFORE UPDATE ON runtime_event_batch
                    BEGIN SELECT RAISE(ABORT, 'runtime event batches are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS runtime_event_batch_no_delete
                    BEFORE DELETE ON runtime_event_batch
                    BEGIN SELECT RAISE(ABORT, 'runtime event batches are append-only'); END;
            """)

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def _rows(self, db: sqlite3.Connection) -> list[sqlite3.Row]:
        return db.execute("SELECT * FROM runtime_event ORDER BY sequence").fetchall()

    @staticmethod
    def _event(row: sqlite3.Row) -> dict[str, Any]:
        return json.loads(row["event_json"])

    def _verify_rows(self, rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        expected_sequence = 1
        previous_hash = self.GENESIS
        for row in rows:
            event = self._event(row)
            if row["sequence"] != expected_sequence or event.get("sequence") != expected_sequence:
                raise RuntimeEventStoreError("runtime event sequence is discontinuous")
            if event.get("event_id") != row["event_id"]:
                raise RuntimeEventStoreError("runtime event row/event ID mismatch")
            if row["previous_hash"] != previous_hash:
                raise RuntimeEventStoreError("runtime event previous hash mismatch")
            expected_hash = hashlib.sha256(
                _canonical({"event": event, "previous_hash": previous_hash})
            ).hexdigest()
            if row["event_hash"] != expected_hash:
                raise RuntimeEventStoreError("runtime event hash mismatch")
            events.append(event)
            expected_sequence += 1
            previous_hash = row["event_hash"]
        errors = validate_runtime_events(events)
        if errors:
            raise RuntimeEventStoreError(
                "persisted runtime stream no longer validates: " + "; ".join(errors)
            )
        return events

    def append_batch(self, events: Iterable[dict[str, Any]], *,
                     idempotency_key: str) -> list[dict[str, Any]]:
        incoming = list(events)
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise RuntimeEventStoreError("idempotency_key must be non-empty text")
        if not incoming:
            raise RuntimeEventStoreError("event batch must not be empty")
        for item in incoming:
            if not isinstance(item, dict):
                raise RuntimeEventStoreError("each event input must be an object")
            if not isinstance(item.get("payload"), dict):
                raise RuntimeEventStoreError("each event requires an object payload")
            if not isinstance(item.get("actor_module"), str) or not isinstance(item.get("event_type"), str):
                raise RuntimeEventStoreError("each event requires actor_module and event_type")
        try:
            request_digest = hashlib.sha256(_canonical(incoming)).hexdigest()
        except (TypeError, ValueError) as exc:
            raise RuntimeEventStoreError("event batch must contain finite JSON data") from exc

        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute(
                "SELECT * FROM runtime_event_batch WHERE idempotency_key=?",
                (idempotency_key,),
            ).fetchone()
            if prior is not None:
                if prior["request_digest"] != request_digest:
                    raise RuntimeEventIdempotencyConflict(
                        "idempotency key already belongs to a different event batch"
                    )
                all_events = self._verify_rows(self._rows(db))
                result = [event for event in all_events
                          if prior["first_sequence"] <= event["sequence"] <= prior["last_sequence"]]
                db.execute("COMMIT")
                return result

            existing_rows = self._rows(db)
            existing_events = self._verify_rows(existing_rows)
            sequence = len(existing_events) + 1
            previous_hash = self.GENESIS if not existing_rows else existing_rows[-1]["event_hash"]
            now = datetime.now(timezone.utc)
            prepared: list[dict[str, Any]] = []
            for offset, raw in enumerate(incoming):
                event = dict(raw)
                event["event_id"] = f"RTEV-{sequence:012d}-{hashlib.sha256(_canonical(raw)).hexdigest()[:12].upper()}"
                event["sequence"] = sequence
                if "occurred_at" not in event:
                    event["occurred_at"] = (now + timedelta(microseconds=offset)).isoformat()
                prepared.append(event)
                sequence += 1

            candidate_stream = existing_events + prepared
            errors = validate_runtime_events(candidate_stream)
            if errors:
                raise RuntimeEventRejected(errors)

            batch_digest = hashlib.sha256(
                (idempotency_key + ":" + request_digest).encode("utf-8")
            ).hexdigest()
            batch_id = "RTEB-" + batch_digest[:24].upper()
            first_sequence = prepared[0]["sequence"]
            last_sequence = prepared[-1]["sequence"]
            created_at = datetime.now(timezone.utc).isoformat()
            db.execute(
                """INSERT INTO runtime_event_batch
                   (batch_id,idempotency_key,request_digest,first_sequence,last_sequence,created_at)
                   VALUES (?,?,?,?,?,?)""",
                (batch_id, idempotency_key, request_digest,
                 first_sequence, last_sequence, created_at),
            )
            for event in prepared:
                event_json = _canonical(event).decode("utf-8")
                event_hash = hashlib.sha256(
                    _canonical({"event": event, "previous_hash": previous_hash})
                ).hexdigest()
                db.execute(
                    """INSERT INTO runtime_event
                       (event_id,sequence,batch_id,event_json,previous_hash,event_hash)
                       VALUES (?,?,?,?,?,?)""",
                    (event["event_id"], event["sequence"], batch_id,
                     event_json, previous_hash, event_hash),
                )
                previous_hash = event_hash
            db.execute("COMMIT")
            return prepared
        except Exception:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def list_events(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = self._rows(db)
        return self._verify_rows(rows)

    def list_verified_event_records(self) -> list[dict[str, Any]]:
        """Return event bodies paired with the verified storage-chain hashes.

        Hash metadata is returned outside the immutable event body so callers
        can bind provenance without changing the canonical event serialization.
        """
        with self._connect() as db:
            rows = self._rows(db)
        events = self._verify_rows(rows)
        return [
            {
                "event": event,
                "previous_hash": row["previous_hash"],
                "event_hash": row["event_hash"],
            }
            for row, event in zip(rows, events)
        ]

    def verify_chain(self) -> list[str]:
        try:
            self.list_events()
            return []
        except RuntimeEventStoreError as exc:
            return [str(exc)]
