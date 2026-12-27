import copy
import tempfile
import unittest
from pathlib import Path

from knife_ledger_store import KnifeLedgerStore
from prediction_identity import prediction_identity_digest

from knife_result_protocol import (
    accept_engine_update,
    record_action_result,
    record_and_persist_action_result,
    replan_after_engine_update,
)


def packet(version=1, sequence=1, processed=None, **extra):
    value = {
        "owner": "Engine",
        "case_id": "CASE-1",
        "run_id": "RUN-1",
        "state_version": version,
        "state_sequence": sequence,
        "processed_action_result_ids": processed or [],
        "action_plan_receipts": [{
            "owner": "Engine", "action_plan_receipt_id": "PLAN-1",
            "case_id": "CASE-1", "run_id": "RUN-1",
            "state_version": version, "state_sequence": sequence,
            "candidate_view_snapshot_id": f"SNAP-{version}",
        }],
        "mechanism_identity_snapshots": [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
        ],
        "candidate_views": {
            "snapshot_id": f"SNAP-{version}", "candidate_count": 2, "sigma": 0.8,
            "rows": [
                {"view_row_id": "CAND-1", "row_no": 1, "row_status": "active",
                 "explanation_claim": "M1 explanation", "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}],
                 "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["FACT-1"], "score_inherited": False},
                {"view_row_id": "CAND-2", "row_no": 2, "row_status": "active",
                 "explanation_claim": "M2 explanation", "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"}],
                 "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["FACT-2"], "score_inherited": False}
            ]
        },
        "mechanism_predictions": [
            {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
            {"prediction_id": "P2", "mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
        ],
    }
    prediction_digest = prediction_identity_digest([
        {field: row[field] for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id")}
        for row in value["mechanism_predictions"]
    ])
    value["action_plan_receipts"][0]["prediction_identity_digest"] = prediction_digest
    value.update(extra)
    return value


def action_pool(version=1, sequence=1):
    prediction_digest = prediction_identity_digest([
        {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
        {"prediction_id": "P2", "mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
    ])
    matrix = [
        {"outcome": "high", "next_path": "Engine interprets", "mechanism_effects": [
            {"mechanism_id": "M1", "interpretation": "A"},
            {"mechanism_id": "M2", "interpretation": "B"},
        ]},
        {"outcome": "low", "next_path": "Engine interprets", "mechanism_effects": [
            {"mechanism_id": "M1", "interpretation": "B"},
            {"mechanism_id": "M2", "interpretation": "A"},
        ]},
    ]
    return {
        "status": "assembled",
        "plan": {
            "case_id": "CASE-1",
            "run_id": "RUN-1",
            "action_plan_receipt_id": "PLAN-1",
            "prediction_identity_digest": prediction_digest,
            "engine_state_version": version,
            "engine_state_sequence": sequence,
            "engine_mechanism_ids": ["M1", "M2"],
            "engine_mechanism_identity_snapshots": [
                {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
                {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
            ],
            "candidate_views": {
                "snapshot_id": f"SNAP-{version}", "candidate_count": 2, "sigma": 0.8,
                "rows": [
                    {"view_row_id": "CAND-1", "row_no": 1, "row_status": "active",
                     "explanation_claim": "M1 explanation", "composition_type": "single_mechanism",
                     "member_registrations": [{"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}],
                     "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                     "score_basis_refs": ["FACT-1"], "score_inherited": False},
                    {"view_row_id": "CAND-2", "row_no": 2, "row_status": "active",
                     "explanation_claim": "M2 explanation", "composition_type": "single_mechanism",
                     "member_registrations": [{"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"}],
                     "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                     "score_basis_refs": ["FACT-2"], "score_inherited": False}
                ]
            },
            "actions": [{
                "action_id": "A1",
                "origin": "physical_model",
                "mechanism_refs": [
                    {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
                    {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
                ],
                "prediction_refs": [
                    {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
                    {"prediction_id": "P2", "mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
                ],
                "prediction_matrix": matrix,
            }],
        },
    }


def selection():
    return {"status": "selected", "selected_action_id": "A1"}


def execution(**overrides):
    value = {
        "action_result_id": "RESULT-1",
        "execution_status": "executed",
        "executed_at": "2026-12-18T10:00:00-08:00",
        "observations": [{
            "observation_id": "OBS-1",
            "kind": "numeric_measurement",
            "value": 24.1,
            "unit": "V",
            "source": "cabinet terminal X1",
            "method": "multimeter DC voltage",
            "instrument_id": "METER-7",
            "range": "0-600V DC",
            "calibration_status": "valid",
            "measurement_status": "valid",
            "observed_at": "2026-12-18T10:00:02-08:00",
            "window_id": "FAULT-WINDOW-1",
        }],
        "fault_window_status": "preserved",
        "deviations": [],
        "operator_qualification": "qualified electrical technician",
        "restoration_status": "restored",
        "raw_notes": "Raw reading only; no diagnosis.",
    }
    value.update(overrides)
    return value


def recorded():
    return record_action_result(packet(), action_pool(), selection(), execution())


def updated_packet():
    return packet(
        version=2,
        sequence=2,
        processed=["RESULT-1"],
        triggering_action_result_id="RESULT-1",
        supersedes_state_version=1,
    )


class KnifeResultProtocolTests(unittest.TestCase):
    def test_rejects_receipt_digest_mismatch_even_when_state_snapshot_matches(self):
        p = packet()
        p["action_plan_receipts"][0]["prediction_identity_digest"] = "0" * 64
        result = record_action_result(p, action_pool(), selection(), execution())
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("prediction revision set" in error for error in result["errors"]))

    def test_record_and_persist_writes_real_ledger_event(self):
        with tempfile.TemporaryDirectory() as temp:
            store = KnifeLedgerStore(Path(temp) / "knife.sqlite3")
            result = record_and_persist_action_result(
                packet(), action_pool(), selection(), execution(), ledger_store=store
            )
            self.assertEqual(result["status"], "facts_recorded")
            self.assertEqual(result["persistence_status"], "durable_append_confirmed")
            event = store.get_event(result["ledger_event_id"])
            self.assertEqual(event["payload"], result["result_record"])
            self.assertEqual(store.verify_chain()["status"], "valid")

    def test_failed_execution_validation_is_not_written_to_ledger(self):
        with tempfile.TemporaryDirectory() as temp:
            store = KnifeLedgerStore(Path(temp) / "knife.sqlite3")
            result = record_and_persist_action_result(
                packet(), action_pool(), selection(),
                execution(execution_status="not_executed"), ledger_store=store
            )
            self.assertEqual(result["status"], "not_admissible")
            self.assertEqual(store.verify_chain()["event_count"], 0)

    def test_records_completed_execution_as_facts_only(self):
        self.assertEqual(recorded()["result_record"]["action_plan_receipt_id"], "PLAN-1")
        result = recorded()
        self.assertEqual(result["status"], "facts_recorded")
        record = result["result_record"]
        self.assertEqual(record["interpretation_authority"], "Engine_only")
        self.assertEqual(record["knife_evidence_adjudication"], "PROHIBITED")
        self.assertEqual(record["observations"][0]["unit"], "V")
        self.assertEqual(record["mechanism_identity_refs"][0]["registration_id"], "REG-1")
        self.assertEqual(record["prediction_identity_refs"][1]["revision_id"], "REV-2")
        self.assertEqual(record["candidate_view_snapshot_id"], "SNAP-1")
        self.assertEqual(record["candidate_view_row_ids"], ["CAND-1", "CAND-2"])

    def test_rejects_numeric_observation_without_unit(self):
        obs = execution()["observations"][0]
        del obs["unit"]
        result = record_action_result(packet(), action_pool(), selection(), execution(observations=[obs]))
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unit" in e for e in result["errors"]))

    def test_rejects_numeric_observation_without_instrument_range_or_calibration(self):
        obs = execution()["observations"][0]
        del obs["instrument_id"]
        del obs["range"]
        del obs["calibration_status"]
        result = record_action_result(packet(), action_pool(), selection(), execution(observations=[obs]))
        self.assertEqual(result["status"], "error")
        self.assertGreaterEqual(len(result["errors"]), 3)

    def test_rejects_observation_without_source_or_time_window(self):
        obs = execution()["observations"][0]
        del obs["source"]
        del obs["window_id"]
        result = record_action_result(packet(), action_pool(), selection(), execution(observations=[obs]))
        self.assertEqual(result["status"], "error")

    def test_saturated_measurement_is_preserved_but_flagged_for_engine_review(self):
        obs = execution()["observations"][0]
        obs["measurement_status"] = "saturated"
        result = record_action_result(packet(), action_pool(), selection(), execution(observations=[obs]))
        self.assertEqual(result["status"], "facts_recorded_engine_review_required")
        self.assertIn("measurement_quality_not_valid", result["result_record"]["quality_flags"])

    def test_requires_reason_when_calibration_is_not_applicable(self):
        obs = execution()["observations"][0]
        obs["calibration_status"] = "not_applicable_with_reason"
        result = record_action_result(packet(), action_pool(), selection(), execution(observations=[obs]))
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("calibration_reason" in e for e in result["errors"]))

    def test_nonexecuted_action_cannot_be_submitted_as_result(self):
        result = record_action_result(packet(), action_pool(), selection(), execution(execution_status="not_executed"))
        self.assertEqual(result["status"], "not_admissible")

    def test_partial_execution_is_preserved_as_facts_for_engine_review(self):
        result = record_action_result(packet(), action_pool(), selection(), execution(execution_status="partially_executed"))
        self.assertEqual(result["status"], "facts_recorded_engine_review_required")
        self.assertIn("partial_execution", result["result_record"]["quality_flags"])

    def test_deviation_is_recorded_but_not_adjudicated_by_knife(self):
        result = record_action_result(packet(), action_pool(), selection(), execution(deviations=["sampling delayed"]))
        self.assertEqual(result["status"], "facts_recorded_engine_review_required")
        self.assertIn("execution_deviation", result["result_record"]["quality_flags"])
        self.assertEqual(result["result_record"]["knife_evidence_adjudication"], "PROHIBITED")

    def test_fault_window_loss_is_flagged_for_engine_review(self):
        result = record_action_result(packet(), action_pool(), selection(), execution(fault_window_status="lost"))
        self.assertEqual(result["status"], "facts_recorded_engine_review_required")
        self.assertIn("fault_window_not_preserved", result["result_record"]["quality_flags"])

    def test_rejects_stale_action_pool_at_result_capture(self):
        result = record_action_result(packet(version=2), action_pool(version=1), selection(), execution())
        self.assertEqual(result["status"], "error")

    def test_rejects_replayed_result_id(self):
        result = record_action_result(packet(processed=["RESULT-1"]), action_pool(), selection(), execution())
        self.assertEqual(result["status"], "error")

    def test_accepts_only_linked_monotonic_engine_update(self):
        result = recorded()["result_record"]
        accepted = accept_engine_update(packet(), result, updated_packet())
        self.assertEqual(accepted["status"], "engine_update_accepted")

    def test_rejects_engine_update_without_version_increment(self):
        result = recorded()["result_record"]
        stale = updated_packet()
        stale["state_version"] = 1
        self.assertEqual(accept_engine_update(packet(), result, stale)["status"], "error")

    def test_rejects_engine_update_without_sequence_increment(self):
        result = recorded()["result_record"]
        stale = updated_packet()
        stale["state_sequence"] = 1
        self.assertEqual(accept_engine_update(packet(), result, stale)["status"], "error")

    def test_rejects_update_not_linked_to_action_result(self):
        result = recorded()["result_record"]
        stale = updated_packet()
        stale["triggering_action_result_id"] = "OTHER"
        self.assertEqual(accept_engine_update(packet(), result, stale)["status"], "error")

    def test_rejects_result_record_from_an_old_engine_state(self):
        result = recorded()["result_record"]
        result["engine_state_sequence_at_selection"] = 0
        self.assertEqual(accept_engine_update(packet(), result, updated_packet())["status"], "error")

    def test_replanning_requires_exact_new_engine_packet(self):
        result = recorded()["result_record"]
        accepted = accept_engine_update(packet(), result, updated_packet())
        stale_pool = action_pool(version=1, sequence=1)
        result = replan_after_engine_update(
            accepted, updated_packet(), stale_pool,
            global_safety_status="pass", site_reviews={},
        )
        self.assertEqual(result["status"], "error")

    def test_replanning_runs_selector_only_on_new_state_pool(self):
        result = recorded()["result_record"]
        new_packet = updated_packet()
        accepted = accept_engine_update(packet(), result, new_packet)
        new_pool = action_pool(version=2, sequence=2)
        result = replan_after_engine_update(
            accepted, new_packet, new_pool,
            global_safety_status="unknown", site_reviews={},
        )
        self.assertEqual(result["status"], "replanned")
        self.assertEqual(result["engine_state_version"], 2)
        self.assertEqual(result["selection"]["status"], "no_action")

    def test_qualitative_observation_can_be_unitless_but_provenanced(self):
        obs = {
            "observation_id": "OBS-Q",
            "kind": "visual_observation",
            "value": "indicator flickered",
            "source": "HMI alarm history",
            "method": "recorded visual observation",
            "observed_at": "2026-12-18T10:00:02-08:00",
            "window_id": "FAULT-WINDOW-1",
        }
        result = record_action_result(packet(), action_pool(), selection(), execution(observations=[obs]))
        self.assertEqual(result["status"], "facts_recorded")

    def test_input_objects_are_not_mutated(self):
        p, pool_value, ex = packet(), action_pool(), execution()
        before = copy.deepcopy((p, pool_value, ex))
        record_action_result(p, pool_value, selection(), ex)
        self.assertEqual((p, pool_value, ex), before)



    def test_rejects_action_pool_with_different_mechanism_identity_snapshot(self):
        p = packet()
        pool = action_pool()
        pool["plan"]["engine_mechanism_identity_snapshots"][0]["revision_id"] = "REV-OLD"
        result = record_action_result(p, pool, selection(), execution())
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("identity snapshot" in e for e in result["errors"]))

    def test_rejects_selected_action_without_identity_refs(self):
        pool = action_pool()
        del pool["plan"]["actions"][0]["mechanism_refs"]
        result = record_action_result(packet(), pool, selection(), execution())
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("identity references" in e for e in result["errors"]))


    def test_rejects_result_record_with_wrong_prediction_identity(self):
        result = recorded()["result_record"]
        result["prediction_identity_refs"][0]["revision_id"] = "REV-OLD"
        accepted = accept_engine_update(packet(), result, updated_packet())
        self.assertEqual(accepted["status"], "error")
        self.assertTrue(any("prediction identity" in e for e in accepted["errors"]))


    def test_rejects_action_pool_from_different_candidate_view_snapshot(self):
        pool = action_pool()
        pool["plan"]["candidate_views"]["snapshot_id"] = "SNAP-OLD"
        result = record_action_result(packet(), pool, selection(), execution())
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("candidate view snapshot" in e for e in result["errors"]))

if __name__ == "__main__":
    unittest.main()
