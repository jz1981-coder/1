import copy, json, unittest
from stage_contracts import StageContractValidator, SUBSTEPS, POSITIONS, SEGMENTS

INV={
 "direction_cards":[f"D{i:02d}" for i in range(1,15)],
 "morphology_hook_ids":["M1","M2"],"sg_ids":["SG1","SG2"],"stop_rule_ids":["S1","S2"],
 "chain_ids":["signal","power","fluid","enable","mechanical"],
 "beta_search_areas":[
  "报警码/故障字及厂商码义",
  "设备类型固有结构分岔、拓扑与支路",
  "同机理异器件的方法同构与失效模式",
  "安全提醒、保护限制与执行规程",
  "厂商参数、版本差异及数值判据来源",
  "库内未覆盖的方向族、持续源或并联系统"
 ],
 "identity_registry_snapshot":{"snapshot_ref":"registry://snapshot-001","catalog_version":"test-registry-v1","identities":[{
  "mechanism_id":"SYN-M-001","mechanism_definition_revision_id":"SYN-M-001-R1",
  "definition_projection":{"causal_subject":"relay coil","causal_process":"intermittent winding open circuit",
   "operating_preconditions":["relay energized"],"result_boundary":"relay releases",
   "falsifiable_axis":["winding continuity"],"counterfactual_prediction":"continuous winding continuity falsifies the claim"}
 }]},
 "rule_refs":{s:[f"rule://{s}"] for s in ["input_normalization","five_step_model_rebuild","direction_scan_pass_1","direction_scan_pass_2","morphology_scan","sg_scan","structure_coverage","stop_condition_review","candidate_route_accounting","mechanism_claim_definition","claim_admissibility","mechanism_evidence_assessment","identity_resolution","formal_registration","candidate_pool_generation","candidate_pool_state_update"]}
}
ART={f"e://{i}" for i in range(1,500)} | {f"rule://{s}" for s in ("input_normalization","five_step_model_rebuild","direction_scan_pass_1","direction_scan_pass_2","morphology_scan","sg_scan","structure_coverage","stop_condition_review","candidate_route_accounting","mechanism_claim_definition","claim_admissibility","mechanism_evidence_assessment","identity_resolution","formal_registration","candidate_pool_generation","candidate_pool_state_update")}
def ev(i): return [f"e://{i}"]
def root(s,**kw): return {"stage_id":s,**kw}
def make_interaction_review(rows, relations=None):
 relations=relations or {}
 singles=sorted(x["candidate_row_id"] for x in rows
  if x.get("seat")=="main" and x.get("composition_type")=="single_mechanism")
 by_id={x["candidate_row_id"]:x for x in rows if x.get("candidate_row_id")}
 pairs=[]
 for i,left in enumerate(singles):
  for right in singles[i+1:]:
   pair=(left,right)
   relation,joint_id=relations.get(pair,("independent",None))
   basis=sorted(set(by_id[left].get("positive_support_refs",[])+by_id[right].get("positive_support_refs",[])))
   item={"candidate_row_ids":[left,right],"relation":relation,
    "rationale":"explicit pairwise causal relationship review",
    "basis_refs":basis}
   if joint_id: item["joint_candidate_row_id"]=joint_id
   pairs.append(item)
 return {"review_id":"IR-POOL-01","scope_candidate_row_ids":singles,
  "pair_reviews":pairs,
  "empty_reason":"fewer than two main single-mechanism candidates" if len(singles)<2 else None}
class Tests(unittest.TestCase):
 def setUp(self): self.inv=copy.deepcopy(INV); self.v=StageContractValidator(inventory=self.inv,artifact_exists=lambda r:r in ART | {"registry://snapshot-001","host://interface-requirements"})
 def check(self,s,d,raw=b"input",context=None): return self.v.validate(s,raw,json.dumps(d).encode(),context or {})["contract_verified"]
 def test_input_quote_must_be_literal_in_captured_input(self):
  d=root("input_normalization",facts=[{"fact_id":"F1","raw_quote":"pump shakes","normalized_fact":"vibration","source_ref":"e://1"}])
  self.assertTrue(self.check("input_normalization",d,b"pump shakes"))
  self.assertFalse(self.check("input_normalization",d,b"pump hums"))
 def input_context(self, fact_id="F1", required_checks=None):
  required_checks=required_checks or [{"check_id":"IF-OPERATING-STOP","interface_kind":"power_source_to_load","allow_not_applicable":False}]
  return {"prior_contract_outputs":{"input_normalization":{"facts":[{"fact_id":fact_id,"normalized_fact":"high temperature trip and stop"}]}},
          "host_contract_output_refs":{"input_normalization":"host://input-normalization"},
          "host_interface_requirements":{"requirement_ref":"host://interface-requirements","required_checks":required_checks}}
 def state_transition_model(self, fact_id="F1"):
  return {
   "input_fact_output_ref":"host://input-normalization",
   "review_scope":"review operating and stop-state changes relevant to the reported symptom",
   "states":[
    {"state_id":"operating","state_label":"operating state","status":"observed",
     "fact_refs":[fact_id],"rationale":"the case input identifies an operating state"},
    {"state_id":"stopped","state_label":"stopped after protective trip","status":"observed",
     "fact_refs":[fact_id],"rationale":"the case input explicitly reports shutdown"},
   ],
   "transitions":[
    {"transition_id":"T-STOP","from_state_id":"operating","to_state_id":"stopped",
     "trigger":"reported trip/stop event","status":"observed","fact_refs":[fact_id],
     "rationale":"the reported event supports the transition"},
   ],
   "interface_review_scope":"review state correspondence across relevant physical, sensing, logic, output, and actuator interfaces",
   "state_interface_checks":[{
    "check_id":"IF-OPERATING-STOP",
    "interface_kind":"power_source_to_load",
    "from_state_id":"operating",
    "to_state_id":"stopped",
    "consistency_status":"unknown",
    "needed_evidence":["supply voltage under load","actual load current"],
    "rationale":"the symptom does not establish the electrical state at the load",
   }],
   "coverage_gaps":[],
  }
 def test_five_step_requires_explicit_interface_review(self):
  model=self.state_transition_model()
  model.pop("state_interface_checks")
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  self.assertFalse(self.check("five_step_model_rebuild",d,context=self.input_context()))
 def test_five_step_exact_set(self):
  items=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)]
  d=root("five_step_model_rebuild",substeps=items,state_transition_model=self.state_transition_model())
  self.assertTrue(self.check("five_step_model_rebuild",d,context=self.input_context()))
  d2=root("five_step_model_rebuild",substeps=items[:-1],state_transition_model=self.state_transition_model())
  self.assertFalse(self.check("five_step_model_rebuild",d2,context=self.input_context()))
 def test_five_step_requires_state_transition_model(self):
  items=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)]
  self.assertFalse(self.check("five_step_model_rebuild",root("five_step_model_rebuild",substeps=items),
                              context=self.input_context()))
 def test_c205_post_stop_oil_and_cooler_paths_remain_unknown_until_evidence(self):
  model=self.state_transition_model()
  model["states"].extend([
   {"state_id":"post_stop_oil_migration","state_label":"lubricant migration after stop",
    "status":"unknown","needed_evidence":["post-stop oil level/location","shutdown valve sealing condition"],
    "rationale":"input reports a trip and stop but does not observe oil movement"},
   {"state_id":"oil_cooler_circulation","state_label":"oil cooler circulation state",
    "status":"unknown","needed_evidence":["oil cooler flow during stop and restart","oil circuit valve position"],
    "rationale":"the case input does not establish whether the cooler circuit is flowing"},
  ])
  model["transitions"].extend([
   {"transition_id":"T-OIL-MIGRATION","from_state_id":"stopped","to_state_id":"post_stop_oil_migration",
    "trigger":"post-stop interval","status":"unknown","needed_evidence":["oil movement after stop","shutoff valve condition"],
    "rationale":"post-stop oil movement is not observed in the symptom report"},
   {"transition_id":"T-COOLER-FLOW","from_state_id":"stopped","to_state_id":"oil_cooler_circulation",
    "trigger":"post-stop/cool-down interval","status":"unknown","needed_evidence":["oil cooler flow state","control valve state"],
    "rationale":"cooler circulation after a stop is not given in the input"},
  ])
  model["coverage_gaps"]=["post-stop oil routing","oil-cooler circulation state"]
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  self.assertTrue(self.check("five_step_model_rebuild",d,context=self.input_context()))
 def test_c684_fan_and_fan_supply_remain_unknown_without_observation(self):
  model=self.state_transition_model()
  model["states"].extend([
   {"state_id":"cooling_fan_rotation","state_label":"cooling fan rotation","status":"unknown",
    "needed_evidence":["fan rotation observation"],"rationale":"symptom alone does not prove fan failure"},
   {"state_id":"cooling_airflow","state_label":"cooling airflow","status":"unknown",
    "needed_evidence":["airflow or obstruction inspection"],"rationale":"fan electrical state does not prove airflow"},
   {"state_id":"internal_temperature","state_label":"internal temperature","status":"unknown",
    "needed_evidence":["internal temperature trend"],"rationale":"no temperature evidence is present in the initial symptom"},
  ])
  model["transitions"].extend([
   {"transition_id":"T-FAN","from_state_id":"operating","to_state_id":"cooling_fan_rotation",
    "trigger":"during operation","status":"unknown","needed_evidence":["fan rotation observation"],
    "rationale":"fan state is not given"},
   {"transition_id":"T-AIRFLOW","from_state_id":"cooling_fan_rotation","to_state_id":"cooling_airflow",
    "trigger":"during operation","status":"unknown","needed_evidence":["airflow inspection"],
    "rationale":"airflow is not given"},
  ])
  requirements=[
   {"check_id":"IF-FAN-POWER","interface_kind":"power_source_to_load","allow_not_applicable":False},
   {"check_id":"IF-FAN-AIRFLOW","interface_kind":"other","allow_not_applicable":False},
   {"check_id":"IF-AIRFLOW-THERMAL","interface_kind":"other","allow_not_applicable":False},
  ]
  model["state_interface_checks"]=[
   {"check_id":"IF-FAN-POWER","interface_kind":"power_source_to_load","from_state_id":"operating","to_state_id":"cooling_fan_rotation",
    "consistency_status":"unknown","needed_evidence":["fan supply voltage/current and fan terminal state"],"rationale":"fan power path is not observed"},
   {"check_id":"IF-FAN-AIRFLOW","interface_kind":"other","from_state_id":"cooling_fan_rotation","to_state_id":"cooling_airflow",
    "consistency_status":"unknown","needed_evidence":["fan rotation and airflow evidence"],"rationale":"fan rotation does not prove airflow"},
   {"check_id":"IF-AIRFLOW-THERMAL","interface_kind":"other","from_state_id":"cooling_airflow","to_state_id":"internal_temperature",
    "consistency_status":"unknown","needed_evidence":["airflow and internal temperature trend"],"rationale":"thermal effect is not measured"},
  ]
  model["coverage_gaps"]=["fan operation","fan supply path","airflow","internal temperature"]
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  result=self.v.validate("five_step_model_rebuild",b"input",json.dumps(d).encode(),self.input_context(required_checks=requirements))
  self.assertTrue(result["contract_verified"],result.get("reason"))
  self.assertEqual(result["verification_class"],"structure_and_reference_only")
  self.assertEqual(result["interface_requirement_ref"],"host://interface-requirements")
  self.assertEqual(result["required_interface_check_ids"],["IF-AIRFLOW-THERMAL","IF-FAN-AIRFLOW","IF-FAN-POWER"])
  self.assertTrue(result["interface_requirements_digest"])
 def test_interface_checks_must_cover_host_pinned_inventory(self):
  model=self.state_transition_model()
  model["state_interface_checks"]=model["state_interface_checks"][:0]
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  self.assertFalse(self.check("five_step_model_rebuild",d,context=self.input_context()))
 def test_not_applicable_interface_requires_host_waiver(self):
  model=self.state_transition_model()
  check=model["state_interface_checks"][0]
  check["consistency_status"]="not_applicable"
  check["not_applicable_reason"]="not relevant"
  check.pop("needed_evidence",None)
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  self.assertFalse(self.check("five_step_model_rebuild",d,context=self.input_context()))
 def test_missing_host_interface_requirements_fail_closed(self):
  model=self.state_transition_model()
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  context=self.input_context()
  context.pop("host_interface_requirements")
  self.assertFalse(self.check("five_step_model_rebuild",d,context=context))
 def test_observed_transition_cannot_reference_unknown_fact(self):
  model=self.state_transition_model()
  model["transitions"][0]["fact_refs"]=["F-MISSING"]
  d=root("five_step_model_rebuild",
         substeps=[{"substep_id":x,"model_statement":x,"evidence_refs":ev(i+1)} for i,x in enumerate(SUBSTEPS)],
         state_transition_model=model)
  result=self.v.validate("five_step_model_rebuild",b"input",json.dumps(d).encode(),self.input_context())
  self.assertFalse(result["contract_verified"])
 def first_pass(self,results=None):
  results=results or {}
  items=[]
  for i in range(1,15):
   cid=f"D{i:02d}"; items.append({"item_id":cid,"result":results.get(cid,"no_hit"),"evidence_refs":ev(i)})
  return root("direction_scan_pass_1",items=items)
 def second_pass(self,prior,candidates):
  return root("direction_scan_pass_2",candidate_direction_ids=candidates,
   first_pass_output_ref="host://first-pass",scope_rationale="all first-pass hit/pending directions retained",
   items=[{"item_id":cid,"result":"pending","basis_kind":"structural_relation",
    "reason":"candidate direction retained for causal/structural review",
    "scenario_scan":{"review_status":"reviewed",
     "scope":"scenario_long_phrases_proprietary_descriptions_specific_failure_scenarios",
     "matched_scenarios":[],"unmatched_summary":"No source scenario phrase matched directly; direction remains under structural review"},
    "evidence_refs":ev(50+i)}
    for i,cid in enumerate(candidates)])
 def test_first_pass_covers_all_fourteen(self):
  d=self.first_pass(); self.assertTrue(self.check("direction_scan_pass_1",d)); d["items"].pop()
  self.assertFalse(self.check("direction_scan_pass_1",d))
 def test_second_pass_covers_all_and_only_first_pass_candidates(self):
  prior=self.first_pass({"D02":"hit","D08":"pending","D14":"hit"})
  context={"prior_contract_outputs":{"direction_scan_pass_1":prior},"host_contract_output_refs":{"direction_scan_pass_1":"host://first-pass"}}
  d=self.second_pass(prior,["D02","D08","D14"])
  self.assertTrue(self.check("direction_scan_pass_2",d,context=context))
  d["items"].pop()
  self.assertFalse(self.check("direction_scan_pass_2",d,context=context))
 def test_second_pass_does_not_expand_into_all_card_fragments(self):
  prior=self.first_pass({"D04":"hit"})
  context={"prior_contract_outputs":{"direction_scan_pass_1":prior},"host_contract_output_refs":{"direction_scan_pass_1":"host://first-pass"}}
  d=self.second_pass(prior,["D04"])
  self.assertTrue(self.check("direction_scan_pass_2",d,context=context))
  self.assertNotIn("element_checks",d["items"][0])
  self.assertEqual(d["items"][0]["scenario_scan"]["scope"],"scenario_long_phrases_proprietary_descriptions_specific_failure_scenarios")
 def test_second_pass_rejects_omitted_or_invented_candidate_directions(self):
  prior=self.first_pass({"D03":"hit","D09":"pending"})
  context={"prior_contract_outputs":{"direction_scan_pass_1":prior},"host_contract_output_refs":{"direction_scan_pass_1":"host://first-pass"}}
  self.assertFalse(self.check("direction_scan_pass_2",self.second_pass(prior,["D03"]),context=context))
  self.assertFalse(self.check("direction_scan_pass_2",self.second_pass(prior,["D03","D09","D11"]),context=context))
 def test_second_pass_allows_empty_candidate_scope(self):
  prior=self.first_pass()
  context={"prior_contract_outputs":{"direction_scan_pass_1":prior},"host_contract_output_refs":{"direction_scan_pass_1":"host://first-pass"}}
  self.assertTrue(self.check("direction_scan_pass_2",self.second_pass(prior,[]),context=context))

 def test_second_pass_requires_scenario_scan_receipt(self):
  prior=self.first_pass({"D04":"hit"})
  context={"prior_contract_outputs":{"direction_scan_pass_1":prior},"host_contract_output_refs":{"direction_scan_pass_1":"host://first-pass"}}
  d=self.second_pass(prior,["D04"])
  d["items"][0].pop("scenario_scan")
  self.assertFalse(self.check("direction_scan_pass_2",d,context=context))
 def test_second_pass_requires_matched_source_quote_in_captured_prompt(self):
  prior=self.first_pass({"D04":"hit"})
  context={"prior_contract_outputs":{"direction_scan_pass_1":prior},"host_contract_output_refs":{"direction_scan_pass_1":"host://first-pass"}}
  d=self.second_pass(prior,["D04"])
  d["items"][0]["scenario_scan"]["matched_scenarios"]=[{
   "source_anchor":"L0:§1.7", "source_quote":"specific failure phrase",
   "relation":"near_semantic_match", "case_basis":"case symptom and structural relation",
   "evidence_refs":ev(90)}]
  self.assertFalse(self.check("direction_scan_pass_2",d,raw=b"case prompt",context=context))
  self.assertTrue(self.check("direction_scan_pass_2",d,raw=b"case prompt; specific failure phrase",context=context))
 def test_second_pass_requires_host_verified_first_pass_context(self):
  self.assertFalse(self.check("direction_scan_pass_2",self.second_pass({},[])))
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

 def valid_claim(self):
  return {"claim_id":"CL-01","claim_revision_id":"CL-01-R1","claim_kind":"single_mechanism",
   "causal_subject":"T-hook and T-slot interface","causal_process":"positional offset causes the hook to contact the table instead of entering the slot",
   "operating_preconditions":["table exchange command","hydraulic hook extension"],
   "result_boundary":"exchange sequence stops before next command",
   "falsifiable_axis":["AX-01: relative lateral displacement at the T-hook/T-slot interface during extension"],
   "falsifiable_axis_details":[{"axis_id":"AX-01","description":"AX-01: relative lateral displacement at the T-hook/T-slot interface during extension",
    "physical_quantity":"relative lateral displacement","trigger_window":"hook extension interval",
    "operating_state":"table exchange","survival_condition":"measurable offset/contact remains at the interface",
    "death_condition":"interface alignment is within specified tolerance and no contact occurs",
    "coverage_scope":"T-hook and T-slot mating surfaces"}],
   "counterfactual_prediction":"If the T-hook and T-slot are aligned within the specified fit tolerance, the hook enters without contact and the exchange sequence proceeds.",
   "survival_prediction":"hook contact/offset persists during extension",
   "death_prediction":"hook enters the slot freely with alignment verified",
   "scar_prediction":"not_applicable: one-time geometric misalignment has no cumulative scar",
   "generation_basis_refs":ev(190),"source_refs":ev(191)}
 def test_mechanism_claim_requires_complete_causal_definition_and_axis(self):
  d=root("mechanism_claim_definition",claims=[self.valid_claim()])
  self.assertTrue(self.check("mechanism_claim_definition",d))
  broken=self.valid_claim(); broken.pop("causal_process")
  self.assertFalse(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[broken])))
  broken=self.valid_claim(); broken["falsifiable_axis_details"][0].pop("trigger_window")
  self.assertFalse(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[broken])))
 def test_mechanism_claim_is_one_independently_falsifiable_unit(self):
  claim=self.valid_claim()
  self.assertTrue(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[claim])))
  claim=self.valid_claim(); claim["claim_kind"]="jointly_required"
  self.assertFalse(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[claim])))
  claim=self.valid_claim(); claim["death_prediction"]=claim["survival_prediction"]
  self.assertFalse(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[claim])))
 def test_empty_mechanism_claim_set_requires_reason(self):
  self.assertFalse(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[])))
  self.assertTrue(self.check("mechanism_claim_definition",root("mechanism_claim_definition",claims=[],empty_reason="all candidate routes ruled out")))

 def valid_admissibility(self, claim):
  criteria=["causal_subject","causal_process","operating_preconditions","result_boundary",
   "falsifiable_axis","counterfactual_prediction","single_mechanism_atomicity","generation_basis","source_provenance"]
  return root("claim_admissibility",claim_definition_output_ref="host://claim-def",reviews=[{
   "claim_id":claim["claim_id"],"claim_revision_id":claim["claim_revision_id"],"status":"admissible",
   "rationale":"all required definition and provenance criteria are reviewed",
   "criterion_checks":[{"criterion":name,"result":"pass","rationale":"criterion is explicitly covered by the immutable claim definition and source record","evidence_refs":ev(190)} for name in criteria]
  }])
 def identity_context(self, claim):
  return {"prior_contract_outputs":{
   "mechanism_claim_definition":{"claims":[claim]},
   "claim_admissibility":{"admissible_claim_ids":[claim["claim_id"]],"blocked_claim_ids":[]},
   "mechanism_evidence_assessment":{"assessed_claim_ids":[claim["claim_id"]]}},
   "host_contract_output_refs":{"mechanism_claim_definition":"host://claim-def",
    "claim_admissibility":"host://claim-admissibility",
    "mechanism_evidence_assessment":"host://evidence-assessment"}}
 def valid_identity_decision(self, claim, mode):
  dimensions=["causal_subject","causal_process","operating_preconditions","result_boundary","falsifiable_axis","counterfactual_prediction"]
  identity=self.inv["identity_registry_snapshot"]["identities"][0]
  if mode=="equivalent":
   identity["definition_projection"]={k:claim[k] for k in dimensions}
  else:
   identity["definition_projection"]={"causal_subject":"relay coil","causal_process":"intermittent winding open circuit",
    "operating_preconditions":["relay energized"],"result_boundary":"relay releases",
    "falsifiable_axis":["winding continuity"],"counterfactual_prediction":"continuous winding continuity falsifies the claim"}
  mid=identity["mechanism_id"]; rev=identity["mechanism_definition_revision_id"]
  evidence=[]; reviews=[]; all_refs=[]
  for i,dim in enumerate(dimensions):
   result=("equivalent" if mode=="equivalent" else "unknown" if mode=="unknown" and i==0 else "different")
   kind={"equivalent":"causal_equivalence","different":"positive_distinction","unknown":"unresolved_relation"}[result]
   ref=f"e://{200+i}"; all_refs.append(ref)
   evidence.append({"evidence_ref":ref,"evidence_kind":kind,"statement":f"{dim} review: {result}",
    "claim_ref":{"claim_id":claim["claim_id"],"claim_revision_id":claim["claim_revision_id"]},
    "compared_endpoints":[f"claim_revision:{claim['claim_revision_id']}",f"identity:{mid}"],
    "mechanism_definition_revision_refs":[{"mechanism_id":mid,"mechanism_definition_revision_id":rev}],
    "provenance":"synthetic_test_fixture"})
   reviews.append({"dimension":dim,"result":result,"rationale":f"explicit {dim} comparison",
    "evidence_refs":[ref]})
  coverage_ref="e://220"
  status={"equivalent":"map_existing","different":"create_new","unknown":"blocked_unknown"}[mode]
  coverage_status="incomplete" if mode=="unknown" else "complete_within_snapshot"
  decision={"claim_id":claim["claim_id"],"claim_revision_id":claim["claim_revision_id"],
   "status":status,"reason":"synthetic contract fixture only","evidence_refs":all_refs+[coverage_ref],
   "coverage":{"registry_snapshot_ref":"registry://snapshot-001","catalog_version":"test-registry-v1",
    "coverage_status":coverage_status,"compared_identity_refs":[mid],"coverage_evidence_refs":[coverage_ref],
    "unresolved_identity_refs":[mid] if mode=="unknown" else []},
   "comparisons":[{"mechanism_id":mid,"mechanism_definition_revision_id":rev,
    "definition_projection":identity["definition_projection"],"dimension_reviews":reviews,
    "comparison_evidence":evidence}]}
  if mode=="equivalent": decision["target_mechanism_id"]=mid
  return root("identity_resolution",claim_definition_output_ref="host://claim-def",
   claim_admissibility_output_ref="host://claim-admissibility",
   case_evidence_assessment_output_ref="host://evidence-assessment",decisions=[decision])
 def test_identity_resolution_requires_full_host_registry_comparison_and_six_dimensions(self):
  claim=self.valid_claim(); context=self.identity_context(claim)
  self.assertTrue(self.check("identity_resolution",self.valid_identity_decision(claim,"different"),context=context))
  self.assertTrue(self.check("identity_resolution",self.valid_identity_decision(claim,"equivalent"),context=context))
  self.assertTrue(self.check("identity_resolution",self.valid_identity_decision(claim,"unknown"),context=context))
  broken=self.valid_identity_decision(claim,"different")
  broken["decisions"][0]["comparisons"][0]["dimension_reviews"].pop()
  self.assertFalse(self.check("identity_resolution",broken,context=context))
  broken=self.valid_identity_decision(claim,"different")
  broken["decisions"][0]["coverage"]["compared_identity_refs"]=[]
  self.assertFalse(self.check("identity_resolution",broken,context=context))
 def test_identity_resolution_zero_hit_does_not_authorize_create_new(self):
  claim=self.valid_claim(); context=self.identity_context(claim)
  self.inv["identity_registry_snapshot"]["identities"]=[]
  d=root("identity_resolution",claim_definition_output_ref="host://claim-def",
   claim_admissibility_output_ref="host://claim-admissibility",
   case_evidence_assessment_output_ref="host://evidence-assessment",
   decisions=[{"claim_id":"CL-01","claim_revision_id":"CL-01-R1","status":"create_new",
    "reason":"zero-hit","evidence_refs":ev(220),
    "coverage":{"registry_snapshot_ref":"registry://snapshot-001","catalog_version":"test-registry-v1",
     "coverage_status":"complete_within_snapshot","compared_identity_refs":[],"coverage_evidence_refs":ev(220),
     "unresolved_identity_refs":[]},"comparisons":[]}])
  self.assertFalse(self.check("identity_resolution",d,context=context))
 def test_claim_admissibility_requires_complete_review_and_host_claim_binding(self):
  claim=self.valid_claim()
  context={"prior_contract_outputs":{"mechanism_claim_definition":{"claims":[claim]}},
   "host_contract_output_refs":{"mechanism_claim_definition":"host://claim-def"}}
  d=self.valid_admissibility(claim)
  self.assertTrue(self.check("claim_admissibility",d,context=context))
  broken=json.loads(json.dumps(d)); broken["reviews"][0]["criterion_checks"].pop()
  self.assertFalse(self.check("claim_admissibility",broken,context=context))
  broken=json.loads(json.dumps(d)); broken["reviews"][0]["claim_revision_id"]="CL-01-R0"
  self.assertFalse(self.check("claim_admissibility",broken,context=context))
  broken=json.loads(json.dumps(d)); broken["reviews"][0]["status"]="admissible"
  broken["reviews"][0]["criterion_checks"][0]["result"]="unknown"
  broken["reviews"][0]["criterion_checks"][0]["needed_information"]=["causal subject detail"]
  self.assertFalse(self.check("claim_admissibility",broken,context=context))
 def test_mechanism_evidence_assessment_separates_compatibility_support_and_unknowns(self):
  claim=self.valid_claim()
  admissibility=self.valid_admissibility(claim)
  prior={"mechanism_claim_definition":{"claims":[claim]},"claim_admissibility":{
    "admissible_claim_ids":["CL-01"],"blocked_claim_ids":[]},
   "input_normalization":{"facts":[{"fact_id":"F1","source_ref":"e://192"}]}}
  context={"prior_contract_outputs":prior,"host_contract_output_refs":{
   "mechanism_claim_definition":"host://claim-def","claim_admissibility":"host://claim-admissibility"}}
  d=root("mechanism_evidence_assessment",claim_definition_output_ref="host://claim-def",
   claim_admissibility_output_ref="host://claim-admissibility",assessments=[{
   "claim_id":"CL-01","generation_basis_refs":ev(190),"compatibility_refs":[],
   "direct_support":[{"fact_ref":"F1","evidence_ref":"e://192","axis_id":"AX-01",
    "physical_quantity":"relative lateral displacement","measurement_point":"T-hook/T-slot interface",
    "trigger_window":"hook extension interval","operating_state":"table exchange",
    "coverage_scope":"mating surfaces","rationale":"measured offset matches the survival prediction"}],
   "counterevidence":[],"unknowns":[{"unknown":"actual offset magnitude","why_material":"needed to compare with fit tolerance",
    "needed_evidence":"measured relative position"}],
   "assessment_rationale":"generation basis and direct support are kept as separate categories"}])
  self.assertTrue(self.check("mechanism_evidence_assessment",d,context=context))
  broken=json.loads(json.dumps(d)); broken["assessments"][0]["direct_support"][0].pop("measurement_point")
  self.assertFalse(self.check("mechanism_evidence_assessment",broken,context=context))
 def test_mechanism_evidence_assessment_must_cover_exact_claim_set(self):
  claim=self.valid_claim()
  context={"prior_contract_outputs":{"mechanism_claim_definition":{"claims":[claim]},
    "claim_admissibility":{"admissible_claim_ids":["CL-01"],"blocked_claim_ids":[]}},
   "host_contract_output_refs":{"mechanism_claim_definition":"host://claim-def",
    "claim_admissibility":"host://claim-admissibility"}}
  d=root("mechanism_evidence_assessment",claim_definition_output_ref="host://claim-def",
   claim_admissibility_output_ref="host://claim-admissibility",assessments=[])
  self.assertFalse(self.check("mechanism_evidence_assessment",d,context=context))
 def test_stages_without_deterministic_contract_fail_closed(self):
  # Stage names in the orchestration list are not proof that runtime contracts exist.
  for stage in ("invented_stage",):
   with self.subTest(stage=stage):
    result=self.v.validate(stage,b"input",json.dumps(root(stage)).encode())
    self.assertFalse(result["contract_verified"])
    self.assertIn("no deterministic contract",result["reason"])
 def test_ruled_out_route_requires_falsification_refs(self):
  x={"route_id":"R1","outcome":"ruled_out","basis_ref":"e://180","evidence_refs":ev(181),"falsification_refs":ev(182)}
  self.assertTrue(self.check("candidate_route_accounting",root("candidate_route_accounting",routes=[x])))
  x["falsification_refs"]=[]; self.assertFalse(self.check("candidate_route_accounting",root("candidate_route_accounting",routes=[x])))
 def test_unknown_stage_fails_closed(self):
  self.assertFalse(self.check("invented",root("invented")))
 def registration_fixture(self):
  receipt={"receipt_id":"REG-001","idempotency_key":"idem-001","request_digest":"a"*64,
   "action":"reused_existing","mechanism_id":"SYN-M-001","registration_id":"REGI-001",
   "registration_revision_id":"REG-REV-1","registration_created":True,"case_id":"CASE-01",
   "claim_id":"CL-01","claim_revision_id":"CL-01-R1",
   "resolution_artifact_ref":"host://identity-resolution",
   "created_at":"2026-12-06T00:00:00+00:00"}
  context={"prior_contract_outputs":{"identity_resolution":{"decisions":[{
   "claim_id":"CL-01","claim_revision_id":"CL-01-R1","status":"map_existing",
   "target_mechanism_id":"SYN-M-001"}]}},
   "host_contract_output_refs":{"identity_resolution":"host://identity-resolution"},
   "host_registration_receipts":{"REG-001":receipt}}
  output=root("formal_registration",identity_resolution_output_ref="host://identity-resolution",
   registrations=[receipt])
  return context,output,receipt
 def candidate_pool_fixture(self):
  registrations=[{"receipt_id":"RCPT-1","mechanism_id":"M-1","registration_id":"REGI-1"},
   {"receipt_id":"RCPT-2","mechanism_id":"M-2","registration_id":"REGI-2"},
   {"receipt_id":"RCPT-3","mechanism_id":"M-3","registration_id":"REGI-3"}]
  routes=[{"route_id":f"ROUTE-{i}","outcome":"candidate_emitted"} for i in range(1,4)]
  cells=["unit_self_drive","external_continuous_source",
   "other_source_maintains_display_after_unit_stopped"]
  rows=[]
  for i,cell in enumerate(cells,1):
   rows.append({"candidate_row_id":f"CP-{i}","seat":"main","g1_cell":cell,"row_state":"active",
    "layer":"structural","hypothesis":f"candidate hypothesis {i}",
    "source_statement":f"source for candidate {i}","route_id":f"ROUTE-{i}",
    "composition_type":"single_mechanism",
    "member_registrations":[{"mechanism_id":f"M-{i}","registration_id":f"REGI-{i}"}],
    "g8_credential":{"kind":"alpha_structure","direction_card_id":f"D{i:02d}",
     "evidence_refs":ev(210+i)},
    "positive_support_refs":ev(220+i)})
  output=root("candidate_pool_generation",formal_registration_output_ref="host://formal",
   candidate_route_accounting_output_ref="host://routes",main_capacity=5,candidate_rows=rows,
   interaction_review=make_interaction_review(rows),
   g7_credential_receipt={"main":{"status":"complete","candidate_row_ids":["CP-1","CP-2","CP-3"]},
    "bench":{"status":"complete","candidate_row_ids":[]}})
  context={"prior_contract_outputs":{
   "formal_registration":{"registrations":registrations},
   "candidate_route_accounting":{"routes":routes}},
   "host_contract_output_refs":{"formal_registration":"host://formal",
    "candidate_route_accounting":"host://routes"}}
  return context,output
 def test_candidate_pool_generation_g1_g8_contract(self):
  context,output=self.candidate_pool_fixture()
  self.assertTrue(self.check("candidate_pool_generation",output,context=context))
  broken=json.loads(json.dumps(output))
  broken["candidate_rows"][1]["member_registrations"][0]["registration_id"]="MODEL-FORGED"
  self.assertFalse(self.check("candidate_pool_generation",broken,context=context))
 def test_candidate_pool_generation_requires_complete_pair_review(self):
  context,output=self.candidate_pool_fixture()
  output["interaction_review"]["pair_reviews"].pop()
  self.assertFalse(self.check("candidate_pool_generation",output,context=context))

 def test_candidate_pool_generation_accepts_explicit_jointly_required_candidate(self):
  context,output=self.candidate_pool_fixture()
  joint={
   "candidate_row_id":"CP-JOINT","seat":"main","g1_cell":"unit_self_drive",
   "row_state":"active","layer":"structural",
   "hypothesis":"M-1 excitation and M-2 structural amplification are jointly required",
   "source_statement":"joint causal composition from two independently registered mechanisms",
   "route_id":"ROUTE-JOINT","composition_type":"jointly_required",
   "member_registrations":[
    {"mechanism_id":"M-1","registration_id":"REGI-1","causal_role":"rotor imbalance supplies excitation",
     "causal_role_type":"excitation_source","role_basis_ref":"e://232","role_status":"hypothesis",
     "necessity_basis_ref":"e://233","falsification_axis_ref":"e://234"},
    {"mechanism_id":"M-2","registration_id":"REGI-2","causal_role":"bearing-seat response amplifies vibration",
     "causal_role_type":"response_amplifier","role_basis_ref":"e://235","role_status":"hypothesis",
     "necessity_basis_ref":"e://236","falsification_axis_ref":"e://237"}],
   "joint_explanation":{
    "joint_relation":"AND","full_symptom_coverage":True,"every_member_necessary":True,
    "independently_falsifiable":True,"alternatives_separated":True,"not_multisite_same_mechanism":True,
    "causal_links":[{"from_mechanism_id":"M-1","to_mechanism_id":"M-2",
      "link_type":"amplifies","causal_link_statement":"M-1 excitation is amplified by M-2 structural response",
      "causal_basis_ref":"e://238","evidence_status":"hypothesis"}],
    "interaction_sequence":["M-1 supplies excitation","M-2 amplifies the response"],
    "joint_expected_outcome_signature":{"pattern":"1x vibration with speed-dependent amplitude peak"},
    "joint_falsifying_conditions":["No excitation or no speed-dependent response peak under valid coverage"],
    "single_member_insufficiency":{
      "REGI-1":"Unbalance alone does not explain the narrow speed-dependent amplitude peak",
      "REGI-2":"Resonance alone does not provide the forcing source"
    },
    "evidence_boundary":{"direct_support_refs":["e://231"],"counterevidence_refs":[],
      "unknowns":["Exact speed and phase unavailable"],"not_established":["Physical root cause remains pending"]}
   },
   "g8_credential":{"kind":"alpha_structure","direction_card_id":"D04",
    "evidence_refs":ev(230)},
   "positive_support_refs":ev(231)}
  output["candidate_rows"].append(joint)
  context["prior_contract_outputs"]["candidate_route_accounting"]["routes"].append(
   {"route_id":"ROUTE-JOINT","outcome":"candidate_emitted"})
  output["g7_credential_receipt"]["main"]["candidate_row_ids"].append("CP-JOINT")
  output["interaction_review"]=make_interaction_review(
   output["candidate_rows"],{("CP-1","CP-2"):("jointly_required","CP-JOINT")})
  self.assertTrue(self.check("candidate_pool_generation",output,context=context))

 def test_g8_alpha_accepts_each_complete_structural_locator_as_an_alternative(self):
  context,output=self.candidate_pool_fixture()
  # Existing pool fixtures use the direction-card locator only.
  self.assertTrue(self.check("candidate_pool_generation",output,context=context))
  # The chain+segment locator is an independent legal alpha form.
  output2=json.loads(json.dumps(output))
  output2["candidate_rows"][0]["g8_credential"]={
   "kind":"alpha_structure","chain":"mechanical","segment":"middle",
   "evidence_refs":ev(210)}
  self.assertTrue(self.check("candidate_pool_generation",output2,context=context))
  # Position class+subclass is legal only with a host-pinned Appendix 7 inventory.
  self.v.inv["position_subclasses"]={
   "connection_interface":["端子/压接","插接件","汇接层","敷设与屏蔽","紧固连接"]}
  output3=json.loads(json.dumps(output))
  output3["candidate_rows"][0]["g8_credential"]={
   "kind":"alpha_structure","position_class":"connection_interface",
   "position_subclass":"插接件","evidence_refs":ev(210)}
  self.assertTrue(self.check("candidate_pool_generation",output3,context=context))

 def test_g8_alpha_rejects_partial_or_mixed_structural_coordinates(self):
  context,output=self.candidate_pool_fixture()
  output["candidate_rows"][0]["g8_credential"]={
   "kind":"alpha_structure","position_class":"connection_interface",
   "evidence_refs":ev(210)}
  self.assertFalse(self.check("candidate_pool_generation",output,context=context))
  output["candidate_rows"][0]["g8_credential"]={
   "kind":"alpha_structure","direction_card_id":"D01",
   "chain":"mechanical","segment":"middle","evidence_refs":ev(210)}
  self.assertFalse(self.check("candidate_pool_generation",output,context=context))

 def test_g8_beta_search_area_must_be_one_of_six_l0_areas(self):
  context,output=self.candidate_pool_fixture()
  output["candidate_rows"][0]["g8_credential"]={
   "kind":"beta_retrieval","search_area":"报警码/故障字及厂商码义",
   "query_original":"Siemens 802D 20002","retrieved_at":"2026-12-06T12:00:00Z",
   "source_level":"S2","evidence_refs":ev(210)}
  output["candidate_rows"][0]["independent_case_basis_refs"]=ev(230)
  self.assertTrue(self.check("candidate_pool_generation",output,context=context))
  output["candidate_rows"][0]["g8_credential"]["search_area"]="random web search"
  self.assertFalse(self.check("candidate_pool_generation",output,context=context))

 def test_candidate_pool_allows_repeated_g1_cell_and_bench_rows_without_displacing_main_cells(self):
  context,output=self.candidate_pool_fixture()
  registrations=context["prior_contract_outputs"]["formal_registration"]["registrations"]
  routes=context["prior_contract_outputs"]["candidate_route_accounting"]["routes"]
  extra_main=json.loads(json.dumps(output["candidate_rows"][0]))
  extra_main.update({
   "candidate_row_id":"CP-4","hypothesis":"second independent self-drive hypothesis",
   "source_statement":"separate source in the same G1 cell","route_id":"ROUTE-4",
   "member_registrations":[{"mechanism_id":"M-4","registration_id":"REGI-4"}],
   "g8_credential":{"kind":"alpha_structure","direction_card_id":"D04",
    "evidence_refs":ev(214)},
   "positive_support_refs":ev(224)})
  bench=json.loads(json.dumps(output["candidate_rows"][2]))
  bench.update({
   "candidate_row_id":"CP-5","seat":"bench","row_state":"bench",
   "layer":"display_measurement_distortion",
   "hypothesis":"unconfirmed display-side distortion hypothesis",
   "source_statement":"bench-only trace without positive support this round",
   "route_id":"ROUTE-5",
   "member_registrations":[{"mechanism_id":"M-5","registration_id":"REGI-5"}],
   "g8_credential":{"kind":"alpha_structure","direction_card_id":"D05",
    "evidence_refs":ev(215)},
   "positive_support_refs":[],
   "bench_demotion":{"exclusion_enumeration_refs":ev(216),
    "mechanism_incompatibility_refs":ev(217),
    "destination":"bench trace","promotion_condition":"new same-direction fact arrives"}})
  output["candidate_rows"].extend([extra_main,bench])
  output["interaction_review"]=make_interaction_review(output["candidate_rows"])
  output["g7_credential_receipt"]={
   "main":{"status":"complete","candidate_row_ids":["CP-1","CP-2","CP-3","CP-4"]},
   "bench":{"status":"complete","candidate_row_ids":["CP-5"]}}
  registrations.extend([
   {"receipt_id":"RCPT-4","mechanism_id":"M-4","registration_id":"REGI-4"},
   {"receipt_id":"RCPT-5","mechanism_id":"M-5","registration_id":"REGI-5"}])
  routes.extend([
   {"route_id":"ROUTE-4","outcome":"candidate_emitted"},
   {"route_id":"ROUTE-5","outcome":"candidate_emitted"}])
  self.assertTrue(self.check("candidate_pool_generation",output,context=context))

 def test_candidate_pool_generation_rejects_missing_g1_and_gamma_minting(self):
  context,output=self.candidate_pool_fixture()
  broken=json.loads(json.dumps(output))
  broken["candidate_rows"][1]["g1_cell"]="unit_self_drive"
  self.assertFalse(self.check("candidate_pool_generation",broken,context=context))
  broken=json.loads(json.dumps(output))
  broken["candidate_rows"][0]["g8_credential"]={"kind":"gamma_fact_backfill"}
  self.assertFalse(self.check("candidate_pool_generation",broken,context=context))

 def test_candidate_pool_state_update_is_gamma_only_and_existing_row_only(self):
  context,pool=self.candidate_pool_fixture()
  context["prior_contract_outputs"]["input_normalization"]={"facts":[
   {"fact_id":"F-01","raw_quote":"measured current increased","normalized_fact":"current increased",
    "source_ref":"e://240"}]}
  context["host_contract_output_refs"]["input_normalization"]="host://input"
  update={"event_id":"EV-01","candidate_row_id":"CP-1","from_state":"active",
   "to_state":"strengthened","state_change_reason":"new same-run measurement supports the row",
   "fact_id":"F-01","round_id":"R1","event_ref":"e://241",
   "evidence_refs":ev(242),"g8_credential":{"kind":"gamma_fact_backfill",
    "fact_id":"F-01","round_id":"R1","existing_candidate_row_id":"CP-1"}}
  output=root("candidate_pool_state_update",base_candidate_pool_output_ref="host://pool",
   updates=[update])
  context["prior_contract_outputs"]["candidate_pool_generation"]=pool
  context["host_contract_output_refs"]["candidate_pool_generation"]="host://pool"
  self.assertTrue(self.check("candidate_pool_state_update",output,context=context))
  forged=json.loads(json.dumps(output))
  forged["updates"][0]["candidate_row_id"]="CP-NEW"
  forged["updates"][0]["g8_credential"]["existing_candidate_row_id"]="CP-NEW"
  self.assertFalse(self.check("candidate_pool_state_update",forged,context=context))
  forged=json.loads(json.dumps(output))
  forged["updates"][0]["fact_id"]="MODEL-FACT"
  forged["updates"][0]["g8_credential"]["fact_id"]="MODEL-FACT"
  self.assertFalse(self.check("candidate_pool_state_update",forged,context=context))

 def test_formal_registration_requires_authoritative_store_receipt(self):
  context,output,_=self.registration_fixture()
  self.assertTrue(self.check("formal_registration",output,context=context))
  forged=json.loads(json.dumps(output))
  forged["registrations"][0]["mechanism_id"]="MECH-FORGED"
  self.assertFalse(self.check("formal_registration",forged,context=context))
 def test_formal_registration_requires_every_registrable_identity_decision(self):
  context,output,_=self.registration_fixture()
  context["prior_contract_outputs"]["identity_resolution"]["decisions"].append({
   "claim_id":"CL-02","claim_revision_id":"CL-02-R1","status":"create_new"})
  result=self.v.validate("formal_registration",b"input",json.dumps(output).encode(),context)
  self.assertFalse(result["contract_verified"])
  self.assertIn("formal registration receipt coverage mismatch",result["reason"])

 def test_formal_registration_all_blocked_decisions_accepts_explicit_empty_result(self):
  context,output,_=self.registration_fixture()
  context["prior_contract_outputs"]["identity_resolution"]["decisions"][0]["status"]="blocked_unknown"
  context["host_registration_receipts"]={}
  output["registrations"]=[]
  output["empty_reason"]="all identity decisions remain blocked_unknown"
  self.assertTrue(self.check("formal_registration",output,context=context))
  output.pop("empty_reason")
  self.assertFalse(self.check("formal_registration",output,context=context))

 def test_formal_registration_rejects_blocked_or_unbound_identity(self):
  context,output,_=self.registration_fixture()
  context["prior_contract_outputs"]["identity_resolution"]["decisions"][0]["status"]="blocked_unknown"
  self.assertFalse(self.check("formal_registration",output,context=context))
  context,output,_=self.registration_fixture()
  output["identity_resolution_output_ref"]="model://forged"
  self.assertFalse(self.check("formal_registration",output,context=context))

if __name__=="__main__": unittest.main()
