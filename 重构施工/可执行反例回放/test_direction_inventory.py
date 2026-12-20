import json, unittest
from pathlib import Path
from validate_direction_inventory import validate

class DirectionInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path(__file__).with_name("direction_card_inventory_v0.3.json").read_text(encoding="utf-8"))
    def test_extraction_is_structurally_complete_but_not_semantically_verified(self):
        self.assertEqual(validate(self.data),[])
    def test_missing_direction_card_fails(self):
        d=json.loads(json.dumps(self.data)); d["cards"].pop()
        self.assertTrue(any("exactly 14" in x for x in validate(d)))
    def test_fragment_must_be_exact_source_substring(self):
        d=json.loads(json.dumps(self.data)); d["cards"][0]["source_units"][0]["fragment_candidates"][0]["raw_span"]="invented"
        self.assertTrue(any("exact substring" in x for x in validate(d)))
    def test_fragment_cannot_be_promoted_without_review(self):
        d=json.loads(json.dumps(self.data)); d["cards"][0]["source_units"][0]["fragment_candidates"][0]["review_status"]="verified"
        self.assertTrue(any("pending semantic review" in x for x in validate(d)))
    def test_duplicate_ids_fail(self):
        d=json.loads(json.dumps(self.data)); d["cards"][1]["source_units"][0]["id"]=d["cards"][0]["source_units"][0]["id"]
        self.assertTrue(any("duplicate stable IDs" in x for x in validate(d)))
    def test_no_false_element_level_readiness(self):
        d=json.loads(json.dumps(self.data)); d["completeness"]["element_level_scan_ready"]=True
        self.assertTrue(any("readiness must remain false" in x for x in validate(d)))
if __name__=="__main__": unittest.main()
