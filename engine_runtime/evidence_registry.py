"""Engine-owned pending evidence registry.

This is a durable registration boundary, NOT an evidence adjudicator.
It stores provenance references only; raw readings remain in the Knife ledger.
No record can become an accepted Engine fact until a production Engine authority
and adjudication transaction are implemented.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

try:
    from .event_inbox_store import EngineInboxStore
except ImportError:  # pragma: no cover - direct-module execution
    from event_inbox_store import EngineInboxStore


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class EngineEvidenceRegistry:
    """Append-only pending-evidence register sharing the Engine inbox database."""

    def __init__(self, database_path: str | Path, *, inbox_store: EngineInboxStore):
        if database_path is None or not str(database_path).strip() or str(database_path) == ":memory:":
            raise ValueError("Engine evidence registry requires an explicit durable database path")
        if not isinstance(inbox_store, EngineInboxStore):
            raise ValueError("the authoritative EngineInboxStore is required")
        if str(Path(database_path).resolve()) != str(Path(inbox_store.database_path).resolve()):
            raise ValueError("evidence registry and Engine inbox must share one database")
        self.database_path = str(database_path)
        self.inbox_store = inbox_store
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
                CREATE TABLE IF NOT EXISTS engine_pending_evidence (
                    registry_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    evidence_record_id TEXT NOT NULL UNIQUE,
                    ledger_event_id TEXT NOT NULL UNIQUE,
                    action_result_id TEXT NOT NULL UNIQUE,
                    case_id TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    source_event_hash TEXT NOT NULL,
                    source_ledger_sequence INTEGER NOT NULL,
                    expected_engine_state_version INTEGER NOT NULL,
                    expected_engine_state_sequence INTEGER NOT NULL,
                    observation_ids_json TEXT NOT NULL,
                    mechanism_refs_json TEXT NOT NULL,
                    prediction_refs_json TEXT NOT NULL,
                    quality_flags_json TEXT NOT NULL,
                    evidence_semantics TEXT NOT NULL CHECK(
                        evidence_semantics='raw_observation_reference_pending_engine_review'
                    ),
                    adjudication_status TEXT NOT NULL CHECK(adjudication_status='pending_review'),
                    record_json TEXT NOT NULL,
                    record_hash TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS engine_pending_evidence_no_update
                BEFORE UPDATE ON engine_pending_evidence
                BEGIN SELECT RAISE(ABORT, 'Engine pending evidence records are immutable'); END
            """)
            db.execute("""
                CREATE TRIGGER IF NOT EXISTS engine_pending_evidence_no_delete
                BEFORE DELETE ON engine_pending_evidence
                BEGIN SELECT RAISE(ABORT, 'Engine pending evidence records are immutable'); END
            """)

    def register_from_inbox(self, ledger_event_id: str, *, expected_event_hash: str, ledger_store: Any) -> dict[str, Any]:
        """Register a pending reference only after verifying its authoritative Knife ledger event."""
        if not isinstance(ledger_event_id, str) or not ledger_event_id.strip():
            raise ValueError("ledger_event_id must be non-empty text")
        if (not isinstance(expected_event_hash, str) or len(expected_event_hash) != 64
                or any(ch not in "0123456789abcdef" for ch in expected_event_hash)):
            raise ValueError("expected_event_hash must be a lowercase SHA-256 digest")

        if ledger_store is None or not callable(getattr(ledger_store, "get_verified_event", None)):
            return {"status": "error", "errors": ["an authoritative Knife ledger verified-read interface is required"]}

        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT * FROM engine_ingestion_inbox WHERE ledger_event_id=?",
                (ledger_event_id,),
            ).fetchone()
            if row is None:
                db.rollback()
                return {"status": "error", "errors": ["inbox event does not exist"]}
            if row["status"] != "pending_adjudication":
                db.rollback()
                return {"status": "error", "errors": ["inbox event is not pending adjudication"]}
            envelope = json.loads(row["envelope_json"])
            envelope_hash = _digest(_canonical(envelope))
            if envelope_hash != row["envelope_hash"]:
                db.rollback()
                return {"status": "error", "errors": ["inbox envelope integrity check failed"]}
            identity = {
                "ledger_event_id": row["ledger_event_id"],
                "action_result_id": row["action_result_id"],
                "case_id": row["case_id"],
                "run_id": row["run_id"],
                "expected_engine_state_version": row["expected_state_version"],
                "expected_engine_state_sequence": row["expected_state_sequence"],
                "ledger_event_hash": row["ledger_event_hash"],
                "ledger_sequence": row["ledger_sequence"],
            }
            envelope_identity = {
                "ledger_event_id": envelope.get("ledger_event_id"),
                "action_result_id": envelope.get("action_result_id"),
                "case_id": envelope.get("case_id"),
                "run_id": envelope.get("run_id"),
                "expected_engine_state_version": envelope.get("expected_engine_state_version"),
                "expected_engine_state_sequence": envelope.get("expected_engine_state_sequence"),
                "ledger_event_hash": envelope.get("ledger_event_hash"),
                "ledger_sequence": envelope.get("ledger_sequence"),
            }
            if identity != envelope_identity:
                db.rollback()
                return {"status": "error", "errors": ["inbox indexed identity does not match its envelope"]}
            if row["ledger_event_hash"] != expected_event_hash:
                db.rollback()
                return {"status": "error", "errors": ["inbox event hash does not match requested identity"]}

            try:
                verified_event = ledger_store.get_verified_event(
                    ledger_event_id, expected_hash=expected_event_hash,
                    expected_sequence=row["ledger_sequence"],
                )
            except (ValueError, RuntimeError, TypeError) as exc:
                db.rollback()
                return {"status": "error", "errors": [f"authoritative Knife ledger verification failed: {exc}"]}
            if verified_event is None:
                db.rollback()
                return {"status": "error", "errors": ["authoritative Knife ledger event does not exist"]}
            source = verified_event.get("payload")
            if not isinstance(source, dict):
                db.rollback()
                return {"status": "error", "errors": ["authoritative Knife ledger payload is malformed"]}
            expected_source = {
                "action_result_id": row["action_result_id"],
                "case_id": row["case_id"],
                "run_id": row["run_id"],
                "engine_state_version_at_selection": row["expected_state_version"],
                "engine_state_sequence_at_selection": row["expected_state_sequence"],
                "action_plan_receipt_id": envelope["action_plan_receipt_id"],
                "action_id": envelope["action_id"],
                "candidate_view_snapshot_id": envelope["candidate_view_snapshot_id"],
                "mechanism_identity_refs": envelope["mechanism_identity_refs"],
                "prediction_identity_refs": envelope["prediction_identity_refs"],
                "prediction_identity_digest": envelope["prediction_identity_digest"],
                "execution_status": envelope["execution_status"],
                "quality_flags": envelope["quality_flags"],
            }
            for key, expected in expected_source.items():
                if source.get(key) != expected:
                    db.rollback()
                    return {"status": "error", "errors": [f"inbox {key} does not match the authoritative Knife ledger"]}
            observations = source.get("observations")
            if not isinstance(observations, list) or [
                item.get("observation_id") for item in observations if isinstance(item, dict)
            ] != envelope["raw_observation_ids"]:
                db.rollback()
                return {"status": "error", "errors": ["inbox observation references do not match the authoritative Knife ledger"]}
            if (verified_event.get("event_id") != ledger_event_id
                    or verified_event.get("event_hash") != row["ledger_event_hash"]
                    or verified_event.get("sequence") != row["ledger_sequence"]
                    or verified_event.get("action_result_id") != row["action_result_id"]
                    or verified_event.get("case_id") != row["case_id"]
                    or verified_event.get("run_id") != row["run_id"]):
                db.rollback()
                return {"status": "error", "errors": ["verified Knife ledger event identity does not match the inbox"]}

            record = {
                "record_type": "EnginePendingEvidenceReference",
                "record_version": "0.1",
                "evidence_record_id": "EPR-" + uuid.uuid4().hex,
                "ledger_event_id": row["ledger_event_id"],
                "action_result_id": row["action_result_id"],
                "case_id": row["case_id"],
                "run_id": row["run_id"],
                "source_event_hash": row["ledger_event_hash"],
                "source_ledger_sequence": row["ledger_sequence"],
                "expected_engine_state_version": row["expected_state_version"],
                "expected_engine_state_sequence": row["expected_state_sequence"],
                "observation_ids": envelope["raw_observation_ids"],
                "mechanism_identity_refs": envelope["mechanism_identity_refs"],
                "prediction_identity_refs": envelope["prediction_identity_refs"],
                "prediction_identity_digest": envelope["prediction_identity_digest"],
                "quality_flags": envelope["quality_flags"],
                "evidence_semantics": "raw_observation_reference_pending_engine_review",
                "adjudication_status": "pending_review",
                "authority": "Engine_registry_pending_only",
                "limitations": [
                    "Raw observation values remain exclusively in the Knife ledger.",
                    "Registration proves provenance linkage, not measurement validity or causal support.",
                    "No Engine fact is accepted and no candidate is eliminated by this record.",
                    "A production Engine adjudication authority is not present in this repository.",
                ],
            }
            canonical = _canonical(record)
            record_hash = _digest(canonical)
            existing = db.execute(
                "SELECT record_json, record_hash, registry_sequence FROM engine_pending_evidence "
                "WHERE ledger_event_id=? OR action_result_id=?",
                (row["ledger_event_id"], row["action_result_id"]),
            ).fetchall()
            if existing:
                if len(existing) == 1 and existing[0]["record_hash"] == record_hash:
                    db.commit()
                    return {"status": "idempotent_replay",
                            "registry_sequence": existing[0]["registry_sequence"],
                            "record": json.loads(existing[0]["record_json"]),
                            "record_hash": record_hash}
                # A retry creates a new random record ID, so compare stable source identity
                # and all source-derived fields rather than the newly generated ID.
                prior = json.loads(existing[0]["record_json"]) if len(existing) == 1 else {}
                for key in ("ledger_event_id", "action_result_id", "case_id", "run_id",
                            "source_event_hash", "source_ledger_sequence",
                            "expected_engine_state_version", "expected_engine_state_sequence",
                            "observation_ids", "mechanism_identity_refs",
                            "prediction_identity_refs", "prediction_identity_digest", "quality_flags"):
                    if prior.get(key) != record.get(key):
                        db.rollback()
                        return {"status": "conflict", "errors": ["source identity was reused with different evidence references"]}
                db.commit()
                return {"status": "idempotent_replay",
                        "registry_sequence": existing[0]["registry_sequence"],
                        "record": prior, "record_hash": existing[0]["record_hash"]}

            cursor = db.execute(
                """INSERT INTO engine_pending_evidence
                (evidence_record_id, ledger_event_id, action_result_id, case_id, run_id,
                 source_event_hash, source_ledger_sequence, expected_engine_state_version,
                 expected_engine_state_sequence, observation_ids_json, mechanism_refs_json,
                 prediction_refs_json, quality_flags_json, evidence_semantics,
                 adjudication_status, record_json, record_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record["evidence_record_id"], record["ledger_event_id"], record["action_result_id"],
                 record["case_id"], record["run_id"], record["source_event_hash"],
                 record["source_ledger_sequence"], record["expected_engine_state_version"],
                 record["expected_engine_state_sequence"], _canonical(record["observation_ids"]),
                 _canonical(record["mechanism_identity_refs"]), _canonical(record["prediction_identity_refs"]),
                 _canonical(record["quality_flags"]), record["evidence_semantics"],
                 record["adjudication_status"], canonical, record_hash),
            )
            sequence = cursor.lastrowid
            db.commit()
        return {"status": "registered_pending_review", "registry_sequence": sequence,
                "record": record, "record_hash": record_hash}

    def get(self, evidence_record_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT * FROM engine_pending_evidence WHERE evidence_record_id=?",
                (evidence_record_id,),
            ).fetchone()
        if row is None:
            return None
        record = json.loads(row["record_json"])
        if _digest(_canonical(record)) != row["record_hash"]:
            raise RuntimeError("Engine pending evidence record integrity check failed")
        indexed = {
            "ledger_event_id": row["ledger_event_id"],
            "action_result_id": row["action_result_id"],
            "case_id": row["case_id"],
            "run_id": row["run_id"],
            "source_event_hash": row["source_event_hash"],
            "source_ledger_sequence": row["source_ledger_sequence"],
            "expected_engine_state_version": row["expected_engine_state_version"],
            "expected_engine_state_sequence": row["expected_engine_state_sequence"],
            "evidence_semantics": row["evidence_semantics"],
            "adjudication_status": row["adjudication_status"],
        }
        record_indexed = {key: record.get(key) for key in indexed}
        if indexed != record_indexed:
            raise RuntimeError("Engine pending evidence indexed identity mismatch")
        return {"registry_sequence": row["registry_sequence"], "record": record,
                "record_hash": row["record_hash"]}

    def apply_adjudication(self, *_: Any, **__: Any) -> dict[str, Any]:
        """Fail closed until a real authenticated Engine adjudication authority exists."""
        return {
            "status": "blocked_no_engine_adjudication_authority",
            "errors": [
                "No production Engine adjudication authority is implemented or authenticated.",
                "Pending evidence cannot be promoted to accepted/observed facts by this registry.",
            ],
        }
