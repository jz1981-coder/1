import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experience_compiler"))
from knife_ledger_store import KnifeLedgerStore
from prediction_adjudicator import evaluate_engine_predictions
from synthesize_engine_actions import synthesize_engine_prediction_actions


def prediction():
    return {
        "prediction_id": "P-1",
        "mechanism_id": "M-1",
        "observation_selector": {
            "kind": "numeric_measurement",
            "source": "terminal X1",
            "unit": "V",
            "window_id": "FAULT-1",
        },
        "outcomes": [
            {"outcome_id": "low", "predicate": {"operator": "lt", "value": 20},
             "interpretation": "supports"},
            {"outcome_id": "normal", "predicate": {"operator": "gte", "value": 20},
             "interpretation": "contradicts"},
        ],
    }


def record(**overrides):
    value = {
        "record_type": "KnifeExecutionFactRecord",
        "case_id": "CASE-1", "run_id": "RUN-1", "action_result_id": "AR-1",
        "action_id": "ACT-1", "execution_status": "executed",
        "fault_window_status": "preserved", "quality_flags": [],
        "observations": [{
            "observation_id": "OBS-1", "kind": "numeric_measurement",
            "value": 12, "unit": "V", "source": "terminal X1",
            "method": "approved voltage measurement",
            "instrument_id": "METER-1", "range": "0-600V",
            "calibration_status": "valid", "measurement_status": "valid",
            "observed_at": "2026-12-23T10:00:00+08:00", "window_id": "FAULT-1",
        }],
    }
    value.update(overrides)
    return value


class EnginePredictionEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = KnifeLedgerStore(Path(self.temp.name) / "ledger.sqlite3")

    def tearDown(self):
        self.temp.cleanup()

    def evaluate(self, event_record=None, predictions=None):
        saved = self.store.append_execution_fact(event_record or record())
        event = self.store.get_verified_event(
            saved["ledger_event_id"], expected_hash=saved["event_hash"],
            expected_sequence=saved["sequence"],
        )
        return evaluate_engine_predictions(predictions or [prediction()], event)

    def test_numeric_prediction_supports_when_exact_engine_predicate_matches(self):
        out = self.evaluate()
        self.assertEqual(out["status"], "evaluated")
        self.assertEqual(out["results"][0]["prediction_result"], "supports")
        self.assertEqual(out["results"][0]["measurement_validity"], "valid")

    def test_numeric_prediction_contradicts_when_rival_branch_matches(self):
        obs = copy.deepcopy(record()["observations"])
        obs[0]["value"] = 24
        out = self.evaluate(record(observations=obs))
        self.assertEqual(out["results"][0]["prediction_result"], "contradicts")

    def test_valid_measurement_can_remain_causally_unresolved(self):
        obs = copy.deepcopy(record()["observations"])
        obs[0]["value"] = 19.5
        pred = prediction()
        pred["outcomes"] = [
            {"outcome_id": "low", "predicate": {"operator": "lt", "value": 19},
             "interpretation": "supports"},
            {"outcome_id": "high", "predicate": {"operator": "gt", "value": 20},
             "interpretation": "contradicts"},
        ]
        out = self.evaluate(record(observations=obs), [pred])
        self.assertEqual(out["results"][0]["measurement_validity"], "valid")
        self.assertEqual(out["results"][0]["prediction_result"], "unresolved")

    def test_invalid_measurement_does_not_become_causal_support(self):
        obs = copy.deepcopy(record()["observations"])
        obs[0]["measurement_status"] = "saturated"
        out = self.evaluate(record(observations=obs))
        self.assertEqual(out["results"][0]["measurement_validity"], "invalid_or_unverified")
        self.assertEqual(out["results"][0]["prediction_result"], "unresolved")


    def test_numeric_reading_without_calibration_metadata_is_not_valid(self):
        observations = copy.deepcopy(record()["observations"])
        observations[0]["calibration_status"] = None
        out = self.evaluate(record(observations=observations))
        self.assertEqual(out["results"][0]["measurement_validity"], "invalid_or_unverified")
        self.assertEqual(out["results"][0]["prediction_result"], "unresolved")

    def test_quality_flag_blocks_causal_interpretation(self):
        out = self.evaluate(record(quality_flags=["fault_window_not_preserved"]))
        self.assertEqual(out["results"][0]["prediction_result"], "unresolved")

    def test_partial_execution_blocks_causal_interpretation(self):
        out = self.evaluate(record(execution_status="partially_executed"))
        self.assertEqual(out["results"][0]["prediction_result"], "unresolved")

    def test_missing_observation_is_unresolved(self):
        observations = copy.deepcopy(record()["observations"])
        observations[0]["source"] = "other terminal"
        out = self.evaluate(record(observations=observations))
        self.assertEqual(out["results"][0]["prediction_result"], "unresolved")
        self.assertEqual(out["results"][0]["reason"], "no_matching_observation")

    def test_ambiguous_observation_matches_are_unresolved(self):
        observations = copy.deepcopy(record()["observations"])
        duplicate = copy.deepcopy(observations[0])
        duplicate["observation_id"] = "OBS-2"
        observations.append(duplicate)
        out = self.evaluate(record(observations=observations))
        self.assertEqual(out["results"][0]["reason"], "ambiguous_matching_observations")

    def test_wrong_unit_or_window_does_not_match(self):
        pred = prediction()
        pred["observation_selector"]["unit"] = "mA"
        out = self.evaluate(predictions=[pred])
        self.assertEqual(out["results"][0]["reason"], "no_matching_observation")

    def test_overlapping_predicates_are_unresolved(self):
        pred = prediction()
        pred["outcomes"][1]["predicate"] = {"operator": "gte", "value": 10}
        out = self.evaluate(predictions=[pred])
        self.assertEqual(out["results"][0]["reason"], "overlapping_predicates")

    def test_non_exhaustive_predicates_are_unresolved_not_guessed(self):
        pred = prediction()
        pred["outcomes"] = [
            {"outcome_id": "low", "predicate": {"operator": "lt", "value": 10},
             "interpretation": "supports"},
            {"outcome_id": "high", "predicate": {"operator": "gt", "value": 20},
             "interpretation": "contradicts"},
        ]
        out = self.evaluate(predictions=[pred])
        self.assertEqual(out["results"][0]["reason"], "no_predicate_matched")

    def test_rejects_ambiguous_free_text_interpretations(self):
        pred = prediction()
        pred["outcomes"][0]["interpretation"] = "probably bad"
        out = self.evaluate(predictions=[pred])
        self.assertEqual(out["status"], "error")

    def test_rejects_non_finite_numeric_threshold(self):
        pred = prediction()
        pred["outcomes"][0]["predicate"]["value"] = float("nan")
        out = self.evaluate(predictions=[pred])
        self.assertEqual(out["status"], "error")

    def test_rejects_invalid_between_range(self):
        pred = prediction()
        pred["outcomes"][0]["predicate"] = {"operator": "between", "value": 30, "upper": 20}
        out = self.evaluate(predictions=[pred])
        self.assertEqual(out["status"], "error")

    def test_rejects_duplicate_prediction_identity(self):
        out = self.evaluate(predictions=[prediction(), prediction()])
        self.assertEqual(out["status"], "error")

    def test_does_not_mutate_predictions_or_event(self):
        pred, event_record = prediction(), record()
        saved = self.store.append_execution_fact(event_record)
        event = self.store.get_verified_event(saved["ledger_event_id"])
        before = copy.deepcopy((pred, event))
        evaluate_engine_predictions([pred], event)
        self.assertEqual((pred, event), before)

    def test_does_not_promote_candidate_or_root_cause_state(self):
        out = self.evaluate()
        self.assertEqual(out["candidate_compatibility"], "not_assessed")
        self.assertEqual(out["root_cause_status"], "not_assessed")
        self.assertEqual(out["state_mutation"], "none")


    def test_engine_action_synthesis_output_flows_into_ledger_prediction_evaluator(self):
        def test_spec():
            return {
                "test_key": "VOLTAGE-AT-FAULT",
                "purpose": "distinguish supply and load mechanisms",
                "goal": "measure voltage during active fault",
                "target_boundary": "terminal X1",
                "state_window": "fault active",
                "measure": "voltage",
                "instrument_or_source": "calibrated multimeter",
                "method": "measure without disturbing wiring",
                "feasibility": "approved test point",
                "cost": "low",
                "blind_spots": "intermittent faults may be missed",
                "recovery": "remove probes and restore covers",
                "decision_basis": "mechanisms predict different voltage signatures",
                "observation_selector": {
                    "kind": "numeric_measurement", "source": "terminal X1",
                    "unit": "V", "window_id": "FAULT-1",
                },
                "outcome_predicates": [
                    {"outcome_id": "voltage_collapsed", "predicate": {"operator": "lt", "value": 20}},
                    {"outcome_id": "voltage_stable", "predicate": {"operator": "gte", "value": 20}},
                ],
                "outcomes": [
                    {"outcome": "voltage_collapsed", "next_path": "review low voltage",
                     "interpretation": "supports"},
                    {"outcome": "voltage_stable", "next_path": "review stable voltage",
                     "interpretation": "contradicts"},
                ],
            }
        compiled = synthesize_engine_prediction_actions(["M1", "M2"], [
            {"prediction_id": "P1", "mechanism_id": "M1", "diagnostic_tests": [test_spec()]},
            {"prediction_id": "P2", "mechanism_id": "M2", "diagnostic_tests": [test_spec()]},
        ])
        self.assertEqual(compiled["status"], "synthesized")
        saved = self.store.append_execution_fact(record())
        event = self.store.get_verified_event(
            saved["ledger_event_id"], expected_hash=saved["event_hash"],
            expected_sequence=saved["sequence"],
        )
        result = evaluate_engine_predictions(
            compiled["actions"][0]["adjudication_predictions"], event
        )
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(
            [row["prediction_result"] for row in result["results"]],
            ["supports", "supports"],
        )

    def test_rejects_unverified_or_malformed_event_shape(self):
        out = evaluate_engine_predictions([prediction()], {"payload": record()})
        self.assertEqual(out["status"], "error")
        self.assertEqual(evaluate_engine_predictions([prediction()], {})["status"], "error")


if __name__ == "__main__":
    unittest.main()
