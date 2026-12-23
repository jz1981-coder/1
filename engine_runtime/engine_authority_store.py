"""Persistent Engine-owned state, plan-receipt and atomic evidence-ingestion core.

This is a concrete SQLite authority implementation, not merely the EngineAuthorityPort
protocol. It must be hosted behind an Engine-only service boundary; do not expose its
bootstrap or receipt-issuance methods to Knife or untrusted clients.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from engine_runtime.prediction_identity import prediction_identity_digest
from engine_runtime.prediction_adjudicator import evaluate_engine_predictions
from engine_runtime.mechanism_state_machine import transition_mechanism_evidence
from engine_runtime.causal_model_compiler import compile_physical_causal_hypotheses


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _prediction_refs(packet: dict[str, Any]) -> list[dict[str, str]]:
    predictions = packet.get("mechanism_predictions")
    if not isinstance(predictions, list) or not predictions:
        raise ValueError("Engine state must contain a non-empty mechanism_predictions list")
    refs = []
    for index, row in enumerate(predictions):
        if not isinstance(row, dict):
            raise ValueError(f"mechanism_predictions[{index}] must be an object")
        refs.append({field: row.get(field) for field in
                     ("prediction_id", "mechanism_id", "registration_id", "revision_id")})
    return refs


def _state_identity(packet: dict[str, Any]) -> tuple[str, str, int, int, str, str]:
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        raise ValueError("state packet must be Engine-owned")
    for field in ("case_id", "run_id"):
        if not isinstance(packet.get(field), str) or not packet[field].strip():
            raise ValueError(f"{field} must be non-empty text")
    if not _positive_int(packet.get("state_version")) or not _positive_int(packet.get("state_sequence")):
        raise ValueError("Engine state version and sequence must be positive integers")
    views = packet.get("candidate_views")
    if not isinstance(views, dict) or not isinstance(views.get("snapshot_id"), str) or not views["snapshot_id"].strip():
        raise ValueError("Engine candidate_views.snapshot_id is required")
    refs = _prediction_refs(packet)
    digest = prediction_identity_digest(refs)
    if packet.get("action_plan_receipts"):
        raise ValueError("bootstrap state must not import caller-supplied action-plan receipts")
    return (packet["case_id"], packet["run_id"], packet["state_version"],
            packet["state_sequence"], views["snapshot_id"], digest)


class EngineAuthorityStore:
    """SQLite-backed Engine authority with durable receipts and one-transaction consumption."""

    def __init__(self, database_path: str | Path):
        if database_path is None or not str(database_path).strip() or str(database_path) == ":memory:":
            raise ValueError("a persistent on-disk Engine database path is required")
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
            db.execute("""CREATE TABLE IF NOT EXISTS engine_current_state (
                case_id TEXT NOT NULL, run_id TEXT NOT NULL,
                state_version INTEGER NOT NULL, state_sequence INTEGER NOT NULL,
                packet_json TEXT NOT NULL, packet_hash TEXT NOT NULL,
                PRIMARY KEY(case_id, run_id)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_action_plan_receipts (
                receipt_id TEXT PRIMARY KEY, case_id TEXT NOT NULL, run_id TEXT NOT NULL,
                state_version INTEGER NOT NULL, state_sequence INTEGER NOT NULL,
                candidate_snapshot_id TEXT NOT NULL, prediction_identity_digest TEXT NOT NULL,
                receipt_json TEXT NOT NULL, receipt_hash TEXT NOT NULL,
                UNIQUE(case_id, run_id, state_version, state_sequence,
                       candidate_snapshot_id, prediction_identity_digest)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_consumed_events (
                ledger_event_id TEXT PRIMARY KEY, action_result_id TEXT NOT NULL UNIQUE,
                ledger_event_hash TEXT NOT NULL, request_hash TEXT NOT NULL,
                transaction_id TEXT NOT NULL UNIQUE, receipt_id TEXT NOT NULL,
                prior_state_version INTEGER NOT NULL, prior_state_sequence INTEGER NOT NULL,
                result_json TEXT NOT NULL, result_hash TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS engine_state_events (
                state_event_sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL, run_id TEXT NOT NULL,
                prior_state_version INTEGER NOT NULL, prior_state_sequence INTEGER NOT NULL,
                new_state_version INTEGER NOT NULL, new_state_sequence INTEGER NOT NULL,
                ledger_event_id TEXT NOT NULL UNIQUE, action_result_id TEXT NOT NULL UNIQUE,
                adjudication_json TEXT NOT NULL, packet_hash TEXT NOT NULL
            )""")
            for table in ("engine_action_plan_receipts", "engine_consumed_events", "engine_state_events"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_delete
                    BEFORE DELETE ON {table}
                    BEGIN SELECT RAISE(ABORT, 'Engine authority records are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS engine_action_plan_receipts_no_update
                BEFORE UPDATE ON engine_action_plan_receipts
                BEGIN SELECT RAISE(ABORT, 'Engine action-plan receipts are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS engine_consumed_events_no_update
                BEFORE UPDATE ON engine_consumed_events
                BEGIN SELECT RAISE(ABORT, 'Engine consumed-event records are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS engine_state_events_no_update
                BEFORE UPDATE ON engine_state_events
                BEGIN SELECT RAISE(ABORT, 'Engine state events are immutable'); END""")

    def install_initial_state(self, packet: dict[str, Any]) -> dict[str, Any]:
        """Privileged Engine bootstrap; compile submitted causal hypotheses before persistence."""
        if not isinstance(packet, dict):
            raise ValueError("Engine bootstrap packet must be an object")
        source_packet = copy.deepcopy(packet)
        if "physical_causal_hypotheses" in source_packet:
            compilation = compile_physical_causal_hypotheses(source_packet)
            if compilation.get("status") != "compiled":
                raise ValueError("Engine physical causal model compilation blocked: " +
                                 "; ".join(compilation.get("errors", [])))
            for field in ("mechanism_predictions", "mechanism_physical_models",
                          "mechanism_falsification_policies"):
                if field in source_packet and source_packet[field] != compilation[field]:
                    raise ValueError(f"caller-supplied {field} conflicts with Engine causal compilation")
                source_packet[field] = compilation[field]
            source_packet["causal_model_compilation"] = compilation["provenance"]
            source_packet.pop("physical_causal_hypotheses", None)
        identity = _state_identity(source_packet)
        case_id, run_id, version, sequence, _, _ = identity
        stored_packet = copy.deepcopy(source_packet)
        stored_packet.pop("action_plan_receipts", None)
        encoded = _canonical(stored_packet)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT packet_json, packet_hash FROM engine_current_state WHERE case_id=? AND run_id=?",
                             (case_id, run_id)).fetchone()
            if row:
                db.rollback()
                if row["packet_hash"] == _digest(row["packet_json"]) and row["packet_json"] == encoded:
                    return {"status": "already_installed", "case_id": case_id, "run_id": run_id}
                raise ValueError("Engine case/run already has a different persisted state")
            db.execute("INSERT INTO engine_current_state VALUES (?, ?, ?, ?, ?, ?)",
                       (case_id, run_id, version, sequence, encoded, _digest(encoded)))
            db.commit()
        return {"status": "installed", "case_id": case_id, "run_id": run_id,
                "state_version": version, "state_sequence": sequence}

    def get_state_packet(self, case_id: str, run_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM engine_current_state WHERE case_id=? AND run_id=?",
                             (case_id, run_id)).fetchone()
            if row is None:
                return None
            if _digest(row["packet_json"]) != row["packet_hash"]:
                raise RuntimeError("Engine current-state packet integrity check failed")
            packet = json.loads(row["packet_json"])
            receipts = db.execute("""SELECT * FROM engine_action_plan_receipts
                WHERE case_id=? AND run_id=? AND state_version=? AND state_sequence=?
                ORDER BY rowid""", (case_id, run_id, row["state_version"], row["state_sequence"])).fetchall()
            packet_receipts = []
            for item in receipts:
                if _digest(item["receipt_json"]) != item["receipt_hash"]:
                    raise RuntimeError("Engine action-plan receipt integrity check failed")
                receipt = json.loads(item["receipt_json"])
                indexed = (item["receipt_id"], item["case_id"], item["run_id"],
                           item["state_version"], item["state_sequence"],
                           item["candidate_snapshot_id"], item["prediction_identity_digest"])
                embedded = (receipt.get("action_plan_receipt_id"), receipt.get("case_id"),
                            receipt.get("run_id"), receipt.get("state_version"),
                            receipt.get("state_sequence"), receipt.get("candidate_view_snapshot_id"),
                            receipt.get("prediction_identity_digest"))
                if indexed != embedded or receipt.get("owner") != "Engine":
                    raise RuntimeError("Engine receipt indexed identity does not match immutable receipt")
                packet_receipts.append(receipt)
            packet["action_plan_receipts"] = packet_receipts
            return packet

    def issue_action_plan_receipt(
        self, case_id: str, run_id: str, *,
        expected_state_version: int, expected_state_sequence: int,
        candidate_view_snapshot_id: str,
    ) -> dict[str, Any]:
        """Issue (or idempotently return) an Engine receipt for the exact persisted state."""
        if not isinstance(case_id, str) or not case_id.strip() or not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("case_id and run_id are required")
        if not _positive_int(expected_state_version) or not _positive_int(expected_state_sequence):
            raise ValueError("expected state version and sequence must be positive integers")
        if not isinstance(candidate_view_snapshot_id, str) or not candidate_view_snapshot_id.strip():
            raise ValueError("candidate_view_snapshot_id is required")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM engine_current_state WHERE case_id=? AND run_id=?",
                             (case_id, run_id)).fetchone()
            if row is None:
                db.rollback()
                raise ValueError("Engine state does not exist")
            if _digest(row["packet_json"]) != row["packet_hash"]:
                db.rollback()
                raise RuntimeError("Engine current-state packet integrity check failed")
            packet = json.loads(row["packet_json"])
            identity = _state_identity(packet)
            if (row["state_version"] != expected_state_version
                    or row["state_sequence"] != expected_state_sequence
                    or identity[4] != candidate_view_snapshot_id):
                db.rollback()
                raise ValueError("requested state or candidate snapshot is stale")
            existing = db.execute("""SELECT receipt_json FROM engine_action_plan_receipts
                WHERE case_id=? AND run_id=? AND state_version=? AND state_sequence=?
                AND candidate_snapshot_id=? AND prediction_identity_digest=?""",
                (case_id, run_id, expected_state_version, expected_state_sequence,
                 candidate_view_snapshot_id, identity[5])).fetchone()
            if existing:
                if _digest(existing["receipt_json"]) != db.execute(
                    "SELECT receipt_hash FROM engine_action_plan_receipts WHERE receipt_id=?",
                    (json.loads(existing["receipt_json"])["action_plan_receipt_id"],)
                ).fetchone()["receipt_hash"]:
                    db.rollback()
                    raise RuntimeError("Engine action-plan receipt integrity check failed")
                db.commit()
                receipt = json.loads(existing["receipt_json"])
            else:
                receipt = {
                    "owner": "Engine",
                    "action_plan_receipt_id": "EPR-" + uuid.uuid4().hex,
                    "case_id": case_id, "run_id": run_id,
                    "state_version": expected_state_version,
                    "state_sequence": expected_state_sequence,
                    "candidate_view_snapshot_id": candidate_view_snapshot_id,
                    "prediction_identity_digest": identity[5],
                }
                encoded = _canonical(receipt)
                db.execute("""INSERT INTO engine_action_plan_receipts
                    (receipt_id, case_id, run_id, state_version, state_sequence,
                     candidate_snapshot_id, prediction_identity_digest, receipt_json, receipt_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (receipt["action_plan_receipt_id"], case_id, run_id, expected_state_version,
                     expected_state_sequence, candidate_view_snapshot_id, identity[5], encoded, _digest(encoded)))
                db.commit()
        current = self.get_state_packet(case_id, run_id)
        return {"status": "issued", "receipt": receipt, "engine_state_packet": current}

    def consume_knife_execution_event_atomically(
        self, request: dict[str, Any], ledger_event: dict[str, Any]
    ) -> dict[str, Any]:
        """Verify receipt, evaluate predictions, CAS and persist the new packet in one DB transaction."""
        if not isinstance(request, dict) or not isinstance(ledger_event, dict):
            raise ValueError("request and verified ledger_event must be objects")
        payload = ledger_event.get("payload")
        if not isinstance(payload, dict):
            raise ValueError("verified ledger event payload is required")
        required_match = {
            "case_id": request.get("case_id"), "run_id": request.get("run_id"),
            "action_result_id": request.get("action_result_id"), "action_id": request.get("action_id"),
            "action_plan_receipt_id": request.get("action_plan_receipt_id"),
            "candidate_view_snapshot_id": request.get("candidate_view_snapshot_id"),
            "execution_status": request.get("execution_status"),
            "prediction_identity_refs": request.get("prediction_identity_refs"),
            "prediction_identity_digest": request.get("prediction_identity_digest"),
        }
        required_match.update({
            "engine_state_version_at_selection": request.get("expected_engine_state_version"),
            "engine_state_sequence_at_selection": request.get("expected_engine_state_sequence"),
            "mechanism_identity_refs": request.get("mechanism_identity_refs"),
            "quality_flags": request.get("quality_flags", []),
        })
        for field, expected in required_match.items():
            if payload.get(field) != expected:
                raise ValueError(f"verified ledger payload {field} does not match Engine request")
        payload_observation_ids = [
            item.get("observation_id") for item in payload.get("observations", [])
            if isinstance(item, dict)
        ]
        if payload_observation_ids != request.get("raw_observation_ids"):
            raise ValueError("verified ledger observation IDs do not match Engine request")
        event_id, event_hash = ledger_event.get("event_id"), ledger_event.get("event_hash")
        if (event_id != request.get("ledger_event_id") or event_hash != request.get("ledger_event_hash")
                or ledger_event.get("sequence") != request.get("ledger_sequence")):
            raise ValueError("verified ledger event identity does not match Engine request")
        request_json = _canonical(request)
        request_hash = _digest(request_json)
        transaction_id = "ETX-" + uuid.uuid4().hex
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT * FROM engine_consumed_events WHERE ledger_event_id=? OR action_result_id=?",
                               (event_id, request["action_result_id"])).fetchone()
            if prior:
                if _digest(prior["result_json"]) != prior["result_hash"]:
                    db.rollback()
                    raise RuntimeError("Engine committed-event result integrity check failed")
                same = (prior["ledger_event_id"] == event_id
                        and prior["action_result_id"] == request["action_result_id"]
                        and prior["ledger_event_hash"] == event_hash
                        and prior["request_hash"] == request_hash)
                db.rollback()
                if not same:
                    raise ValueError("Engine idempotency key was reused with a different event or request")
                result = json.loads(prior["result_json"])
                result["transaction_status"] = "idempotent_replay"
                return result

            row = db.execute("SELECT * FROM engine_current_state WHERE case_id=? AND run_id=?",
                             (request["case_id"], request["run_id"])).fetchone()
            if row is None:
                db.rollback()
                raise ValueError("Engine current state does not exist for this case/run")
            if _digest(row["packet_json"]) != row["packet_hash"]:
                db.rollback()
                raise RuntimeError("Engine current-state packet integrity check failed")
            if (row["state_version"] != request["expected_engine_state_version"]
                    or row["state_sequence"] != request["expected_engine_state_sequence"]):
                db.rollback()
                raise ValueError("Engine compare-and-swap failed: state version/sequence is stale")
            packet = json.loads(row["packet_json"])
            identity = _state_identity(packet)
            if (identity[4] != request["candidate_view_snapshot_id"]
                    or identity[5] != request["prediction_identity_digest"]):
                db.rollback()
                raise ValueError("Engine candidate snapshot or prediction revision digest is stale")
            receipt_row = db.execute("SELECT * FROM engine_action_plan_receipts WHERE receipt_id=?",
                                     (request["action_plan_receipt_id"],)).fetchone()
            if receipt_row is None:
                db.rollback()
                raise ValueError("Engine action-plan receipt does not exist in authoritative registry")
            if _digest(receipt_row["receipt_json"]) != receipt_row["receipt_hash"]:
                db.rollback()
                raise RuntimeError("Engine action-plan receipt integrity check failed")
            receipt = json.loads(receipt_row["receipt_json"])
            expected_receipt = {
                "owner": "Engine", "action_plan_receipt_id": request["action_plan_receipt_id"],
                "case_id": request["case_id"], "run_id": request["run_id"],
                "state_version": request["expected_engine_state_version"],
                "state_sequence": request["expected_engine_state_sequence"],
                "candidate_view_snapshot_id": request["candidate_view_snapshot_id"],
                "prediction_identity_digest": request["prediction_identity_digest"],
            }
            if receipt != expected_receipt:
                db.rollback()
                raise ValueError("Engine action-plan receipt identity does not match the exact persisted state")
            if receipt_row["case_id"] != request["case_id"] or receipt_row["run_id"] != request["run_id"]:
                db.rollback()
                raise ValueError("Engine action-plan receipt belongs to another case/run")

            predictions = packet["mechanism_predictions"]
            evaluation = evaluate_engine_predictions(predictions, ledger_event)
            if evaluation.get("status") != "evaluated":
                db.rollback()
                raise ValueError("Engine prediction evaluation failed closed: " + "; ".join(evaluation.get("errors", [])))
            # Apply the Engine-owned cumulative mechanism transition inside this same
            # transaction; unresolved or unconfigured mechanisms remain unresolved.
            new_packet = transition_mechanism_evidence(packet, evaluation, ledger_event)
            new_packet["state_version"] = row["state_version"] + 1
            new_packet["state_sequence"] = row["state_sequence"] + 1
            new_packet["last_consumed_action_result_id"] = request["action_result_id"]
            new_packet["last_consumed_ledger_event_id"] = event_id
            new_packet["last_evidence_evaluation"] = evaluation
            new_packet["evidence_event_count"] = int(new_packet.get("evidence_event_count", 0)) + 1
            new_packet.pop("action_plan_receipts", None)
            encoded_packet = _canonical(new_packet)
            packet_hash = _digest(encoded_packet)
            updated = db.execute("""UPDATE engine_current_state SET state_version=?, state_sequence=?,
                packet_json=?, packet_hash=? WHERE case_id=? AND run_id=? AND state_version=? AND state_sequence=?""",
                (new_packet["state_version"], new_packet["state_sequence"], encoded_packet, packet_hash,
                 request["case_id"], request["run_id"], row["state_version"], row["state_sequence"]))
            if updated.rowcount != 1:
                db.rollback()
                raise RuntimeError("Engine compare-and-swap update affected no state row")
            result = {
                "transaction_status": "committed", "atomic_commit": True, "receipt_verified": True,
                "transaction_id": transaction_id, "ledger_event_id": event_id,
                "ledger_event_hash": event_hash, "action_result_id": request["action_result_id"],
                "expected_state_version": request["expected_engine_state_version"],
                "expected_state_sequence": request["expected_engine_state_sequence"],
                "new_engine_state_packet": new_packet,
            }
            encoded_result = _canonical(result)
            db.execute("""INSERT INTO engine_consumed_events
                (ledger_event_id, action_result_id, ledger_event_hash, request_hash,
                 transaction_id, receipt_id, prior_state_version, prior_state_sequence,
                 result_json, result_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (event_id, request["action_result_id"], event_hash, request_hash, transaction_id,
                 request["action_plan_receipt_id"], request["expected_engine_state_version"],
                 request["expected_engine_state_sequence"], encoded_result, _digest(encoded_result)))
            adjudication_json = _canonical(evaluation)
            db.execute("""INSERT INTO engine_state_events
                (case_id, run_id, prior_state_version, prior_state_sequence,
                 new_state_version, new_state_sequence, ledger_event_id, action_result_id,
                 adjudication_json, packet_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (request["case_id"], request["run_id"], request["expected_engine_state_version"],
                 request["expected_engine_state_sequence"], new_packet["state_version"],
                 new_packet["state_sequence"], event_id, request["action_result_id"],
                 adjudication_json, packet_hash))
            db.commit()
            return result

    def verify_integrity(self) -> dict[str, Any]:
        counts = {}
        with self._connect() as db:
            for table in ("engine_current_state", "engine_action_plan_receipts",
                          "engine_consumed_events", "engine_state_events"):
                counts[table] = db.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"]
            states = db.execute("SELECT packet_json, packet_hash FROM engine_current_state").fetchall()
            receipts = db.execute("SELECT receipt_json, receipt_hash FROM engine_action_plan_receipts").fetchall()
            consumed = db.execute("SELECT result_json, result_hash FROM engine_consumed_events").fetchall()
        for row in states:
            if _digest(row["packet_json"]) != row["packet_hash"]:
                return {"status": "error", "errors": ["Engine current-state packet hash mismatch"]}
        for row in receipts:
            if _digest(row["receipt_json"]) != row["receipt_hash"]:
                return {"status": "error", "errors": ["Engine action-plan receipt hash mismatch"]}
        for row in consumed:
            if _digest(row["result_json"]) != row["result_hash"]:
                return {"status": "error", "errors": ["Engine consumed-event result hash mismatch"]}
        return {"status": "valid", "counts": counts}
