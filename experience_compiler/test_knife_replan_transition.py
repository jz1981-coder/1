import copy
import unittest

from knife_replan_transition import validate_replan_transition


def previous_pool():
    return {
        "status": "assembled",
        "plan": {
            "case_id": "CASE-9",
            "run_id": "RUN-9",
            "engine_state_version": 3,
            "engine_state_sequence": 5,
            "candidate_views": {"snapshot_id": "SNAP-5", "candidate_count": 2},
            "actions": [
                {"action_id": "A-1", "request_id": "REQ-1"},
                {"action_id": "A-2", "request_id": "REQ-2"},
            ],
        },
    }


def updated_state():
    return {
        "owner": "Engine",
        "case_id": "CASE-9",
        "run_id": "RUN-9",
        "state_version": 4,
        "state_sequence": 6,
        "candidate_views": {"snapshot_id": "SNAP-6", "candidate_count": 2},
        "engine_mechanism_ids": ["M1", "M2"],
        "mechanism_predictions": [
            {"prediction_id": "P1-R2", "mechanism_id": "M1"},
            {"prediction_id": "P2-R2", "mechanism_id": "M2"},
        ],
        "engine_fact_registry": [
            {"fact_id": "F-OBS-1", "epistemic_status": "observed", "source_ref": "OBS-1"},
        ],
    }


def receipt(**overrides):
    value = {
        "case_id": "CASE-9",
        "run_id": "RUN-9",
        "action_id": "A-1",
        "request_id": "REQ-1",
        "execution_status": "completed",
        "raw_observations": [
            {"observation_id": "OBS-1", "raw_value": "23.6 V during fault", "epistemic_status": "observed"},
        ],
        "observation_fact_ids": ["F-OBS-1"],
    }
    value.update(overrides)
    return value


class KnifeReplanTransitionTests(unittest.TestCase):
    def test_accepts_completed_request_with_new_engine_observed_evidence_and_predictions(self):
        result = validate_replan_transition(previous_pool(), updated_state(), receipt())
        self.assertEqual(result["status"], "ready_for_replan")
        self.assertEqual(result["current_snapshot_id"], "SNAP-6")
        self.assertIn("Discard all previous rankings", result["instruction"])

    def test_blocks_conclusion_without_raw_observations(self):
        r = receipt()
        r.pop("raw_observations")
        result = validate_replan_transition(previous_pool(), updated_state(), r)
        self.assertEqual(result["status"], "blocked")

    def test_rejects_interpretation_masquerading_as_raw_observation(self):
        r = receipt(raw_observations=[{"observation_id": "OBS-1", "raw_value": "M1 is false", "epistemic_status": "inferred"}])
        result = validate_replan_transition(previous_pool(), updated_state(), r)
        self.assertEqual(result["status"], "error")

    def test_rejects_receipt_for_action_not_in_prior_pool(self):
        result = validate_replan_transition(previous_pool(), updated_state(), receipt(action_id="A-NEW"))
        self.assertEqual(result["status"], "mismatch")

    def test_rejects_receipt_when_request_does_not_match_action(self):
        result = validate_replan_transition(previous_pool(), updated_state(), receipt(request_id="REQ-2"))
        self.assertEqual(result["status"], "mismatch")

    def test_rejects_cross_case_or_cross_run_receipt(self):
        result = validate_replan_transition(previous_pool(), updated_state(), receipt(run_id="OTHER"))
        self.assertEqual(result["status"], "mismatch")

    def test_blocks_when_observation_fact_is_not_registered_by_engine(self):
        state = updated_state()
        state["engine_fact_registry"] = []
        result = validate_replan_transition(previous_pool(), state, receipt())
        self.assertEqual(result["status"], "blocked")

    def test_blocks_when_fact_is_inferred_not_observed(self):
        state = updated_state()
        state["engine_fact_registry"][0]["epistemic_status"] = "inferred"
        result = validate_replan_transition(previous_pool(), state, receipt())
        self.assertEqual(result["status"], "blocked")

    def test_requires_engine_state_version_and_sequence_to_advance(self):
        state = updated_state()
        state["state_sequence"] = 5
        result = validate_replan_transition(previous_pool(), state, receipt())
        self.assertEqual(result["status"], "stale")

    def test_requires_new_candidate_snapshot(self):
        state = updated_state()
        state["candidate_views"]["snapshot_id"] = "SNAP-5"
        result = validate_replan_transition(previous_pool(), state, receipt())
        self.assertEqual(result["status"], "stale")

    def test_requires_current_predictions_for_every_mechanism(self):
        state = updated_state()
        state["mechanism_predictions"].pop()
        result = validate_replan_transition(previous_pool(), state, receipt())
        self.assertEqual(result["status"], "blocked")

    def test_rejects_duplicate_raw_observation_ids(self):
        r = receipt(raw_observations=[
            {"observation_id": "OBS-1", "raw_value": "23.6 V", "epistemic_status": "observed"},
            {"observation_id": "OBS-1", "raw_value": "23.7 V", "epistemic_status": "observed"},
        ])
        result = validate_replan_transition(previous_pool(), updated_state(), r)
        self.assertEqual(result["status"], "error")

    def test_does_not_mutate_engine_snapshot_or_receipt(self):
        state, r = updated_state(), receipt()
        before_state, before_receipt = copy.deepcopy(state), copy.deepcopy(r)
        validate_replan_transition(previous_pool(), state, r)
        self.assertEqual(state, before_state)
        self.assertEqual(r, before_receipt)


if __name__ == "__main__":
    unittest.main()
