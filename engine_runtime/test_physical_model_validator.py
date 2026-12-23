import unittest

from engine_runtime.physical_model_validator import validate_engine_physical_models


def valid_packet():
    return {
        "owner": "Engine",
        "mechanism_predictions": [{
            "prediction_id": "P1", "mechanism_id": "M1",
            "causal_link": {
                "physical_step": "supply drops at coil",
                "variable": "voltage", "expected_direction": "low",
                "necessity": "necessary_condition",
            },
            "observation_selector": {
                "kind": "voltage", "source": "coil_terminal",
                "unit": "V", "window_id": "fault_active",
            },
            "outcomes": [
                {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10}, "interpretation": "supports"},
                {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10}, "interpretation": "contradicts"},
            ],
        }],
        "mechanism_physical_models": [{
            "mechanism_id": "M1",
            "initiating_condition": "control supply interruption",
            "physical_process": "voltage falls across coil",
            "failure_mode": "coil cannot energize",
            "affected_variable": "voltage",
            "predicted_direction": "low",
            "necessary_conditions": ["coil terminal voltage falls during fault"],
        }],
    }


class PhysicalModelValidatorTests(unittest.TestCase):
    def test_complete_traceable_physical_model_validates(self):
        result = validate_engine_physical_models(valid_packet())
        self.assertEqual(result["status"], "validated")
        self.assertEqual(result["validated_mechanism_ids"], ["M1"])

    def test_missing_model_blocks(self):
        packet = valid_packet()
        packet.pop("mechanism_physical_models")
        self.assertEqual(validate_engine_physical_models(packet)["status"], "blocked")

    def test_prediction_variable_must_match_mechanism_model(self):
        packet = valid_packet()
        packet["mechanism_predictions"][0]["causal_link"]["variable"] = "current"
        result = validate_engine_physical_models(packet)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("causal variable" in error for error in result["errors"]))

    def test_expected_direction_must_match_model(self):
        packet = valid_packet()
        packet["mechanism_predictions"][0]["causal_link"]["expected_direction"] = "high"
        result = validate_engine_physical_models(packet)
        self.assertEqual(result["status"], "blocked")

    def test_each_prediction_must_have_measurable_selector(self):
        packet = valid_packet()
        packet["mechanism_predictions"][0].pop("observation_selector")
        self.assertEqual(validate_engine_physical_models(packet)["status"], "blocked")

    def test_each_mechanism_requires_explicit_necessary_conditions(self):
        packet = valid_packet()
        packet["mechanism_physical_models"][0]["necessary_conditions"] = []
        self.assertEqual(validate_engine_physical_models(packet)["status"], "blocked")

    def test_every_prediction_must_map_to_a_physical_model(self):
        packet = valid_packet()
        packet["mechanism_predictions"][0]["mechanism_id"] = "MISSING"
        self.assertEqual(validate_engine_physical_models(packet)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
