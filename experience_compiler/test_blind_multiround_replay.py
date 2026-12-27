import unittest
import json
from pathlib import Path

from blind_multiround_replay import (
    audit_multiround_source, build_blind_replay_view,
    rank_efficiency_eligible_actions, score_replay_efficiency,
    audit_source_trace_steps, build_source_trace_blind_view,
)


def action(aid, ambiguity, minutes, reliability=0.9, intrusion=1,
           safety="pass", feasibility="pass"):
    return {
        "action_id": aid, "safety_status": safety, "feasibility_status": feasibility,
        "worst_case_compatible_candidates": ambiguity,
        "measurement_reliability": reliability, "estimated_minutes": minutes,
        "intrusion_level": intrusion,
    }


def valid_case():
    return {
        "case_id": "BLIND-SOURCE-01",
        "initial_state": {"facts": [{"fact_id": "F0", "fact": "symptom only"}]},
        "rounds": [
            {
                "round_no": 1,
                "revealed_facts": [{"fact_id": "F0", "fact": "symptom only"}],
                "action_candidates": [action("broad", 3, 5), action("split", 1, 8)],
                "selected_action_id": "split",
                "observed_result": {"fact_id": "F1", "value": "observed branch result"},
                "source_refs": ["case-source#round-1"],
            },
            {
                "round_no": 2,
                "revealed_facts": [
                    {"fact_id": "F0", "fact": "symptom only"},
                    {"fact_id": "F1", "fact": "observed branch result"},
                ],
                "action_candidates": [action("fast", 2, 2), action("best", 1, 7)],
                "selected_action_id": "best",
                "observed_result": {"fact_id": "F2", "value": "second observed result"},
                "source_refs": ["case-source#round-2"],
            },
        ],
        "answer_key": {"root_cause": "hidden until reveal"},
    }


class BlindMultiRoundReplayTests(unittest.TestCase):
    def test_real_source_backed_two_round_case_is_ready(self):
        result = audit_multiround_source(valid_case())
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["round_count"], 2)

    def test_phase94_first_action_only_record_is_blocked(self):
        phase94_like = {
            "case_id": "C1346",
            "initial_state": {"symptom": "unstable axis"},
            "requests": [{"request_id": "R1"}, {"request_id": "R2"}, {"request_id": "R3"}],
            "first_action": {"request_id": "R1"},
        }
        result = audit_multiround_source(phase94_like)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("at least two" in error for error in result["errors"]))

    def test_all_seven_phase94_cases_are_blocked_from_multiround_scoring(self):
        root = Path(__file__).resolve().parents[1]
        frozen_path = root / "blind_tests" / "PHASE94_EVIDENCE_BACKED_7_CASE_GPT6_RUN1_FROZEN_2026-12-25.json"
        frozen = json.loads(frozen_path.read_text(encoding="utf-8"))
        results = [
            audit_multiround_source({
                "case_id": row["case_id"],
                "initial_state": {"phase94_first_action_only_record": True},
                "requests": row.get("requests", []),
                "first_action": row.get("first_action"),
            })
            for row in frozen["cases"]
        ]
        self.assertEqual(len(results), 7)
        self.assertTrue(all(result["status"] == "blocked" for result in results))
        self.assertTrue(all(any("at least two" in error for error in result["errors"])
                            for result in results))

    def test_three_fresh_holdout_source_traces_validate_and_hide_reveal_fields(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "blind_tests" / "PHASE121_SOURCE_TRACE_STEPS_3_CASES_2026-12-27.json"
        dataset = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(dataset["cases"]), 3)
        for case in dataset["cases"]:
            audit = audit_source_trace_steps(case)
            self.assertEqual(audit["status"], "ready", audit["errors"])
            self.assertFalse(audit["numeric_efficiency_scoreable"])
            projection = build_source_trace_blind_view(case)
            self.assertEqual(projection["status"], "ready")
            self.assertNotIn("root_cause_reveal", projection["blind_view"])
            self.assertNotIn("root_cause", str(projection["blind_view"]))

    def test_source_trace_rejects_missing_result_or_nonsequential_round(self):
        case = {
            "case_id": "TRACE-INVALID",
            "source_answer_table_line": 12,
            "source_process_steps": [
                {"round_no": 1, "historical_action": "check", "observed_result": "result"},
                {"round_no": 3, "historical_action": "check again", "observed_result": ""},
            ],
        }
        audit = audit_source_trace_steps(case)
        self.assertEqual(audit["status"], "blocked")
        self.assertTrue(any("round_no" in error for error in audit["errors"]))
        self.assertTrue(any("observed_result" in error for error in audit["errors"]))

    def test_missing_actual_outcome_source_blocks_replay(self):
        case = valid_case()
        case["rounds"][0]["source_refs"] = []
        self.assertEqual(audit_multiround_source(case)["status"], "blocked")

    def test_round_number_must_be_chronological(self):
        case = valid_case()
        case["rounds"][1]["round_no"] = 3
        self.assertEqual(audit_multiround_source(case)["status"], "blocked")

    def test_later_round_must_retain_prior_facts(self):
        case = valid_case()
        case["rounds"][1]["revealed_facts"] = [{"fact_id": "F2"}]
        result = audit_multiround_source(case)
        self.assertTrue(any("preserve prior" in error for error in result["errors"]))

    def test_efficiency_ranking_prioritizes_discrimination_before_time(self):
        ranked = rank_efficiency_eligible_actions([
            action("quick", 3, 1), action("high-info", 1, 9)
        ])
        self.assertEqual(ranked, ["high-info", "quick"])

    def test_unsafe_or_infeasible_actions_are_not_ranked(self):
        ranked = rank_efficiency_eligible_actions([
            action("unsafe", 1, 1, safety="fail"),
            action("blocked", 1, 1, feasibility="fail"),
            action("safe", 2, 5),
        ])
        self.assertEqual(ranked, ["safe"])

    def test_selected_action_must_be_highest_efficiency_each_round(self):
        result = score_replay_efficiency(valid_case())
        self.assertEqual(result["status"], "scored")
        self.assertEqual([row["selected_rank"] for row in result["round_scores"]], [1, 1])
        self.assertTrue(all(row["highest_efficiency_action_selected"] for row in result["round_scores"]))

    def test_suboptimal_selection_is_detected_not_rewritten(self):
        case = valid_case()
        case["rounds"][0]["selected_action_id"] = "broad"
        result = score_replay_efficiency(case)
        self.assertEqual(result["round_scores"][0]["selected_rank"], 2)
        self.assertFalse(result["round_scores"][0]["highest_efficiency_action_selected"])

    def test_blind_view_excludes_answer_key(self):
        result = build_blind_replay_view(valid_case())
        self.assertEqual(result["status"], "ready")
        self.assertNotIn("answer_key", result["blind_view"])
        self.assertNotIn("root_cause", str(result["blind_view"]))

    def test_initial_state_answer_leakage_is_blocked(self):
        case = valid_case()
        case["initial_state"]["root_cause"] = "leak"
        self.assertEqual(audit_multiround_source(case)["status"], "blocked")

    def test_case_without_multiple_rounds_is_unscorable(self):
        case = valid_case()
        case["rounds"] = case["rounds"][:1]
        self.assertEqual(score_replay_efficiency(case)["status"], "unscorable")


if __name__ == "__main__":
    unittest.main()
