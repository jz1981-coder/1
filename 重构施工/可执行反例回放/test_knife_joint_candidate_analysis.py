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
    row["member_registrations"].append(dict(IDENTITY_C))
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
        "basis_refs": ["KB-MECHANISM-A", "KB-MECHANISM-C"],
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

    def test_derived_joint_analysis_requires_prediction_for_every_member(self):
        h = joint_handoff()
        ctx = build_knife_prediction_context(h)
        pset = validate_knife_predictions(ctx, [prediction("P-A", "ROW-A", IDENTITY_A, "drop")])
        with self.assertRaises(KnifeJointAnalysisError):
            analyze_joint_candidate_relationships(ctx, pset, [joint_analysis()])

if __name__ == "__main__":
    unittest.main()
