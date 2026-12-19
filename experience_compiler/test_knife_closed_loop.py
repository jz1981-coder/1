import unittest

from knife_result_protocol import (
    accept_engine_update,
    record_action_result,
    replan_after_engine_update,
)
from knife_runtime_entry import assemble_action_pool
from select_next_action import select_next_action


def candidate_row(view_row_id, row_no, mechanism_id, registration_id, revision_id):
    return {
        "view_row_id": view_row_id, "row_no": row_no, "row_status": "active",
        "explanation_claim": f"Mechanism {mechanism_id} explains the current symptom pattern",
        "composition_type": "single_mechanism",
        "member_registrations": [{
            "mechanism_id": mechanism_id, "registration_id": registration_id, "revision_id": revision_id
        }],
        "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
        "score_basis_refs": ["FACT-1"], "score_inherited": False,
    }


def engine_packet(version, sequence, processed=None, update_fields=None):
    packet = {
        "owner": "Engine",
        "case_id": "LOOP-01",
        "run_id": "LOOP-RUN-01",
        "state_version": version,
        "state_sequence": sequence,
        "processed_action_result_ids": processed or [],
        "engine_mechanism_ids": ["M1", "M2"],
        "candidate_ids": ["CAND-1", "CAND-2"],
        "candidate_views": {
            "snapshot_id": f"SNAP-{version}", "candidate_count": 2, "sigma": 0.8,
            "rows": [
                candidate_row("CAND-1", 1, "M1", "REG-1", f"REV-{version}-1"),
                candidate_row("CAND-2", 2, "M2", "REG-2", f"REV-{version}-2"),
            ],
        },
        "mechanism_identity_snapshots": [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": f"REV-{version}-1"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": f"REV-{version}-2"},
        ],
        "mechanism_predictions": [
            {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "REG-1", "revision_id": f"REV-{version}-1", "prediction_axis_id": "AXIS-M1", "mechanism_preconditions": "machine has a spring-loaded tool retention drawbar; exact design unverified", "physical_variable": "DC voltage", "trigger_window": "active fault", "work_state": "machine enabled", "survival_prediction": "voltage remains within M1 expected range", "death_prediction": "voltage falls outside M1 expected range", "observables": [{"observable_id": "OBS-P1", "prediction_axis_id": "AXIS-M1", "measurand": "DC voltage", "unit": "V", "target_boundary": "shared process boundary", "operating_window": "active fault window", "collection_mode": "instrumented_measurement", "safe_constraints": "no bypass or disconnection; site approval required", "measurement_sources": ["approved rated meter at the terminal"], "blind_spots": "single-point sample may miss a transient", "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1}]},
            {"prediction_id": "P2", "mechanism_id": "M2", "registration_id": "REG-2", "revision_id": f"REV-{version}-2", "prediction_axis_id": "AXIS-M2", "mechanism_preconditions": "machine has a gripper-segment tool retention assembly; exact design unverified", "physical_variable": "DC voltage", "trigger_window": "active fault", "work_state": "machine enabled", "survival_prediction": "voltage remains within M2 expected range", "death_prediction": "voltage falls outside M2 expected range", "observables": [{"observable_id": "OBS-P2", "prediction_axis_id": "AXIS-M2", "measurand": "DC voltage", "unit": "V", "target_boundary": "shared process boundary", "operating_window": "active fault window", "collection_mode": "instrumented_measurement", "safe_constraints": "no bypass or disconnection; site approval required", "measurement_sources": ["approved rated meter at the terminal"], "blind_spots": "single-point sample may miss a transient", "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1}]},
        ],
        "experiences": [],
        "strategy_reasoning": {
            "functional_path": {
                "nodes": [
                    {"role": "input", "description": "control/input boundary", "epistemic_status": "observed"},
                    {"role": "transfer", "description": "transmission boundary", "epistemic_status": "unknown"},
                    {"role": "constraint", "description": "external constraint", "epistemic_status": "unknown"},
                    {"role": "output", "description": "expected output", "epistemic_status": "observed"}
                ],
                "coverage_limit": "internal topology remains unknown",
                "unresolved_boundaries": ["transfer", "constraint"]
            },
            "mentor_operations": [
                {"mentor": "道电份子", "operation": "trace_path", "status": "applied", "grounding": "input/output discrepancy", "causal_invariant": "preserve input/output boundary relation", "target_analogue": "input-to-output measurement boundary", "nontransferable_boundary": "machine-specific topology not assumed", "counterfactual_without_method": "no boundary-localized request", "decision_delta": "localizes measurement to transfer boundary", "would_change_request_set": True, "target_boundary": "transfer", "changed_unknown": "transfer continuity", "strategy_effect": "trace boundary", "generated_request_ids": ["R1"]},
                {"mentor": "布衣说电气", "operation": "outside_in", "status": "not_applicable", "grounding": "the closed-loop fixture contains no independent external-constraint symptom", "not_applicable_reason": "this fixed-voltage round-trip test has no evidence-triggered external constraint branch", "generated_request_ids": []},
                {"mentor": "钱佬说实操", "operation": "reconstruct_from_field", "status": "not_applicable", "grounding": "the closed-loop fixture predefines a voltage measurement and contains no unresolved field topology", "not_applicable_reason": "this test validates result round-trip, not topology reconstruction", "generated_request_ids": []}
            ],
            "information_requests": [
                {"request_id": "R1", "action_id": "A1", "target_unknown": "transfer continuity", "target_boundary": "transfer", "question": "Where does input cease to produce expected output?", "source_type": "approved_measurement", "availability": "confirmed", "access_status": "pass", "safety_status": "pass", "burden_level": 2, "intrusion_level": 1,
                 "expected_outcomes": [
                    {"outcome": "input present output absent", "next_path": "inspect transfer", "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports", "prediction_id": "P1"}, {"mechanism_id": "M2", "interpretation": "conflicts", "prediction_id": "P2"}]},
                    {"outcome": "input and output absent", "next_path": "inspect source", "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts", "prediction_id": "P1"}, {"mechanism_id": "M2", "interpretation": "supports", "prediction_id": "P2"}]}
                 ]}
            ]
        },
        "actions": [{
            "action_id": "A1",
            "origin": "physical_model",
            "safety_status": "unknown",
            "purpose": "distinguish two Engine predictions",
            "goal": "observe a pre-registered physical variable",
            "target_boundary": "shared process boundary",
            "state_window": "active fault window",
            "trigger_window": "active fault",
            "work_state": "machine enabled",
            "measure": "DC voltage",
            "prediction_alignment": [
                {"prediction_id": "P1", "observable_id": "OBS-P1", "physical_variable": "DC voltage",
                 "trigger_window": "active fault", "work_state": "machine enabled"},
                {"prediction_id": "P2", "observable_id": "OBS-P2", "physical_variable": "DC voltage",
                 "trigger_window": "active fault", "work_state": "machine enabled"},
            ],
            "instrument_or_source": "calibrated multimeter",
            "feasibility": "site review required",
            "cost": "low",
            "blind_spots": "single-point sample",
            "recovery": "restore normal configuration",
            "decision_basis": "different predicted signatures",
            "atomic": True,
            "relevant_mechanism_ids": ["M1", "M2"],
            "covered_prediction_ids": ["P1", "P2"],
            "prediction_matrix": [
                {"outcome": "high", "next_path": "Engine interprets raw result", "mechanism_effects": [
                    {"mechanism_id": "M1", "interpretation": "unresolved", "prediction_id": "P1"},
                    {"mechanism_id": "M2", "interpretation": "unresolved", "prediction_id": "P2"},
                ]},
                {"outcome": "low", "next_path": "Engine interprets raw result", "mechanism_effects": [
                    {"mechanism_id": "M1", "interpretation": "unresolved", "prediction_id": "P1"},
                    {"mechanism_id": "M2", "interpretation": "unresolved", "prediction_id": "P2"},
                ]},
            ],
        }],
    }
    if update_fields:
        packet.update(update_fields)
    return packet


def site_review():
    return {
        "A1": {
            "safety_status": "pass",
            "feasibility_status": "pass",
            "measurement_validity": "pass",
            "reversible": True,
            "fault_window_preserved": True,
            "measurement_reliability": 0.95,
            "estimated_minutes": 3,
            "intrusion_level": 0,
        }
    }


def execution_result():
    return {
        "action_result_id": "LOOP-RESULT-1",
        "execution_status": "executed",
        "executed_at": "2026-12-18T11:00:00-08:00",
        "observations": [{
            "observation_id": "OBS-LOOP-1",
            "kind": "numeric_measurement",
            "value": 23.8,
            "unit": "V",
            "source": "terminal X1",
            "method": "DC voltage measurement",
            "instrument_id": "METER-1",
            "range": "0-600V DC",
            "calibration_status": "valid",
            "measurement_status": "valid",
            "observed_at": "2026-12-18T11:00:02-08:00",
            "window_id": "FAULT-WINDOW-1",
        }],
        "fault_window_status": "preserved",
        "deviations": [],
        "operator_qualification": "qualified technician",
        "restoration_status": "restored",
        "raw_notes": "Raw reading only.",
    }


class KnifeClosedLoopIntegrationTests(unittest.TestCase):
    def test_engine_knife_execution_engine_knife_full_round_trip(self):
        first_engine = engine_packet(1, 1)
        first_pool = assemble_action_pool(first_engine)
        self.assertEqual(first_pool["status"], "assembled")

        first_selection = select_next_action(
            first_pool,
            global_safety_status="pass",
            site_reviews=site_review(),
        )
        self.assertEqual(first_selection["status"], "selected")
        self.assertEqual(first_selection["selected_action_id"], "A1")

        recorded = record_action_result(
            first_engine, first_pool, first_selection, execution_result()
        )
        self.assertEqual(recorded["status"], "facts_recorded")

        updated_engine = engine_packet(
            2, 2, processed=["LOOP-RESULT-1"],
            update_fields={
                "triggering_action_result_id": "LOOP-RESULT-1",
                "supersedes_state_version": 1,
                "engine_update_note": "Engine-owned state update after reviewing raw facts",
            },
        )
        accepted = accept_engine_update(
            first_engine, recorded["result_record"], updated_engine
        )
        self.assertEqual(accepted["status"], "engine_update_accepted")

        second_pool = assemble_action_pool(updated_engine)
        self.assertEqual(second_pool["status"], "assembled")
        self.assertEqual(second_pool["plan"]["engine_state_version"], 2)
        self.assertEqual(second_pool["plan"]["engine_state_sequence"], 2)

        replanned = replan_after_engine_update(
            accepted,
            updated_engine,
            second_pool,
            global_safety_status="pass",
            site_reviews=site_review(),
        )
        self.assertEqual(replanned["status"], "replanned")
        self.assertEqual(replanned["engine_state_version"], 2)
        self.assertEqual(replanned["selection"]["status"], "selected")
        self.assertEqual(replanned["selection"]["selected_action_id"], "A1")

    def test_full_round_trip_rejects_reuse_of_first_round_pool(self):
        first_engine = engine_packet(1, 1)
        first_pool = assemble_action_pool(first_engine)
        first_selection = select_next_action(
            first_pool, global_safety_status="pass", site_reviews=site_review()
        )
        recorded = record_action_result(
            first_engine, first_pool, first_selection, execution_result()
        )
        updated_engine = engine_packet(
            2, 2, processed=["LOOP-RESULT-1"],
            update_fields={
                "triggering_action_result_id": "LOOP-RESULT-1",
                "supersedes_state_version": 1,
            },
        )
        accepted = accept_engine_update(
            first_engine, recorded["result_record"], updated_engine
        )
        refused = replan_after_engine_update(
            accepted,
            updated_engine,
            first_pool,
            global_safety_status="pass",
            site_reviews=site_review(),
        )
        self.assertEqual(refused["status"], "error")


if __name__ == "__main__":
    unittest.main()
