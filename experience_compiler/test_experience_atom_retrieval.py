import copy
import unittest

from experience_atom_retrieval import retrieve_static_atoms, retrieve_strategy_operators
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
            signal["fact_ids"] = ["U-BOUNDARY"]
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "retrieved", result)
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
        atom["trigger_profile"]["forbidden_signal_tags"] = ["repair_completed"]
        case = context()
        case["engine_signal_registry"].append({
            "signal_tag": "repair_completed", "epistemic_status": "observed",
            "fact_ids": ["F-IN"],
        })
        result = retrieve_static_atoms(catalog, case)
        self.assertEqual(result["candidate_count"], 0)
        d4 = next(row for row in result["audit"] if row["atom_id"] == "D4")
        self.assertEqual(d4["blocked_by_signal_tags"], ["repair_completed"])

    def test_all_28_profiles_have_at_least_one_fact_backed_match(self):
        catalog = load_catalog()
        for atom in catalog["atoms"]:
            case = context()
            case["engine_signal_registry"] = []
            profile = atom["trigger_profile"]
            tags = list(profile["all_signal_tags"])
            tags.extend(profile["any_signal_tags"][:profile["min_any_matches"]])
            for index, tag in enumerate(tags):
                case["engine_signal_registry"].append({
                    "signal_tag": tag, "epistemic_status": "observed",
                    "fact_ids": ["F-IN"],
                })
            result = retrieve_static_atoms(catalog, case)
            self.assertEqual(result["status"], "retrieved", atom["atom_id"])
            matched = {row["atom_id"] for row in result["candidates"]}
            self.assertIn(atom["atom_id"], matched, atom["atom_id"])

    def test_empty_engine_signal_registry_triggers_no_atoms(self):
        case = context()
        case["engine_signal_registry"] = []
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "retrieved")
        self.assertEqual(result["candidate_count"], 0)

    def test_duplicate_signal_tags_are_rejected(self):
        case = context()
        case["engine_signal_registry"].append(copy.deepcopy(case["engine_signal_registry"][0]))
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("duplicate signal_tag" in e for e in result["errors"]))

    def test_fact_without_source_reference_is_rejected(self):
        case = context()
        case["engine_fact_registry"][0].pop("source_ref")
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("no source_ref" in e for e in result["errors"]))

    def test_signal_outside_closed_vocabulary_is_rejected(self):
        case = context()
        case["engine_signal_registry"].append({
            "signal_tag": "model_guess_from_keywords", "epistemic_status": "observed",
            "fact_ids": ["F-IN"],
        })
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("outside the closed signal vocabulary" in e for e in result["errors"]))

    def test_every_profile_tag_has_a_defined_evidence_requirement(self):
        catalog = load_catalog()
        vocabulary = catalog["signal_vocabulary"]["tags"]
        profile_tags = {
            tag
            for atom in catalog["atoms"]
            for tag in (atom["trigger_profile"]["all_signal_tags"]
                        + atom["trigger_profile"]["any_signal_tags"]
                        + atom["trigger_profile"]["forbidden_signal_tags"])
        }
        self.assertEqual(len(vocabulary), 89)
        self.assertTrue(profile_tags.issubset(vocabulary))
        self.assertTrue(all(v["meaning"] and v["evidence_requirement"] for v in vocabulary.values()))

    def test_stale_catalog_version_is_rejected(self):
        case = context()
        case["experience_catalog_id"] = "older-catalog"
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("experience_catalog_id" in e for e in result["errors"]))

    def test_stale_signal_vocabulary_version_is_rejected(self):
        case = context()
        case["signal_vocabulary_version"] = "0.9.0"
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("signal_vocabulary_version" in e for e in result["errors"]))

    def test_d4_context_retrieves_energy_signal_operator_k04(self):
        result = retrieve_strategy_operators(load_catalog(), context())
        self.assertEqual(result["status"], "retrieved")
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["candidates"][0]["operator_id"], "K04")
        self.assertEqual(result["action_generation"], "prohibited_until_operator_case_application")

    def test_all_19_operators_have_fact_backed_trigger_profiles(self):
        catalog = load_catalog()
        for operator in catalog["strategy_operators"]:
            case = context()
            case["engine_signal_registry"] = []
            profile = operator["trigger_profile"]
            tags = list(profile["all_signal_tags"])
            tags.extend(profile["any_signal_tags"][:profile["min_any_matches"]])
            for tag in tags:
                case["engine_signal_registry"].append({
                    "signal_tag": tag, "epistemic_status": "observed",
                    "fact_ids": ["F-IN"],
                })
            result = retrieve_strategy_operators(catalog, case)
            self.assertEqual(result["status"], "retrieved", operator["operator_id"])
            matched = {row["operator_id"] for row in result["candidates"]}
            self.assertIn(operator["operator_id"], matched, operator["operator_id"])

    def test_empty_signal_registry_retrieves_no_strategy_operators(self):
        case = context()
        case["engine_signal_registry"] = []
        result = retrieve_strategy_operators(load_catalog(), case)
        self.assertEqual(result["status"], "retrieved")
        self.assertEqual(result["candidate_count"], 0)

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



    def test_unknown_signal_cannot_be_backed_by_observed_fact(self):
        case = context()
        case["engine_signal_registry"][0]["epistemic_status"] = "unknown"
        result = retrieve_static_atoms(load_catalog(), case)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unknown signal is not backed only by Engine-registered unknowns" in e
                            for e in result["errors"]))

    def test_unknown_forbidden_signal_blocks_atom_and_operator_retrieval(self):
        catalog = load_catalog()
        d4 = next(a for a in catalog["atoms"] if a["atom_id"] == "D4")
        d4["trigger_profile"]["forbidden_signal_tags"] = ["repair_completed"]
        operator = next(o for o in catalog["strategy_operators"] if o["operator_id"] == "K04")
        operator["trigger_profile"]["forbidden_signal_tags"] = ["repair_completed"]
        case = context()
        case["engine_fact_registry"].append(
            {"fact_id": "U-REPAIR", "epistemic_status": "unknown", "source_ref": "UNKNOWN-REPAIR"})
        case["engine_signal_registry"].append({
            "signal_tag": "repair_completed", "epistemic_status": "unknown", "fact_ids": ["U-REPAIR"]})
        atoms = retrieve_static_atoms(catalog, case)
        operators = retrieve_strategy_operators(catalog, case)
        d4_audit = next(row for row in atoms["audit"] if row["atom_id"] == "D4")
        k04_audit = next(row for row in operators["audit"] if row["operator_id"] == "K04")
        self.assertFalse(d4_audit["eligible"])
        self.assertEqual(d4_audit["uncertain_forbidden_signal_tags"], ["repair_completed"])
        self.assertFalse(k04_audit["eligible"])
        self.assertEqual(k04_audit["uncertain_forbidden_signal_tags"], ["repair_completed"])

if __name__ == "__main__":
    unittest.main()
