import copy
import json
import unittest
from pathlib import Path

from experience_atom_library import validate_static_atom_catalog


CATALOG_PATH = Path(__file__).with_name("experience_atom_catalog_v1.json")


class StaticAtomCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

    def test_real_method_catalog_is_valid_and_contains_all_28_atoms(self):
        result = validate_static_atom_catalog(self.catalog)
        self.assertEqual(result["status"], "validated_static_catalog")
        self.assertEqual(result["atom_count"], 28)
        self.assertEqual(result["action_generation"], "prohibited_without_separate_case_application")

    def test_case_mapping_cannot_be_written_into_static_atom(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["atoms"][0]["target_mapping"] = {"mapping_id": "CASE-LEAK"}
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("target_mapping must remain null" in e for e in result["errors"]))

    def test_missing_source_closure_is_not_silently_filled(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["atoms"][0]["source_result"] = "repaired successfully"
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("preserve missing closure" in e for e in result["errors"]))

    def test_duplicate_atom_identity_is_rejected(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["atoms"][1]["atom_id"] = catalog["atoms"][0]["atom_id"]
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unique non-empty" in e for e in result["errors"]))

    def test_catalog_cannot_be_promoted_to_production_by_label(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["status"] = "production"
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")


if __name__ == "__main__":
    unittest.main()
