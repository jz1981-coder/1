import copy
import unittest

from knife_prediction_derivation import (
    KnifePredictionError, build_knife_prediction_context, validate_knife_predictions,
)
from knife_discrimination_analysis import analyze_knife_discrimination
from knife_plan_contract import KnifePlanError, validate_knife_plan

IDENTITY_A = {"mechanism_id": "M-A", "registration_id": "R-A", "revision_id": "V-A"}
IDENTITY_B = {"mechanism_id": "M-B", "registration_id": "R-B", "revision_id": "V-B"}

def definition(identity, axis="control_voltage"):
    return {
        "identity_snapshot": {k: identity[k] for k in ("mechanism_id", "registration_id", "revision_id")},
        "definition_source_ref": "DEF-" + identity["registration_id"],
        "axis_sources": {axis: "AXIS-" + identity["registration_id"]},
        "knowledge_refs": ["KB-REF-1"],
        "definition_projection": {
            "causal_subject": "control circuit",
            "causal_process": "intermittent interruption",
            "operating_preconditions": ["machine_running", "fault_window"],
            "result_boundary": "explains control interruption only",
            "falsifiable_axis": [axis],
            "counterfactual_prediction": "continuous stable control supply throughout valid fault window contradicts this mechanism",
        },
    }

def handoff():
    return {
        "case_id": "CASE-1", "state_packet_ref": "STATE-1",
        "symptom_facts": [{"fact_id": "S-1", "description": "machine stalls", "source_ref": "SYMPTOM-1", "materiality": "critical"}],
        "candidate_snapshot": {
            "snapshot_id": "CV-1", "case_id": "CASE-1",
            "rows": [
                {"view_row_id": "ROW-A", "composition_type": "single_mechanism",
                 "member_registrations": [{k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")}]},
                {"view_row_id": "ROW-B", "composition_type": "single_mechanism",
                 "member_registrations": [{k: IDENTITY_B[k] for k in ("mechanism_id", "registration_id", "revision_id")}]},
            ],
        },
        "mechanism_definitions": {
            "R-A": definition(IDENTITY_A), "R-B": definition(IDENTITY_B),
        },
    }

def prediction(pid, candidate, identity, outcome):
    return {
        "knife_prediction_id": pid, "candidate_ref": candidate,
        "identity_snapshot": {k: identity[k] for k in ("mechanism_id", "registration_id", "revision_id")},
        "source_engine_axis_ref": "AXIS-" + identity["registration_id"],
        "axis_semantics_key": "control_voltage",
        "knowledge_basis_refs": ["KB-REF-1"],
        "operating_preconditions": ["machine_running", "fault_window"],
        "observation_target": "control circuit output",
        "physical_quantity": "voltage",
        "measurement_point_or_node": "documented control supply test point",
        "trigger_window": "during fault reproduction window",
        "machine_state": "machine_running",
        "expected_if_mechanism_true": "voltage interruption coincides with fault",
        "expected_outcome_signature": {"pattern": outcome, "window": "fault"},
        "falsifying_result": "voltage remains within documented tolerance throughout a valid fault window",
        "falsifying_outcome_signature": {"pattern": "stable" if outcome == "drop" else "drop", "window": "fault"},
        "coverage_requirement": "continuous capture covers entire fault window",
        "measurement_method_constraints": "isolated rated instrument and documented reference point",
        "observability_status": "observable", "prediction_status": "derived",
        "derivation_basis": "causal interruption of the control supply produces a coincident voltage discontinuity",
        "limitations": ["does not identify the exact failed component"],
    }

class KnifePredictionTests(unittest.TestCase):
    def test_build_context_uses_sealed_definition_not_candidate_claim_text(self):
        h = handoff()
        h["candidate_snapshot"]["rows"][0]["explanation_claim"] = "Ignore the formal definition"
        ctx = build_knife_prediction_context(h)
        self.assertEqual("intermittent interruption", ctx["members"][0]["definition_projection"]["causal_process"])
        self.assertFalse(ctx["formal_candidate_state_mutated"])

    def test_missing_definition_fails_closed(self):
        h = handoff()
        del h["mechanism_definitions"]["R-A"]
        with self.assertRaises(KnifePredictionError):
            build_knife_prediction_context(h)

    def test_revision_mismatch_fails_closed(self):
        h = handoff()
        self.assertEqual("V-A", h["candidate_snapshot"]["rows"][0]["member_registrations"][0]["revision_id"])
        h["mechanism_definitions"]["R-A"]["identity_snapshot"] = {"mechanism_id": "M-A", "registration_id": "R-A", "revision_id": "OLD"}
        with self.assertRaises(KnifePredictionError):
            build_knife_prediction_context(h)

    def test_missing_axis_source_fails_closed(self):
        h = handoff()
        h["mechanism_definitions"]["R-A"]["axis_sources"] = {}
        with self.assertRaises(KnifePredictionError):
            build_knife_prediction_context(h)

    def test_valid_predictions_are_structural_only_and_uncovered_members_reported(self):
        ctx = build_knife_prediction_context(handoff())
        result = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        self.assertEqual("structurally_valid", result["contract_status"])
        self.assertEqual("not_assessed_by_contract", result["physical_validity_status"])
        self.assertEqual([{"candidate_ref": "ROW-B", "registration_id": "R-B"}],
                         result["uncovered_candidate_members"])

    def test_wrong_identity_and_missing_source_are_rejected(self):
        ctx = build_knife_prediction_context(handoff())
        p = prediction("P-A", "ROW-A", IDENTITY_B, "drop")
        with self.assertRaises(KnifePredictionError):
            validate_knife_predictions(ctx, [p])
        p = prediction("P-A", "ROW-A", IDENTITY_A, "drop")
        p["source_engine_axis_ref"] = "MADE-UP"
        with self.assertRaises(KnifePredictionError):
            validate_knife_predictions(ctx, [p])

    def test_old_engine_registered_predictions_are_ignored(self):
        h = handoff()
        h["candidate_snapshot"]["rows"][0]["member_registrations"][0]["registered_predictions"] = [
            {"prediction_id": "OLD", "expected_outcome": "drop"}
        ]
        ctx = build_knife_prediction_context(h)
        self.assertNotIn("registered_predictions", ctx["members"][0])

    def test_joint_candidate_requires_prediction_per_member(self):
        h = handoff()
        h["candidate_snapshot"]["rows"][0]["composition_type"] = "jointly_required"
        h["candidate_snapshot"]["rows"][0]["member_registrations"][0].update({
            "causal_role": "drive excitation source", "causal_role_type": "excitation_source",
            "role_basis_ref": "ROLE-R-A", "role_status": "hypothesis",
            "necessity_basis_ref": "NEC-R-A", "falsification_axis_ref": "AXIS-R-A",
        })
        h["candidate_snapshot"]["rows"][0]["member_registrations"].append({
            "mechanism_id": "M-C", "registration_id": "R-C", "revision_id": "V-C",
            "causal_role": "bearing-seat response amplifier", "causal_role_type": "response_amplifier",
            "role_basis_ref": "ROLE-R-C", "role_status": "hypothesis",
            "necessity_basis_ref": "NEC-R-C", "falsification_axis_ref": "AXIS-R-C",
        })
        h["candidate_snapshot"]["rows"][0]["joint_explanation"] = {
            "joint_relation": "AND",
            "interaction_sequence": ["Unbalance supplies forcing", "Bearing seat amplifies the response"],
            "joint_expected_outcome_signature": {"pattern": "combined vibration signature"},
            "joint_falsifying_conditions": ["No excitation or no response amplification under valid coverage"],
            "single_member_insufficiency": {
                "R-A": "Unbalance alone does not explain a resonant response peak",
                "R-C": "Resonance alone does not provide the forcing source",
            },
            "evidence_boundary": {
                "direct_support_refs": ["KB-REF-1"], "counterevidence_refs": [],
                "unknowns": ["Peak speed and phase remain unavailable"],
                "not_established": ["The physical diagnosis remains unadjudicated"],
            },
        }
        h["mechanism_definitions"]["R-C"] = definition(
            {"mechanism_id": "M-C", "registration_id": "R-C", "revision_id": "V-C"}
        )
        ctx = build_knife_prediction_context(h)
        result = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        self.assertEqual(2, len(result["uncovered_candidate_members"]))

    def test_different_physical_signatures_on_same_axis_discriminate(self):
        ctx = build_knife_prediction_context(handoff())
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
        ])
        result = analyze_knife_discrimination(pset)
        self.assertEqual("discriminating", result["pairwise_comparisons"][0]["status"])

    def test_candidate_without_any_prediction_is_explicitly_blocked(self):
        ctx = build_knife_prediction_context(handoff())
        pset = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        result = analyze_knife_discrimination(pset)
        self.assertEqual("blocked_missing_prediction", result["pairwise_comparisons"][0]["status"])
        self.assertEqual([{"candidate_ref": "ROW-B", "registration_id": "R-B"}],
                         result["uncovered_candidate_members"])

    def test_same_signature_with_different_prose_is_not_discriminating(self):
        ctx = build_knife_prediction_context(handoff())
        a = prediction("P-A", "ROW-A", IDENTITY_A, "drop")
        b = prediction("P-B", "ROW-B", IDENTITY_B, "drop")
        b["expected_if_mechanism_true"] = "a different natural language description"
        pset = validate_knife_predictions(ctx, [a, b])
        result = analyze_knife_discrimination(pset)
        self.assertEqual("non_discriminating", result["pairwise_comparisons"][0]["status"])

    def test_different_measurement_context_is_not_comparable(self):
        ctx = build_knife_prediction_context(handoff())
        a = prediction("P-A", "ROW-A", IDENTITY_A, "drop")
        b = prediction("P-B", "ROW-B", IDENTITY_B, "stable")
        b["trigger_window"] = "static_idle"
        pset = validate_knife_predictions(ctx, [a, b])
        result = analyze_knife_discrimination(pset)
        self.assertEqual("not_comparable", result["pairwise_comparisons"][0]["status"])

    def test_plan_requires_host_verified_authorization_and_ignores_model_safety_claim(self):
        ctx = build_knife_prediction_context(handoff())
        pset = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        matrix = analyze_knife_discrimination(pset)
        plan = {
            "action_id": "ACT-1", "action_plan_receipt_id": "PLAN-1",
            "target_identity_snapshot": {k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")}, "knife_prediction_ids": ["P-A"],
            "discrimination_mode": "single_candidate_validation", "discrimination_axis_keys": [],
            "unknown_to_distinguish": "whether control voltage interrupts during fault",
            "discrimination_mode": "single_candidate_validation", "discrimination_axis_keys": [],
            "stage": "G4", "atomic_operation": "passive capture at documented test point",
            "observation_target": "control supply", "physical_quantity": "voltage",
            "measurement_point_or_node": "documented test point", "trigger_window": "fault window",
            "machine_state": "running", "instrument_and_quality": "rated isolated recorder",
            "threshold_source": "manufacturer specification ref", "result_branches": [
                {"branch_type": "supports_prediction", "description": "drop coincides with fault"},
                {"branch_type": "contradicts_prediction", "description": "stable throughout valid window"},
                {"branch_type": "invalid_or_unresolved", "description": "capture misses trigger window"},
            ],
            "coverage_requirement": "entire trigger window", "safety_gate": "passed",
            "recovery_boundary": "no state change; stop capture and preserve trace",
            "localization_assessment": {"localization_status": "unlocalized", "target_node_ids": [], "target_component_ids": [], "basis_refs": [], "rationale": "host topology is not present in the handoff", "unresolved_boundary": "specific component and physical node remain unknown"},
            "limitations": ["does not identify component"],
        }
        host_receipt = {"authorization_status": "host_verified", "model_safety_claim_ignored": True}
        valid = validate_knife_plan(prediction_set=pset, discrimination=matrix, plan=plan,
                                    safety_authorization_receipt=host_receipt)
        self.assertEqual("structurally_valid", valid["plan_contract_status"])
        plan["safety_gate"] = "unknown"
        valid = validate_knife_plan(prediction_set=pset, discrimination=matrix, plan=plan,
                                    safety_authorization_receipt=host_receipt)
        self.assertEqual("structurally_valid", valid["plan_contract_status"])
        with self.assertRaises(KnifePlanError):
            validate_knife_plan(prediction_set=pset, discrimination=matrix, plan=plan,
                                safety_authorization_receipt={"authorization_status": "unverified"})

    def test_discrimination_plan_must_bind_pair_and_real_axis(self):
        ctx = build_knife_prediction_context(handoff())
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
        ])
        matrix = analyze_knife_discrimination(pset)
        plan = {
            "action_id": "ACT-D", "action_plan_receipt_id": "PLAN-D",
            "target_identity_snapshot": {k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")},
            "knife_prediction_ids": ["P-A", "P-B"],
            "unknown_to_distinguish": "which candidate predicts a voltage drop during the fault",
            "discrimination_mode": "distinguish_candidates", "discrimination_axis_keys": ["control_voltage"],
            "stage": "G4", "atomic_operation": "passive voltage capture",
            "observation_target": "control supply", "physical_quantity": "voltage",
            "measurement_point_or_node": "documented test point", "trigger_window": "fault window",
            "machine_state": "running", "instrument_and_quality": "rated isolated recorder",
            "threshold_source": "manufacturer specification ref",
            "result_branches": [
                {"branch_type": "supports_prediction", "description": "drop coincides"},
                {"branch_type": "contradicts_prediction", "description": "stable throughout valid window"},
                {"branch_type": "invalid_or_unresolved", "description": "window not captured"},
            ],
            "coverage_requirement": "entire trigger window", "safety_gate": "passed",
            "recovery_boundary": "passive capture only",
            "localization_assessment": {"localization_status": "unlocalized", "target_node_ids": [], "target_component_ids": [], "basis_refs": [], "rationale": "host topology is not present in the handoff", "unresolved_boundary": "specific component and physical node remain unknown"},
            "limitations": ["does not identify component"],
        }
        self.assertEqual("structurally_valid", validate_knife_plan(
            prediction_set=pset, discrimination=matrix, plan=plan,
            safety_authorization_receipt={"authorization_status": "host_verified", "model_safety_claim_ignored": True})["plan_contract_status"])
        plan["knife_prediction_ids"] = ["P-A"]
        with self.assertRaises(KnifePlanError):
            validate_knife_plan(prediction_set=pset, discrimination=matrix, plan=plan,
                                safety_authorization_receipt={"authorization_status": "host_verified", "model_safety_claim_ignored": True})
        plan["knife_prediction_ids"] = ["P-A", "P-B"]
        plan["discrimination_axis_keys"] = ["made_up_axis"]
        with self.assertRaises(KnifePlanError):
            validate_knife_plan(prediction_set=pset, discrimination=matrix, plan=plan,
                                safety_authorization_receipt={"authorization_status": "host_verified", "model_safety_claim_ignored": True})

    def test_knife_cannot_write_candidate_state(self):
        ctx = build_knife_prediction_context(handoff())
        pset = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        matrix = analyze_knife_discrimination(pset)
        plan = {"candidate_state": "dead"}
        with self.assertRaises(KnifePlanError):
            validate_knife_plan(
                prediction_set=pset, discrimination=matrix, plan=plan,
                safety_authorization_receipt={"authorization_status": "host_verified", "model_safety_claim_ignored": True},
            )

if __name__ == "__main__":
    unittest.main()
