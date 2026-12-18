import unittest

from method_execution_audit import validate_method_execution_trace, compare_method_runs


class MethodExecutionAuditTests(unittest.TestCase):
    def setUp(self):
        self.requests = [{
            "request_id": "R1",
            "method_provenance": [{
                "application_id": "APP1", "operator_id": "Q04", "source_atom_id": "Q2",
                "trigger_fact_ids": ["F1"]
            }]
        }]
        self.facts = [
            {"fact_id": "F1", "epistemic_status": "observed"},
            {"fact_id": "U1", "epistemic_status": "unknown"},
        ]
        self.path = {"nodes": [{"role": "input"}, {"role": "transfer"}, {"role": "output"}]}
        self.trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [{"operator_id": "Q04", "source_atom_ids": ["Q2"]}],
            "evaluated_operator_ids": ["Q04"],
            "applications": [{
                "application_id": "APP1", "operator_id": "Q04", "source_atom_id": "Q2",
                "status": "applied", "trigger_fact_ids": ["F1"], "target_unknown_fact_ids": ["U1"],
                "transferable_invariant": "compare equivalent signal boundary",
                "nontransferable_boundary": "do not copy source device pin numbers",
                "target_mapping": {"source_role": "signal output", "target_role": "transfer"},
                "generated_request_ids": ["R1"],
            }]
        }

    def test_valid_application_is_bound_to_real_request_and_engine_facts(self):
        self.assertEqual(validate_method_execution_trace(
            self.trace, self.requests, self.facts, self.path), [])

    def test_fake_generated_request_id_is_rejected(self):
        trace = {**self.trace, "applications": [
            {**self.trace["applications"][0], "generated_request_ids": ["GHOST"]}
        ]}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("claims missing request GHOST" in e for e in errors))

    def test_unobserved_trigger_fact_is_rejected(self):
        trace = {**self.trace, "applications": [
            {**self.trace["applications"][0], "trigger_fact_ids": ["U1"]}
        ]}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("not an Engine-registered observed fact" in e for e in errors))

    def test_unretrieved_operator_and_orphan_provenance_are_rejected(self):
        trace = {**self.trace, "evaluated_operator_ids": []}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("evaluated exactly once" in e for e in errors))

    def test_method_delta_is_computed_from_actual_paired_outputs(self):
        baseline = [{"request_id": "B1", "target_unknown": "U1", "question": "observe input",
                     "source_type": "approved_measurement", "expected_outcomes": []}]
        experienced = baseline + [{"request_id": "E1", "target_unknown": "U1",
                                   "question": "compare signal before and after boundary",
                                   "source_type": "external_visual", "expected_outcomes": []}]
        result = compare_method_runs(baseline, experienced)
        self.assertTrue(result["request_set_changed"])
        self.assertEqual(result["quality_judgment"], "not_evaluated")


if __name__ == "__main__":
    unittest.main()
