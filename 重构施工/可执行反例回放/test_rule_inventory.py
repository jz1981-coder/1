import json, unittest
from pathlib import Path
from validate_rule_inventory import validate_inventory

class RuleInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path(__file__).with_name("rule_inventory_audit_v0.2.json").read_text(encoding="utf-8"))
    def test_source_inventory_is_consistent_but_explicitly_partial(self):
        self.assertEqual(validate_inventory(self.data),[])
    def test_missing_stop0_asset_fails_closed(self):
        d=json.loads(json.dumps(self.data))
        d["stop0"]["requirements"].pop()
        self.assertTrue(any("STOP-0 requirement inventory mismatch" in x for x in validate_inventory(d)))
    def test_ptc_gap_cannot_be_silently_cleared(self):
        d=json.loads(json.dumps(self.data))
        d["stop0"]["audit_findings"]=[]
        self.assertTrue(any("PTC/thermal-protector" in x for x in validate_inventory(d)))
    def test_no_false_claim_of_closed_morphology_set(self):
        d=json.loads(json.dumps(self.data))
        d["morphology_hooks"]["closed_set_status"]="complete"
        self.assertTrue(any("morphology register must not claim" in x for x in validate_inventory(d)))
    def test_duplicate_asset_item_fails(self):
        d=json.loads(json.dumps(self.data))
        d["stop0"]["requirements"][0]["items"][1]["label"]=d["stop0"]["requirements"][0]["items"][0]["label"]
        self.assertTrue(any("missing/duplicate item labels" in x for x in validate_inventory(d)))
if __name__=="__main__": unittest.main()
