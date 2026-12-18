import json
import unittest
from pathlib import Path

from knife_runtime_entry import assemble_action_pool
from select_next_action import select_next_action, _action_ambiguity


class Blind01CaseTests(unittest.TestCase):
    def test_frozen_engine_packet_compiles_one_shared_categorical_event_action(self):
        packet_path = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R1_simulated.json"
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        result = assemble_action_pool(packet)
        self.assertEqual(result["status"], "assembled", result.get("errors"))
        self.assertEqual(result["action_count"], 1)
        self.assertEqual(result["engine_observable_action_ids"], ["OBS-DROP-EVENT-SIGNATURE"])
        action = result["plan"]["actions"][0]
        self.assertEqual(action["origin"], "engine_observable")
        self.assertEqual(len(action["relevant_mechanism_ids"]), 8)
        self.assertEqual(set(action["covered_prediction_ids"]), {f"P0{i}" for i in range(1, 9)})
        self.assertGreaterEqual(len(action["prediction_matrix"]), 2)
        self.assertEqual(action["safety_status"], "unknown")
        self.assertIn("no machine run or fault reproduction", action["goal"])
        self.assertIn("Retrospective review", action["measurement_method"])

    def test_blind01_cannot_authorize_field_action_without_site_review(self):
        packet_path = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R1_simulated.json"
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        pool = assemble_action_pool(packet)
        selection = select_next_action(
            pool, global_safety_status="unknown", site_reviews={}
        )
        self.assertEqual(selection["status"], "no_action")



    def test_unlisted_event_signature_is_model_miss_not_a_predicted_branch(self):
        packet_path = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R1_simulated.json"
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        pool = assemble_action_pool(packet)
        action = pool["plan"]["actions"][0]
        self.assertTrue(any(b.get("outcome_type") == "model_miss" for b in action["prediction_matrix"]))
        self.assertEqual(_action_ambiguity(action, packet["engine_mechanism_ids"]), 7)

if __name__ == "__main__":
    unittest.main()
