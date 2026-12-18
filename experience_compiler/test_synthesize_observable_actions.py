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


def preds(a=None, b=None):
    return [
        {"prediction_id": "P1", "mechanism_id": "M1", "observables": [a or obs(22, 24)]},
        {"prediction_id": "P2", "mechanism_id": "M2", "observables": [b or obs(10, 12)]},
    ]


class ObservableSynthesisTests(unittest.TestCase):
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
        result = synthesize_observable_actions(["M1", "M2"], p)
        self.assertEqual(result["status"], "error")
        self.assertIn("collide", result["errors"][0])


    def test_categorical_signature_sets_generate_action_without_numeric_thresholds(self):
        a = obs(0, 0, observable_id="TOOL-RETENTION")
        b = obs(0, 0, observable_id="TOOL-RETENTION")
        for item, signatures in ((a, ["retention_knob_intact", "retention_knob_worn"]),
                                 (b, ["retention_knob_fractured", "retention_knob_worn"])):
            item.pop("expected_range")
            item.pop("uncertainty")
            item["expected_signatures"] = signatures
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
        a = obs(0, 0)
        b = obs(0, 0)
        for item in (a, b):
            item.pop("expected_range")
            item.pop("uncertainty")
            item["expected_signatures"] = ["normal", "abnormal"]
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["action_count"], 0)
        self.assertIn("identical", result["skipped_non_discriminating"][0]["reason"])

    def test_rejects_mixed_numeric_and_categorical_predictions_for_same_observable(self):
        a = obs(20, 22)
        b = obs(10, 12)
        b.pop("expected_range")
        b.pop("uncertainty")
        b["expected_signatures"] = ["low", "normal"]
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("mixes numeric, categorical", result["errors"][0])

    def test_rejects_empty_categorical_signature_set(self):
        a = obs(0, 0)
        a.pop("expected_range")
        a.pop("uncertainty")
        a["expected_signatures"] = []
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
        self.assertEqual(branch["mechanism_effects"][1]["interpretation"], "inconsistent")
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
        a = obs(0, 0, observable_id="EVENT")
        b = obs(0, 0, observable_id="EVENT")
        for item, signatures in ((a, ["phase_a"]), (b, ["phase_b"])):
            item.pop("expected_range")
            item.pop("uncertainty")
            item["expected_signatures"] = signatures
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        branches = {branch["outcome"]: branch for branch in result["actions"][0]["prediction_matrix"]}
        self.assertEqual(branches["phase_a"]["mechanism_effects"][1]["interpretation"], "unresolved")
        self.assertEqual(branches["phase_b"]["mechanism_effects"][0]["interpretation"], "unresolved")

    def test_engine_must_explicitly_supply_a_death_effect_for_categorical_outcome(self):
        a = obs(0, 0, observable_id="EVENT")
        b = obs(0, 0, observable_id="EVENT")
        for item, signatures in ((a, ["phase_a"]), (b, ["phase_b"])):
            item.pop("expected_range")
            item.pop("uncertainty")
            item["expected_signatures"] = signatures
        a["signature_effects"] = {"phase_b": "inconsistent"}
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        branches = {branch["outcome"]: branch for branch in result["actions"][0]["prediction_matrix"]}
        self.assertEqual(branches["phase_b"]["mechanism_effects"][0]["interpretation"], "inconsistent")
        self.assertEqual(branches["phase_b"]["mechanism_effects"][1]["interpretation"], "consistent")

    def test_rejects_invalid_explicit_categorical_effect(self):
        a = obs(0, 0)
        b = obs(0, 0)
        for item, signatures in ((a, ["phase_a"]), (b, ["phase_b"])):
            item.pop("expected_range")
            item.pop("uncertainty")
            item["expected_signatures"] = signatures
        a["signature_effects"] = {"phase_b": "probably_false"}
        result = synthesize_observable_actions(["M1", "M2"], preds(a, b))
        self.assertEqual(result["status"], "error")
        self.assertIn("signature_effects", result["errors"][0])

    def test_c1406_frozen_engine_packet_categorical_matrix_is_conservative(self):
        fixture = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R1_simulated.json"
        packet = json.loads(fixture.read_text(encoding="utf-8"))
        result = synthesize_observable_actions(
            packet["engine_mechanism_ids"], packet["mechanism_predictions"]
        )
        self.assertEqual(result["status"], "synthesized")
        self.assertEqual(result["action_count"], 1)
        action = result["actions"][0]
        self.assertEqual(action["action_id"], "OBS-DROP-EVENT-SIGNATURE")
        self.assertEqual(action["covered_prediction_ids"], [f"P0{i}" for i in range(1, 9)])
        branches = {branch["outcome"]: branch for branch in action["prediction_matrix"]}
        self.assertEqual(
            branches["during_steady_spindle_rotation_or_cutting"]["mechanism_effects"][5]["interpretation"],
            "unresolved",
        )
        self.assertEqual(
            branches["coincident_with_uncommanded_release_actuation"]["mechanism_effects"][0]["interpretation"],
            "unresolved",
        )
        self.assertFalse(any(
            effect["interpretation"] == "inconsistent"
            for branch in action["prediction_matrix"]
            for effect in branch.get("mechanism_effects", [])
        ))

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
