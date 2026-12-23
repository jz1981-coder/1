"""Tests for the Engine-owned pending evidence registry."""
import tempfile
import unittest
from pathlib import Path

from engine_runtime.event_inbox_store import EngineInboxStore
from engine_runtime.evidence_registry import EngineEvidenceRegistry


def envelope():
    return {
        "contract": "EngineKnifeExecutionIngestionRequest", "contract_version": "0.1",
        "command": "consume_knife_ledger_event", "status": "ready_for_engine_consumer",
        "write_authority": "Engine_only", "evidence_adjudication_owner": "Engine",
        "raw_observation_source": "knife_ledger_only",
        "ledger_event_id": "KLE-1", "ledger_event_hash": "a" * 64, "ledger_sequence": 1,
        "action_result_id": "AR-1", "case_id": "C1", "run_id": "R1", "action_id": "A-1",
        "expected_engine_state_version": 2, "expected_engine_state_sequence": 3,
        "action_plan_receipt_id": "PR-1", "candidate_view_snapshot_id": "CV-1",
        "execution_status": "executed", "quality_flags": ["meter_verified"],
        "raw_observation_ids": ["O-1"],
        "mechanism_identity_refs": [{"mechanism_id": "M-1"}],
        "prediction_identity_refs": [{"prediction_id": "P-1"}],
        "requested_engine_outputs": ["new_state_packet"], "limitations": ["pending review only"],
    }


class EngineEvidenceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "engine.sqlite3"
        self.inbox = EngineInboxStore(self.path)
        self.inbox.enqueue(envelope())
        self.registry = EngineEvidenceRegistry(self.path, inbox_store=self.inbox)

    def tearDown(self):
        self.temp.cleanup()

    def test_registers_pending_reference_without_raw_reading_values(self):
        result = self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        self.assertEqual(result["status"], "registered_pending_review")
        record = result["record"]
        self.assertEqual(record["adjudication_status"], "pending_review")
        self.assertEqual(record["evidence_semantics"], "raw_observation_reference_pending_engine_review")
        self.assertEqual(record["observation_ids"], ["O-1"])
        self.assertNotIn("observations", record)
        self.assertNotIn("value", record)

    def test_retry_is_idempotent(self):
        first = self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        second = self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        self.assertEqual(first["status"], "registered_pending_review")
        self.assertEqual(second["status"], "idempotent_replay")
        self.assertEqual(first["registry_sequence"], second["registry_sequence"])
        self.assertEqual(first["record"]["ledger_event_id"], second["record"]["ledger_event_id"])

    def test_wrong_source_hash_is_rejected(self):
        result = self.registry.register_from_inbox("KLE-1", expected_event_hash="b" * 64)
        self.assertEqual(result["status"], "error")

    def test_missing_inbox_event_is_rejected(self):
        result = self.registry.register_from_inbox("KLE-missing", expected_event_hash="a" * 64)
        self.assertEqual(result["status"], "error")

    def test_restart_preserves_pending_record(self):
        result = self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        reopened_inbox = EngineInboxStore(self.path)
        reopened = EngineEvidenceRegistry(self.path, inbox_store=reopened_inbox)
        saved = reopened.get(result["record"]["evidence_record_id"])
        self.assertEqual(saved["record"]["adjudication_status"], "pending_review")

    def test_no_production_authority_means_adjudication_fails_closed(self):
        self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        result = self.registry.apply_adjudication("EPR-any", decision="accepted", reviewer_id="fake")
        self.assertEqual(result["status"], "blocked_no_engine_adjudication_authority")

    def test_registry_and_inbox_must_share_database(self):
        other = Path(self.temp.name) / "other.sqlite3"
        with self.assertRaises(ValueError):
            EngineEvidenceRegistry(other, inbox_store=self.inbox)

    def test_requires_explicit_durable_database(self):
        with self.assertRaises(ValueError):
            EngineEvidenceRegistry(":memory:", inbox_store=self.inbox)

    def test_readback_verifies_indexed_identity(self):
        result = self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        evidence_id = result["record"]["evidence_record_id"]
        with self.registry._connect() as db:
            db.execute("DROP TRIGGER engine_pending_evidence_no_update")
            db.execute("UPDATE engine_pending_evidence SET case_id='TAMPERED'")
        with self.assertRaises(RuntimeError):
            self.registry.get(evidence_id)

    def test_records_are_immutable(self):
        self.registry.register_from_inbox("KLE-1", expected_event_hash="a" * 64)
        with self.assertRaises(Exception):
            with self.registry._connect() as db:
                db.execute("UPDATE engine_pending_evidence SET adjudication_status='accepted'")


if __name__ == "__main__":
    unittest.main()
