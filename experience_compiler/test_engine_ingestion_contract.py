import copy
import unittest

from engine_ingestion_contract import build_engine_ingestion_request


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
        }],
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
        "prediction_identity_refs": [{"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}],
        "execution_status": "executed", "observations": [{"observation_id": "OBS-1", "value": 24}],
        "quality_flags": [], "interpretation_authority": "Engine_only",
        "knife_evidence_adjudication": "PROHIBITED",
    }


class EngineIngestionContractTests(unittest.TestCase):
    def build(self, packet=None, record=None, **kwargs):
        return build_engine_ingestion_request(
            packet or engine_packet(), record or result_record(),
            ledger_event_id="LEDGER-1", action_plan_receipt_id="PLAN-1", **kwargs
        )

    def test_builds_reference_only_request_without_copying_raw_readings(self):
        out = self.build()
        self.assertEqual(out["status"], "request_built")
        req = out["request"]
        self.assertEqual(req["ledger_event_id"], "LEDGER-1")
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
        self.assertEqual(build_engine_ingestion_request(p, r, ledger_event_id="", action_plan_receipt_id="PLAN-1")["status"], "error")
        self.assertEqual(build_engine_ingestion_request(p, r, ledger_event_id="LEDGER-1", action_plan_receipt_id=" ")["status"], "error")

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

    def test_flags_that_engine_consumer_must_verify_authoritative_references(self):
        req = self.build()["request"]
        self.assertTrue(any("authoritative stores" in item for item in req["limitations"]))
        self.assertEqual(req["write_authority"], "Engine_only")


if __name__ == "__main__":
    unittest.main()
