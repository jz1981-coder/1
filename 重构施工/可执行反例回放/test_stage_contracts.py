import json, unittest
from stage_contracts import StageContractValidator, SUBSTEPS, POSITIONS, SEGMENTS

INV={
 "direction_cards":{f"D{i:02d}":[f"D{i:02d}-E1",f"D{i:02d}-E2"] for i in range(1,15)},
 "morphology_hook_ids":["M1","M2"],"sg_ids":["SG1","SG2"],"stop_rule_ids":["S1","S2"],
 "chain_ids":["signal","power","fluid","enable","mechanical"],
 "rule_refs":{s:[f"rule://{s}"] for s in ["input_normalization","five_step_model_rebuild","direction_scan_pass_1","direction_scan_pass_2","morphology_scan","sg_scan","structure_coverage","stop_condition_review","candidate_route_accounting"]}
}
ART={f"e://{i}" for i in range(1,500)} | {f"rule://{s}" for s in ("input_normalization","five_step_model_rebuild","direction_scan_pass_1","direction_scan_pass_2","morphology_scan","sg_scan","structure_coverage","stop_condition_review","candidate_route_accounting")}
def ev(i): return [f"e://{i}"]
def root(s,**kw): return {"stage_id":s,**kw}
class Tests(unittest.TestCase):
 def setUp(self): self.v=StageContractValidator(inventory=INV,artifact_exists=lambda r:r in ART)
 def check(self,s,d,raw=b"input"): return self.v.validate(s,raw,json.dumps(d).encode())["verified"]
 def test_input_quote_must_be_literal_in_captured_input(self):
  d=root("input_normalization",facts=[{"fact_id":"F1","raw_quote":"pump shakes","normalized_fact":"vibration","source_ref":"e://1"}])
  self.assertTrue(self.check("input_normalization",d,b"pump shakes"))
  self.assertFalse(self.check("input_normalization",d,b"pump hums"))
 def test_five_step_exact_set(self):
  items=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)]
  self.assertTrue(self.check("five_step_model_rebuild",root("five_step_model_rebuild",substeps=items)))
  self.assertFalse(self.check("five_step_model_rebuild",root("five_step_model_rebuild",substeps=items[:-1])))
 def direction(self,stage):
  items=[]
  for i in range(1,15):
   cid=f"D{i:02d}"; x={"item_id":cid,"result":"no_hit","evidence_refs":ev(i)}
   if stage.endswith("pass_2"): x["element_checks"]=[{"element_id":f"{cid}-E{j}","result":"no_hit","evidence_refs":ev(30+i+j)} for j in (1,2)]
   items.append(x)
  return root(stage,items=items)
 def test_both_direction_passes_cover_all_fourteen(self):
  for s in ("direction_scan_pass_1","direction_scan_pass_2"):
   d=self.direction(s); self.assertTrue(self.check(s,d)); d["items"].pop(); self.assertFalse(self.check(s,d))
 def test_second_pass_covers_each_card_element(self):
  d=self.direction("direction_scan_pass_2"); d["items"][0]["element_checks"].pop()
  self.assertFalse(self.check("direction_scan_pass_2",d))
 def test_sg_and_morphology_full_inventory(self):
  for s,ids in (("sg_scan",INV["sg_ids"]),("morphology_scan",INV["morphology_hook_ids"])):
   d=root(s,items=[{"item_id":x,"result":"no_hit","evidence_refs":ev(60+i)} for i,x in enumerate(ids)])
   self.assertTrue(self.check(s,d)); d["items"].pop(); self.assertFalse(self.check(s,d))
 def test_structure_nine_positions_and_five_four_segment_chains(self):
  d=root("structure_coverage",positions=[{"position_id":p,"evidence_refs":ev(80+i)} for i,p in enumerate(POSITIONS)],chains=[
   {"chain_id":c,"segments":[{"segment_id":z,"evidence_refs":ev(110+i*5+j)} for j,z in enumerate(SEGMENTS)]}
   for i,c in enumerate(INV["chain_ids"])])
  self.assertTrue(self.check("structure_coverage",d)); d["chains"][0]["segments"].pop(); self.assertFalse(self.check("structure_coverage",d))
 def test_stop_rules_are_not_optional(self):
  d=root("stop_condition_review",items=[{"item_id":x,"result":"no_hit","evidence_refs":ev(150+i)} for i,x in enumerate(INV["stop_rule_ids"])])
  self.assertTrue(self.check("stop_condition_review",d)); d["items"].pop(); self.assertFalse(self.check("stop_condition_review",d))
 def test_missing_evidence_artifact_fails(self):
  d=root("sg_scan",items=[{"item_id":x,"result":"no_hit","evidence_refs":["e://missing"]} for x in INV["sg_ids"]])
  self.assertFalse(self.check("sg_scan",d))
 def test_ruled_out_route_requires_falsification_refs(self):
  x={"route_id":"R1","outcome":"ruled_out","basis_ref":"e://180","evidence_refs":ev(181),"falsification_refs":ev(182)}
  self.assertTrue(self.check("candidate_route_accounting",root("candidate_route_accounting",routes=[x])))
  x["falsification_refs"]=[]; self.assertFalse(self.check("candidate_route_accounting",root("candidate_route_accounting",routes=[x])))
 def test_unknown_stage_fails_closed(self):
  self.assertFalse(self.check("invented",root("invented")))
if __name__=="__main__": unittest.main()
