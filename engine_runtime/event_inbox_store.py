"""Durable Engine-side inbox for reference-only Knife event hand-offs.

The inbox persists pending commands and provenance references only. It deliberately
does not copy raw observations, adjudicate evidence, update candidates, or produce
state packets. Those operations belong to the real Engine transaction owner.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class EngineInboxStore:
    """SQLite-backed, durable, idempotent inbox. Requires an explicit disk path."""

    def __init__(self, database_path: str | Path):
        if database_path is None or not str(database_path).strip() or str(database_path) == ":memory:":
            raise ValueError("Engine inbox requires an explicit durable database path")
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database_path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def _initialize(self) -> None:
        with self._connect() as db:
            # Avoid issuing a journal-mode transition on every worker startup. Repeated
            # concurrent PRAGMA journal_mode=WAL calls can race during process startup.
            mode = db.execute("PRAGMA journal_mode").fetchone()[0]
            if str(mode).lower() != "wal":
                db.execute("PRAGMA journal_mode=WAL")
            db.execute("""
                CREATE TABLE IF NOT EXISTS engine_ingestion_inbox (
                    inbox_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    ledger_event_id TEXT NOT NULL UNIQUE,
                    action_result_id TEXT NOT NULL UNIQUE,
                    case_id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    expected_state_version INTEGER NOT NULL,
                    expected_state_sequence INTEGER NOT NULL,
                    ledger_event_hash TEXT NOT NULL,
                    ledger_sequence INTEGER NOT NULL,
                    envelope_json TEXT NOT NULL,
                    envelope_hash TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending_adjudication')),
                    UNIQUE(case_id, run_id, action_result_id)
                )
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS engine_inbox_no_update
                BEFORE UPDATE ON engine_ingestion_inbox
                BEGIN SELECT RAISE(ABORT, 'Engine ingestion inbox records are immutable'); END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS engine_inbox_no_delete
                BEFORE DELETE ON engine_ingestion_inbox
                BEGIN SELECT RAISE(ABORT, 'Engine ingestion inbox records are immutable'); END
            """)

    @staticmethod
    def _validate(envelope: dict[str, Any]) -> None:
        allowed = {
            "contract", "contract_version", "command", "case_id", "run_id",
            "expected_engine_state_version", "expected_engine_state_sequence",
            "ledger_event_id", "ledger_event_hash", "ledger_sequence",
            "action_result_id", "action_id", "action_plan_receipt_id",
            "candidate_view_snapshot_id", "mechanism_identity_refs",
            "prediction_identity_refs", "prediction_identity_digest", "execution_status", "quality_flags",
            "raw_observation_source", "raw_observation_ids",
            "evidence_adjudication_owner", "requested_engine_outputs",
            "write_authority", "status", "limitations",
        }
        if not isinstance(envelope, dict) or envelope.get("contract") != "EngineKnifeExecutionIngestionRequest":
            raise ValueError("a valid EngineKnifeExecutionIngestionRequest is required")
        unknown = set(envelope) - allowed
        missing = allowed - set(envelope)
        if unknown:
            raise ValueError("unexpected envelope fields: " + ", ".join(sorted(unknown)))
        if missing:
            raise ValueError("missing envelope fields: " + ", ".join(sorted(missing)))
        if envelope.get("contract_version") != "0.2" or envelope.get("command") != "consume_knife_ledger_event":
            raise ValueError("unsupported Engine ingestion contract version or command")
        if envelope.get("status") != "ready_for_engine_consumer":
            raise ValueError("only ready_for_engine_consumer envelopes can enter the inbox")
        if envelope.get("write_authority") != "Engine_only" or envelope.get("evidence_adjudication_owner") != "Engine":
            raise ValueError("Engine-only write and adjudication authority are required")
        if envelope.get("raw_observation_source") != "knife_ledger_only":
            raise ValueError("raw observations must remain in the Knife ledger")
        required_text = (
            "ledger_event_id", "ledger_event_hash", "action_result_id", "case_id",
            "run_id", "action_id", "action_plan_receipt_id", "candidate_view_snapshot_id", "prediction_identity_digest",
        )
        for field in required_text:
            if not isinstance(envelope.get(field), str) or not envelope[field].strip():
                raise ValueError(f"{field} must be non-empty text")
        for field in ("expected_engine_state_version", "expected_engine_state_sequence", "ledger_sequence"):
            value = envelope.get(field)
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"{field} must be a positive integer")
        for digest_field in ("ledger_event_hash", "prediction_identity_digest"):
            digest = envelope[digest_field]
            if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                raise ValueError(f"{digest_field} must be a lowercase SHA-256 digest")
        for field in ("raw_observation_ids", "mechanism_identity_refs", "prediction_identity_refs"):
            value = envelope.get(field)
            if not isinstance(value, list) or not value:
                raise ValueError(f"{field} must be a non-empty reference list")
        observation_ids = envelope["raw_observation_ids"]
        if any(not isinstance(item, str) or not item.strip() for item in observation_ids):
            raise ValueError("raw_observation_ids must contain only non-empty strings")
        if len(set(observation_ids)) != len(observation_ids):
            raise ValueError("raw_observation_ids must be unique")
        for field in ("mechanism_identity_refs", "prediction_identity_refs"):
            if any(not isinstance(item, dict) or not item for item in envelope[field]):
                raise ValueError(f"{field} must contain non-empty identity objects")
        for field in ("quality_flags", "requested_engine_outputs", "limitations"):
            if not isinstance(envelope.get(field), list) or any(not isinstance(x, str) for x in envelope[field]):
                raise ValueError(f"{field} must be a list of text values")
        if envelope.get("execution_status") not in ("executed", "partially_executed"):
            raise ValueError("only executed or partially_executed records can enter the inbox")

    def enqueue(self, envelope: dict[str, Any]) -> dict[str, Any]:
        """Persist one pending reference-only hand-off; identical retries are idempotent."""
        self._validate(envelope)
        canonical = _canonical(envelope)
        envelope_hash = _digest(canonical)
        event_id = envelope["ledger_event_id"]
        result_id = envelope["action_result_id"]
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT inbox_sequence, ledger_event_id, action_result_id, envelope_hash "
                "FROM engine_ingestion_inbox WHERE ledger_event_id=? OR action_result_id=?",
                (event_id, result_id),
            ).fetchall()
            if existing:
                if (len(existing) == 1 and existing[0]["ledger_event_id"] == event_id
                        and existing[0]["action_result_id"] == result_id
                        and existing[0]["envelope_hash"] == envelope_hash):
                    db.commit()
                    return {"status": "idempotent_replay", "inbox_sequence": existing[0]["inbox_sequence"],
                            "ledger_event_id": event_id, "action_result_id": result_id,
                            "envelope_hash": envelope_hash}
                db.rollback()
                return {"status": "conflict", "errors": ["event or action_result id was already used by a different envelope"]}
            cursor = db.execute(
                """INSERT INTO engine_ingestion_inbox
                   (ledger_event_id, action_result_id, case_id, run_id,
                    expected_state_version, expected_state_sequence, ledger_event_hash,
                    ledger_sequence, envelope_json, envelope_hash, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_adjudication')""",
                (event_id, result_id, envelope["case_id"], envelope["run_id"],
                 envelope["expected_engine_state_version"], envelope["expected_engine_state_sequence"],
                 envelope["ledger_event_hash"], envelope["ledger_sequence"], canonical, envelope_hash),
            )
            sequence = cursor.lastrowid
            db.commit()
        return {"status": "queued_for_engine_adjudication", "inbox_sequence": sequence,
                "ledger_event_id": event_id, "action_result_id": result_id, "envelope_hash": envelope_hash}

    def get(self, ledger_event_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM engine_ingestion_inbox WHERE ledger_event_id=?",
                             (ledger_event_id,)).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["envelope"] = json.loads(result.pop("envelope_json"))
        if _digest(_canonical(result["envelope"])) != result["envelope_hash"]:
            raise RuntimeError("Engine inbox envelope integrity check failed")
        envelope = result["envelope"]
        row_identity = {
            "ledger_event_id": result["ledger_event_id"],
            "action_result_id": result["action_result_id"],
            "case_id": result["case_id"],
            "run_id": result["run_id"],
            "expected_engine_state_version": result["expected_state_version"],
            "expected_engine_state_sequence": result["expected_state_sequence"],
            "ledger_event_hash": result["ledger_event_hash"],
            "ledger_sequence": result["ledger_sequence"],
        }
        envelope_identity = {
            "ledger_event_id": envelope["ledger_event_id"],
            "action_result_id": envelope["action_result_id"],
            "case_id": envelope["case_id"],
            "run_id": envelope["run_id"],
            "expected_engine_state_version": envelope["expected_engine_state_version"],
            "expected_engine_state_sequence": envelope["expected_engine_state_sequence"],
            "ledger_event_hash": envelope["ledger_event_hash"],
            "ledger_sequence": envelope["ledger_sequence"],
        }
        if row_identity != envelope_identity:
            raise RuntimeError("Engine inbox indexed identity columns do not match the immutable envelope")
        return result

    def verify_integrity(self) -> dict[str, Any]:
        with self._connect() as db:
            rows = db.execute("SELECT ledger_event_id, envelope_json, envelope_hash FROM engine_ingestion_inbox ORDER BY inbox_sequence").fetchall()
        for row in rows:
            if _digest(row["envelope_json"]) != row["envelope_hash"]:
                return {"status": "error", "errors": [f"Engine inbox integrity failure at {row['ledger_event_id']}"]}
        return {"status": "valid", "event_count": len(rows)}
