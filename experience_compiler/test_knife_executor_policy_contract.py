import unittest

from knife_executor_contract import build_executor_contract, OPERATOR_ACTION_POLICY_FIELDS, OPERATOR_ACTION_POLICY_RULES


class ExecutorPolicyContractTests(unittest.TestCase):
    def test_all_nineteen_operators_have_policy_field_declarations(self):
        self.assertEqual(set(OPERATOR_ACTION_POLICY_FIELDS), {f"K{i:02d}" for i in range(1, 20)})
        for operator_id, fields in OPERATOR_ACTION_POLICY_FIELDS.items():
            self.assertIsInstance(fields, list)
            self.assertEqual(len(fields), len(set(fields)))

    def test_k06_to_k19_require_engine_fact_basis(self):
        for number in range(6, 20):
            self.assertIn("basis_fact_ids", OPERATOR_ACTION_POLICY_FIELDS[f"K{number:02d}"])

    def test_executor_contract_exposes_policy_fields_and_fail_closed_rule(self):
        result = build_executor_contract(
            {"owner": "Engine", "snapshot_id": "SNAP-1", "engine_fact_registry": []},
            [], [], None, None
        )
        gate = result["operator_selection_and_execution_gate"]
        self.assertEqual(result["strategy_protocol_version"], "method_execution_v2")
        self.assertIn("method_execution_trace", result)
        self.assertIn("path_boundary", result["physical_backtrace_scan"]["required_schema"]["selected_action_mapping"])
        self.assertEqual(gate["operator_action_policy_fields"], OPERATOR_ACTION_POLICY_FIELDS)
        self.assertEqual(gate["operator_action_policy_rules"], OPERATOR_ACTION_POLICY_RULES)
        self.assertEqual(set(OPERATOR_ACTION_POLICY_RULES), {f"K{i:02d}" for i in range(6, 20)})
        self.assertIn("K01-K19 all have executable action-policy contracts", gate["operator_action_policy_rule"])


if __name__ == "__main__":
    unittest.main()
