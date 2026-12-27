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


def candidate_row(row_id, row_no, mechanism_ids, joint=False):
    members = [
        {"mechanism_id": mid, "registration_id": "REG-" + mid, "revision_id": "REV-" + mid}
        for mid in mechanism_ids
    ]
    row = {
        "view_row_id": row_id, "row_no": row_no, "row_status": "active",
        "explanation_claim": "candidate explanation " + row_id,
        "composition_type": "jointly_required" if joint else "single_mechanism",
        "member_registrations": members,
        "confidence_value": 0.1, "score_owner": "candidate_hypothesis",
        "score_basis_refs": ["FACT-1"], "score_inherited": False,
    }
    if joint:
        for i, member in enumerate(row["member_registrations"]):
            member.update({
                "causal_role": "causal role " + str(i),
                "necessity_basis_ref": "NECESSITY-" + str(i),
                "falsification_axis_ref": "AXIS-" + str(i),
            })
        row["joint_explanation"] = {
            "joint_relation": "AND", "full_symptom_coverage": True,
            "every_member_necessary": True, "independently_falsifiable": True,
            "alternatives_separated": True, "not_multisite_same_mechanism": True,
            "causal_links": [{
                "from_mechanism_id": mechanism_ids[0],
                "to_mechanism_id": mechanism_ids[1],
                "causal_basis_ref": "CAUSAL-LINK",
            }],
        }
    return row


def pool(actions, mechanisms=None, candidate_rows=None):
    mechanisms = mechanisms or ["M1", "M2", "M3"]
    rows = candidate_rows or [
        candidate_row("CAND-" + str(i), i, [mid])
        for i, mid in enumerate(mechanisms[:5], 1)
    ]
    return {
        "status": "assembled",
        "plan": {
            "engine_mechanism_ids": mechanisms,
            "candidate_views": {
                "snapshot_id": "SNAP-SELECTOR-TEST",
                "candidate_count": len(rows),
                "sigma": sum(row["confidence_value"] for row in rows),
                "rows": rows,
            },
            "actions": actions,
            "strategy_evaluation": {
                "status": "selected",
                "selected_request_id": "TEST-REQUEST",
                "selection_gate": {
                    "status": "passed",
                    "method_execution_audited": True,
                    "physical_backtrace_audited": True,
                    "gate_version": "method_physical_selection_gate_v1",
                },
                "ranked_request_ids": ["TEST-REQUEST"],
                "ranked_action_ids": [item["action_id"] for item in actions],
            },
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
    def test_final_selector_rejects_forged_selected_strategy_without_gate_marker(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        p = pool([a])
        p["plan"]["strategy_evaluation"].pop("selection_gate")
        result = select_next_action(
            p, global_safety_status="pass", site_reviews={"A": review()}
        )
        self.assertEqual(result["status"], "no_action")
        self.assertEqual(result["selection_state"], "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT")

    def test_selects_action_with_best_worst_case_discrimination(self):
        broad = action("A-BROAD", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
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
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 1)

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
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 3)

    def test_full_cross_mechanism_predictions_reduce_worst_case_ambiguity(self):
        partial = action("PARTIAL", ["M1"], [
            branch("x", {"M1": "same"}),
            branch("y", {"M1": "same"}),
        ])
        complete = action("COMPLETE", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        result = select_next_action(
            pool([partial, complete]),
            global_safety_status="pass",
            site_reviews={"PARTIAL": review(), "COMPLETE": review()},
        )
        self.assertEqual(result["selected_action_id"], "COMPLETE")
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 1)

    def test_uses_time_after_discrimination_and_reliability_tie(self):
        m = [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ]
        a, b = action("SLOW", ["M1", "M2", "M3"], m), action("FAST", ["M1", "M2", "M3"], m)
        result = select_next_action(
            pool([a, b]),
            global_safety_status="pass",
            site_reviews={"SLOW": review(minutes=15), "FAST": review(minutes=4)},
        )
        self.assertEqual(result["selected_action_id"], "FAST")

    def test_pairwise_candidate_separation_precedes_time_and_model_rank(self):
        high = action("HIGH-INFO", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "unresolved"}),
        ])
        fast = action("FAST-LOW-INFO", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "supports", "M3": "conflicts"}),
            branch("y", {"M1": "supports", "M2": "supports", "M3": "conflicts"}),
        ])
        p = pool([fast, high])
        result = select_next_action(
            p, global_safety_status="pass",
            site_reviews={
                "HIGH-INFO": review(minutes=15),
                "FAST-LOW-INFO": review(minutes=4),
            },
        )
        self.assertEqual(result["selected_action_id"], "HIGH-INFO")
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 2)
        self.assertEqual(result["selected_metrics"]["pairwise_separated_candidates"], 3)
        fast_metrics = next(row for row in result["pareto_frontier"] if row["action_id"] == "FAST-LOW-INFO")
        self.assertEqual(fast_metrics["pairwise_separated_candidates"], 2)

    def test_method_driven_strategy_breaks_complete_action_quality_tie(self):
        matrix = [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ]
        a, b = action("A", ["M1", "M2", "M3"], matrix), action("B", ["M1", "M2", "M3"], matrix)
        p = pool([a, b])
        p["plan"]["strategy_evaluation"]["ranked_action_ids"] = ["B", "A"]
        result = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"A": review(), "B": review()},
        )
        self.assertEqual(result["selected_action_id"], "B")
        self.assertEqual(result["strategy_rank"], 0)

    def test_fails_closed_when_global_safety_not_pass(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        result = select_next_action(pool([a]), global_safety_status="unknown",
                                    site_reviews={"A": review()})
        self.assertEqual(result["status"], "no_action")

    def test_rejects_action_when_fault_window_not_preserved(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"A": review(fault_window_preserved=False)},
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("fault_window_preserved", result["rejected_actions"][0]["reason"])

    def test_rejects_action_with_unreliable_measurement_metadata(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"A": review(measurement_reliability=1.5)},
        )
        self.assertEqual(result["status"], "no_action")

    def test_missing_site_review_never_selects(self):
        a = action("A", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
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
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 4)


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
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 2)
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
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 3)
        self.assertTrue(result["selected_metrics"]["model_miss_possible"])


    def test_jointly_required_candidate_is_scored_as_one_complete_explanation(self):
        rows = [
            candidate_row("C-JOINT", 1, ["M1", "M2"], joint=True),
            candidate_row("C-ALT", 2, ["M3"]),
        ]
        a = action("JOINT-TEST", ["M1", "M2", "M3"], [
            branch("joint-support", {"M1": "supports", "M2": "supports", "M3": "conflicts"}),
            branch("joint-fail", {"M1": "supports", "M2": "conflicts", "M3": "supports"}),
        ])
        result = select_next_action(
            pool([a], candidate_rows=rows),
            global_safety_status="pass",
            site_reviews={"JOINT-TEST": review()},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_metrics"]["worst_case_compatible_candidates"], 1)
        self.assertEqual(
            result["selected_metrics"]["candidate_effects_by_outcome"]["joint-support::C-JOINT"],
            "supports",
        )
        self.assertEqual(
            result["selected_metrics"]["candidate_effects_by_outcome"]["joint-fail::C-JOINT"],
            "conflicts",
        )


    def test_motor_cable_current_is_first_cut_and_downstream_check_waits_for_observed_outcome(self):
        current = action("MOTOR-CURRENT", ["M1", "M2", "M3"], [
            branch("motor_current_present", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("motor_current_absent", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        current["observation_key"] = "motor_cable_current_same_fault_window"
        downstream = action("CHECK-CONTROL-CHAIN", ["M1", "M2", "M3"], [
            branch("control_output_present", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("control_output_absent", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        downstream["requires_observed_outcomes"] = [{
            "action_id": "MOTOR-CURRENT", "outcome_id": "motor_current_present",
        }]
        p = pool([current, downstream])
        p["plan"].update({"case_id": "CASE-MOTOR", "run_id": "RUN-1",
                          "engine_action_outcome_registry": [], "engine_fact_registry": [],
                          "completed_observation_keys": []})
        first = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"MOTOR-CURRENT": review(minutes=2), "CHECK-CONTROL-CHAIN": review(minutes=5)},
        )
        self.assertEqual(first["status"], "selected")
        self.assertEqual(first["selected_action_id"], "MOTOR-CURRENT")
        blocked = next(row for row in first["rejected_actions"] if row["action_id"] == "CHECK-CONTROL-CHAIN")
        self.assertIn("required observed outcome", blocked["reason"])

        p["plan"]["engine_action_outcome_registry"] = [{
            "action_id": "MOTOR-CURRENT", "outcome_id": "motor_current_present",
            "result_fact_id": "F-CURRENT", "epistemic_status": "observed",
            "case_id": "CASE-MOTOR", "run_id": "RUN-1", "action_id": "MOTOR-CURRENT",
        }]
        p["plan"]["engine_fact_registry"] = [{
            "fact_id": "F-CURRENT", "epistemic_status": "observed",
            "case_id": "CASE-MOTOR", "run_id": "RUN-1", "action_id": "MOTOR-CURRENT",
        }]
        p["plan"]["completed_observation_keys"] = ["motor_cable_current_same_fault_window"]
        second = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"MOTOR-CURRENT": review(minutes=2), "CHECK-CONTROL-CHAIN": review(minutes=5)},
        )
        self.assertEqual(second["status"], "selected")
        self.assertEqual(second["selected_action_id"], "CHECK-CONTROL-CHAIN")
        self.assertTrue(any("repeating it is not a new diagnostic action" in row["reason"]
                            for row in second["rejected_actions"]))

    def test_downstream_action_does_not_unlock_on_opposite_motor_current_outcome(self):
        current = action("MOTOR-CURRENT", ["M1", "M2", "M3"], [
            branch("motor_current_present", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("motor_current_absent", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        current["observation_key"] = "motor_cable_current_same_fault_window"
        downstream = action("CHECK-CONTROL-CHAIN", ["M1", "M2", "M3"], [
            branch("control_output_present", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("control_output_absent", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        downstream["requires_observed_outcomes"] = [{
            "action_id": "MOTOR-CURRENT", "outcome_id": "motor_current_present",
        }]
        p = pool([current, downstream])
        p["plan"].update({
            "case_id": "CASE-MOTOR", "run_id": "RUN-1",
            "engine_action_outcome_registry": [{
                "action_id": "MOTOR-CURRENT", "outcome_id": "motor_current_absent",
                "result_fact_id": "F-CURRENT", "epistemic_status": "observed",
                "case_id": "CASE-MOTOR", "run_id": "RUN-1",
            }],
            "engine_fact_registry": [{"fact_id": "F-CURRENT", "epistemic_status": "observed",
                               "case_id": "CASE-MOTOR", "run_id": "RUN-1", "action_id": "MOTOR-CURRENT"}],
            "completed_observation_keys": ["motor_cable_current_same_fault_window"],
        })
        result = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"MOTOR-CURRENT": review(), "CHECK-CONTROL-CHAIN": review()},
        )
        self.assertEqual(result["status"], "no_action")
        reason = next(row["reason"] for row in result["rejected_actions"]
                      if row["action_id"] == "CHECK-CONTROL-CHAIN")
        self.assertIn("motor_current_present", reason)

    def test_branch_result_from_another_run_cannot_unlock_followup_action(self):
        downstream = action("FOLLOW-UP", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        downstream["requires_observed_outcomes"] = [{"action_id": "PROBE", "outcome_id": "pass"}]
        p = pool([downstream])
        p["plan"].update({
            "case_id": "CASE-1", "run_id": "RUN-2",
            "engine_action_outcome_registry": [{
                "action_id": "PROBE", "outcome_id": "pass", "result_fact_id": "F1",
                "epistemic_status": "observed", "case_id": "CASE-1", "run_id": "RUN-1",
            }],
            "engine_fact_registry": [{"fact_id": "F1", "epistemic_status": "observed", "case_id": "CASE-1", "run_id": "RUN-1", "action_id": "PROBE"}],
        })
        result = select_next_action(
            p, global_safety_status="pass", site_reviews={"FOLLOW-UP": review()},
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("mismatched run_id", result["rejected_actions"][0]["reason"])

    def test_repeated_observation_key_is_rejected_even_when_strategy_ranks_it(self):
        a = action("REPEAT", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        a["observation_key"] = "same_terminal_voltage_fault_window"
        p = pool([a])
        p["plan"]["completed_observation_keys"] = ["same_terminal_voltage_fault_window"]
        result = select_next_action(
            p, global_safety_status="pass", site_reviews={"REPEAT": review()},
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("repeating it is not a new diagnostic action", result["rejected_actions"][0]["reason"])

    def test_outcome_with_fact_from_another_case_cannot_unlock_followup(self):
        downstream = action("FOLLOW-UP", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "unresolved"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "supports"}),
        ])
        downstream["requires_observed_outcomes"] = [{"action_id": "PROBE", "outcome_id": "pass"}]
        p = pool([downstream])
        p["plan"].update({
            "case_id": "CASE-1", "run_id": "RUN-1",
            "engine_action_outcome_registry": [{
                "action_id": "PROBE", "outcome_id": "pass", "result_fact_id": "F-OTHER",
                "epistemic_status": "observed", "case_id": "CASE-1", "run_id": "RUN-1",
            }],
            "engine_fact_registry": [{
                "fact_id": "F-OTHER", "epistemic_status": "observed",
                "case_id": "CASE-OTHER", "run_id": "RUN-1", "action_id": "PROBE",
            }],
        })
        result = select_next_action(
            p, global_safety_status="pass", site_reviews={"FOLLOW-UP": review()},
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("not bound to an observed fact", result["rejected_actions"][0]["reason"])

    def test_cross_member_action_blocked_without_engine_shared_resource_registry(self):
        a = action("CHECK-T-AXIS", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        a["requires_verified_shared_resource"] = {
            "resource_id": "DUAL-DRIVE-1", "alarm_display_member": "Z-axis"
        }
        result = select_next_action(
            pool([a]), global_safety_status="pass",
            site_reviews={"CHECK-T-AXIS": review()},
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("Engine-issued", result["rejected_actions"][0]["reason"])

    def test_cross_member_action_unlocked_by_exact_engine_observed_shared_scope(self):
        a = action("CHECK-T-AXIS", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        a["requires_verified_shared_resource"] = {
            "resource_id": "DUAL-DRIVE-1", "alarm_display_member": "Z-axis"
        }
        p = pool([a])
        p["plan"].update({"case_id": "CASE-1", "run_id": "RUN-1"})
        p["plan"]["engine_shared_resource_scope_registry"] = [{
            "status": "shared_resource_scope_verified",
            "epistemic_status": "observed",
            "fault_owner": "unresolved_within_shared_resource",
            "case_id": "CASE-1", "run_id": "RUN-1",
            "resource_id": "DUAL-DRIVE-1", "alarm_display_member": "Z-axis",
            "members": ["T-axis", "Z-axis"],
        }]
        result = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"CHECK-T-AXIS": review()},
        )
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_action_id"], "CHECK-T-AXIS")

    def test_cross_member_action_rejects_wrong_run_or_single_member_scope(self):
        a = action("CHECK-T-AXIS", ["M1", "M2", "M3"], [
            branch("x", {"M1": "supports", "M2": "conflicts", "M3": "conflicts"}),
            branch("y", {"M1": "conflicts", "M2": "supports", "M3": "conflicts"}),
        ])
        a["requires_verified_shared_resource"] = {
            "resource_id": "DUAL-DRIVE-1", "alarm_display_member": "Z-axis"
        }
        p = pool([a])
        p["plan"].update({"case_id": "CASE-1", "run_id": "RUN-1"})
        base = {
            "status": "shared_resource_scope_verified", "epistemic_status": "observed",
            "fault_owner": "unresolved_within_shared_resource",
            "case_id": "CASE-1", "resource_id": "DUAL-DRIVE-1",
            "alarm_display_member": "Z-axis",
        }
        p["plan"]["engine_shared_resource_scope_registry"] = [
            dict(base, run_id="OTHER-RUN", members=["T-axis", "Z-axis"])
        ]
        result = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"CHECK-T-AXIS": review()},
        )
        self.assertEqual(result["status"], "no_action")
        p["plan"]["engine_shared_resource_scope_registry"] = [
            dict(base, run_id="RUN-1", members=["Z-axis"])
        ]
        result = select_next_action(
            p, global_safety_status="pass",
            site_reviews={"CHECK-T-AXIS": review()},
        )
        self.assertEqual(result["status"], "no_action")


if __name__ == "__main__":
    unittest.main()
