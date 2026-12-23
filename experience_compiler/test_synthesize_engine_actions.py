import copy
import unittest

from synthesize_engine_actions import synthesize_engine_prediction_actions


def spec(key="VOLTAGE-AT-FAULT", measure="24V control supply at terminal X1"):
    return {
        "test_key": key,
        "purpose": "distinguish supply-collapse from downstream-load mechanisms",
        "goal": "measure the same electrical quantity during the active fault",
        "target_boundary": "24V supply output and shared return boundary",
        "state_window": "fault active, before reset",
        "measure": measure,
        "instrument_or_source": "rated calibrated multimeter",
        "method": "record voltage and timestamp without disturbing wiring",
        "feasibility": "existing approved test point; site review required",
        "cost": "low",
        "blind_spots": "single point does not localize every intermittent connection",
        "recovery": "no circuit change; remove probes and restore covers",
        "decision_basis": "Engine predictions specify different voltage signatures",
        "outcomes": [
            {"outcome": "voltage_collapsed", "next_path": "Engine reviews raw low reading",
             "interpretation": "supports"},
            {"outcome": "voltage_stable", "next_path": "Engine reviews raw stable reading",
             "interpretation": "conflicts"},
        ],
    }


def predictions():
    return [
        {"prediction_id": "P1", "mechanism_id": "M1", "diagnostic_tests": [spec()]},
        {"prediction_id": "P2", "mechanism_id": "M2", "diagnostic_tests": [spec()]},
    ]


class EngineActionSynthesisTests(unittest.TestCase):
    def test_compiles_shared_engine_predictions_into_one_atomic_action(self):
        result = synthesize_engine_prediction_actions(["M1", "M2"], predictions())
        self.assertEqual(result["status"], "synthesized")
        self.assertEqual(result["action_count"], 1)
        action = result["actions"][0]
        self.assertEqual(action["action_id"], "ENG-VOLTAGE-AT-FAULT")
        self.assertEqual(action["origin"], "engine_prediction")
        self.assertTrue(action["atomic"])
        self.assertEqual(action["relevant_mechanism_ids"], ["M1", "M2"])
        self.assertEqual(action["covered_prediction_ids"], ["P1", "P2"])
        self.assertEqual(len(action["prediction_matrix"]), 2)
        self.assertEqual(action["safety_status"], "unknown")
        self.assertEqual(action["synthesis_provenance"]["owner"], "Engine")

    def test_single_mechanism_test_is_not_falsely_called_discriminating(self):
        result = synthesize_engine_prediction_actions(
            ["M1", "M2"],
            [{"prediction_id": "P1", "mechanism_id": "M1", "diagnostic_tests": [spec()]}],
        )
        self.assertEqual(result["action_count"], 0)
        self.assertEqual(len(result["skipped_non_discriminating"]), 1)

    def test_rejects_conflicting_definitions_for_same_test_key(self):
        p = predictions()
        p[1]["diagnostic_tests"][0]["measure"] = "different measurement"
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        self.assertIn("conflicting", result["errors"][0])

    def test_rejects_different_outcome_sets(self):
        p = predictions()
        p[1]["diagnostic_tests"][0]["outcomes"][1]["outcome"] = "unknown"
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")

    def test_rejects_missing_test_spec_fields(self):
        p = predictions()
        del p[0]["diagnostic_tests"][0]["instrument_or_source"]
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")

    def test_does_not_mutate_engine_predictions(self):
        p = predictions()
        before = copy.deepcopy(p)
        synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(p, before)


    def test_compiles_machine_evaluable_predictions_for_adjudicator(self):
        p = predictions()
        for item in p:
            item["diagnostic_tests"][0]["observation_selector"] = {
                "kind": "numeric_measurement", "source": "terminal X1",
                "unit": "V", "window_id": "FAULT-1",
            }
            item["diagnostic_tests"][0]["outcome_predicates"] = [
                {"outcome_id": "voltage_collapsed", "predicate": {"operator": "lt", "value": 20}},
                {"outcome_id": "voltage_stable", "predicate": {"operator": "gte", "value": 20}},
            ]
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "synthesized")
        compiled = result["actions"][0]["adjudication_predictions"]
        self.assertEqual(len(compiled), 2)
        self.assertEqual(compiled[0]["observation_selector"]["window_id"], "FAULT-1")
        self.assertEqual(compiled[0]["outcomes"][0]["predicate"]["operator"], "gte")
        self.assertEqual(compiled[0]["outcomes"][0]["interpretation"], "contradicts")

    def test_machine_evaluable_schema_must_be_present_for_all_mechanisms(self):
        p = predictions()
        p[0]["diagnostic_tests"][0]["observation_selector"] = {
            "kind": "numeric_measurement", "source": "terminal X1",
            "unit": "V", "window_id": "FAULT-1",
        }
        p[0]["diagnostic_tests"][0]["outcome_predicates"] = [
            {"outcome_id": "voltage_collapsed", "predicate": {"operator": "lt", "value": 20}},
            {"outcome_id": "voltage_stable", "predicate": {"operator": "gte", "value": 20}},
        ]
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        self.assertIn("every mechanism", result["errors"][0])

    def test_rejects_non_exhaustive_or_invalid_predicate_schema(self):
        p = predictions()
        for item in p:
            item["diagnostic_tests"][0]["observation_selector"] = {
                "kind": "numeric_measurement", "source": "terminal X1",
                "unit": "V", "window_id": "FAULT-1",
            }
            item["diagnostic_tests"][0]["outcome_predicates"] = [
                {"outcome_id": "voltage_collapsed", "predicate": {"operator": "lt", "value": 20}},
                {"outcome_id": "voltage_stable", "predicate": {"operator": "gte", "value": float("nan")}},
            ]
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")

    def test_machine_evaluable_compilation_does_not_mutate_engine_input(self):
        p = predictions()
        for item in p:
            item["diagnostic_tests"][0]["observation_selector"] = {
                "kind": "numeric_measurement", "source": "terminal X1",
                "unit": "V", "window_id": "FAULT-1",
            }
            item["diagnostic_tests"][0]["outcome_predicates"] = [
                {"outcome_id": "voltage_collapsed", "predicate": {"operator": "lt", "value": 20}},
                {"outcome_id": "voltage_stable", "predicate": {"operator": "gte", "value": 20}},
            ]
        before = copy.deepcopy(p)
        synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(p, before)

    def test_rejects_prediction_owned_by_unknown_mechanism(self):
        p = predictions()
        p[0]["mechanism_id"] = "M-OTHER"
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")

    def test_rejects_multiple_predictions_from_same_mechanism_for_one_test(self):
        p = predictions()
        p.append({"prediction_id": "P3", "mechanism_id": "M1", "diagnostic_tests": [spec()]})
        result = synthesize_engine_prediction_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        self.assertIn("same mechanism", result["errors"][0])


if __name__ == "__main__":
    unittest.main()
