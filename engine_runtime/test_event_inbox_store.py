import tempfile
import unittest
from pathlib import Path

from engine_runtime.event_inbox_store import EngineInboxStore


def envelope():
    return {
        "contract": "EngineKnifeExecutionIngestionRequest",
        "status": "ready_for_engine_consumer",
        "write_authority": "Engine_only", "evidence_adjudication_owner": "Engine",
        "raw_observation_source": "knife_ledger_only",
        "ledger_event_id": "KLE-1", "ledger_event_hash": "a" * 64, "ledger_sequence": 1,
        "action_result_id": "AR-1", "case_id": "C1", "run_id": "R1",
        "expected_engine_state_version": 2, "expected_engine_state_sequence": 3,
        "action_plan_receipt_id": "PR-1", "candidate_view_snapshot_id": "CV-1",
        "raw_observation_ids": ["O-1"],
        "mechanism_identity_refs": [{"mechanism_id": "M-1"}],
        "prediction_identity_refs": [{"prediction_id": "P-1"}],
    }


class EngineInboxStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "engine.sqlite3"
        self.store = EngineInboxStore(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_persists_reference_only_pending_event(self):
        result = self.store.enqueue(envelope())
        self.assertEqual(result["status"], "queued_for_engine_adjudication")
        saved = self.store.get("KLE-1")
        self.assertEqual(saved["status"], "pending_adjudication")
        self.assertNotIn("observations", saved["envelope"])
        self.assertEqual(saved["envelope"]["raw_observation_ids"], ["O-1"])

    def test_identical_retry_is_idempotent(self):
        first = self.store.enqueue(envelope())
        second = self.store.enqueue(envelope())
        self.assertEqual(first["status"], "queued_for_engine_adjudication")
        self.assertEqual(second["status"], "idempotent_replay")
        self.assertEqual(first["inbox_sequence"], second["inbox_sequence"])

    def test_event_or_action_result_reuse_with_different_envelope_is_conflict(self):
        self.store.enqueue(envelope())
        changed = envelope()
        changed["expected_engine_state_version"] = 99
        self.assertEqual(self.store.enqueue(changed)["status"], "conflict")

    def test_rejects_raw_observation_duplication(self):
        item = envelope()
        item["observations"] = [{"observation_id": "O-1", "value": 5}]
        with self.assertRaises(ValueError):
            self.store.enqueue(item)

    def test_rejects_wrong_authority_and_non_ready_request(self):
        for field, value in (("write_authority", "Knife"), ("status", "draft"),
                             ("raw_observation_source", "inline_payload")):
            item = envelope()
            item[field] = value
            with self.assertRaises(ValueError):
                self.store.enqueue(item)

    def test_requires_explicit_durable_path(self):
        with self.assertRaises(ValueError):
            EngineInboxStore(":memory:")

    def test_reopen_preserves_pending_inbox(self):
        self.store.enqueue(envelope())
        reopened = EngineInboxStore(self.path)
        self.assertEqual(reopened.get("KLE-1")["status"], "pending_adjudication")

    def test_immutability_and_integrity(self):
        self.store.enqueue(envelope())
        with self.assertRaises(Exception):
            with self.store._connect() as db:
                db.execute("UPDATE engine_ingestion_inbox SET status='pending_adjudication'")
        self.assertEqual(self.store.verify_integrity()["status"], "valid")


if __name__ == "__main__":
    unittest.main()
