import unittest

from candidate_discrimination_matrix import (
    CandidateDiscriminationError, build_candidate_discrimination_matrix,
)


def member(mid, rid, rev, predictions):
    return {
        "mechanism_id": mid, "registration_id": rid, "revision_id": rev,
        "registration_state": "active",
        "registered_predictions": predictions,
    }


def prediction(pid, outcome, axis="voltage", layer="node"):
    return {
        "prediction_id": pid,
        "evidence_layer": layer,
        "measurement_axis": axis,
        "expected_outcome": outcome,
        "falsification_condition": "observed outcome differs from expected",
        "source_ref": "PRED-REF-" + pid,
    }


def fixture(predictions_a, predictions_b):
    snapshot = {
        "snapshot_id": "CV-1", "case_id": "CASE-1",
        "rows": [
            {
                "view_row_id": "ROW-A", "row_no": 1,
                "explanation_claim": "candidate A",
                "composition_type": "single_mechanism",
                "member_registrations": [member("M-A", "R-A", "V-A", predictions_a)],
            },
            {
                "view_row_id": "ROW-B", "row_no": 2,
                "explanation_claim": "candidate B",
                "composition_type": "single_mechanism",
                "member_registrations": [member("M-B", "R-B", "V-B", predictions_b)],
            },
        ],
    }
    evidence = {
        "candidate_snapshot_ref": "CV-1",
        "candidate_evidence": [
            {
                "view_row_id": "ROW-A",
                "member_results": [{
                    "axis_judgement_counts": {"node::voltage": {"成立": 0, "证伪": 0, "待核": 1}}
                }],
            },
            {
                "view_row_id": "ROW-B",
                "member_results": [{
                    "axis_judgement_counts": {}
                }],
            },
        ],
    }
    return snapshot, evidence


class CandidateDiscriminationMatrixTests(unittest.TestCase):
    def test_shared_axis_with_different_registered_outcomes_is_discriminating(self):
        snapshot, evidence = fixture(
            [prediction("A1", "voltage_stable")],
            [prediction("B1", "voltage_drops")],
        )
        result = build_candidate_discrimination_matrix(
            candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
        )
        pair = result["pairwise_comparisons"][0]
        self.assertEqual("存在可区分预测轴", pair["pair_status"])
        self.assertEqual(["node::voltage"], [x["axis_key"] for x in pair["discriminating_axes"]])
        self.assertEqual(["node::voltage"], result["candidate_axis_coverage"][1]["uncovered_prediction_axes"])

    def test_missing_prediction_contract_is_not_filled_from_claim_text(self):
        snapshot, evidence = fixture([], [prediction("B1", "voltage_drops")])
        result = build_candidate_discrimination_matrix(
            candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
        )
        pair = result["pairwise_comparisons"][0]
        self.assertTrue(pair["pair_status"].startswith("不可比较"))
        self.assertEqual(["ROW-A"], pair["missing_prediction_contracts"])
        self.assertEqual([], pair["discriminating_axes"])

    def test_same_registered_outcome_does_not_claim_discrimination(self):
        snapshot, evidence = fixture(
            [prediction("A1", "voltage_stable")],
            [prediction("B1", "voltage_stable")],
        )
        result = build_candidate_discrimination_matrix(
            candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
        )
        self.assertEqual("当前预注册预测未显示区分轴",
                         result["pairwise_comparisons"][0]["pair_status"])

    def test_different_axes_without_shared_axis_are_not_discriminating(self):
        snapshot, evidence = fixture(
            [prediction("A1", "stable", axis="voltage")],
            [prediction("B1", "low", axis="pressure")],
        )
        result = build_candidate_discrimination_matrix(
            candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
        )
        pair = result["pairwise_comparisons"][0]
        self.assertEqual([], pair["shared_prediction_axes"])
        self.assertEqual("当前预注册预测未显示区分轴", pair["pair_status"])

    def test_joint_candidate_with_one_member_missing_predictions_is_incomplete(self):
        snapshot, evidence = fixture(
            [prediction("A1", "stable")], [prediction("B1", "low")]
        )
        joint = snapshot["rows"][0]
        joint["composition_type"] = "jointly_required"
        joint["member_registrations"].append(
            member("M-A2", "R-A2", "V-A2", [])
        )
        result = build_candidate_discrimination_matrix(
            candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
        )
        pair = result["pairwise_comparisons"][0]
        self.assertTrue(pair["pair_status"].startswith("不可比较"))
        self.assertEqual(["ROW-A"], pair["missing_prediction_contracts"])

    def test_duplicate_candidate_evidence_row_fails_closed(self):
        snapshot, evidence = fixture(
            [prediction("A1", "stable")], [prediction("B1", "low")]
        )
        evidence["candidate_evidence"].append(evidence["candidate_evidence"][0])
        with self.assertRaises(CandidateDiscriminationError):
            build_candidate_discrimination_matrix(
                candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
            )

    def test_evidence_snapshot_mismatch_fails_closed(self):
        snapshot, evidence = fixture(
            [prediction("A1", "stable")], [prediction("B1", "low")]
        )
        evidence["candidate_snapshot_ref"] = "CV-OLD"
        with self.assertRaises(CandidateDiscriminationError):
            build_candidate_discrimination_matrix(
                candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
            )

    def test_matrix_never_changes_candidate_state_or_assigns_field_action(self):
        snapshot, evidence = fixture(
            [prediction("A1", "stable")], [prediction("B1", "low")]
        )
        result = build_candidate_discrimination_matrix(
            candidate_snapshot=snapshot, candidate_evidence_matrix=evidence
        )
        self.assertFalse(result["formal_state_changed"])
        self.assertNotIn("selected_action", result)
        self.assertIn("Knife不得判定候选成立/证伪/死亡",
                      result["knife_handoff"]["prohibited"])


if __name__ == "__main__":
    unittest.main()
