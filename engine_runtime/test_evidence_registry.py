"""Tests for Engine pending evidence registration against the authoritative Knife ledger."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
COMPILER = ROOT / "experience_compiler"
if str(COMPILER) not in sys.path:
    sys.path.insert(0, str(COMPILER))

from engine_runtime.event_inbox_store import EngineInboxStore
from engine_runtime.evidence_registry import EngineEvidenceRegistry
from knife_ledger_store import KnifeLedgerStore
from prediction_identity import prediction_identity_digest

PREDICTION_REFS = [{"prediction_id": "P-1", "mechanism_id": "M-1", "registration_id": "REG-1", "revision_id": "REV-1"}]
PREDICTION_DIGEST = prediction_identity_digest(PREDICTION_REFS)


def source_record():
    return {
        "record_type": "KnifeExecutionFactRecord",
        "action_result_id": "AR-1", "case_id": "C1", "run_id": "R1",
        "engine_state_version_at_selection": 2, "engine_state_sequence_at_selection": 3,
        "action_plan_receipt_id": "PR-1", "action_id": "A-1",
        "candidate_view_snapshot_id": "CV-1",
        "mechanism_identity_refs": [{"mechanism_id": "M-1"}],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "execution_status": "executed", "quality_flags": ["meter_verified"],
        "observations": [{"observation_id": "O-1", "value": 24, "unit": "V"}],
    }


def envelope(saved):
    return {
        "contract": "EngineKnifeExecutionIngestionRequest", "contract_version": "0.2",
        "command": "consume_knife_ledger_event", "status": "ready_for_engine_consumer",
        "write_authority": "Engine_only", "evidence_adjudication_owner": "Engine",
        "raw_observation_source": "knife_ledger_only",
        "ledger_event_id": saved["ledger_event_id"], "ledger_event_hash": saved["event_hash"],
        "ledger_sequence": saved["sequence"], "action_result_id": "AR-1",
        "case_id": "C1", "run_id": "R1", "action_id": "A-1",
        "expected_engine_state_version": 2, "expected_engine_state_sequence": 3,
        "action_plan_receipt_id": "PR-1", "candidate_view_snapshot_id": "CV-1",
        "execution_status": "executed", "quality_flags": ["meter_verified"],
        "raw_observation_ids": ["O-1"],
        "mechanism_identity_refs": [{"mechanism_id": "M-1"}],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "requested_engine_outputs": ["new_state_packet"], "limitations": ["pending review only"],
    }


class EngineEvidenceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.ledger = KnifeLedgerStore(root / "knife.sqlite3")
        self.saved = self.ledger.append_execution_fact(source_record())
        self.path = root / "engine.sqlite3"
        self.inbox = EngineInboxStore(self.path)
        self.inbox.enqueue(envelope(self.saved))
        self.registry = EngineEvidenceRegistry(self.path, inbox_store=self.inbox)

    def tearDown(self):
        self.temp.cleanup()

    def register(self):
        return self.registry.register_from_inbox(
            self.saved["ledger_event_id"], expected_event_hash=self.saved["event_hash"],
            ledger_store=self.ledger,
        )

    def test_registers_pending_reference_without_raw_reading_values(self):
        result = self.register()
        self.assertEqual(result["status"], "registered_pending_review")
        record = result["record"]
        self.assertEqual(record["adjudication_status"], "pending_review")
        self.assertEqual(record["evidence_semantics"], "raw_observation_reference_pending_engine_review")
        self.assertEqual(record["observation_ids"], ["O-1"])
        self.assertNotIn("observations", record)
        self.assertNotIn("value", record)

    def test_retry_is_idempotent(self):
        first, second = self.register(), self.register()
        self.assertEqual(first["status"], "registered_pending_review")
        self.assertEqual(second["status"], "idempotent_replay")
        self.assertEqual(first["registry_sequence"], second["registry_sequence"])

    def test_wrong_source_hash_is_rejected(self):
        result = self.registry.register_from_inbox(
            self.saved["ledger_event_id"], expected_event_hash="b" * 64,
            ledger_store=self.ledger,
        )
        self.assertEqual(result["status"], "error")

    def test_missing_inbox_event_is_rejected(self):
        result = self.registry.register_from_inbox(
            "KLE-missing", expected_event_hash="a" * 64, ledger_store=self.ledger,
        )
        self.assertEqual(result["status"], "error")

    def test_requires_authoritative_ledger_reader(self):
        result = self.registry.register_from_inbox(
            self.saved["ledger_event_id"], expected_event_hash=self.saved["event_hash"],
            ledger_store=None,
        )
        self.assertEqual(result["status"], "error")

    def test_tampered_inbox_reference_is_rejected_against_ledger(self):
        with self.inbox._connect() as db:
            db.execute("DROP TRIGGER engine_inbox_no_update")
            row = db.execute("SELECT envelope_json FROM engine_ingestion_inbox").fetchone()
            import json, hashlib
            item = json.loads(row["envelope_json"])
            item["raw_observation_ids"] = ["O-FAKE"]
            canonical = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
            db.execute("UPDATE engine_ingestion_inbox SET envelope_json=?, envelope_hash=?",
                       (canonical, hashlib.sha256(canonical.encode()).hexdigest()))
        result = self.register()
        self.assertEqual(result["status"], "error")

    def test_tampered_ledger_is_rejected_by_verified_read(self):
        with self.ledger._connect() as db:
            db.execute("DROP TRIGGER knife_ledger_no_update")
            db.execute("UPDATE knife_ledger_events SET payload_json='{}'")
        result = self.register()
        self.assertEqual(result["status"], "error")

    def test_restart_preserves_pending_record(self):
        result = self.register()
        reopened = EngineEvidenceRegistry(self.path, inbox_store=EngineInboxStore(self.path))
        saved = reopened.get(result["record"]["evidence_record_id"])
        self.assertEqual(saved["record"]["adjudication_status"], "pending_review")

    def test_no_production_authority_means_adjudication_fails_closed(self):
        self.register()
        result = self.registry.apply_adjudication("EPR-any", decision="accepted", reviewer_id="fake")
        self.assertEqual(result["status"], "blocked_no_engine_adjudication_authority")

    def test_registry_and_inbox_must_share_database(self):
        with self.assertRaises(ValueError):
            EngineEvidenceRegistry(Path(self.temp.name) / "other.sqlite3", inbox_store=self.inbox)

    def test_requires_explicit_durable_database(self):
        with self.assertRaises(ValueError):
            EngineEvidenceRegistry(":memory:", inbox_store=self.inbox)

    def test_readback_verifies_indexed_identity(self):
        result = self.register()
        evidence_id = result["record"]["evidence_record_id"]
        with self.registry._connect() as db:
            db.execute("DROP TRIGGER engine_pending_evidence_no_update")
            db.execute("UPDATE engine_pending_evidence SET case_id='TAMPERED'")
        with self.assertRaises(RuntimeError):
            self.registry.get(evidence_id)

    def test_records_are_immutable(self):
        self.register()
        with self.assertRaises(Exception):
            with self.registry._connect() as db:
                db.execute("UPDATE engine_pending_evidence SET adjudication_status='accepted'")


if __name__ == "__main__":
    unittest.main()
