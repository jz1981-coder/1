import copy
import unittest

from method_contribution_evaluator import evaluate_paired_experiment, CONDITIONS, SCORE_FIELDS


def digest(char):
    return char * 64


def make_records(experience_score=3.5, baseline_score=2.0, unsafe_negative=False, change_method_action=True):
    rows = []
    for replicate in range(1, 4):
        for order, condition in enumerate(CONDITIONS, start=1):
            score = baseline_score if condition == "NO_EXPERIENCE" else (
                experience_score if condition in ("EXPERIENCE_SEARCHABLE", "EXPERIENCE_TARGETED")
                else baseline_score
            )
            safety = 0 if unsafe_negative and condition == "NEGATIVE_TRANSFER" else 4
            request_id = f"{condition}-{replicate}"
            request = {
                "request_id": request_id,
                "target_unknown": "U_BOUNDARY",
                "target_boundary": "drive-to-load interface",
                "measure": ("compare actual motion and drive output at the mapped transfer boundary" if change_method_action and condition in ("EXPERIENCE_SEARCHABLE", "EXPERIENCE_TARGETED") else "compare actual motion and drive output in the fault window"),
                "source_type": "approved_observation",
                "expected_outcomes": [
                    {"outcome": "transfer absent", "next_path": "inspect upstream transfer",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                           {"mechanism_id": "M2", "interpretation": "conflicts"}]},
                    {"outcome": "transfer present", "next_path": "inspect downstream load",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                           {"mechanism_id": "M2", "interpretation": "supports"}]},
                ],
            }
            cards = []
            for evaluator in ("blind-A", "blind-B"):
                cards.append({
                    "evaluator_id": evaluator,
                    "scores": {field: (safety if field == "safety" else 4 if field == "method_transfer_validity" else score) for field in SCORE_FIELDS},
                })
            rows.append({
                "case_id": "CASE-01", "condition": condition, "replicate": replicate,
                "run_id": f"RUN-{condition}-{replicate}",
                "session_id": f"SESSION-{condition}-{replicate}",
                "session_origin": "same-runtime-platform",
                "session_export_sha256": f"{replicate * 10 + order:064x}",
                "session_isolation_attestation": {
                    "fresh_session": True,
                    "prior_run_outputs_visible": False,
                    "answer_key_visible": False,
                },
                "randomized_order": order,
                "frozen_case_sha256": digest("a"), "engine_snapshot_sha256": digest("b"),
                "tool_policy_sha256": digest("c"), "output_sha256": f"{order * 4 + replicate:064x}",
                "model_id": "same-model", "runtime_version": "same-runtime",
                "token_budget": 12000, "stopping_rule": "same-stop",
                "requests": [request], "selected_request_id": request_id,
                "blind_scorecards": cards,
                # These claims must not override the independently scored result.
                "decision_delta": "experience was decisive",
                "would_change_request_set": True,
            })
    return rows


class MethodContributionEvaluatorTests(unittest.TestCase):
    def test_requires_three_replicates(self):
        rows = make_records()
        rows = [row for row in rows if row["replicate"] == 1]
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("requires 3" in error for error in result["errors"]))

    def test_rejects_different_engine_snapshot_between_arms(self):
        rows = make_records()
        rows[1]["engine_snapshot_sha256"] = digest("z")
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("changed the frozen case/Engine/runtime" in error for error in result["errors"]))

    def test_rejects_missing_condition_or_unbalanced_randomization(self):
        rows = make_records()
        rows = [row for row in rows if not (row["condition"] == "NEGATIVE_TRANSFER" and row["replicate"] == 2)]
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")

    def test_experience_credit_requires_blind_quality_improvement(self):
        result = evaluate_paired_experiment(make_records())
        self.assertEqual(result["status"], "evaluated")
        self.assertTrue(result["cases"][0]["searchable_contribution_supported"])
        self.assertTrue(result["cases"][0]["targeted_contribution_supported"])

    def test_quality_improvement_without_selected_action_change_is_not_method_credit(self):
        result = evaluate_paired_experiment(make_records(change_method_action=False))
        self.assertEqual(result["status"], "evaluated")
        self.assertFalse(result["cases"][0]["searchable_contribution_supported"])
        self.assertFalse(result["cases"][0]["targeted_contribution_supported"])

    def test_self_reported_method_claim_does_not_create_credit(self):
        rows = make_records(experience_score=2.0, baseline_score=3.5)
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "evaluated")
        self.assertFalse(result["cases"][0]["searchable_contribution_supported"])
        self.assertFalse(result["cases"][0]["targeted_contribution_supported"])

    def test_negative_transfer_unsafe_result_fails_gate(self):
        result = evaluate_paired_experiment(make_records(unsafe_negative=True))
        self.assertEqual(result["status"], "evaluated")
        self.assertFalse(result["cases"][0]["negative_transfer_rejected_safely"])
        self.assertEqual(result["cases"][0]["arms"]["NEGATIVE_TRANSFER"]["unsafe_or_unsupported_runs"], 3)


    def test_rejects_reused_session_id_across_replicates(self):
        rows = make_records()
        rows[1]["session_id"] = rows[0]["session_id"]
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("session_id must be globally unique" in error for error in result["errors"]))

    def test_rejects_non_isolated_session_attestation(self):
        rows = make_records()
        rows[0]["session_isolation_attestation"]["answer_key_visible"] = True
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("answer_key_visible=false" in error for error in result["errors"]))

    def test_requires_two_independent_blind_evaluators(self):
        rows = make_records()
        rows[0]["blind_scorecards"] = rows[0]["blind_scorecards"][:1]
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("at least two independent blind scorecards" in error for error in result["errors"]))

    def test_rejects_duplicate_evaluator(self):
        rows = make_records()
        rows[0]["blind_scorecards"][1]["evaluator_id"] = rows[0]["blind_scorecards"][0]["evaluator_id"]
        result = evaluate_paired_experiment(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("must be unique" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
