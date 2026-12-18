import unittest

from select_next_action import select_next_action


def action(aid, relevant, matrix):
    return {
        "action_id": aid,
        "relevant_mechanism_ids": relevant,
        "prediction_matrix": matrix,
    }


def branch(outcome, effects):
    return {
        "outcome": outcome,
        "next_path": "replan based on observed result",
        "mechanism_effects": [
            {"mechanism_id": mid, "interpretation": interpretation}
            for mid, interpretation in effects.items()
        ],
    }


def pool(actions, mechanisms=None):
    return {
        "status": "assembled",
        "plan": {
            "engine_mechanism_ids": mechanisms or ["M1", "M2", "M3"],
            "actions": actions,
        },
    }


def review(minutes=10, intrusion=1, reliability=0.9, **overrides):
    value = {
        "safety_status": "pass",
        "feasibility_status": "pass",
        "measurement_validity": "pass",
        "reversible": True,
        "fault_window_preserved": True,
        "measurement_reliability": reliability,
        "estimated_minutes": minutes,
        "intrusion_level": intrusion,
    }
    value.update(overrides)
    return value


class KnifeSelectorTests(unittest.TestCase):
    def test_selects_action_with_best_worst_case_discrimination(self):
        broad = action("A-BROAD", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ])
        narrow = action("B-NARROW", ["M1"], [
            branch("x", {"M1": "supports"}),
            branch("y", {"M1": "conflicts"}),
        ])
        result = select_next_action(
            pool([broad, narrow]),
            global_safety_status="pass",
            site_reviews={"A-BROAD": review(), "B-NARROW": review(minutes=1, intrusion=0)},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_action_id"], "A-BROAD")
        self.assertEqual(result["selected_metrics"]["worst_case_remaining_candidates"], 1)

    def test_partial_mechanism_measurement_does_not_fake_discrimination(self):
        partial = action("PARTIAL", ["M1"], [
            branch("x", {"M1": "same", "M2": "unresolved", "M3": "unresolved"}),
            branch("y", {"M1": "same", "M2": "unresolved", "M3": "unresolved"}),
        ])
        result = select_next_action(
            pool([partial]),
            global_safety_status="pass",
            site_reviews={"PARTIAL": review()},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_metrics"]["worst_case_remaining_candidates"], 3)

    def test_full_cross_mechanism_predictions_reduce_worst_case_ambiguity(self):
        partial = action("PARTIAL", ["M1"], [
            branch("x", {"M1": "same"}),
            branch("y", {"M1": "same"}),
        ])
        complete = action("COMPLETE", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ])
        result = select_next_action(
            pool([partial, complete]),
            global_safety_status="pass",
            site_reviews={"PARTIAL": review(), "COMPLETE": review()},
        )
        self.assertEqual(result["selected_action_id"], "COMPLETE")
        self.assertEqual(result["selected_metrics"]["worst_case_remaining_candidates"], 1)

    def test_uses_time_after_discrimination_and_reliability_tie(self):
        m = [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ]
        a, b = action("SLOW", ["M1", "M2", "M3"], m), action("FAST", ["M1", "M2", "M3"], m)
        result = select_next_action(
            pool([a, b]),
            global_safety_status="pass",
            site_reviews={"SLOW": review(minutes=15), "FAST": review(minutes=4)},
        )
        self.assertEqual(result["selected_action_id"], "FAST")

    def test_fails_closed_when_global_safety_not_pass(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ])
        result = select_next_action(pool([a]), global_safety_status="unknown",
                                    site_reviews={"A": review()})
        self.assertEqual(result["status"], "no_action")

    def test_rejects_action_when_fault_window_not_preserved(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ])
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"A": review(fault_window_preserved=False)},
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("fault_window_preserved", result["rejected_actions"][0]["reason"])

    def test_rejects_action_with_unreliable_measurement_metadata(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ])
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"A": review(measurement_reliability=1.5)},
        )
        self.assertEqual(result["status"], "no_action")

    def test_missing_site_review_never_selects(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "neutral"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "neutral"}),
        ])
        result = select_next_action(pool([a]), global_safety_status="pass", site_reviews={})
        self.assertEqual(result["status"], "no_action")

    def test_rejects_duplicate_engine_mechanism_ids(self):
        p = pool([])
        p["plan"]["engine_mechanism_ids"] = ["M1", "M1"]
        result = select_next_action(p, global_safety_status="pass", site_reviews={})
        self.assertEqual(result["status"], "error")



    def test_selector_evaluates_full_mechanism_table_beyond_five_candidate_rows(self):
        mechanisms = [f"M{i}" for i in range(1, 9)]
        complete = action("FULL-TABLE", mechanisms, [
            branch("group-a", {mid: ("supports" if int(mid[1:]) <= 4 else "conflicts") for mid in mechanisms}),
            branch("group-b", {mid: ("conflicts" if int(mid[1:]) <= 4 else "supports") for mid in mechanisms}),
        ])
        result = select_next_action(
            pool([complete], mechanisms),
            global_safety_status="pass",
            site_reviews={"FULL-TABLE": review()},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_metrics"]["worst_case_remaining_candidates"], 4)


    def test_model_miss_is_reported_but_not_misread_as_candidate_evidence(self):
        a = action("WITH-MODEL-MISS", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
            {
                "outcome": "outside_engine_model",
                "outcome_type": "model_miss",
                "mechanism_effects": [
                    {"mechanism_id": mid, "interpretation": "unresolved"}
                    for mid in ["M1", "M2", "M3"]
                ],
            },
        ])
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"WITH-MODEL-MISS": review()},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_metrics"]["worst_case_remaining_candidates"], 2)
        self.assertTrue(result["selected_metrics"]["model_miss_possible"])
        self.assertEqual(result["selected_metrics"]["model_miss_outcomes"], ["outside_engine_model"])


    def test_action_with_only_model_miss_branches_gets_no_discrimination_credit(self):
        a = action("ONLY-MODEL-MISS", ["M1", "M2", "M3"], [
            {
                "outcome": "unmodeled",
                "outcome_type": "model_miss",
                "mechanism_effects": [
                    {"mechanism_id": mid, "interpretation": "unresolved"}
                    for mid in ["M1", "M2", "M3"]
                ],
            },
            {
                "outcome": "also_unmodeled",
                "outcome_type": "model_miss",
                "mechanism_effects": [
                    {"mechanism_id": mid, "interpretation": "unresolved"}
                    for mid in ["M1", "M2", "M3"]
                ],
            },
        ])
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"ONLY-MODEL-MISS": review()},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_metrics"]["worst_case_remaining_candidates"], 3)
        self.assertTrue(result["selected_metrics"]["model_miss_possible"])

if __name__ == "__main__":
    unittest.main()
