import unittest

from engine_runtime.knife_prediction_projection import (
    OBSERVABLE_LIST_FIELDS,
    OBSERVABLE_NUMERIC_FIELDS,
    OBSERVABLE_TEXT_FIELDS,
    PREDICTION_TEXT_FIELDS,
    project_engine_predictions_to_knife,
)


def _prediction(mid, pid, variable, source):
    return {
        "prediction_id": pid,
        "mechanism_id": mid,
        "registration_id": "REG-" + mid,
        "revision_id": "REV-" + mid,
        "causal_link": {"variable": variable},
        "observation_selector": {
            "kind": "voltage", "source": source, "unit": "V", "window_id": "fault_active",
        },
        "outcomes": [
            {"outcome_id": "supports-" + mid, "interpretation": "supports", "predicate": {"operator": "lte", "value": 10}},
            {"outcome_id": "contradicts-" + mid, "interpretation": "contradicts", "predicate": {"operator": "gt", "value": 10}},
        ],
    }


def _contract(mid, pid, variable, source, fact_id):
    axis = "AXIS-" + mid
    contract = {
        "mechanism_id": mid, "prediction_id": pid,
        "prediction_axis_id": axis,
        "mechanism_preconditions": "Engine-verified mechanism preconditions",
        "physical_variable": variable,
        "trigger_window": "fault_active",
        "work_state": "automatic operation during failed start",
        "survival_prediction": "measured voltage remains within the Engine-verified normal range",
        "death_prediction": "measured voltage crosses the Engine-verified failure boundary",
        "survival_outcome_id": "supports-" + mid,
        "death_outcome_id": "contradicts-" + mid,
    }
    contract["source_fact_ids"] = {field: [fact_id] for field in PREDICTION_TEXT_FIELDS}
    observable = {
        "observable_id": "OBS-" + mid, "prediction_axis_id": axis,
        "measurand": variable, "unit": "V", "target_boundary": "Engine-identified terminal",
        "operating_window": "fault_active", "collection_mode": "approved instrumented measurement",
        "safe_constraints": "site-approved measurement only; no bypass or disconnection",
        "measurement_sources": [source], "blind_spots": "single-point sampling may miss a transient",
        "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1,
    }
    observable["source_fact_ids"] = {
        field: [fact_id] for field in (
            set(OBSERVABLE_TEXT_FIELDS) | set(OBSERVABLE_LIST_FIELDS) | set(OBSERVABLE_NUMERIC_FIELDS)
        )
    }
    contract["observables"] = [observable]
    return contract


class KnifePredictionProjectionTests(unittest.TestCase):
    def setUp(self):
        self.packet = {
            "owner": "Engine",
            "engine_mechanism_ids": ["M1", "M2"],
            "engine_fact_registry": [
                {"fact_id": "F1", "epistemic_status": "observed", "statement": "Observed M1 voltage evidence"},
                {"fact_id": "F2", "epistemic_status": "observed", "statement": "Observed M2 voltage evidence"},
            ],
        }
        self.predictions = [
            _prediction("M1", "P1", "coil_voltage", "test_point_M1"),
            _prediction("M2", "P2", "return_voltage", "test_point_M2"),
        ]
        self.packet["knife_prediction_contracts"] = [
            _contract("M1", "P1", "coil_voltage", "test_point_M1", "F1"),
            _contract("M2", "P2", "return_voltage", "test_point_M2", "F2"),
        ]

    def test_projects_only_complete_engine_contracts(self):
        result = project_engine_predictions_to_knife(self.packet, self.predictions)
        self.assertEqual(result["status"], "projected", result)
        self.assertEqual({row["mechanism_id"] for row in result["mechanism_predictions"]}, {"M1", "M2"})
        for row in result["mechanism_predictions"]:
            self.assertTrue(row["projection_provenance"]["source_fact_ids"])
            self.assertEqual(len(row["observables"]), 1)

    def test_missing_contract_blocks_without_inventing_fields(self):
        self.packet.pop("knife_prediction_contracts")
        result = project_engine_predictions_to_knife(self.packet, self.predictions)
        self.assertEqual(result["status"], "blocked")
        self.assertIn("Engine knife_prediction_contracts are required", result["errors"])

    def test_inferred_fact_cannot_back_projection(self):
        self.packet["engine_fact_registry"][0]["epistemic_status"] = "inferred"
        result = project_engine_predictions_to_knife(self.packet, self.predictions)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("source_fact_ids" in error for error in result["errors"]))

    def test_projection_must_match_compiled_engine_selector(self):
        self.packet["knife_prediction_contracts"][0]["observables"][0]["measurement_sources"] = ["wrong_source"]
        result = project_engine_predictions_to_knife(self.packet, self.predictions)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("compiled Engine source" in error for error in result["errors"]))

    def test_contracts_must_cover_every_mechanism(self):
        self.packet["knife_prediction_contracts"].pop()
        result = project_engine_predictions_to_knife(self.packet, self.predictions)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("one Knife diagnostic contract" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
