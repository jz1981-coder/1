import copy
import json
import unittest

from engine_runtime.hypothesis_generation import (
    build_physical_hypothesis_request,
    invoke_physical_hypothesis_model,
    validate_physical_hypothesis_response,
)


def base_packet():
    return {
        "owner": "Engine",
        "case_id": "CASE-GEN",
        "run_id": "RUN-GEN",
        "equipment_context": {
            "asset_type": "motor-driven conveyor",
            "function": "transport material",
            "operating_mode": "automatic",
            "current_state": "motor fails to start intermittently",
        },
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": "observed",
             "fact_type": "symptom", "statement": "motor does not rotate during failed start",
             "source": "operator observation"},
            {"fact_id": "F2", "epistemic_status": "observed",
             "fact_type": "measurement", "statement": "control supply voltage falls during failed start",
             "value": 8, "unit": "V", "source": "meter"},
            {"fact_id": "F3", "epistemic_status": "unknown",
             "fact_type": "unknown", "statement": "contactor coil voltage not yet measured"},
        ],
    }


def proposal(mid, pid, failure_mode, source, target, source_var, target_var, basis):
    return {
        "mechanism_id": mid,
        "prediction_id": pid,
        "registration_id": "MODEL-REG",
        "revision_id": "1",
        "initiating_condition": "intermittent start failure",
        "initiating_variable": source_var,
        "initiating_direction": "decrease",
        "failure_mode": failure_mode,
        "physical_process": "reduced electrical supply propagates through the control path",
        "source_node_id": source,
        "target_node_id": target,
        "causal_nodes": [
            {"node_id": source, "variable": source_var},
            {"node_id": target, "variable": target_var},
        ],
        "causal_edges": [{
            "edge_id": mid + "-E1", "from_node": source, "to_node": target,
            "polarity": "positive", "basis_fact_ids": basis,
        }],
        "necessary_conditions": ["the measured supply reduction is present in the fault window"],
        "prediction_target": {
            "variable": target_var,
            "expected_direction": "decrease",
            "observation_selector": {
                "kind": "voltage", "source": "test_point_" + mid,
                "unit": "V", "window_id": "fault_active",
            },
            "outcomes": [
                {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                 "interpretation": "supports"},
                {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                 "interpretation": "contradicts"},
            ],
        },
    }


def response():
    return {"hypotheses": [
        proposal("M1", "P1", "control supply interruption", "N1", "N2",
                 "supply_voltage", "coil_voltage", ["F2"]),
        proposal("M2", "P2", "high-resistance connection in a separate feed path", "N3", "N4",
                 "feed_voltage", "load_voltage", ["F1"]),
    ]}


class PhysicalHypothesisGenerationTests(unittest.TestCase):
    def test_request_exposes_only_allowlisted_context_and_engine_facts(self):
        packet = base_packet()
        packet["equipment_context"]["private_notes"] = "must not be sent"
        packet["engine_fact_registry"][0]["debug_payload"] = {"raw": "omit"}
        request = build_physical_hypothesis_request(packet)
        self.assertEqual(request["status"], "ready_for_model")
        self.assertNotIn("private_notes", request["input_payload"]["equipment_context"])
        self.assertNotIn("debug_payload", request["input_payload"]["engine_facts"][0])
        self.assertEqual(request["input_payload"]["engine_facts"][0]["fact_id"], "F1")

    def test_nested_context_payload_is_rejected_not_forwarded(self):
        packet = base_packet()
        packet["equipment_context"]["subsystems"] = [{"name": "drive", "debug": "secret"}]
        with self.assertRaisesRegex(ValueError, "list of plain strings"):
            build_physical_hypothesis_request(packet)

    def test_non_scalar_fact_payload_is_rejected(self):
        packet = base_packet()
        packet["engine_fact_registry"][0]["value"] = {"raw": "unfiltered"}
        with self.assertRaisesRegex(ValueError, "scalar value"):
            build_physical_hypothesis_request(packet)

    def test_answer_bearing_input_is_blocked_before_model_call(self):
        packet = base_packet()
        packet["root_cause"] = "known answer"
        with self.assertRaisesRegex(ValueError, "answer-bearing"):
            build_physical_hypothesis_request(packet)

    def test_unknown_fact_is_not_presented_as_grounded_causal_support(self):
        packet = base_packet()
        bad = response()
        bad["hypotheses"][0]["causal_edges"][0]["basis_fact_ids"] = ["F3"]
        result = validate_physical_hypothesis_response(packet, bad)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("observed/inferred" in error for error in result["errors"]))

    def test_two_distinct_hypotheses_compile(self):
        result = validate_physical_hypothesis_response(base_packet(), response())
        self.assertEqual(result["status"], "validated", result)
        self.assertEqual(result["hypothesis_count"], 2)
        self.assertEqual(len(result["mechanism_predictions"]), 2)

    def test_one_hypothesis_is_not_accepted_as_competing_set(self):
        result = validate_physical_hypothesis_response(
            base_packet(), {"hypotheses": response()["hypotheses"][:1]}
        )
        self.assertEqual(result["status"], "rejected")

    def test_duplicate_failure_modes_are_not_competing_hypotheses(self):
        bad = response()
        bad["hypotheses"][1]["failure_mode"] = bad["hypotheses"][0]["failure_mode"]
        result = validate_physical_hypothesis_response(base_packet(), bad)
        self.assertEqual(result["status"], "rejected")

    def test_invalid_json_is_rejected(self):
        result = validate_physical_hypothesis_response(base_packet(), "{bad")
        self.assertEqual(result["status"], "rejected")

    def test_insufficient_evidence_is_valid_non_failure_response(self):
        result = validate_physical_hypothesis_response(
            base_packet(), {"status": "insufficient_evidence", "reason": "No measured baseline"}
        )
        self.assertEqual(result["status"], "insufficient_evidence")

    def test_adapter_is_actually_invoked_and_response_validated(self):
        calls = []
        def adapter(request):
            calls.append(request["request_id"])
            return response()
        result = invoke_physical_hypothesis_model(base_packet(), adapter)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["status"], "validated")
        self.assertEqual(result["provider_invocation"], "adapter_called")

    def test_no_adapter_does_not_fabricate_model_output(self):
        with self.assertRaisesRegex(ValueError, "adapter callable"):
            invoke_physical_hypothesis_model(base_packet(), None)

    def test_model_output_cannot_contain_answer_or_repair_fields(self):
        bad = response()
        bad["root_cause"] = "answer"
        result = validate_physical_hypothesis_response(base_packet(), bad)
        self.assertEqual(result["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
