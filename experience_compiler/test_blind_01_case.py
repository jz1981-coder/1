import json
import unittest
from pathlib import Path

from knife_runtime_entry import assemble_action_pool


class Blind01CaseTests(unittest.TestCase):
    def test_frozen_pre_candidate_view_packet_is_rejected_by_current_contract(self):
        packet_path = Path(__file__).resolve().parents[1] / "blind_tests" / "BLIND-01_engine_state_R1_simulated.json"
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        result = assemble_action_pool(packet)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("candidate_views" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
