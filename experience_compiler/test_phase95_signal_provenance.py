import json
import unittest
from pathlib import Path

from experience_atom_retrieval import retrieve_static_atoms

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = ROOT / "blind_tests" / "phase95_inputs" / "phase95_engine_snapshots_v1.json"
CATALOG = ROOT / "experience_compiler" / "experience_atom_catalog_v1.json"


class Phase95SignalProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads(SNAPSHOTS.read_text(encoding="utf-8"))
        cls.catalog = json.loads(CATALOG.read_text(encoding="utf-8"))

    def test_path_boundary_unknown_is_an_observed_record_scope_signal(self):
        for case in self.source["cases"]:
            with self.subTest(case_id=case["case_id"]):
                snapshot = case["engine_snapshot"]
                facts = {row["fact_id"]: row for row in snapshot["engine_fact_registry"]}
                signals = [
                    row for row in snapshot["engine_signal_registry"]
                    if row["signal_tag"] == "path_boundary_unknown"
                ]
                self.assertEqual(len(signals), 1)
                signal = signals[0]
                self.assertEqual(signal["epistemic_status"], "observed")
                self.assertTrue(signal["fact_ids"])
                for fact_id in signal["fact_ids"]:
                    self.assertEqual(facts[fact_id]["epistemic_status"], "observed")
                    self.assertIn("symptom-only case record contains no measurement", facts[fact_id]["fact"])

    def test_d4_path_tracing_atom_remains_retrievable_for_all_seven_cases(self):
        for case in self.source["cases"]:
            with self.subTest(case_id=case["case_id"]):
                snapshot = dict(case["engine_snapshot"])
                snapshot["owner"] = "Engine"
                snapshot["experience_catalog_id"] = self.catalog["catalog_id"]
                snapshot["signal_vocabulary_version"] = self.catalog["signal_vocabulary"]["version"]
                snapshot["observed_fact_ids"] = [
                    row["fact_id"] for row in snapshot["engine_fact_registry"]
                    if row["epistemic_status"] == "observed"
                ]
                snapshot["unknown_ids"] = [
                    row["fact_id"] for row in snapshot["engine_fact_registry"]
                    if row["epistemic_status"] == "unknown"
                ]
                result = retrieve_static_atoms(self.catalog, snapshot)
                self.assertEqual(result["status"], "retrieved", result.get("errors"))
                d4 = next((row for row in result["candidates"] if row["atom_id"] == "D4"), None)
                self.assertIsNotNone(d4, "D4 must be retrievable when the case record leaves a functional boundary unresolved")


if __name__ == "__main__":
    unittest.main()
