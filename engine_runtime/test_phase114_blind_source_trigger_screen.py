"""Source-only blind-case regression for Phase114 L0 trigger screening.

Reads only frozen Engine fact registries whose source file declares that answer
rows were not opened. It never imports or reads reveal/scoring files.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from engine_runtime.structure_coverage_ledger import screen_structure_triggers


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "blind_tests"
    / "phase94_inputs"
    / "phase94_engine_snapshots_v1.json"
)


class Phase114BlindSourceTriggerScreenTests(unittest.TestCase):
    def test_phase94_seven_source_only_cases_replay_without_answer_rows(self):
        payload = json.loads(SOURCE.read_text(encoding="utf-8"))
        self.assertIs(payload.get("answer_rows_opened"), False)
        self.assertEqual(len(payload["cases"]), 7)

        expected = {
            "C1346": ({"power_chain", "mechanical_chain"}, {"S-G6"}),
            "C1353": ({"power_chain", "signal_chain", "enable_chain"}, {"S-G9", "S-G15"}),
            "C1364": ({"fluid_chain"}, {"S-G14"}),
            "C1366": ({"fluid_chain", "mechanical_chain"}, set()),
            "C1378": ({"fluid_chain", "mechanical_chain"}, {"S-G9", "S-G14"}),
            "C1386": ({"fluid_chain", "signal_chain", "enable_chain"}, {"S-G9", "S-G14"}),
            "C1391": ({"signal_chain", "mechanical_chain"}, {"S-G10"}),
        }

        for case in payload["cases"]:
            with self.subTest(case_id=case["case_id"]):
                snapshot = case["engine_snapshot"]
                facts = snapshot["engine_fact_registry"]
                observed_ids = [
                    row["fact_id"] for row in facts
                    if row.get("epistemic_status") == "observed"
                ]
                screen = screen_structure_triggers(facts, symptom_fact_ids=observed_ids)
                expected_chains, expected_signatures = expected[case["case_id"]]
                actual_chains = {
                    chain for chain, result in screen["chain_screen"].items()
                    if result["status"] == "triggered"
                }
                self.assertTrue(expected_chains.issubset(actual_chains), {
                    "expected": sorted(expected_chains),
                    "actual": sorted(actual_chains),
                    "screen": screen,
                })
                self.assertTrue(expected_signatures.issubset(set(screen["signature_screen"])), {
                    "expected": sorted(expected_signatures),
                    "actual": sorted(screen["signature_screen"]),
                })
                self.assertEqual(screen["parallel_branch_screen"]["status"], "unknown")
                self.assertFalse(screen["negative_inference_permitted"])
                self.assertTrue(set(observed_ids).issubset(set(screen["screened_observed_fact_ids"])))


if __name__ == "__main__":
    unittest.main()
