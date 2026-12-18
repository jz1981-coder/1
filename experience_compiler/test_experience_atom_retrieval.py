import copy
import unittest

from experience_atom_retrieval import retrieve_static_atoms
from test_experience_atom_library import context, load_catalog


class ExperienceAtomRetrievalTests(unittest.TestCase):
    def test_d4_retrieved_only_when_engine_signals_match_structural_profile(self):
        result = retrieve_static_atoms(load_catalog(), context())
        self.assertEqual(result["status"], "retrieved")
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["candidates"][0]["atom_id"], "D4")
        self.assertEqual(result["action_generation"], "prohibited_retrieval_only")

    def test_unknown_signal_does_not_trigger_atom(self):
        case = context()
        for signal in case["engine_signal_registry"]:
            signal["epistemic_status"] = "unknown"
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "retrieved")
        self.assertEqual(result["candidate_count"], 0)

    def test_observed_signal_cannot_be_backed_by_unknown_fact(self):
        case = context()
        case["engine_signal_registry"][0]["fact_ids"] = ["U-BOUNDARY"]
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("not backed only by observed facts" in e for e in result["errors"]))

    def test_forbidden_signal_blocks_retrieval(self):
        catalog = load_catalog()
        atom = next(a for a in catalog["atoms"] if a["atom_id"] == "D4")
        atom["trigger_profile"]["forbidden_signal_tags"] = ["unsafe_context"]
        case = context()
        case["engine_signal_registry"].append({
            "signal_tag": "unsafe_context", "epistemic_status": "observed",
            "fact_ids": ["F-IN"],
        })
        result = retrieve_static_atoms(catalog, case)
        self.assertEqual(result["candidate_count"], 0)
        d4 = next(row for row in result["audit"] if row["atom_id"] == "D4")
        self.assertEqual(d4["blocked_by_signal_tags"], ["unsafe_context"])

    def test_non_engine_context_is_rejected(self):
        case = context()
        case["owner"] = "Knife"
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")

    def test_unregistered_fact_reference_is_rejected(self):
        case = context()
        case["engine_signal_registry"][0]["fact_ids"] = ["FACT-NOT-REGISTERED"]
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unregistered fact_ids" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
