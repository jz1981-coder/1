import copy
import unittest

from replay_stability_audit import evaluate_replay_stability


def digest(value):
    return f"{value:064x}"


def make_records():
    records = []
    for replicate in range(1, 4):
        request = {
            "request_id": f"R-{replicate}",
            "target_unknown": "U-feedback",
            "target_boundary": "encoder-signal interface",
            "measure": "compare feedback waveform across the fault trigger",
            "source_type": "approved_observation",
            "state_window": "machine enabled",
            "trigger_window": "axis acceleration",
            "work_state": "normal production cycle",
            "expected_outcomes": [
                {
                    "outcome": "waveform remains stable",
                    "next_path": "inspect downstream controller interpretation",
                    "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "conflicts"},
                        {"mechanism_id": "M2", "interpretation": "supports"},
                        {"mechanism_id": "M3", "interpretation": "unresolved"},
                    ],
                },
                {
                    "outcome": "waveform distorts or drops",
                    "next_path": "localize sensor, cable and reference boundary",
                    "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "supports"},
                        {"mechanism_id": "M2", "interpretation": "conflicts"},
                        {"mechanism_id": "M3", "interpretation": "unresolved"},
                    ],
                },
            ],
        }
        records.append({
            "case_id": "CASE-REPLAY-01",
            "condition": "EXPERIENCE_SEARCHABLE",
            "replicate": replicate,
            "run_id": f"RUN-{replicate}",
            "session_id": f"SESSION-{replicate}",
            "session_origin": "test-runtime",
            "session_export_sha256": digest(100 + replicate),
            "output_sha256": digest(200 + replicate),
            "frozen_case_sha256": digest(1),
            "engine_snapshot_sha256": digest(2),
            "condition_prompt_sha256": digest(3),
            "experiment_config_sha256": digest(4),
            "tool_policy_sha256": digest(5),
            "model_id": "test-model",
            "runtime_version": "test-runtime-v1",
            "token_budget": 12000,
            "stopping_rule": "one primary action, then stop",
            "session_isolation_attestation": {
                "fresh_session": True,
                "prior_run_outputs_visible": False,
                "answer_key_visible": False,
            },
            "ranked_mechanism_ids": ["M1", "M2", "M3"],
            "retrieved_operator_ids": ["K04", "K11"],
            "applied_operator_ids": ["K04"],
            "requests": [request],
            "selected_request_id": request["request_id"],
        })
    return records


class ReplayStabilityAuditTests(unittest.TestCase):
    def test_identical_repeated_runs_pass_strict_stability(self):
        result = evaluate_replay_stability(make_records())
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(result["strict_stability_pass_groups"], 1)
        group = result["results"][0]
        self.assertTrue(group["primary_action"]["all_identical"])
        self.assertTrue(group["conditional_branches"]["all_identical"])
        self.assertTrue(group["mechanism_ranking"]["all_rankings_identical"])
        self.assertTrue(group["operator_retrieval"]["all_identical"])
        self.assertTrue(group["operator_application"]["all_identical"])

    def test_first_action_drift_is_reported_without_calling_accuracy(self):
        rows = make_records()
        rows[2]["requests"][0]["target_boundary"] = "controller-feedback interface"
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "evaluated")
        group = result["results"][0]
        self.assertFalse(group["primary_action"]["all_identical"])
        self.assertEqual(group["primary_action"]["modal_agreement"], 0.6667)
        self.assertFalse(group["strict_stability_pass"])

    def test_conditional_path_drift_is_detected(self):
        rows = make_records()
        rows[1]["requests"][0]["expected_outcomes"][0]["next_path"] = "inspect the supply boundary"
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "evaluated")
        self.assertFalse(result["results"][0]["conditional_branches"]["all_identical"])
        self.assertFalse(result["results"][0]["strict_stability_pass"])

    def test_mechanism_rank_order_drift_is_detected(self):
        rows = make_records()
        rows[1]["ranked_mechanism_ids"] = ["M1", "M3", "M2"]
        rows[2]["ranked_mechanism_ids"] = ["M2", "M1", "M3"]
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "evaluated")
        ranking = result["results"][0]["mechanism_ranking"]
        self.assertFalse(ranking["all_rankings_identical"])
        self.assertLess(ranking["mean_pairwise_kendall_agreement"], 1.0)
        self.assertFalse(result["results"][0]["strict_stability_pass"])

    def test_method_retrieval_and_application_drift_are_reported(self):
        rows = make_records()
        rows[2]["retrieved_operator_ids"] = ["K04"]
        rows[2]["applied_operator_ids"] = []
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "evaluated")
        group = result["results"][0]
        self.assertFalse(group["operator_retrieval"]["all_identical"])
        self.assertFalse(group["operator_application"]["all_identical"])
        self.assertFalse(group["strict_stability_pass"])

    def test_reused_session_id_is_rejected(self):
        rows = make_records()
        rows[1]["session_id"] = rows[0]["session_id"]
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("session_id is not unique" in error for error in result["errors"]))

    def test_non_isolated_session_attestation_is_rejected(self):
        rows = make_records()
        rows[0]["session_isolation_attestation"]["prior_run_outputs_visible"] = True
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("prior_run_outputs_visible=false" in error for error in result["errors"]))

    def test_inconsistent_snapshot_is_rejected(self):
        rows = make_records()
        rows[1]["engine_snapshot_sha256"] = digest(99)
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("changed frozen case" in error for error in result["errors"]))

    def test_applied_operator_must_have_been_retrieved(self):
        rows = make_records()
        rows[0]["applied_operator_ids"] = ["K99"]
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("subset of retrieved_operator_ids" in error for error in result["errors"]))

    def test_two_runs_cannot_meet_minimum_replication(self):
        rows = make_records()[:2]
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("requires 3" in error for error in result["errors"]))

    def test_changed_engine_candidate_set_is_rejected(self):
        rows = make_records()
        rows[2]["ranked_mechanism_ids"] = ["M1", "M2", "M4"]
        for branch in rows[2]["requests"][0]["expected_outcomes"]:
            for effect in branch["mechanism_effects"]:
                if effect["mechanism_id"] == "M3":
                    effect["mechanism_id"] = "M4"
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("changed the Engine mechanism set" in error for error in result["errors"]))

    def test_digest_and_branch_schema_are_fail_closed(self):
        rows = make_records()
        rows[0]["output_sha256"] = "not-a-digest"
        rows[1]["requests"][0]["expected_outcomes"][0]["next_path"] = ""
        result = evaluate_replay_stability(rows)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("output_sha256" in error for error in result["errors"]))
        self.assertTrue(any("requires outcome and next_path" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
