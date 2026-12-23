"""Regression tests for the Engine-owned multi-round mechanism state machine."""
import unittest

from engine_runtime.mechanism_state_machine import transition_mechanism_evidence


def packet():
    return {
        "owner": "Engine",
        "mechanism_predictions": [
            {"prediction_id": "P-1", "mechanism_id": "M-1", "causal_link": {"physical_step": "pressure loss", "variable": "pressure", "expected_direction": "low", "necessity": "necessary_condition"}, "observation_selector": {"kind": "pressure", "source": "line", "unit": "bar", "window_id": "fault"}, "outcomes": [{"outcome_id": "low", "predicate": {"operator": "lte", "value": 10}, "interpretation": "supports"}, {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10}, "interpretation": "contradicts"}]},
            {"prediction_id": "P-2", "mechanism_id": "M-1", "causal_link": {"physical_step": "flow reduction", "variable": "pressure", "expected_direction": "low", "necessity": "necessary_condition"}, "observation_selector": {"kind": "pressure", "source": "line", "unit": "bar", "window_id": "fault"}, "outcomes": [{"outcome_id": "low", "predicate": {"operator": "lte", "value": 10}, "interpretation": "supports"}, {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10}, "interpretation": "contradicts"}]},
            {"prediction_id": "P-3", "mechanism_id": "M-2", "causal_link": {"physical_step": "load increase", "variable": "current", "expected_direction": "high", "necessity": "necessary_condition"}, "observation_selector": {"kind": "current", "source": "motor", "unit": "A", "window_id": "fault"}, "outcomes": [{"outcome_id": "low", "predicate": {"operator": "lte", "value": 10}, "interpretation": "supports"}, {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10}, "interpretation": "contradicts"}]},
        ],
        "mechanism_physical_models": [
            {"mechanism_id": "M-1", "initiating_condition": "leak", "physical_process": "pressure escapes", "failure_mode": "pressure loss", "affected_variable": "pressure", "predicted_direction": "low", "necessary_conditions": ["line pressure falls"]},
            {"mechanism_id": "M-2", "initiating_condition": "mechanical overload", "physical_process": "motor torque demand rises", "failure_mode": "overload", "affected_variable": "current", "predicted_direction": "high", "necessary_conditions": ["motor current rises"]},
        ],
        "mechanism_falsification_policies": [{
            "mechanism_id": "M-1",
            "required_prediction_ids": ["P-1", "P-2"],
            "rule": "all_required_predictions_contradicted",
        }],
        "candidate_views": {"rows": [
            {"view_row_id": "C-1", "mechanism_ids": ["M-1"]},
            {"view_row_id": "C-2", "mechanism_ids": ["M-2"]},
            {"view_row_id": "C-3"},
        ]},
    }


def evaluation(rows):
    return {"status": "evaluated", "results": rows}


def result(pid, mid, outcome, validity="valid"):
    return {
        "prediction_id": pid, "mechanism_id": mid,
        "prediction_result": outcome, "measurement_validity": validity,
        "matched_observation_id": "OBS-" + pid,
        "reason": "test",
    }


def event(event_id, sequence):
    return {"event_id": event_id, "sequence": sequence}


class MechanismStateMachineTests(unittest.TestCase):
    def test_single_contradiction_does_not_falsify_multi_prediction_mechanism(self):
        updated = transition_mechanism_evidence(
            packet(), evaluation([result("P-1", "M-1", "contradicts")]), event("E-1", 1)
        )
        self.assertEqual(updated["mechanism_assessments"]["M-1"]["status"], "unresolved")
        self.assertEqual(updated["candidate_assessments"]["C-1"], "unresolved")

    def test_all_required_necessary_predictions_contradicted_falsifies_mechanism(self):
        first = transition_mechanism_evidence(
            packet(), evaluation([result("P-1", "M-1", "contradicts")]), event("E-1", 1)
        )
        second = transition_mechanism_evidence(
            first, evaluation([result("P-2", "M-1", "contradicts")]), event("E-2", 2)
        )
        self.assertEqual(
            second["mechanism_assessments"]["M-1"]["status"],
            "falsified_under_engine_policy",
        )
        self.assertEqual(
            second["candidate_assessments"]["C-1"],
            "incompatible_under_engine_policy",
        )
        self.assertEqual(second["root_cause_status"], "not_established")
        self.assertEqual(len(second["mechanism_evidence_events"]), 2)

    def test_supporting_evidence_prevents_falsification(self):
        first = transition_mechanism_evidence(
            packet(), evaluation([result("P-1", "M-1", "contradicts")]), event("E-1", 1)
        )
        second = transition_mechanism_evidence(
            first, evaluation([result("P-1", "M-1", "supports")]), event("E-2", 2)
        )
        self.assertEqual(second["mechanism_assessments"]["M-1"]["status"], "conflicting_evidence")
        self.assertNotEqual(
            second["mechanism_assessments"]["M-1"]["status"],
            "falsified_under_engine_policy",
        )

    def test_invalid_measurement_is_unresolved_and_cannot_falsify(self):
        first = transition_mechanism_evidence(
            packet(), evaluation([result("P-1", "M-1", "contradicts", "invalid_or_unverified")]),
            event("E-1", 1),
        )
        second = transition_mechanism_evidence(
            first, evaluation([result("P-2", "M-1", "contradicts")]), event("E-2", 2)
        )
        self.assertEqual(
            second["mechanism_assessments"]["M-1"]["status"], "unresolved"
        )
        self.assertEqual(
            second["mechanism_assessments"]["M-1"]["counts"]["unresolved"], 1
        )

    def test_missing_physical_model_blocks_falsification_even_with_policy(self):
        state = packet()
        state.pop("mechanism_physical_models")
        updated = transition_mechanism_evidence(
            state, evaluation([result("P-1", "M-1", "contradicts"), result("P-2", "M-1", "contradicts")]),
            event("E-1", 1),
        )
        self.assertEqual(updated["mechanism_assessments"]["M-1"]["status"], "unresolved")
        self.assertFalse(updated["mechanism_assessments"]["M-1"]["falsification_policy_applied"])
        self.assertEqual(updated["physical_model_validation"]["status"], "blocked")

    def test_unconfigured_mechanism_is_never_falsified(self):
        state = packet()
        state["mechanism_falsification_policies"] = []
        updated = transition_mechanism_evidence(
            state, evaluation([result("P-3", "M-2", "contradicts")]), event("E-1", 1)
        )
        self.assertEqual(updated["mechanism_assessments"]["M-2"]["status"], "unresolved")
        self.assertEqual(updated["mechanism_assessments"]["M-2"]["falsification_policy_applied"], False)
        self.assertEqual(
            updated["candidate_compatibility"], "not_assessed_no_falsification_policy"
        )

    def test_duplicate_event_cannot_be_aggregated_twice(self):
        first = transition_mechanism_evidence(
            packet(), evaluation([result("P-1", "M-1", "contradicts")]), event("E-1", 1)
        )
        with self.assertRaisesRegex(ValueError, "already applied"):
            transition_mechanism_evidence(
                first, evaluation([result("P-2", "M-1", "contradicts")]), event("E-1", 1)
            )

    def test_unknown_or_misbound_prediction_result_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unknown or duplicated"):
            transition_mechanism_evidence(
                packet(), evaluation([result("P-X", "M-1", "contradicts")]), event("E-1", 1)
            )
        with self.assertRaisesRegex(ValueError, "mechanism identity mismatch"):
            transition_mechanism_evidence(
                packet(), evaluation([result("P-1", "M-2", "contradicts")]), event("E-1", 1)
            )

    def test_original_packet_is_not_mutated(self):
        original = packet()
        transition_mechanism_evidence(
            original, evaluation([result("P-1", "M-1", "supports")]), event("E-1", 1)
        )
        self.assertNotIn("mechanism_evidence_events", original)
        self.assertNotIn("mechanism_assessments", original)


if __name__ == "__main__":
    unittest.main()
