import copy
import tempfile
import unittest
from pathlib import Path

from knife_ledger_store import KnifeLedgerStore

from engine_ingestion_contract import build_engine_ingestion_request
from prediction_identity import prediction_identity_digest

PREDICTION_REFS = [{"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}]
PREDICTION_DIGEST = prediction_identity_digest(PREDICTION_REFS)


def engine_packet():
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


def result_record():
    return {
        "record_type": "KnifeExecutionFactRecord",
        "action_result_id": "AR-1", "case_id": "CASE-1", "run_id": "RUN-1",
        "action_plan_receipt_id": "PLAN-1",
        "engine_state_version_at_selection": 7,
        "engine_state_sequence_at_selection": 12,
        "action_id": "ACT-1", "candidate_view_snapshot_id": "CV-7",
        "mechanism_identity_refs": [{"mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "execution_status": "executed", "observations": [{"observation_id": "OBS-1", "value": 24}],
        "quality_flags": [], "interpretation_authority": "Engine_only",
        "knife_evidence_adjudication": "PROHIBITED",
    }


class EngineIngestionContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = KnifeLedgerStore(Path(self.temp.name) / "ledger.sqlite3")
        self.saved = self.store.append_execution_fact(result_record())

    def tearDown(self):
        self.temp.cleanup()

    def build(self, packet=None, record=None, **kwargs):
        return build_engine_ingestion_request(
            packet or engine_packet(), record or result_record(),
            ledger_event_id=self.saved["ledger_event_id"], action_plan_receipt_id="PLAN-1",
            ledger_store=self.store, **kwargs
        )

    def test_rejects_execution_digest_not_bound_to_engine_receipt(self):
        p = engine_packet()
        p["action_plan_receipts"][0]["prediction_identity_digest"] = "0" * 64
        out = self.build(packet=p)
        self.assertEqual(out["status"], "error")
        self.assertTrue(any("complete current Engine prediction" in error for error in out["errors"]))

    def test_builds_reference_only_request_without_copying_raw_readings(self):
        out = self.build()
        self.assertEqual(out["status"], "request_built")
        req = out["request"]
        self.assertEqual(req["ledger_event_id"], self.saved["ledger_event_id"])
        self.assertEqual(req["ledger_event_hash"], self.saved["event_hash"])
        self.assertEqual(req["raw_observation_source"], "knife_ledger_only")
        self.assertEqual(req["raw_observation_ids"], ["OBS-1"])
        self.assertNotIn("observations", req)
        self.assertEqual(req["evidence_adjudication_owner"], "Engine")

    def test_rejects_non_engine_packet(self):
        p = engine_packet()
        p["owner"] = "Knife"
        self.assertEqual(self.build(packet=p)["status"], "error")

    def test_rejects_wrong_case_or_run(self):
        r = result_record()
        r["case_id"] = "OTHER"
        self.assertEqual(self.build(record=r)["status"], "error")
        r = result_record()
        r["run_id"] = "OTHER"
        self.assertEqual(self.build(record=r)["status"], "error")

    def test_rejects_stale_engine_state(self):
        r = result_record()
        r["engine_state_sequence_at_selection"] = 11
        self.assertEqual(self.build(record=r)["status"], "error")

    def test_rejects_candidate_snapshot_mismatch(self):
        r = result_record()
        r["candidate_view_snapshot_id"] = "OLD"
        self.assertEqual(self.build(record=r)["status"], "error")

    def test_rejects_plan_receipt_mismatch_with_frozen_result_record(self):
        r = result_record()
        r["action_plan_receipt_id"] = "OTHER-PLAN"
        self.assertEqual(self.build(record=r)["status"], "error")

    def test_rejects_missing_ledger_or_plan_reference(self):
        p, r = engine_packet(), result_record()
        self.assertEqual(build_engine_ingestion_request(
            p, r, ledger_event_id="", action_plan_receipt_id="PLAN-1", ledger_store=self.store
        )["status"], "error")
        self.assertEqual(build_engine_ingestion_request(
            p, r, ledger_event_id=self.saved["ledger_event_id"], action_plan_receipt_id=" ",
            ledger_store=self.store
        )["status"], "error")

    def test_rejects_plan_receipt_not_present_in_engine_state(self):
        p = engine_packet()
        p["action_plan_receipts"] = []
        self.assertEqual(self.build(packet=p)["status"], "error")

    def test_rejects_stale_plan_receipt(self):
        p = engine_packet()
        p["action_plan_receipts"][0]["state_sequence"] = 11
        self.assertEqual(self.build(packet=p)["status"], "error")

    def test_rejects_unexecuted_record(self):
        r = result_record()
        r["execution_status"] = "not_executed"
        self.assertEqual(self.build(record=r)["status"], "error")

    def test_rejects_knife_evidence_adjudication(self):
        r = result_record()
        r["knife_evidence_adjudication"] = "ALLOWED"
        self.assertEqual(self.build(record=r)["status"], "error")

    def test_does_not_mutate_inputs(self):
        p, r = engine_packet(), result_record()
        before = copy.deepcopy((p, r))
        self.build(packet=p, record=r)
        self.assertEqual((p, r), before)

    def test_rejects_nonexistent_ledger_event(self):
        out = build_engine_ingestion_request(
            engine_packet(), result_record(), ledger_event_id="KLE-MISSING",
            action_plan_receipt_id="PLAN-1", ledger_store=self.store
        )
        self.assertEqual(out["status"], "error")

    def test_rejects_record_not_matching_persisted_event(self):
        changed = result_record()
        changed["observations"][0]["value"] = 99
        self.assertEqual(self.build(record=changed)["status"], "error")

    def test_requires_authoritative_ledger_store(self):
        out = build_engine_ingestion_request(
            engine_packet(), result_record(), ledger_event_id=self.saved["ledger_event_id"],
            action_plan_receipt_id="PLAN-1", ledger_store=None
        )
        self.assertEqual(out["status"], "error")

    def test_flags_that_engine_consumer_must_independently_verify_references(self):
        req = self.build()["request"]
        self.assertTrue(any("independently verify" in item for item in req["limitations"]))
        self.assertEqual(req["write_authority"], "Engine_only")


if __name__ == "__main__":
    unittest.main()
