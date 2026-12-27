import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine_runtime.event_inbox_store import EngineInboxStore
from engine_runtime.evidence_registry import EngineEvidenceRegistry
from knife_ledger_store import KnifeLedgerStore
from engine_ingestion_contract import build_engine_ingestion_request
from prediction_identity import prediction_identity_digest

PREDICTION_REFS = [{"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}]
PREDICTION_DIGEST = prediction_identity_digest(PREDICTION_REFS)


def packet():
    return {
        "owner": "Engine", "case_id": "CASE-1", "run_id": "RUN-1",
        "state_version": 7, "state_sequence": 12,
        "candidate_views": {"snapshot_id": "CV-7"},
        "action_plan_receipts": [{
            "owner": "Engine", "action_plan_receipt_id": "PLAN-1",
            "case_id": "CASE-1", "run_id": "RUN-1",
            "state_version": 7, "state_sequence": 12,
            "candidate_view_snapshot_id": "CV-7",
            "prediction_identity_digest": PREDICTION_DIGEST,
        }],
        "mechanism_predictions": PREDICTION_REFS,
    }


def record():
    return {
        "record_type": "KnifeExecutionFactRecord",
        "action_result_id": "AR-1", "case_id": "CASE-1", "run_id": "RUN-1",
        "action_plan_receipt_id": "PLAN-1",
        "engine_state_version_at_selection": 7, "engine_state_sequence_at_selection": 12,
        "action_id": "ACT-1", "candidate_view_snapshot_id": "CV-7",
        "mechanism_identity_refs": [{"mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "execution_status": "executed",
        "observations": [{"observation_id": "OBS-1", "value": 24}],
        "quality_flags": [], "interpretation_authority": "Engine_only",
        "knife_evidence_adjudication": "PROHIBITED",
    }


class EngineInboxIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.ledger = KnifeLedgerStore(root / "knife.sqlite3")
        self.inbox = EngineInboxStore(root / "engine.sqlite3")
        self.record = record()
        self.saved = self.ledger.append_execution_fact(self.record)

    def tearDown(self):
        self.temp.cleanup()

    def build(self):
        return build_engine_ingestion_request(
            packet(), self.record, ledger_event_id=self.saved["ledger_event_id"],
            action_plan_receipt_id="PLAN-1", ledger_store=self.ledger
        )

    def test_real_knife_ledger_event_becomes_reference_only_pending_engine_inbox_item(self):
        built = self.build()
        self.assertEqual(built["status"], "request_built")
        request = built["request"]
        self.assertNotIn("observations", request)
        self.assertEqual(request["raw_observation_ids"], ["OBS-1"])
        queued = self.inbox.enqueue(request)
        self.assertEqual(queued["status"], "queued_for_engine_adjudication")
        persisted = self.inbox.get(self.saved["ledger_event_id"])
        self.assertEqual(persisted["status"], "pending_adjudication")
        self.assertEqual(persisted["envelope"]["ledger_event_hash"], self.saved["event_hash"])
        self.assertNotIn("observations", persisted["envelope"])

    def test_full_ledger_to_inbox_to_engine_pending_registry_chain(self):
        request = self.build()["request"]
        queued = self.inbox.enqueue(request)
        self.assertEqual(queued["status"], "queued_for_engine_adjudication")
        registry = EngineEvidenceRegistry(self.inbox.database_path, inbox_store=self.inbox)
        result = registry.register_from_inbox(
            self.saved["ledger_event_id"], expected_event_hash=self.saved["event_hash"],
            ledger_store=self.ledger,
        )
        self.assertEqual(result["status"], "registered_pending_review")
        self.assertEqual(result["record"]["observation_ids"], ["OBS-1"])
        self.assertEqual(result["record"]["adjudication_status"], "pending_review")
        self.assertNotIn("observations", result["record"])
        replay = registry.register_from_inbox(
            self.saved["ledger_event_id"], expected_event_hash=self.saved["event_hash"],
            ledger_store=self.ledger,
        )
        self.assertEqual(replay["status"], "idempotent_replay")

    def test_retry_is_idempotent_across_store_reopen(self):
        request = self.build()["request"]
        first = self.inbox.enqueue(request)
        reopened = EngineInboxStore(self.inbox.database_path)
        second = reopened.enqueue(request)
        self.assertEqual(first["status"], "queued_for_engine_adjudication")
        self.assertEqual(second["status"], "idempotent_replay")

    def test_same_event_with_stale_state_envelope_is_rejected_as_conflict(self):
        request = self.build()["request"]
        self.inbox.enqueue(request)
        changed = dict(request)
        changed["expected_engine_state_version"] = 8
        self.assertEqual(self.inbox.enqueue(changed)["status"], "conflict")


if __name__ == "__main__":
    unittest.main()
