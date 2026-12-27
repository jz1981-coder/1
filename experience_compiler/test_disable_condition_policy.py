import unittest

from disable_condition_policy import evaluate_disable_condition_policy


def ctx(status="not_triggered", fact_type="measurement_context", epistemic="observed"):
    return {
        "owner": "Engine", "snapshot_id": "S1",
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": epistemic, "fact_type": fact_type},
        ],
        "disable_condition_assessments": [
            {"condition_id": "C1", "snapshot_id": "S1", "status": status, "basis_fact_ids": ["F1"], "gate_id": "G0"},
        ],
    }


def policy(kind="case_predicate"):
    row = {"condition_id": "C1", "kind": kind, "required_fact_types": ["measurement_context"]}
    if kind == "action_invariant":
        row = {"condition_id": "I1", "kind": kind, "constraint": "不得破坏唯一触发窗口", "overridable": False, "enforcement_scope": "all_generated_actions"}
    return [row]


class DisableConditionPolicyTests(unittest.TestCase):
    def test_case_predicate_clears_only_with_typed_observed_evidence(self):
        result = evaluate_disable_condition_policy(policy(), ctx(), "K04")
        self.assertTrue(result["operator_allowed"])

    def test_triggered_case_predicate_blocks_operator(self):
        result = evaluate_disable_condition_policy(policy(), ctx(status="triggered"), "K04")
        self.assertFalse(result["operator_allowed"])
        self.assertEqual(result["results"][0]["status"], "triggered")

    def test_unknown_case_predicate_fails_closed(self):
        result = evaluate_disable_condition_policy(policy(), ctx(status="unknown"), "K04")
        self.assertFalse(result["operator_allowed"])

    def test_wrong_semantic_fact_type_does_not_clear_condition(self):
        result = evaluate_disable_condition_policy(policy(), ctx(fact_type="operator_opinion"), "K04")
        self.assertFalse(result["operator_allowed"])
        self.assertEqual(result["results"][0]["status"], "wrong_fact_type")

    def test_unknown_fact_cannot_clear_condition(self):
        result = evaluate_disable_condition_policy(policy(), ctx(epistemic="unknown"), "K04")
        self.assertFalse(result["operator_allowed"])

    def test_missing_assessment_fails_closed(self):
        case = ctx()
        case["disable_condition_assessments"] = []
        result = evaluate_disable_condition_policy(policy(), case, "K04")
        self.assertFalse(result["operator_allowed"])

    def test_stale_assessment_fails_closed(self):
        case = ctx()
        case["disable_condition_assessments"][0]["snapshot_id"] = "OLD"
        result = evaluate_disable_condition_policy(policy(), case, "K04")
        self.assertEqual(result["status"], "error")

    def test_action_invariant_is_always_retained_and_not_model_clearable(self):
        result = evaluate_disable_condition_policy(policy("action_invariant"), ctx(), "K04")
        self.assertTrue(result["operator_allowed"])
        self.assertEqual(result["non_overridable_constraints"], ["不得破坏唯一触发窗口"])

    def test_action_invariant_cannot_be_marked_overridable(self):
        p = policy("action_invariant")
        p[0]["overridable"] = True
        result = evaluate_disable_condition_policy(p, ctx(), "K04")
        self.assertEqual(result["status"], "error")

    def test_safety_gate_requires_engine_pass(self):
        p = [{"condition_id": "C1", "kind": "safety_gate", "gate_id": "G0", "required_fact_types": ["measurement_context"]}]
        self.assertTrue(evaluate_disable_condition_policy(p, ctx(status="pass"), "K04")["operator_allowed"])
        self.assertFalse(evaluate_disable_condition_policy(p, ctx(status="unknown"), "K04")["operator_allowed"])


if __name__ == "__main__":
    unittest.main()


class CatalogPolicyMappingTests(unittest.TestCase):
    def test_all_nineteen_operators_and_original_disable_conditions_are_preserved(self):
        import json
        from pathlib import Path
        from experience_atom_library import validate_static_atom_catalog
        base = Path(__file__).with_name("experience_atom_catalog_v1.json")
        policy_path = Path(__file__).with_name("disable_condition_policy_v1.json")
        catalog = json.loads(base.read_text(encoding="utf-8"))
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
        self.assertEqual(policy["status"], "K01-K05_atomized_and_enforced_in_experimental_assembly_runtime_not_field_authorization")
        self.assertEqual({x["operator_id"] for x in policy["operators"]},
                         {x["operator_id"] for x in catalog["strategy_operators"]})
        source = {x["operator_id"]: x for x in catalog["strategy_operators"]}
        for row in policy["operators"]:
            op = source[row["operator_id"]]
            mapped = [x["original_text"] for x in row["conditions"] if x["condition_id"].endswith(("-D1", "-D2"))]
            self.assertEqual(mapped, op["disable_conditions"])
            self.assertEqual(len(row["conditions"]), 3)
            self.assertEqual(row["conditions"][2]["gate_id"], "G0")
            self.assertTrue(all(x["unknown_blocks"] for x in row["conditions"] if x["kind"] != "action_invariant"))
