import unittest

from knife_prediction_derivation import build_knife_prediction_context, validate_knife_predictions
from knife_joint_candidate_analysis import (
    KnifeJointAnalysisError, analyze_joint_candidate_relationships,
)
from test_knife_prediction_pipeline import handoff, prediction, IDENTITY_A

IDENTITY_C = {"mechanism_id": "M-C", "registration_id": "R-C", "revision_id": "V-C"}

def joint_handoff():
    h = handoff()
    row = h["candidate_snapshot"]["rows"][0]
    row["composition_type"] = "jointly_required"
    row["member_registrations"][0].update({
        "causal_role": "drive excitation source",
        "causal_role_type": "excitation_source",
        "role_basis_ref": "ROLE-R-A", "role_status": "hypothesis",
        "necessity_basis_ref": "NEC-R-A", "falsification_axis_ref": "AXIS-R-A",
    })
    row["member_registrations"].append({
        **dict(IDENTITY_C),
        "causal_role": "bearing-seat structural response amplifier",
        "causal_role_type": "response_amplifier",
        "role_basis_ref": "ROLE-R-C", "role_status": "hypothesis",
        "necessity_basis_ref": "NEC-R-C", "falsification_axis_ref": "AXIS-R-C",
    })
    row["joint_explanation"] = {
        "joint_relation": "AND",
        "interaction_sequence": ["Excitation is generated", "Structural response amplifies the forcing"],
        "joint_expected_outcome_signature": {"pattern": "combined 1x speed-dependent response"},
        "joint_falsifying_conditions": ["No excitation or no response peak under valid coverage"],
        "single_member_insufficiency": {
            "R-A": "Excitation source alone does not explain the response peak",
            "R-C": "Response amplification alone does not provide the excitation source",
        },
        "evidence_boundary": {
            "direct_support_refs": ["KB-REF-1"], "counterevidence_refs": [],
            "unknowns": ["Original phase and speed curve are unavailable"],
            "not_established": ["The physical mechanism remains unadjudicated"],
        },
    }
    from test_knife_prediction_pipeline import definition
    h["mechanism_definitions"]["R-C"] = definition(IDENTITY_C)
    return h

def joint_analysis():
    return {
        "joint_analysis_id": "J-A", "candidate_ref": "ROW-A",
        "member_registration_ids": ["R-A", "R-C"],
        "causal_link": "Member R-C creates a station obstruction while R-A changes the drive transfer response",
        "interaction_sequence": "The actuator fails to retract; the chain binds at the station; drive torque is then transmitted through the worn key interface",
        "shared_preconditions": ["machine_stopped_for_observation", "station_3_fault_context"],
        "joint_expected_outcome_signature": {"pattern": "station_local_bind_with_drive_transfer_slip"},
        "single_member_insufficiency": {
            "R-A": "Drive key wear alone does not explain the station-local high resistance",
            "R-C": "Actuator obstruction alone does not explain the independent drive-end transfer defect",
        },
        "falsifying_joint_result": "Under valid coverage, neither the station obstruction nor the drive transfer anomaly is present",
        "basis_refs": ["KB-REF-1", "P-A", "P-C"],
        "member_prediction_contrasts": [{
            "member_registration_ids": ["R-A", "R-C"],
            "knife_prediction_ids": ["P-A", "P-C"],
            "distinguishing_fields": ["expected_outcome_signature"],
            "explanation": "The two member mechanisms predict different observable response signatures under the declared test conditions",
            "basis_refs": ["P-A", "P-C"],
        }],
        "analysis_status": "derived",
    }

class KnifeJointCandidateAnalysisTests(unittest.TestCase):
    def test_joint_candidate_requires_explicit_relation_record(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
        ])
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [])

    def test_valid_joint_analysis_covers_exact_members_and_is_non_authoritative(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
        ])
        result = analyze_joint_candidate_relationships(ctx, pset, [joint_analysis()])
        self.assertEqual("structurally_valid", result["contract_status"])
        self.assertEqual(["R-A", "R-C"], result["joint_analyses"][0]["member_registration_ids"])
        self.assertFalse(result["formal_candidate_state_mutated"])
        self.assertEqual("not_assessed_by_contract", result["physical_validity_status"])

    def test_joint_analysis_cannot_omit_or_duplicate_a_member(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
        ])
        item = joint_analysis()
        item["member_registration_ids"] = ["R-A"]
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [item])

    def test_single_candidate_cannot_receive_joint_analysis(self):
        h = handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [joint_analysis()])


    def test_derived_joint_analysis_rejects_non_distinguishing_member_predictions(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        first = prediction("P-A", "ROW-A", IDENTITY_A, "drop")
        second = prediction("P-C", "ROW-A", IDENTITY_C, "stable")
        second["expected_outcome_signature"] = dict(first["expected_outcome_signature"])
        second["falsifying_outcome_signature"] = {"pattern": "other_valid_falsifier", "window": "fault"}
        pset = validate_knife_predictions(ctx, [first, second])
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [joint_analysis()])

    def test_derived_joint_analysis_requires_every_member_pair_contrast(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
        ])
        item = joint_analysis()
        item["member_prediction_contrasts"] = []
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [item])


    def test_member_prediction_contrast_rejects_untrusted_basis_refs(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
        ])
        item = joint_analysis()
        item["member_prediction_contrasts"][0]["basis_refs"].append("MODEL-INVENTED-REF")
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [item])

    def test_joint_analysis_can_cite_engine_handoff_symptom_role_and_causal_refs(self):
        h = joint_handoff()
        row = h["candidate_snapshot"]["rows"][0]
        row["joint_explanation"]["causal_links"] = [{
            "from_mechanism_id": "M-A", "to_mechanism_id": "M-C",
            "link_type": "amplifies", "causal_link_statement": "Engine-owned causal link",
            "causal_basis_ref": "CAUSE-ENGINE-1", "evidence_status": "hypothesis",
        }]
        row["joint_explanation"]["evidence_boundary"]["direct_support_refs"] = ["ENGINE-SUPPORT-1"]
        row["joint_explanation"]["evidence_boundary"]["counterevidence_refs"] = ["ENGINE-COUNTER-1"]
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
        ])
        item = joint_analysis()
        item["basis_refs"].extend([
            "SYMPTOM-1", "ROLE-R-A", "NEC-R-A", "AXIS-R-A",
            "ROLE-R-C", "NEC-R-C", "AXIS-R-C",
            "CAUSE-ENGINE-1", "ENGINE-SUPPORT-1", "ENGINE-COUNTER-1",
        ])
        result = analyze_joint_candidate_relationships(ctx, pset, [item])
        self.assertEqual("structurally_valid", result["contract_status"])

    def test_derived_joint_analysis_rejects_partial_or_unobservable_member_predictions(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        p1 = prediction("P-A", "ROW-A", IDENTITY_A, "drop")
        p2 = prediction("P-C", "ROW-A", IDENTITY_C, "stable")
        p1["prediction_status"] = "partial"
        p1["observability_status"] = "unknown"
        pset = validate_knife_predictions(ctx, [p1, p2])
        with self.assertRaisesRegex(KnifeJointAnalysisError, "derived and observable"):
            analyze_joint_candidate_relationships(ctx, pset, [joint_analysis()])

    def test_partial_joint_analysis_preserves_unknown_observability(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        p1 = prediction("P-A", "ROW-A", IDENTITY_A, "drop")
        p2 = prediction("P-C", "ROW-A", IDENTITY_C, "stable")
        p1["prediction_status"] = "partial"
        p1["observability_status"] = "unknown"
        p2["prediction_status"] = "partial"
        p2["observability_status"] = "unknown"
        pset = validate_knife_predictions(ctx, [p1, p2])
        item = joint_analysis()
        item["analysis_status"] = "partial"
        result = analyze_joint_candidate_relationships(ctx, pset, [item])
        self.assertEqual("partial", result["joint_analyses"][0]["analysis_status"])
        self.assertEqual("not_assessed_by_contract", result["physical_validity_status"])

    def test_derived_joint_analysis_requires_prediction_for_every_member(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [joint_analysis()])

if __name__ == "__main__":
    unittest.main()
