import unittest

from knife_executor_contract import (
    build_knife_executor_prompt_payload,
    render_knife_executor_prompt,
)


def engine_snapshot():
    return {
        "snapshot_id": "SNAP-PROMPT-1",
        "case_id": "CASE-PROMPT-1",
        "engine_fact_registry": [
            {"fact_id": "F01", "epistemic_status": "observed", "fact": "Pump start coincides with alarm."},
            {"fact_id": "F02", "epistemic_status": "unknown", "fact": "Pressure-switch branch state is unknown."},
        ],
        "engine_signal_registry": [
            {"signal_id": "S01", "signal_tag": "path_boundary_unknown", "basis_fact_ids": ["F01", "F02"]},
        ],
        "candidate_views": {
            "snapshot_id": "SNAP-PROMPT-1",
            "rows": [
                {
                    "view_row_id": "CV01",
                    "mechanism_id": "M01",
                    "prediction_ids": ["P01"],
                    "falsifiable_prediction": "If the pump output device is faulty, the command is present but the load-side output is absent.",
                }
            ],
        },
        "engine_mechanism_ids": ["M01"],
        "unresolved_boundaries": ["PLC command to intermediate relay output"],
        "safety_constraints": ["Do not force pump start or bypass pressure interlock."],
    }


def retrieval_audit(eligible_ids=()):
    eligible_ids = set(eligible_ids)
    return [
        {"operator_id": f"K{index:02d}", "eligible": f"K{index:02d}" in eligible_ids}
        for index in range(1, 20)
    ]


class KnifePromptHarnessTests(unittest.TestCase):
    def test_prompt_contains_full_contract_protocols_engine_snapshot_and_separate_method_layers(self):
        atoms = [{"atom_id": "D4", "title": "Source-to-receiver boundary comparison"}]
        operators = [{"operator_id": "K04", "source_atom_ids": ["D4"], "name": "Trace the first failed transfer boundary"}]
        payload = build_knife_executor_prompt_payload(
            engine_snapshot(), atoms, operators, retrieval_audit(["K04"])
        )
        self.assertEqual(payload["snapshot_id"], "SNAP-PROMPT-1")
        self.assertEqual(payload["required_protocol_review_count"], 48)
        self.assertIn("protocol_applicability_review_contract", payload["executor_contract"])
        self.assertEqual(payload["retrieved_strategy_operators"][0]["operator_id"], "K04")
        self.assertEqual(payload["supporting_source_atoms"][0]["atom_id"], "D4")
        self.assertEqual(payload["host_operator_retrieval_audit"][3]["operator_id"], "K04")
        self.assertIn("branch_chain_assessment", payload["executor_contract"]["physical_backtrace_scan"]["required_schema"])
        self.assertIn("medium_components", payload["executor_contract"]["physical_backtrace_scan"]["required_schema"])
        self.assertIn("no_specialized_protocol_reason", payload["executor_contract"]["physical_backtrace_scan"]["required_schema"])
        self.assertIn("first_action_priority", payload["executor_contract"]["physical_backtrace_scan"]["required_schema"])
        self.assertIn("coverage_evidence", payload["executor_contract"]["protocol_applicability_review_contract"]["required_check_coverage_fields"])
        self.assertIn("verbatim_coverage_evidence", payload["response_requirements"])
        self.assertIn("first_action_priority", payload["response_requirements"])
        self.assertEqual(len(payload["functional_element_roles"]), 12)
        self.assertIn("functional_element_inventory", payload["response_requirements"])
        self.assertIn("candidate_mechanism_role_mapping", payload["response_requirements"])
        self.assertIn("mechanical_force_torque_transmission", [row["role_id"] for row in payload["functional_element_roles"]])
        runtime_handoff = payload["response_requirements"]["runtime_handoff"]
        self.assertIn("strategy_reasoning", runtime_handoff["required_response_shape"])
        self.assertIn("method_execution_trace", runtime_handoff["required_strategy_reasoning_fields"])
        self.assertIn("physical_backtrace_scan", runtime_handoff["required_strategy_reasoning_fields"])
        self.assertIn("feedback_signal_integrity_assessment", runtime_handoff["required_physical_backtrace_scan_fields"])
        self.assertIn("shared_resource_assessment", runtime_handoff["required_physical_backtrace_scan_fields"])
        self.assertIn("branch_chain_assessment", runtime_handoff["conditional_physical_scan_fields"])
        self.assertIn("summary-only", runtime_handoff["required_response_shape"])
        self.assertIn("process_water", payload["executor_contract"]["energy_medium_assessment_output_contract"]["allowed_media"])
        self.assertIn("process_liquid", payload["executor_contract"]["energy_medium_assessment_output_contract"]["allowed_media"])
        self.assertIn("process_water", payload["executor_contract"]["energy_medium_assessment_output_contract"]["conditional_medium_condition_assessment"]["required_for_media"])
        self.assertIn("process_liquid", payload["executor_contract"]["energy_medium_assessment_output_contract"]["conditional_medium_condition_assessment"]["required_for_media"])
        self.assertIn("no_specialized_protocol_fallback", payload["response_requirements"])
        self.assertIn("protocol_to_action_coverage", payload["response_requirements"])
        self.assertEqual(payload["required_protocol_review_count"], len(payload["protocol_required_checks"]))
        self.assertTrue(all(rows for rows in payload["protocol_required_checks"].values()))
        self.assertIn("control/actuation air", payload["method_executor_protocol_text"])

    def test_rendered_prompt_includes_full_method_protocol_and_response_contract(self):
        prompt = render_knife_executor_prompt(
            engine_snapshot(),
            [{"atom_id": "D4", "title": "Boundary comparison"}],
            [{"operator_id": "K04", "source_atom_ids": ["D4"]}],
            retrieval_audit(["K04"]),
        )
        self.assertIn("required_protocol_ids", prompt)
        self.assertIn("host_operator_retrieval_audit", prompt)
        self.assertIn("supporting_source_atoms", prompt)
        self.assertIn("retrieved_strategy_operators", prompt)
        self.assertIn("co_activated_branch_assessment", prompt)
        self.assertIn("只输出符合 response_requirements 的 JSON", prompt)

    def test_no_eligible_operator_is_a_valid_prompt_input(self):
        payload = build_knife_executor_prompt_payload(
            engine_snapshot(), [], [], retrieval_audit()
        )
        self.assertEqual(payload["retrieved_strategy_operators"], [])
        self.assertEqual(payload["response_requirements"]["no_force_fit"].startswith("If no K operator"), True)

    def test_incomplete_host_retrieval_audit_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cover K01-K19 exactly once"):
            build_knife_executor_prompt_payload(
                engine_snapshot(), [], [], retrieval_audit()[:-1]
            )

    def test_candidate_operator_must_match_host_eligible_set(self):
        with self.assertRaisesRegex(ValueError, "exactly match host-audited eligible"):
            build_knife_executor_prompt_payload(
                engine_snapshot(),
                [{"atom_id": "D4"}],
                [{"operator_id": "K04", "source_atom_ids": ["D4"]}],
                retrieval_audit(),
            )

    def test_source_atom_cannot_be_mislabeled_as_operator(self):
        with self.assertRaisesRegex(ValueError, "exactly match host-audited eligible"):
            build_knife_executor_prompt_payload(
                engine_snapshot(),
                [{"atom_id": "D4"}],
                [{"operator_id": "D4", "source_atom_ids": []}],
                retrieval_audit(),
            )

    def test_answer_key_fields_are_rejected_from_blind_input(self):
        snapshot = engine_snapshot()
        snapshot["answer_key"] = {"root_cause": "hidden"}
        with self.assertRaisesRegex(ValueError, "answer-bearing fields are forbidden"):
            build_knife_executor_prompt_payload(
                snapshot, [], [], retrieval_audit()
            )

    def test_candidate_snapshot_must_match_engine_snapshot_id(self):
        snapshot = engine_snapshot()
        snapshot["candidate_views"]["snapshot_id"] = "STALE-SNAPSHOT"
        with self.assertRaisesRegex(ValueError, "exact Engine snapshot"):
            build_knife_executor_prompt_payload(
                snapshot, [], [], retrieval_audit()
            )

    def test_every_retrieved_operator_must_have_its_supporting_atoms(self):
        with self.assertRaisesRegex(ValueError, "missing supporting source atoms"):
            build_knife_executor_prompt_payload(
                engine_snapshot(),
                [],
                [{"operator_id": "K04", "source_atom_ids": ["D4"]}],
                retrieval_audit(["K04"]),
            )


if __name__ == "__main__":
    unittest.main()
