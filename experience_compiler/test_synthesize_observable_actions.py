import copy
import json
import unittest
from pathlib import Path

from synthesize_observable_actions import synthesize_observable_actions


def obs(lo, hi, uncertainty=1, **overrides):
    value = {
        "observable_id": "BUS-24V-FAULT",
        "prediction_axis_id": "AXIS-24V-FAULT",
        "measurand": "control supply voltage",
        "unit": "V",
        "target_boundary": "approved measurement boundary X1",
        "operating_window": "fault active before reset",
        "collection_mode": "instrumented_measurement",
        "expected_range": {"lower": lo, "upper": hi},
        "uncertainty": uncertainty,
        "measurement_sources": ["existing rated meter at approved point", "PLC trend if already available"],
        "safe_constraints": "no disconnection, no bypass, no approach to exposed live parts",
        "blind_spots": "single point may miss intermittent return fault",
    }
    value.update(overrides)
    return value



def pattern_obs(patterns, **overrides):
    value = {
        "observable_id": "ATC-SEQUENCE-CAPTURE",
        "prediction_axis_id": "AXIS-ATC-SEQUENCE",
        "measurand": "time-synchronized ATC sequence state",
        "unit": "categorical channel vector",
        "target_boundary": "physical actuator state, PLC feedback inputs and release command",
        "operating_window": "authorized diagnostic window; no forced fault reproduction",
        "collection_mode": "instrumented_measurement",
        "measurement_sources": ["existing PLC I/O monitor and time-stamped event trace"],
        "safe_constraints": "no interlock bypass; no unsafe access; controlled test only after site authorization",
        "blind_spots": "time synchronization and actual physical state observation may be incomplete",
        "channels": [
            {"channel_id": "physical_arm_position", "measurand": "actual arm position", "unit": "state", "source": "safe physical observation or existing position record"},
            {"channel_id": "plc_arm_in_position", "measurand": "PLC arm-position input", "unit": "boolean", "source": "PLC I/O monitor"},
            {"channel_id": "release_command", "measurand": "spindle release command", "unit": "boolean", "source": "PLC output/event trace"},
        ],
        "expected_patterns": [{"channel_signatures": item} for item in patterns],
    }
    value.update(overrides)
    return value


def categorical_obs(signatures, outcome_space, effects, **overrides):
    value = obs(0, 0, **overrides)
    value.pop("expected_range")
    value.pop("uncertainty")
    value["outcome_dimension"] = "tool_drop_phase"
    value["outcome_partition_basis"] = "Each drop event is assigned exactly one phase at the release instant; phase boundaries are reviewed for overlap and gaps."
    value["outcome_space"] = list(outcome_space)
    value["expected_signatures"] = list(signatures)
    value["signature_effects"] = dict(effects)
    return value


def preds(a=None, b=None):
    first, second = a or obs(22, 24), b or obs(10, 12)
    return [
        {"prediction_id": "P1", "mechanism_id": "M1",
         "prediction_axis_id": first["prediction_axis_id"], "observables": [first]},
        {"prediction_id": "P2", "mechanism_id": "M2",
         "prediction_axis_id": second["prediction_axis_id"], "observables": [second]},
    ]


class ObservableSynthesisTests(unittest.TestCase):
    def test_distinct_engine_prediction_axes_can_share_one_physical_observable(self):
        first = obs(22, 24, prediction_axis_id="AXIS-M1")
        second = obs(10, 12, prediction_axis_id="AXIS-M2")
        result = synthesize_observable_actions(["M1", "M2"], preds(first, second))
        self.assertEqual(result["status"], "synthesized")
        self.assertEqual(result["action_count"], 1)
        self.assertEqual(result["actions"][0]["covered_prediction_ids"], ["P1", "P2"])

    def test_observable_must_bind_to_its_own_engine_prediction_axis(self):
        p = preds()
        p[0]["observables"][0]["prediction_axis_id"] = "AXIS-OTHER"
        result = synthesize_observable_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        self.assertIn("bind to its own prediction_axis_id", result["errors"][0])

    def test_derives_atomic_action_from_minimal_engine_observables(self):
        result = synthesize_observable_actions(["M1", "M2"], preds())
        self.assertEqual(result["status"], "synthesized")
        self.assertEqual(result["action_count"], 1)
        action = result["actions"][0]
        self.assertEqual(action["origin"], "engine_observable")
        self.assertEqual(action["covered_prediction_ids"], ["P1", "P2"])
        self.assertEqual(action["relevant_mechanism_ids"], ["M1", "M2"])
        self.assertEqual(len(action["prediction_matrix"]), 3)
        self.assertEqual(action["safety_status"], "unknown")
        self.assertIn("Knife-derived proposal", action["measurement_method"])

    def test_uncertainty_expanded_ranges_that_overlap_are_not_discriminating(self):
        result = synthesize_observable_actions(
            ["M1", "M2"], preds(obs(20, 22, 2), obs(23, 25, 2))
        )
        self.assertEqual(result["action_count"], 0)
        self.assertIn("overlap", result["skipped_non_discriminating"][0]["reason"])

    def test_disjoint_ranges_after_uncertainty_remain_discriminating(self):
        result = synthesize_observable_actions(
            ["M1", "M2"], preds(obs(20, 22, 1), obs(26, 28, 1))
        )
        self.assertEqual(result["action_count"], 1)

    def test_does_not_merge_different_measurement_boundaries(self):
        result = synthesize_observable_actions(
            ["M1", "M2"], preds(obs(20, 22), obs(10, 12, target_boundary="different boundary"))
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("target_boundary", result["errors"][0])

    def test_does_not_merge_different_operating_windows(self):
        result = synthesize_observable_actions(
            ["M1", "M2"], preds(obs(20, 22), obs(10, 12, operating_window="steady state"))
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("operating_window", result["errors"][0])

    def test_requires_measurement_source_and_uncertainty(self):
        p = preds()
        del p[0]["observables"][0]["measurement_sources"]
        result = synthesize_observable_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        p = preds()
        p[0]["observables"][0]["uncertainty"] = -1
        result = synthesize_observable_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")

    def test_single_mechanism_observable_is_not_discriminating(self):
        result = synthesize_observable_actions(["M1", "M2"], [preds()[0]])
        self.assertEqual(result["action_count"], 0)

    def test_input_predictions_are_immutable(self):
        p = preds()
        before = copy.deepcopy(p)
        synthesize_observable_actions(["M1", "M2"], p)
        self.assertEqual(p, before)



    def test_rejects_malformed_engine_ids_and_prediction_ids(self):
        self.assertEqual(
            synthesize_observable_actions(["M1", {}], preds())["status"], "error"
        )
        p = preds()
        p[1]["prediction_id"] = "P1"
        self.assertEqual(
            synthesize_observable_actions(["M1", "M2"], p)["status"], "error"
        )

    def test_rejects_action_id_collisions_after_normalization(self):
        p = [
            {"prediction_id": "P1", "mechanism_id": "M1",
             "observables": [obs(22, 24, observable_id="bus / voltage")]},
            {"prediction_id": "P2", "mechanism_id": "M2",
             "observables": [obs(10, 12, observable_id="bus / voltage")]},
            {"prediction_id": "P3", "mechanism_id": "M1",
             "observables": [obs(30, 32, observable_id="bus-voltage")]},
            {"prediction_id": "P4", "mechanism_id": "M2",
             "observables": [obs(10, 12, observable_id="bus-voltage")]},
        ]
        for prediction in p:
            prediction["prediction_axis_id"] = prediction["observables"][0]["prediction_axis_id"]
        result = synthesize_observable_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        self.assertIn("collide", result["errors"][0])


    def test_categorical_signature_sets_generate_action_without_numeric_thresholds(self):
        space = ["retention_knob_intact", "retention_knob_fractured", "retention_knob_worn"]
        a = categorical_obs(
            ["retention_knob_intact", "retention_knob_worn"], space,
            {"retention_knob_intact": "consistent", "retention_knob_fractured": "unresolved",
             "retention_knob_worn": "consistent"}, observable_id="TOOL-RETENTION",
        )
        b = categorical_obs(
            ["retention_knob_fractured", "retention_knob_worn"], space,
            {"retention_knob_intact": "unresolved", "retention_knob_fractured": "consistent",
             "retention_knob_worn": "consistent"}, observable_id="TOOL-RETENTION",
        )
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "synthesized")
        self.assertEqual(result["action_count"], 1)
        action = result["actions"][0]
        self.assertEqual(action["origin"], "engine_observable")
        outcomes = {branch["outcome"]: branch for branch in action["prediction_matrix"]}
        self.assertEqual(outcomes["retention_knob_intact"]["mechanism_effects"][0]["interpretation"], "consistent")
        self.assertEqual(outcomes["retention_knob_intact"]["mechanism_effects"][1]["interpretation"], "unresolved")
        self.assertEqual(outcomes["retention_knob_worn"]["mechanism_effects"][0]["interpretation"], "consistent")
        self.assertEqual(outcomes["retention_knob_worn"]["mechanism_effects"][1]["interpretation"], "consistent")
    def test_identical_categorical_sets_are_not_called_discriminating(self):
        space = ["normal", "abnormal"]
        a = categorical_obs(space, space, {"normal": "consistent", "abnormal": "consistent"})
        b = categorical_obs(space, space, {"normal": "consistent", "abnormal": "consistent"})
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["action_count"], 0)
        self.assertIn("identical", result["skipped_non_discriminating"][0]["reason"])
    def test_rejects_mixed_numeric_and_categorical_predictions_for_same_observable(self):
        a = obs(20, 22)
        b = categorical_obs(["low"], ["low", "normal"],
                            {"low": "consistent", "normal": "unresolved"})
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("mixes numeric, categorical", result["errors"][0])
    def test_rejects_empty_categorical_signature_set(self):
        a = categorical_obs([], ["normal", "abnormal"],
                            {"normal": "unresolved", "abnormal": "unresolved"})
        result = synthesize_observable_actions(["M1", "M2"], preds(a, obs(0, 0)))
        self.assertEqual(result["status"], "error")
        self.assertIn("expected_signatures", result["errors"][0])
    def test_rejects_unknown_collection_mode(self):
        a = obs(20, 22, collection_mode="continue_running_until_failure")
        result = synthesize_observable_actions(["M1", "M2"], preds(a, obs(10, 12)))
        self.assertEqual(result["status"], "error")
        self.assertIn("collection_mode", result["errors"][0])


    def test_synthesizes_one_atomic_action_from_synchronized_channel_patterns(self):
        a = pattern_obs([{
            "physical_arm_position": "not_at_pick_position",
            "plc_arm_in_position": "high",
            "release_command": "on",
        }])
        b = pattern_obs([{
            "physical_arm_position": "at_pick_position",
            "plc_arm_in_position": "high",
            "release_command": "off",
        }])
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "synthesized")
        self.assertEqual(result["action_count"], 1)
        action = result["actions"][0]
        self.assertEqual(action["action_id"], "OBS-ATC-SEQUENCE-CAPTURE")
        self.assertEqual(len(action["observable_synthesis_provenance"]["channels"]), 3)
        branch = next(b for b in action["prediction_matrix"] if "physical_arm_position=not_at_pick_position" in b["outcome"])
        self.assertEqual(branch["mechanism_effects"][0]["interpretation"], "consistent")
        self.assertEqual(branch["mechanism_effects"][1]["interpretation"], "unresolved")
        self.assertIn("Time-synchronized", action["measure"])


    def test_engine_can_explicitly_falsify_a_synchronized_pattern(self):
        pattern_a = {
            "physical_arm_position": "not_at_pick_position",
            "plc_arm_in_position": "high",
            "release_command": "on",
        }
        pattern_b = {
            "physical_arm_position": "at_pick_position",
            "plc_arm_in_position": "high",
            "release_command": "off",
        }
        a = pattern_obs([pattern_a])
        b = pattern_obs([pattern_b])
        b["expected_patterns"].append({
            "channel_signatures": pattern_a,
            "interpretation": "inconsistent",
        })
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "synthesized")
        branch = next(x for x in result["actions"][0]["prediction_matrix"]
                      if "physical_arm_position=not_at_pick_position" in x["outcome"])
        self.assertEqual(branch["mechanism_effects"][0]["interpretation"], "consistent")
        self.assertEqual(branch["mechanism_effects"][1]["interpretation"], "inconsistent")

    def test_rejects_synchronized_experiment_with_different_channel_definitions(self):
        a = pattern_obs([{"physical_arm_position": "home", "plc_arm_in_position": "high", "release_command": "off"}])
        b = pattern_obs([{"physical_arm_position": "home", "plc_arm_in_position": "high", "release_command": "off"}])
        b["channels"][1]["source"] = "different input source"
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("incompatible synchronized channel definitions", result["errors"][0])

    def test_rejects_synchronized_pattern_missing_a_channel(self):
        a = pattern_obs([{"physical_arm_position": "home", "plc_arm_in_position": "high"}])
        b = pattern_obs([{"physical_arm_position": "home", "plc_arm_in_position": "low"}])
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("every channel", result["errors"][0])

    def test_identical_synchronized_patterns_are_not_discriminating(self):
        pattern = {
            "physical_arm_position": "home",
            "plc_arm_in_position": "high",
            "release_command": "off",
        }
        a, b = pattern_obs([pattern]), pattern_obs([pattern])
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["action_count"], 0)
        self.assertIn("identical", result["skipped_non_discriminating"][0]["reason"])


    def test_omitted_categorical_signature_is_unresolved_not_a_false_contradiction(self):
        space = ["phase_a", "phase_b"]
        a = categorical_obs(["phase_a"], space, {"phase_a": "consistent", "phase_b": "unresolved"}, observable_id="EVENT")
        b = categorical_obs(["phase_b"], space, {"phase_a": "unresolved", "phase_b": "consistent"}, observable_id="EVENT")
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        branches = {branch["outcome"]: branch for branch in result["actions"][0]["prediction_matrix"]}
        self.assertEqual(branches["phase_a"]["mechanism_effects"][1]["interpretation"], "unresolved")
        self.assertEqual(branches["phase_b"]["mechanism_effects"][0]["interpretation"], "unresolved")
    def test_engine_must_explicitly_supply_a_death_effect_for_categorical_outcome(self):
        space = ["phase_a", "phase_b"]
        a = categorical_obs(["phase_a"], space, {"phase_a": "consistent", "phase_b": "inconsistent"}, observable_id="EVENT")
        b = categorical_obs(["phase_b"], space, {"phase_a": "unresolved", "phase_b": "consistent"}, observable_id="EVENT")
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        branches = {branch["outcome"]: branch for branch in result["actions"][0]["prediction_matrix"]}
        self.assertEqual(branches["phase_b"]["mechanism_effects"][0]["interpretation"], "inconsistent")
        self.assertEqual(branches["phase_b"]["mechanism_effects"][1]["interpretation"], "consistent")
    def test_rejects_invalid_explicit_categorical_effect(self):
        space = ["phase_a", "phase_b"]
        a = categorical_obs(["phase_a"], space, {"phase_a": "consistent", "phase_b": "probably_false"})
        b = categorical_obs(["phase_b"], space, {"phase_a": "unresolved", "phase_b": "consistent"})
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("signature_effects", result["errors"][0])

    def test_categorical_partition_requires_explicit_rationale(self):
        space = ["phase_a", "phase_b"]
        a = categorical_obs(["phase_a"], space, {"phase_a": "consistent", "phase_b": "unresolved"})
        b = categorical_obs(["phase_b"], space, {"phase_a": "unresolved", "phase_b": "consistent"})
        del a["outcome_partition_basis"]
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("outcome_partition_basis", result["errors"][0])

    def test_c1406_frozen_engine_packet_is_rejected_as_non_partitioned_categorical_data(self):
        fixture = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R1_simulated.json"
        packet = json.loads(fixture.read_text(encoding="utf-8"))
        result = synthesize_observable_actions(
            packet["engine_mechanism_ids"], packet["mechanism_predictions"]
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("outcome_partition_basis", result["errors"][0])
    def test_c1406_r0_missing_collection_mode_fails_closed(self):
        fixture = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R0_simulated.json"
        packet = json.loads(fixture.read_text(encoding="utf-8"))
        result = synthesize_observable_actions(
            packet["engine_mechanism_ids"], packet["mechanism_predictions"]
        )
        self.assertEqual(result["status"], "error")
        self.assertIn("collection_mode", result["errors"][0])

if __name__ == "__main__":
    unittest.main()
