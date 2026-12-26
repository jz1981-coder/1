import copy
import unittest

from engine_runtime.causal_model_compiler import compile_physical_causal_hypotheses
from engine_runtime.physical_model_validator import validate_engine_physical_models


def packet():
    return {
        "owner": "Engine",
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": "observed"},
            {"fact_id": "F2", "epistemic_status": "inferred"},
            {"fact_id": "U1", "epistemic_status": "unknown"},
        ],
        "physical_causal_hypotheses": [{
            "mechanism_id": "M1",
            "prediction_id": "P1",
            "registration_id": "REG1",
            "revision_id": "REV1",
            "initiating_condition": "supply interruption",
            "initiating_variable": "supply_voltage",
            "initiating_direction": "decrease",
            "failure_mode": "actuator fails to move",
            "physical_process": "reduced coil voltage reduces magnetic force",
            "source_node_id": "N1",
            "target_node_id": "N3",
            "causal_nodes": [
                {"node_id": "N1", "variable": "supply_voltage"},
                {"node_id": "N2", "variable": "coil_voltage"},
                {"node_id": "N3", "variable": "magnetic_force"},
            ],
            "causal_edges": [
                {"edge_id": "E1", "from_node": "N1", "to_node": "N2",
                 "polarity": "positive", "basis_fact_ids": ["F1"]},
                {"edge_id": "E2", "from_node": "N2", "to_node": "N3",
                 "polarity": "positive", "basis_fact_ids": ["F2"]},
            ],
            "necessary_conditions": ["coil voltage decreases during fault"],
            "prediction_target": {
                "variable": "magnetic_force",
                "expected_direction": "decrease",
                "observation_selector": {
                    "kind": "voltage_proxy", "source": "coil_terminal",
                    "unit": "V", "window_id": "fault_active",
                },
                "outcomes": [
                    {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                     "interpretation": "supports"},
                    {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                     "interpretation": "contradicts"},
                ],
            },
        }],
    }


class CausalModelCompilerTests(unittest.TestCase):
    def test_compiles_grounded_signed_path_and_physical_validator_accepts_it(self):
        source = packet()
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "compiled", result)
        self.assertEqual(result["mechanism_physical_models"][0]["predicted_direction"], "decrease")
        self.assertEqual(result["mechanism_predictions"][0]["causal_path_edge_ids"], ["E1", "E2"])
        merged = dict(source)
        merged.update({k: result[k] for k in (
            "mechanism_physical_models", "mechanism_predictions",
            "mechanism_falsification_policies",
        )})
        self.assertEqual(validate_engine_physical_models(merged)["status"], "validated")

    def test_unregistered_mechanism_identity_is_rejected_not_defaulted(self):
        for field in ("registration_id", "revision_id"):
            source = packet()
            source["physical_causal_hypotheses"][0].pop(field)
            result = compile_physical_causal_hypotheses(source)
            self.assertEqual(result["status"], "blocked", result)
            self.assertTrue(any(field in error for error in result["errors"]), result)

    def test_negative_edge_flips_direction(self):
        source = packet()
        source["physical_causal_hypotheses"][0]["causal_edges"][1]["polarity"] = "negative"
        source["physical_causal_hypotheses"][0]["prediction_target"]["expected_direction"] = "increase"
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "compiled", result)
        self.assertEqual(result["mechanism_predictions"][0]["causal_link"]["expected_direction"], "increase")

    def test_wrong_direction_is_rejected_not_silently_corrected(self):
        source = packet()
        source["physical_causal_hypotheses"][0]["prediction_target"]["expected_direction"] = "increase"
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("signed causal-path propagation" in error for error in result["errors"]))

    def test_unknown_fact_cannot_ground_a_causal_edge(self):
        source = packet()
        source["physical_causal_hypotheses"][0]["causal_edges"][0]["basis_fact_ids"] = ["U1"]
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("observed/inferred" in error for error in result["errors"]))

    def test_ambiguous_parallel_paths_are_rejected(self):
        source = packet()
        source["physical_causal_hypotheses"][0]["causal_edges"].append({
            "edge_id": "E3", "from_node": "N1", "to_node": "N3",
            "polarity": "positive", "basis_fact_ids": ["F1"],
        })
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("exactly one directed causal path" in error for error in result["errors"]))

    def test_unconnected_target_is_rejected(self):
        source = packet()
        source["physical_causal_hypotheses"][0]["target_node_id"] = "N1"
        source["physical_causal_hypotheses"][0]["prediction_target"]["variable"] = "supply_voltage"
        source["physical_causal_hypotheses"][0]["prediction_target"]["expected_direction"] = "decrease"
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "blocked")

    def test_does_not_invent_thresholds_or_change_source_packet(self):
        source = packet()
        original = copy.deepcopy(source)
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(source, original)
        self.assertEqual(
            result["mechanism_predictions"][0]["outcomes"],
            original["physical_causal_hypotheses"][0]["prediction_target"]["outcomes"],
        )

    def test_non_executable_predicate_is_rejected(self):
        source = packet()
        source["physical_causal_hypotheses"][0]["prediction_target"]["outcomes"][0]["predicate"] = {
            "operator": "approximately", "value": 10
        }
        result = compile_physical_causal_hypotheses(source)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("unsupported" in error for error in result["errors"]))

    def test_non_engine_packet_is_blocked(self):
        source = packet()
        source["owner"] = "Knife"
        self.assertEqual(compile_physical_causal_hypotheses(source)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
