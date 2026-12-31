"""Deterministic structural/provenance contracts; never a semantic truth oracle."""
from __future__ import annotations
import hashlib
import json
from typing import Any, Callable

from engine_candidate_interaction_review import validate_candidate_interaction_review, validate_joint_candidate_semantics

SUBSTEPS={"equipment_boundary","energy_and_material_flow","control_and_signal","mechanical_and_process_structure","symptom_and_timeline"}
POSITIONS={"power_source","transmission_path","connection_interface","control_node","actuator_end","sensor_node","equipment_body","medium","adjustment_variable"}
SEGMENTS={"source","middle","receiver","symptom_exit"}
RESULTS={"hit","no_hit","pending","not_applicable"}

def obj(x): return isinstance(x,dict)
def txt(x): return isinstance(x,str) and bool(x.strip())
def unique_list(x): return isinstance(x,list) and all(txt(v) for v in x) and len(x)==len(set(x))

class StageContractValidator:
    """Inventories and artifact resolver must be host-owned, pinned and immutable."""
    def __init__(self, *, inventory:dict[str,Any], artifact_exists:Callable[[str],bool]):
        self.inv=inventory; self.exists=artifact_exists
    def refs(self, value, where, errors):
        if not unique_list(value) or not value:
            errors.append(f"{where}: evidence_refs must be non-empty unique list"); return
        for ref in value:
            if not self.exists(ref): errors.append(f"{where}: unresolved evidence_ref {ref}")
    def indexed(self,data,expected,where,errors):
        items=data.get("items")
        if not isinstance(items,list): errors.append(f"{where}: items must be list"); return {}
        found={}
        for i,x in enumerate(items):
            if not obj(x) or not txt(x.get("item_id")): errors.append(f"{where}[{i}]: item_id missing"); continue
            k=x["item_id"]
            if k in found: errors.append(f"{where}: duplicate {k}"); continue
            found[k]=x
            if x.get("result") not in RESULTS: errors.append(f"{where}.{k}: invalid result")
            self.refs(x.get("evidence_refs"),where+"."+k,errors)
        if set(found)!=set(expected): errors.append(f"{where}: inventory mismatch missing={sorted(set(expected)-set(found))} extra={sorted(set(found)-set(expected))}")
        return found
    def validate(self,stage_id,input_bytes,output_bytes,context=None):
        try: d=json.loads(output_bytes.decode("utf-8"))
        except Exception: return {"contract_verified":False,"semantic_verified":False,"semantic_assessment":"not_assessed","reason":"output must be UTF-8 JSON"}
        if not obj(d) or d.get("stage_id")!=stage_id: return {"contract_verified":False,"semantic_verified":False,"semantic_assessment":"not_assessed","reason":"root object/stage_id mismatch"}
        context=context or {}
        e=[]; refs=[]; rules=self.inv.get("rule_refs",{}).get(stage_id,[])
        if stage_id=="input_normalization":
            facts=d.get("facts")
            if not isinstance(facts,list) or not facts: e.append("facts must be non-empty list")
            else:
                ids=set()
                for i,x in enumerate(facts):
                    if not obj(x): e.append(f"facts[{i}] malformed"); continue
                    fid=x.get("fact_id")
                    if not txt(fid) or fid in ids: e.append(f"facts[{i}] fact_id missing/duplicate")
                    ids.add(fid)
                    for k in ("raw_quote","normalized_fact","source_ref"):
                        if not txt(x.get(k)): e.append(f"facts[{i}] {k} missing")
                    if txt(x.get("raw_quote")) and x["raw_quote"].encode() not in input_bytes: e.append(f"facts[{i}] raw_quote not in captured input")
                    if txt(x.get("source_ref")):
                        if not self.exists(x["source_ref"]): e.append(f"facts[{i}] unresolved source_ref")
                        refs.append(x["source_ref"])
        elif stage_id=="five_step_model_rebuild":
            items=d.get("substeps")
            if not isinstance(items,list): e.append("substeps must be list")
            else:
                ids=set()
                for x in items:
                    if not obj(x) or not txt(x.get("substep_id")): e.append("substep_id missing"); continue
                    sid=x["substep_id"]
                    if sid in ids: e.append(f"duplicate {sid}")
                    ids.add(sid)
                    if not txt(x.get("model_statement")): e.append(f"{sid}: model_statement missing")
                    self.refs(x.get("evidence_refs"),sid,e)
                    if isinstance(x.get("evidence_refs"),list): refs.extend(x["evidence_refs"])
                if ids!=SUBSTEPS: e.append("five-step inventory mismatch")

            # State/transition coverage is a required part of model rebuild.
            # This records the temporal/system-state graph without turning
            # inferred or unknown edges into observed facts.
            prior=context.get("prior_contract_outputs",{})
            input_output=prior.get("input_normalization")
            input_ref=context.get("host_contract_output_refs",{}).get("input_normalization")
            input_facts=input_output.get("facts",[]) if obj(input_output) else []
            fact_ids={x.get("fact_id") for x in input_facts if obj(x) and txt(x.get("fact_id"))}
            model=d.get("state_transition_model")
            if not obj(model):
                e.append("state_transition_model must be an object")
            else:
                if not txt(model.get("review_scope")):
                    e.append("state_transition_model.review_scope missing")
                if not txt(input_ref) or model.get("input_fact_output_ref") != input_ref:
                    e.append("state_transition_model.input_fact_output_ref must equal host-verified input normalization artifact")
                if not isinstance(input_output,dict) or not isinstance(input_output.get("facts"),list):
                    e.append("host contract-validated input_normalization facts required for state transition review")
                states=model.get("states")
                state_index={}
                if not isinstance(states,list) or not states:
                    e.append("state_transition_model.states must be a non-empty list")
                    states=[]
                for si,state in enumerate(states):
                    where=f"state_transition_model.states[{si}]"
                    if not obj(state) or not txt(state.get("state_id")):
                        e.append(f"{where}: state_id missing"); continue
                    sid=state["state_id"]
                    if sid in state_index:
                        e.append(f"{where}: duplicate state_id")
                        continue
                    state_index[sid]=state
                    if not txt(state.get("state_label")):
                        e.append(f"{where}: state_label missing")
                    status=state.get("status")
                    if status not in ("observed","inferred","unknown","not_applicable"):
                        e.append(f"{where}: invalid status")
                    elif status=="observed":
                        facts=state.get("fact_refs")
                        if not unique_list(facts) or not facts or not set(facts).issubset(fact_ids):
                            e.append(f"{where}: observed state fact_refs must resolve to host input facts")
                    elif status=="inferred":
                        bases=state.get("basis_refs")
                        if not unique_list(bases) or not bases:
                            e.append(f"{where}: inferred state basis_refs must be non-empty unique refs")
                        else:
                            for ref in bases:
                                if not self.exists(ref): e.append(f"{where}: unresolved basis_ref {ref}")
                                else: refs.append(ref)
                        if not txt(state.get("rationale")):
                            e.append(f"{where}: inferred state rationale missing")
                    elif status=="unknown":
                        if not unique_list(state.get("needed_evidence")) or not state.get("needed_evidence"):
                            e.append(f"{where}: unknown state needed_evidence must be non-empty")
                        if not txt(state.get("rationale")):
                            e.append(f"{where}: unknown state rationale missing")
                    else:
                        if not txt(state.get("rationale")):
                            e.append(f"{where}: not_applicable state rationale missing")
                transitions=model.get("transitions")
                if not isinstance(transitions,list) or not transitions:
                    e.append("state_transition_model.transitions must be a non-empty list")
                    transitions=[]
                seen_transition_ids=set()
                for ti,edge in enumerate(transitions):
                    where=f"state_transition_model.transitions[{ti}]"
                    if not obj(edge) or not txt(edge.get("transition_id")):
                        e.append(f"{where}: transition_id missing"); continue
                    tid=edge["transition_id"]
                    if tid in seen_transition_ids: e.append(f"{where}: duplicate transition_id")
                    seen_transition_ids.add(tid)
                    source=edge.get("from_state_id"); target=edge.get("to_state_id")
                    if source not in state_index or target not in state_index:
                        e.append(f"{where}: from/to state must reference declared state IDs")
                    if source == target:
                        e.append(f"{where}: transition endpoints must differ")
                    if not txt(edge.get("trigger")):
                        e.append(f"{where}: trigger missing")
                    if not txt(edge.get("rationale")):
                        e.append(f"{where}: rationale missing")
                    status=edge.get("status")
                    if status not in ("observed","inferred","unknown","not_applicable"):
                        e.append(f"{where}: invalid status")
                    elif status=="observed":
                        facts=edge.get("fact_refs")
                        if not unique_list(facts) or not facts or not set(facts).issubset(fact_ids):
                            e.append(f"{where}: observed transition fact_refs must resolve to host input facts")
                    elif status=="inferred":
                        bases=edge.get("basis_refs")
                        if not unique_list(bases) or not bases:
                            e.append(f"{where}: inferred transition basis_refs must be non-empty unique refs")
                        else:
                            for ref in bases:
                                if not self.exists(ref): e.append(f"{where}: unresolved basis_ref {ref}")
                                else: refs.append(ref)
                    elif status=="unknown":
                        if not unique_list(edge.get("needed_evidence")) or not edge.get("needed_evidence"):
                            e.append(f"{where}: unknown transition needed_evidence must be non-empty")
                    else:
                        if not txt(edge.get("not_applicable_reason")):
                            e.append(f"{where}: not_applicable_reason missing")
                # Reconcile adjacent states across physical, sensing, logic, electrical-output, and actuator interfaces.
                # A PLC output image is not proof of voltage/current at the module terminal or actuator movement.
                interface_scope=model.get("interface_review_scope")
                if not txt(interface_scope):
                    e.append("state_transition_model.interface_review_scope missing")
                # The model cannot define its own interface-review scope. The host must
                # pin the required interface inventory for this asset/run; otherwise a
                # one-row checklist or blanket not_applicable result could look complete.
                host_interface_requirements=context.get("host_interface_requirements")
                if (not obj(host_interface_requirements)
                        or not txt(host_interface_requirements.get("requirement_ref"))
                        or not self.exists(host_interface_requirements.get("requirement_ref"))):
                    e.append("host-pinned interface requirement set is required")
                    required_interface_checks=[]
                else:
                    required_interface_checks=host_interface_requirements.get("required_checks")
                    if (not isinstance(required_interface_checks,list) or not required_interface_checks
                            or any(not obj(x) or not txt(x.get("check_id"))
                                   or x.get("interface_kind") not in {
                                       "physical_to_sensor_feedback","sensor_to_plc_input",
                                       "plc_logic_to_output_command","output_module_to_terminal",
                                       "terminal_to_actuator","actuator_to_physical_effect",
                                       "power_source_to_load","interlock_chain","other"}
                                   or not isinstance(x.get("allow_not_applicable"),bool)
                                   for x in required_interface_checks)):
                        e.append("host-pinned required_checks must be a non-empty, typed inventory")
                        required_interface_checks=[]
                required_interface_index={}
                for req in required_interface_checks:
                    rid=req.get("check_id")
                    if rid in required_interface_index:
                        e.append(f"host interface requirement duplicated check_id {rid}")
                    required_interface_index[rid]=req
                interface_checks=model.get("state_interface_checks")
                if not isinstance(interface_checks,list):
                    e.append("state_transition_model.state_interface_checks must be an explicit list")
                    interface_checks=[]
                allowed_interface_kinds={
                    "physical_to_sensor_feedback","sensor_to_plc_input",
                    "plc_logic_to_output_command","output_module_to_terminal",
                    "terminal_to_actuator","actuator_to_physical_effect",
                    "power_source_to_load","interlock_chain","other"
                }
                seen_interface_checks=set()
                for ii,check in enumerate(interface_checks):
                    where=f"state_transition_model.state_interface_checks[{ii}]"
                    if not obj(check) or not txt(check.get("check_id")):
                        e.append(f"{where}: check_id missing"); continue
                    check_id=check["check_id"]
                    if check_id in seen_interface_checks:
                        e.append(f"{where}: duplicate check_id")
                    seen_interface_checks.add(check_id)
                    requirement=required_interface_index.get(check_id)
                    if requirement is None:
                        e.append(f"{where}: check_id is outside host-pinned interface requirements")
                    elif check.get("interface_kind") != requirement.get("interface_kind"):
                        e.append(f"{where}: interface_kind does not match host-pinned requirement")
                    if check.get("interface_kind") not in allowed_interface_kinds:
                        e.append(f"{where}: invalid interface_kind")
                    source=check.get("from_state_id"); target=check.get("to_state_id")
                    if source not in state_index or target not in state_index:
                        e.append(f"{where}: from/to state must reference declared state IDs")
                    if source == target:
                        e.append(f"{where}: interface endpoints must differ")
                    if not txt(check.get("rationale")):
                        e.append(f"{where}: rationale missing")
                    consistency=check.get("consistency_status")
                    if consistency not in ("consistent","inconsistent","unknown","not_applicable"):
                        e.append(f"{where}: invalid consistency_status")
                    elif consistency in ("consistent","inconsistent"):
                        self.refs(check.get("evidence_refs"),where,e)
                        if isinstance(check.get("evidence_refs"),list): refs.extend(check["evidence_refs"])
                    elif consistency=="unknown":
                        if not unique_list(check.get("needed_evidence")) or not check.get("needed_evidence"):
                            e.append(f"{where}: unknown interface requires needed_evidence")
                    elif not txt(check.get("not_applicable_reason")):
                        e.append(f"{where}: not_applicable_reason missing")
                    elif requirement is None or requirement.get("allow_not_applicable") is not True:
                        e.append(f"{where}: not_applicable is not authorized by host-pinned requirement")
                if seen_interface_checks != set(required_interface_index):
                    e.append("state_interface_checks do not exactly cover host-pinned required interface inventory")
                gaps=model.get("coverage_gaps")
                if not isinstance(gaps,list) or any(not txt(x) for x in gaps):
                    e.append("state_transition_model.coverage_gaps must be an explicit list of text")
                canonical_model=json.dumps(model,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")
                canonical_interface_requirements=json.dumps(
                    host_interface_requirements,ensure_ascii=False,sort_keys=True,separators=(",",":")
                ).encode("utf-8") if obj(host_interface_requirements) else b""
                proof_fields={"state_ids":sorted(state_index),"transition_ids":sorted(seen_transition_ids),
                              "input_fact_output_ref":input_ref,
                              "state_transition_model_digest":hashlib.sha256(canonical_model).hexdigest(),
                              "interface_requirement_ref":host_interface_requirements.get("requirement_ref") if obj(host_interface_requirements) else None,
                              "interface_requirements_digest":hashlib.sha256(canonical_interface_requirements).hexdigest() if canonical_interface_requirements else None,
                              "required_interface_check_ids":sorted(required_interface_index)}
        elif stage_id == "direction_scan_pass_1":
            cards=self.inv.get("direction_cards")
            if not isinstance(cards,list) or len(cards)!=14 or not unique_list(cards):
                e.append("host direction_cards inventory must contain exactly 14 unique card IDs")
                cards=[]
            found=self.indexed(d,set(cards),stage_id,e)
            for x in found.values():
                if isinstance(x.get("evidence_refs"),list): refs.extend(x["evidence_refs"])
            proof_fields = {"covered_card_ids": sorted(found)}
        elif stage_id == "direction_scan_pass_2":
            # Pass 2 is scoped to every direction retained by the verified pass 1,
            # not to every fragment/sub-item on all 14 cards.
            cards=self.inv.get("direction_cards")
            if not isinstance(cards,list) or len(cards)!=14 or not unique_list(cards):
                e.append("host direction_cards inventory must contain exactly 14 unique card IDs")
                cards=[]
            prior=context.get("prior_contract_outputs",{}).get("direction_scan_pass_1")
            prior_items=prior.get("items") if obj(prior) else None
            if not isinstance(prior_items,list):
                e.append("contract-validated direction_scan_pass_1 output required in host context")
                prior_items=[]
            prior_index={}
            for x in prior_items:
                if not obj(x) or not txt(x.get("item_id")) or x["item_id"] in prior_index:
                    e.append("prior direction pass contains malformed/duplicate item")
                    continue
                prior_index[x["item_id"]]=x
            if set(prior_index)!=set(cards):
                e.append("prior direction pass must contain the complete 14-card closed set")
            expected_candidates={cid for cid,x in prior_index.items() if x.get("result") in ("hit","pending")}
            candidate_ids=d.get("candidate_direction_ids")
            if not unique_list(candidate_ids):
                e.append("candidate_direction_ids must be a unique list (empty is permitted)")
                candidate_ids=[]
            if set(candidate_ids)!=expected_candidates:
                e.append("candidate_direction_ids must equal all hit/pending directions from verified pass 1")
            host_first_ref = context.get("host_contract_output_refs", {}).get("direction_scan_pass_1")
            if not txt(host_first_ref):
                e.append("host-verified first-pass output reference missing")
            if d.get("first_pass_output_ref") != host_first_ref:
                e.append("first_pass_output_ref must equal host-verified first-pass artifact ref")
            if not txt(d.get("scope_rationale")):
                e.append("scope_rationale missing")
            found=self.indexed(d,set(candidate_ids),stage_id,e)
            proof_fields = {"candidate_direction_ids": sorted(candidate_ids), "first_pass_output_ref": host_first_ref, "scope_rationale": d.get("scope_rationale")}
            for cid,x in found.items():
                if not txt(x.get("reason")):
                    e.append(f"{cid}: second-pass reasoning record missing")
                if x.get("basis_kind") not in ("symptom_pattern","structural_relation","causal_constraint","scenario_anchor","mixed","insufficient_information"):
                    e.append(f"{cid}: invalid basis_kind")
                scan=x.get("scenario_scan")
                if not obj(scan) or scan.get("review_status") != "reviewed":
                    e.append(f"{cid}: scenario_scan receipt missing or not reviewed")
                    continue
                if scan.get("scope") != "scenario_long_phrases_proprietary_descriptions_specific_failure_scenarios":
                    e.append(f"{cid}: scenario_scan scope mismatch")
                if not txt(scan.get("unmatched_summary")):
                    e.append(f"{cid}: scenario_scan unmatched_summary missing")
                matches=scan.get("matched_scenarios")
                if not isinstance(matches,list):
                    e.append(f"{cid}: matched_scenarios must be a list")
                    continue
                for mi,match in enumerate(matches):
                    if not obj(match):
                        e.append(f"{cid}: matched_scenarios[{mi}] malformed")
                        continue
                    for field in ("source_anchor","source_quote","relation","case_basis"):
                        if not txt(match.get(field)):
                            e.append(f"{cid}: matched_scenarios[{mi}] {field} missing")
                    quote=match.get("source_quote")
                    if txt(quote) and quote.encode("utf-8") not in input_bytes:
                        e.append(f"{cid}: matched scenario source_quote not present in captured prompt")
                    self.refs(match.get("evidence_refs"),f"{cid}.matched_scenarios[{mi}]",e)
                    if isinstance(match.get("evidence_refs"),list): refs.extend(match["evidence_refs"])
                if isinstance(x.get("evidence_refs"),list): refs.extend(x["evidence_refs"])
        elif stage_id in ("morphology_scan","sg_scan","stop_condition_review"):
            if stage_id in ("morphology_scan", "sg_scan") and d.get("status") == "not_triggered":
                if not txt(d.get("trigger_evaluation_ref")): e.append(f"{stage_id}: trigger_evaluation_ref missing")
                if not txt(d.get("rationale")): e.append(f"{stage_id}: not_triggered rationale missing")
                self.refs(d.get("evidence_refs"), stage_id + ".not_triggered", e)
                if isinstance(d.get("evidence_refs"), list): refs.extend(d["evidence_refs"])
                proof_fields = {"stage_status": "not_triggered", "trigger_evaluation_ref": d.get("trigger_evaluation_ref"), "rationale": d.get("rationale")}
            else:
                key={"morphology_scan":"morphology_hook_ids","sg_scan":"sg_ids","stop_condition_review":"stop_rule_ids"}[stage_id]
                expected=self.inv.get(key,[])
                if not expected: e.append(f"host {key} missing")
                found=self.indexed(d,set(expected),stage_id,e)
                for x in found.values():
                    if isinstance(x.get("evidence_refs"),list): refs.extend(x["evidence_refs"])
        elif stage_id=="structure_coverage":
            positions=d.get("positions")
            if not isinstance(positions,list): e.append("positions must be list")
            else:
                got=set()
                for x in positions:
                    if not obj(x) or not txt(x.get("position_id")): e.append("position_id missing"); continue
                    pid=x["position_id"]
                    if pid in got: e.append(f"duplicate position {pid}")
                    got.add(pid); self.refs(x.get("evidence_refs"),pid,e)
                    if isinstance(x.get("evidence_refs"),list): refs.extend(x["evidence_refs"])
                if got!=POSITIONS: e.append("nine-position inventory mismatch")
            chains=d.get("chains"); expected=set(self.inv.get("chain_ids",[]))
            if len(expected)!=5 or not isinstance(chains,list): e.append("trusted five-chain inventory/chains missing")
            else:
                got=set()
                for ch in chains:
                    if not obj(ch) or not txt(ch.get("chain_id")): e.append("chain_id missing"); continue
                    cid=ch["chain_id"]
                    if cid in got: e.append(f"duplicate chain {cid}")
                    got.add(cid); segs=ch.get("segments"); sg=set()
                    if not isinstance(segs,list): e.append(f"{cid}: segments missing"); continue
                    for s in segs:
                        if not obj(s) or not txt(s.get("segment_id")): e.append(f"{cid}: segment_id missing"); continue
                        sid=s["segment_id"]
                        if sid in sg: e.append(f"{cid}: duplicate segment {sid}")
                        sg.add(sid); self.refs(s.get("evidence_refs"),f"{cid}.{sid}",e)
                        if isinstance(s.get("evidence_refs"),list): refs.extend(s["evidence_refs"])
                    if sg!=SEGMENTS: e.append(f"{cid}: four-segment mismatch")
                if got!=expected: e.append("five-chain inventory mismatch")
        elif stage_id=="mechanism_claim_definition":
            claims=d.get("claims")
            if not isinstance(claims,list):
                e.append("claims must be a list")
                claims=[]
            claim_ids=[]; revision_ids=set()
            if not claims and not txt(d.get("empty_reason")):
                e.append("empty claim list requires empty_reason")
            for ci,claim in enumerate(claims):
                where=f"claims[{ci}]"
                if not obj(claim):
                    e.append(f"{where} malformed"); continue
                cid=claim.get("claim_id"); rev=claim.get("claim_revision_id")
                if not txt(cid) or cid in claim_ids: e.append(f"{where}: claim_id missing/duplicate")
                else: claim_ids.append(cid)
                if not txt(rev) or rev in revision_ids: e.append(f"{where}: claim_revision_id missing/duplicate")
                elif txt(rev): revision_ids.add(rev)
                for field in ("causal_subject","causal_process","result_boundary","survival_prediction","death_prediction","scar_prediction","counterfactual_prediction"):
                    if not txt(claim.get(field)): e.append(f"{where}: {field} missing")
                for field in ("operating_preconditions","falsifiable_axis"):
                    values=claim.get(field)
                    if not isinstance(values,list) or not values or not all(txt(v) for v in values) or len(values)!=len(set(values)):
                        e.append(f"{where}: {field} must be a non-empty unique list of text")
                axes=claim.get("falsifiable_axis_details")
                if not isinstance(axes,list) or not axes:
                    e.append(f"{where}: falsifiable_axis_details must be a non-empty list")
                    axes=[]
                axis_ids=set(); axis_descriptions=set()
                for ai,axis in enumerate(axes):
                    ap=f"{where}.falsifiable_axis_details[{ai}]"
                    if not obj(axis): e.append(f"{ap} malformed"); continue
                    aid=axis.get("axis_id"); desc=axis.get("description")
                    if not txt(aid) or aid in axis_ids: e.append(f"{ap}: axis_id missing/duplicate")
                    elif txt(aid): axis_ids.add(aid)
                    if not txt(desc) or desc in axis_descriptions: e.append(f"{ap}: description missing/duplicate")
                    elif txt(desc): axis_descriptions.add(desc)
                    for field in ("physical_quantity","trigger_window","operating_state","survival_condition","death_condition","coverage_scope"):
                        if not txt(axis.get(field)): e.append(f"{ap}: {field} missing")
                if isinstance(claim.get("falsifiable_axis"),list) and axis_descriptions != set(claim.get("falsifiable_axis",[])):
                    e.append(f"{where}: falsifiable_axis text projection must exactly match falsifiable_axis_details descriptions")
                if txt(claim.get("survival_prediction")) and txt(claim.get("death_prediction")) and claim["survival_prediction"].strip()==claim["death_prediction"].strip():
                    e.append(f"{where}: survival_prediction and death_prediction must be distinct")
                if claim.get("claim_kind") != "single_mechanism":
                    e.append(f"{where}: each claim must define one independently falsifiable mechanism; composition belongs to candidate view")
                axes=claim.get("falsifiable_axis_details",[])
                axis_ids={a.get("axis_id") for a in axes if obj(a) and txt(a.get("axis_id"))}
                for field in ("generation_basis_refs","source_refs"):
                    self.refs(claim.get(field),where+"."+field,e)
                    if isinstance(claim.get(field),list): refs.extend(claim[field])
            proof_fields={"claim_ids":claim_ids,"claim_count":len(claims)}
            if not claims: proof_fields["empty_reason"]=d.get("empty_reason")
        elif stage_id=="claim_admissibility":
            prior=context.get("prior_contract_outputs",{})
            claim_output=prior.get("mechanism_claim_definition")
            claim_ref=context.get("host_contract_output_refs",{}).get("mechanism_claim_definition")
            if not obj(claim_output) or not txt(claim_ref):
                e.append("host contract-validated mechanism_claim_definition output required")
                claims=[]
            else:
                claims=claim_output.get("claims",[])
            if d.get("claim_definition_output_ref") != claim_ref:
                e.append("claim_definition_output_ref must equal host contract-validated claim definition artifact")
            reviews=d.get("reviews")
            if not isinstance(reviews,list):
                e.append("reviews must be a list"); reviews=[]
            claim_map={x.get("claim_id"):x for x in claims if obj(x) and txt(x.get("claim_id"))}
            review_map={}
            criteria={
                "causal_subject","causal_process","operating_preconditions",
                "result_boundary","falsifiable_axis","counterfactual_prediction",
                "single_mechanism_atomicity","generation_basis","source_provenance"
            }
            for ri,item in enumerate(reviews):
                where=f"reviews[{ri}]"
                if not obj(item) or not txt(item.get("claim_id")):
                    e.append(f"{where}: claim_id missing"); continue
                cid=item["claim_id"]
                if cid in review_map: e.append(f"{where}: duplicate claim_id")
                review_map[cid]=item
                claim=claim_map.get(cid)
                if claim is None:
                    e.append(f"{where}: claim_id not present in host claim definition"); continue
                if item.get("claim_revision_id") != claim.get("claim_revision_id"):
                    e.append(f"{where}: claim_revision_id does not match host claim revision")
                status=item.get("status")
                if status not in ("admissible","needs_definition","rejected_definition"):
                    e.append(f"{where}: invalid admissibility status")
                if not txt(item.get("rationale")):
                    e.append(f"{where}: rationale missing")
                checks=item.get("criterion_checks")
                if not isinstance(checks,list):
                    e.append(f"{where}: criterion_checks must be a list"); checks=[]
                check_map={}
                for ci,check in enumerate(checks):
                    cp=f"{where}.criterion_checks[{ci}]"
                    if not obj(check) or check.get("criterion") not in criteria:
                        e.append(f"{cp}: invalid criterion"); continue
                    criterion=check["criterion"]
                    if criterion in check_map: e.append(f"{cp}: duplicate criterion")
                    check_map[criterion]=check
                    result=check.get("result")
                    if result not in ("pass","fail","unknown"):
                        e.append(f"{cp}: invalid result")
                    if not txt(check.get("rationale")):
                        e.append(f"{cp}: rationale missing")
                    if result in ("pass","fail"):
                        self.refs(check.get("evidence_refs"),cp,e)
                        if isinstance(check.get("evidence_refs"),list): refs.extend(check["evidence_refs"])
                    elif result=="unknown":
                        if not unique_list(check.get("needed_information")) or not check.get("needed_information"):
                            e.append(f"{cp}: unknown result requires needed_information")
                if set(check_map)!=criteria:
                    e.append(f"{where}: criterion coverage mismatch missing={sorted(criteria-set(check_map))} extra={sorted(set(check_map)-criteria)}")
                results={k:v.get("result") for k,v in check_map.items()}
                expected_status=("rejected_definition" if "fail" in results.values()
                                 else "needs_definition" if "unknown" in results.values()
                                 else "admissible" if set(results.values())=={"pass"}
                                 else None)
                if expected_status and status != expected_status:
                    e.append(f"{where}: status must be {expected_status} for criterion results")
            if set(review_map)!=set(claim_map):
                e.append(f"claim review coverage mismatch missing={sorted(set(claim_map)-set(review_map))} extra={sorted(set(review_map)-set(claim_map))}")
            if not claim_map and not txt(d.get("empty_reason")):
                e.append("empty admissibility review requires empty_reason")
            proof_fields={
                "admissible_claim_ids":sorted(cid for cid,x in review_map.items() if x.get("status")=="admissible"),
                "blocked_claim_ids":sorted(cid for cid,x in review_map.items() if x.get("status")!="admissible"),
                "claim_definition_output_ref":claim_ref,
            }
            if not review_map: proof_fields["empty_reason"]=d.get("empty_reason")
        elif stage_id=="mechanism_evidence_assessment":
            prior=context.get("prior_contract_outputs",{})
            claim_output=prior.get("mechanism_claim_definition")
            claim_ref=context.get("host_contract_output_refs",{}).get("mechanism_claim_definition")
            admissibility_output=prior.get("claim_admissibility")
            admissibility_ref=context.get("host_contract_output_refs",{}).get("claim_admissibility")
            if not obj(claim_output) or not txt(claim_ref):
                e.append("host contract-validated mechanism_claim_definition output required")
                claims=[]
            else:
                claims=claim_output.get("claims",[])
            if not obj(admissibility_output) or not txt(admissibility_ref):
                e.append("host contract-validated claim_admissibility output required")
                admissible_ids=set()
            else:
                admissible_ids=set(admissibility_output.get("admissible_claim_ids",[]))
            if d.get("claim_definition_output_ref") != claim_ref:
                e.append("claim_definition_output_ref must equal host contract-validated claim definition artifact")
            if d.get("claim_admissibility_output_ref") != admissibility_ref:
                e.append("claim_admissibility_output_ref must equal host contract-validated admissibility artifact")
            assessments=d.get("assessments")
            if not isinstance(assessments,list):
                e.append("assessments must be a list"); assessments=[]
            claim_map={x.get("claim_id"):x for x in claims
                       if obj(x) and txt(x.get("claim_id")) and x.get("claim_id") in admissible_ids}
            assessment_map={}
            for ai,item in enumerate(assessments):
                where=f"assessments[{ai}]"
                if not obj(item) or not txt(item.get("claim_id")):
                    e.append(f"{where}: claim_id missing"); continue
                cid=item["claim_id"]
                if cid in assessment_map: e.append(f"{where}: duplicate claim_id")
                assessment_map[cid]=item
                claim=claim_map.get(cid)
                if claim is None:
                    e.append(f"{where}: claim_id not present in host claim definition"); continue
                generation=item.get("generation_basis_refs")
                expected_generation=claim.get("generation_basis_refs")
                if not unique_list(generation) or set(generation)!=set(expected_generation or []):
                    e.append(f"{where}: generation_basis_refs must preserve the claim's generation basis exactly")
                for field in ("compatibility_refs","direct_support","counterevidence","unknowns"):
                    if not isinstance(item.get(field),list):
                        e.append(f"{where}: {field} must be an explicit list")
                facts=prior.get("input_normalization",{}).get("facts",[])
                fact_ids={f.get("fact_id") for f in facts if obj(f) and txt(f.get("fact_id"))}
                for field in ("compatibility_refs",):
                    vals=item.get(field,[])
                    if isinstance(vals,list):
                        for fact_id in vals:
                            if not txt(fact_id) or fact_id not in fact_ids:
                                e.append(f"{where}: {field} contains unknown fact_id {fact_id!r}")
                axis_ids={a.get("axis_id") for a in claim.get("falsifiable_axis_details",[]) if obj(a) and txt(a.get("axis_id"))}
                for field in ("direct_support","counterevidence"):
                    vals=item.get(field,[])
                    if not isinstance(vals,list): continue
                    for vi,entry in enumerate(vals):
                        ep=f"{where}.{field}[{vi}]"
                        if not obj(entry): e.append(f"{ep} malformed"); continue
                        for key in ("fact_ref","evidence_ref","axis_id","physical_quantity","measurement_point",
                                    "trigger_window","operating_state","coverage_scope","rationale"):
                            if not txt(entry.get(key)): e.append(f"{ep}: {key} missing")
                        if entry.get("fact_ref") not in fact_ids: e.append(f"{ep}: fact_ref is not in host input facts")
                        if entry.get("axis_id") not in axis_ids: e.append(f"{ep}: axis_id is not in this claim's falsifiable axes")
                        if txt(entry.get("evidence_ref")):
                            if not self.exists(entry["evidence_ref"]): e.append(f"{ep}: unresolved evidence_ref")
                            else: refs.append(entry["evidence_ref"])
                unknowns=item.get("unknowns",[])
                if isinstance(unknowns,list):
                    for ui,unknown in enumerate(unknowns):
                        up=f"{where}.unknowns[{ui}]"
                        if not obj(unknown): e.append(f"{up} malformed"); continue
                        for key in ("unknown","why_material","needed_evidence"):
                            if not txt(unknown.get(key)): e.append(f"{up}: {key} missing")
                if not txt(item.get("assessment_rationale")):
                    e.append(f"{where}: assessment_rationale missing")
            if set(assessment_map)!=set(claim_map):
                e.append(f"assessment claim coverage mismatch missing={sorted(set(claim_map)-set(assessment_map))} extra={sorted(set(assessment_map)-set(claim_map))}")
            if not claim_map and not txt(d.get("empty_reason")):
                e.append("empty assessment set requires empty_reason")
            proof_fields={"assessed_claim_ids":sorted(assessment_map),"claim_definition_output_ref":claim_ref}
            if not assessment_map: proof_fields["empty_reason"]=d.get("empty_reason")
        elif stage_id=="identity_resolution":
            prior=context.get("prior_contract_outputs",{})
            claim_output=prior.get("mechanism_claim_definition")
            claim_ref=context.get("host_contract_output_refs",{}).get("mechanism_claim_definition")
            admissibility=prior.get("claim_admissibility")
            admissibility_ref=context.get("host_contract_output_refs",{}).get("claim_admissibility")
            evidence_assessment=prior.get("mechanism_evidence_assessment")
            evidence_ref=context.get("host_contract_output_refs",{}).get("mechanism_evidence_assessment")
            if not obj(claim_output) or not txt(claim_ref):
                e.append("host contract-validated mechanism_claim_definition output required")
                claims=[]
            else: claims=claim_output.get("claims",[])
            if not obj(admissibility) or not txt(admissibility_ref):
                e.append("host contract-validated claim_admissibility output required")
                admissible_ids=set()
            else: admissible_ids=set(admissibility.get("admissible_claim_ids",[]))
            if not obj(evidence_assessment) or not txt(evidence_ref):
                e.append("host contract-validated mechanism_evidence_assessment output required")
                assessed_ids=set()
            else: assessed_ids=set(evidence_assessment.get("assessed_claim_ids",[]))
            if d.get("claim_definition_output_ref") != claim_ref:
                e.append("claim_definition_output_ref must equal host-validated claim definition ref")
            if d.get("claim_admissibility_output_ref") != admissibility_ref:
                e.append("claim_admissibility_output_ref must equal host-validated admissibility ref")
            if d.get("case_evidence_assessment_output_ref") != evidence_ref:
                e.append("case_evidence_assessment_output_ref must equal host-validated E7 ref")
            if assessed_ids != admissible_ids:
                e.append("host E7 assessed claim set must equal host-admissible claim set")
            claim_map={x.get("claim_id"):x for x in claims
                       if obj(x) and txt(x.get("claim_id")) and x.get("claim_id") in admissible_ids}
            registry=self.inv.get("identity_registry_snapshot")
            if not obj(registry) or not txt(registry.get("snapshot_ref")) or not txt(registry.get("catalog_version")) or not isinstance(registry.get("identities"),list):
                e.append("host-pinned identity_registry_snapshot with snapshot_ref/catalog_version/identities required")
                registry={}
            snapshot_ref=registry.get("snapshot_ref")
            if txt(snapshot_ref) and not self.exists(snapshot_ref):
                e.append("unresolved host identity registry snapshot_ref")
            identity_map={}
            dimensions=("causal_subject","causal_process","operating_preconditions","result_boundary","falsifiable_axis","counterfactual_prediction")
            for ii,identity in enumerate(registry.get("identities",[]) if isinstance(registry.get("identities"),list) else []):
                ip=f"identity_registry_snapshot.identities[{ii}]"
                if not obj(identity) or not txt(identity.get("mechanism_id")) or not txt(identity.get("mechanism_definition_revision_id")):
                    e.append(f"{ip}: stable mechanism/revision IDs required"); continue
                mid=identity["mechanism_id"]
                if mid in identity_map: e.append(f"{ip}: duplicate mechanism_id")
                identity_map[mid]=identity
                projection=identity.get("definition_projection")
                if not obj(projection) or any(not txt(projection.get(k)) for k in ("causal_subject","causal_process","result_boundary","counterfactual_prediction")) or any(not isinstance(projection.get(k),list) or not projection.get(k) or not all(txt(v) for v in projection.get(k,[])) for k in ("operating_preconditions","falsifiable_axis")):
                    e.append(f"{ip}: complete six-dimension definition_projection required")
            decisions=d.get("decisions")
            if not isinstance(decisions,list):
                e.append("decisions must be a list"); decisions=[]
            decision_map={}
            for di,decision in enumerate(decisions):
                dp=f"decisions[{di}]"
                if not obj(decision) or not txt(decision.get("claim_id")):
                    e.append(f"{dp}: claim_id missing"); continue
                cid=decision["claim_id"]
                if cid in decision_map: e.append(f"{dp}: duplicate claim_id")
                decision_map[cid]=decision
                claim=claim_map.get(cid)
                if claim is None:
                    e.append(f"{dp}: claim_id is not in the host-admissible claim set"); continue
                if decision.get("claim_revision_id") != claim.get("claim_revision_id"):
                    e.append(f"{dp}: claim_revision_id mismatch")
                status=decision.get("status")
                if status not in ("map_existing","create_new","blocked_unknown"):
                    e.append(f"{dp}: invalid identity decision status")
                if not txt(decision.get("reason")):
                    e.append(f"{dp}: reason missing")
                coverage=decision.get("coverage")
                if not obj(coverage):
                    e.append(f"{dp}: coverage object missing"); coverage={}
                if coverage.get("registry_snapshot_ref") != snapshot_ref or coverage.get("catalog_version") != registry.get("catalog_version"):
                    e.append(f"{dp}: coverage must bind the host-pinned registry snapshot/version")
                expected_ids=set(identity_map)
                compared=coverage.get("compared_identity_refs")
                if not unique_list(compared) or set(compared)!=expected_ids:
                    e.append(f"{dp}: compared_identity_refs must exactly cover host registry identities")
                coverage_status=coverage.get("coverage_status")
                if coverage_status not in ("complete_within_snapshot","incomplete"):
                    e.append(f"{dp}: invalid coverage_status")
                coverage_refs=coverage.get("coverage_evidence_refs")
                self.refs(coverage_refs,dp+".coverage",e)
                if isinstance(coverage_refs,list): refs.extend(coverage_refs)
                unresolved=coverage.get("unresolved_identity_refs",[])
                if not isinstance(unresolved,list) or any(not txt(x) for x in unresolved):
                    e.append(f"{dp}: unresolved_identity_refs must be a list of identity IDs")
                comparisons=decision.get("comparisons")
                if not isinstance(comparisons,list): e.append(f"{dp}: comparisons must be a list"); comparisons=[]
                comparison_map={}
                evidence_index={}
                for ci,comp in enumerate(comparisons):
                    cp=f"{dp}.comparisons[{ci}]"
                    if not obj(comp) or not txt(comp.get("mechanism_id")):
                        e.append(f"{cp}: mechanism_id missing"); continue
                    mid=comp["mechanism_id"]
                    if mid in comparison_map: e.append(f"{cp}: duplicate comparison identity")
                    comparison_map[mid]=comp
                    identity=identity_map.get(mid)
                    if identity is None:
                        e.append(f"{cp}: identity not present in host registry snapshot"); continue
                    if comp.get("mechanism_definition_revision_id") != identity.get("mechanism_definition_revision_id"):
                        e.append(f"{cp}: mechanism definition revision mismatch")
                    if comp.get("definition_projection") != identity.get("definition_projection"):
                        e.append(f"{cp}: compared definition projection differs from host registry snapshot")
                    reviews=comp.get("dimension_reviews")
                    if not isinstance(reviews,list): e.append(f"{cp}: dimension_reviews must be a list"); reviews=[]
                    review_map={}
                    for ri,review in enumerate(reviews):
                        rp=f"{cp}.dimension_reviews[{ri}]"
                        if not obj(review) or review.get("dimension") not in dimensions:
                            e.append(f"{rp}: invalid dimension"); continue
                        dim=review["dimension"]
                        if dim in review_map: e.append(f"{rp}: duplicate dimension")
                        review_map[dim]=review
                        if review.get("result") not in ("equivalent","different","unknown"):
                            e.append(f"{rp}: invalid dimensional result")
                        if not txt(review.get("rationale")):
                            e.append(f"{rp}: rationale missing")
                        self.refs(review.get("evidence_refs"),rp,e)
                        if isinstance(review.get("evidence_refs"),list): refs.extend(review["evidence_refs"])
                    if set(review_map)!=set(dimensions):
                        e.append(f"{cp}: six-dimension comparison coverage mismatch")
                    evidence_items=comp.get("comparison_evidence")
                    if not isinstance(evidence_items,list): e.append(f"{cp}: comparison_evidence must be a list"); evidence_items=[]
                    for ei,item in enumerate(evidence_items):
                        ep=f"{cp}.comparison_evidence[{ei}]"
                        if not obj(item) or not txt(item.get("evidence_ref")):
                            e.append(f"{ep}: evidence_ref missing"); continue
                        eref=item["evidence_ref"]
                        if eref in evidence_index: e.append(f"{ep}: duplicate evidence_ref")
                        evidence_index[eref]=item
                        if not self.exists(eref): e.append(f"{ep}: unresolved evidence_ref")
                        else: refs.append(eref)
                        if item.get("evidence_kind") not in ("causal_equivalence","positive_distinction","unresolved_relation"):
                            e.append(f"{ep}: invalid evidence_kind")
                        if not txt(item.get("statement")) or not txt(item.get("provenance")):
                            e.append(f"{ep}: statement/provenance missing")
                        if item.get("claim_ref") != {"claim_id":cid,"claim_revision_id":claim.get("claim_revision_id")}:
                            e.append(f"{ep}: claim_ref does not bind exact candidate revision")
                        endpoints=item.get("compared_endpoints")
                        expected_endpoints={f"claim_revision:{claim.get('claim_revision_id')}",f"identity:{mid}"}
                        if not isinstance(endpoints,list) or set(endpoints)!=expected_endpoints:
                            e.append(f"{ep}: compared_endpoints must bind exact claim revision and identity")
                        revs=item.get("mechanism_definition_revision_refs")
                        expected_revs=[{"mechanism_id":mid,"mechanism_definition_revision_id":identity.get("mechanism_definition_revision_id")}]
                        if revs != expected_revs:
                            e.append(f"{ep}: mechanism_definition_revision_refs mismatch")
                    for dim,review in review_map.items():
                        for eref in review.get("evidence_refs",[]) if isinstance(review.get("evidence_refs"),list) else []:
                            item=evidence_index.get(eref)
                            expected_kind={"equivalent":"causal_equivalence","different":"positive_distinction","unknown":"unresolved_relation"}.get(review.get("result"))
                            if item is None or item.get("evidence_kind")!=expected_kind:
                                e.append(f"{cp}.{dim}: evidence kind does not support declared dimensional result")
                if set(comparison_map)!=expected_ids:
                    e.append(f"{dp}: comparison identities must exactly match host registry snapshot")
                relations={}
                for mid,comp in comparison_map.items():
                    rels={x.get("result") for x in comp.get("dimension_reviews",[]) if obj(x)}
                    relations[mid]=rels
                evidence_refs=decision.get("evidence_refs")
                if not unique_list(evidence_refs) or not evidence_refs:
                    e.append(f"{dp}: evidence_refs must be a non-empty unique list")
                else:
                    all_comp_refs={r for comp in comparison_map.values() for r in comp.get("comparison_evidence",[]) if isinstance(r,str)}
                    for mid,comp in comparison_map.items():
                        all_comp_refs.update(x.get("evidence_ref") for x in comp.get("comparison_evidence",[]) if obj(x) and txt(x.get("evidence_ref")))
                    required_refs=all_comp_refs | set(coverage_refs or [])
                    if set(evidence_refs)!=required_refs:
                        e.append(f"{dp}: evidence_refs must equal all comparison and coverage evidence refs")
                    for ref in evidence_refs:
                        if not self.exists(ref): e.append(f"{dp}: unresolved decision evidence_ref {ref}")
                        else: refs.append(ref)
                all_equivalent=[mid for mid,rels in relations.items() if rels=={"equivalent"}]
                has_unknown=any("unknown" in rels for rels in relations.values())
                target=decision.get("target_mechanism_id")
                if status=="map_existing":
                    if coverage_status!="complete_within_snapshot" or unresolved:
                        e.append(f"{dp}: map_existing requires complete comparison coverage")
                    if len(all_equivalent)!=1 or has_unknown:
                        e.append(f"{dp}: map_existing requires exactly one equivalent identity and no unresolved comparisons")
                    elif any("different" not in rels for mid,rels in relations.items() if mid != all_equivalent[0]):
                        e.append(f"{dp}: every non-target identity must have positive distinguishing evidence")
                    if target != (all_equivalent[0] if len(all_equivalent)==1 else None):
                        e.append(f"{dp}: target_mechanism_id must equal the unique equivalent canonical identity")
                    if not any(item.get("evidence_kind")=="causal_equivalence" for comp in comparison_map.values() for item in comp.get("comparison_evidence",[]) if obj(item)):
                        e.append(f"{dp}: map_existing requires positive causal_equivalence evidence")
                elif status=="create_new":
                    if not identity_map:
                        e.append(f"{dp}: zero-hit registry cannot independently authorize create_new")
                    if coverage_status!="complete_within_snapshot" or unresolved:
                        e.append(f"{dp}: create_new requires complete comparison coverage")
                    if has_unknown or not all("different" in rels for rels in relations.values()):
                        e.append(f"{dp}: create_new requires positive distinction from every compared identity")
                    for mid,comp in comparison_map.items():
                        if not any(item.get("evidence_kind")=="positive_distinction" for item in comp.get("comparison_evidence",[]) if obj(item)):
                            e.append(f"{dp}: missing positive_distinction evidence for {mid}")
                    if target not in (None,""):
                        e.append(f"{dp}: create_new must not mint or assign a mechanism_id before formal registration")
                else:
                    if target not in (None,""):
                        e.append(f"{dp}: blocked_unknown must not create a target mechanism_id")
                    if not (coverage_status=="incomplete" or has_unknown or unresolved):
                        e.append(f"{dp}: blocked_unknown requires an unresolved dimension or coverage gap")
                    if identity_map and not any(item.get("evidence_kind")=="unresolved_relation" for comp in comparison_map.values() for item in comp.get("comparison_evidence",[]) if obj(item)):
                        e.append(f"{dp}: blocked_unknown requires unresolved_relation evidence")
                    if not identity_map and not coverage_refs:
                        e.append(f"{dp}: empty registry snapshot must remain blocked without comparison evidence")
            if set(decision_map)!=set(claim_map):
                e.append(f"identity decision coverage mismatch missing={sorted(set(claim_map)-set(decision_map))} extra={sorted(set(decision_map)-set(claim_map))}")
            if not claim_map and not txt(d.get("empty_reason")):
                e.append("empty identity decision set requires empty_reason")
            proof_fields={"resolved_claim_ids":sorted(decision_map),"identity_registry_snapshot_ref":snapshot_ref}
            if not decision_map: proof_fields["empty_reason"]=d.get("empty_reason")
        elif stage_id=="formal_registration":
            prior=context.get("prior_contract_outputs",{})
            identity_output=prior.get("identity_resolution")
            identity_ref=context.get("host_contract_output_refs",{}).get("identity_resolution")
            if not obj(identity_output) or not txt(identity_ref):
                e.append("same-run host contract-validated identity_resolution output required")
                decisions=[]
            else:
                decisions=identity_output.get("decisions",[])
            if d.get("identity_resolution_output_ref") != identity_ref:
                e.append("identity_resolution_output_ref must equal host-validated E8 artifact ref")
            decision_map={x.get("claim_id"):x for x in decisions
                          if obj(x) and txt(x.get("claim_id"))}
            registrations=d.get("registrations")
            if not isinstance(registrations,list):
                e.append("registrations must be an explicit list")
                registrations=[]
            eligible_claims={
                cid for cid,decision in decision_map.items()
                if decision.get("status") in ("map_existing","create_new")
            }
            if not eligible_claims:
                if registrations:
                    e.append("no registrable E8 decisions exist; formal registration must be an explicit empty result")
                if not txt(d.get("empty_reason")):
                    e.append("empty formal registration requires empty_reason")
            elif not registrations:
                e.append("all map_existing/create_new decisions require authoritative registration receipts")
            host_receipts=context.get("host_registration_receipts",{})
            if not obj(host_receipts):
                e.append("host-owned registration receipt registry required")
                host_receipts={}
            seen_receipts=set()
            registered_claims=set()
            for ri,receipt in enumerate(registrations):
                rp=f"registrations[{ri}]"
                if not obj(receipt):
                    e.append(f"{rp}: malformed receipt"); continue
                rid=receipt.get("receipt_id")
                if not txt(rid) or rid in seen_receipts:
                    e.append(f"{rp}: receipt_id missing or duplicated")
                seen_receipts.add(rid)
                authoritative=host_receipts.get(rid)
                if not obj(authoritative):
                    e.append(f"{rp}: receipt is not present in host-owned store receipt registry")
                    continue
                if receipt != authoritative:
                    e.append(f"{rp}: model/output receipt differs from authoritative host store receipt")
                cid=receipt.get("claim_id")
                if not txt(cid) or cid in registered_claims:
                    e.append(f"{rp}: claim_id missing or duplicated")
                registered_claims.add(cid)
                decision=decision_map.get(cid)
                if decision is None:
                    e.append(f"{rp}: claim_id has no host-validated E8 decision")
                    continue
                if decision.get("status") not in ("map_existing","create_new"):
                    e.append(f"{rp}: blocked E8 decision cannot be registered")
                if receipt.get("claim_revision_id") != decision.get("claim_revision_id"):
                    e.append(f"{rp}: receipt claim revision does not match E8")
                if receipt.get("resolution_artifact_ref") != identity_ref:
                    e.append(f"{rp}: receipt must bind exact same-run E8 artifact")
                if not all(txt(receipt.get(k)) for k in (
                    "idempotency_key","request_digest","mechanism_id","registration_id",
                    "case_id","registration_revision_id","created_at")):
                    e.append(f"{rp}: incomplete case-scoped host registration receipt")
                if not isinstance(receipt.get("registration_created"), bool):
                    e.append(f"{rp}: registration_created must be an explicit boolean")
                if decision.get("status")=="map_existing":
                    if receipt.get("action")!="reused_existing":
                        e.append(f"{rp}: map_existing must produce reused_existing receipt")
                    if receipt.get("mechanism_id") != decision.get("target_mechanism_id"):
                        e.append(f"{rp}: mapped mechanism ID differs from E8 target")
                elif receipt.get("action") != "created" or receipt.get("registration_created") is not True:
                    e.append(f"{rp}: create_new must create a new mechanism identity and case registration")
            if not registered_claims.issubset(eligible_claims):
                e.append("formal registration may cover only same-run map_existing/create_new decisions")
            if registered_claims != eligible_claims:
                e.append(
                    "formal registration receipt coverage mismatch "
                    f"missing={sorted(eligible_claims-registered_claims)} "
                    f"extra={sorted(registered_claims-eligible_claims)}"
                )
            proof_fields={
                "registered_claim_ids":sorted(registered_claims),
                "eligible_claim_ids":sorted(eligible_claims),
                "identity_resolution_output_ref":identity_ref,
                "registration_receipt_ids":sorted(x for x in seen_receipts if txt(x)),
            }
            if not eligible_claims:
                proof_fields["empty_reason"]=d.get("empty_reason")
        elif stage_id=="candidate_pool_generation":
            prior=context.get("prior_contract_outputs",{})
            registration_output=prior.get("formal_registration")
            registration_ref=context.get("host_contract_output_refs",{}).get("formal_registration")
            route_output=prior.get("candidate_route_accounting")
            route_ref=context.get("host_contract_output_refs",{}).get("candidate_route_accounting")
            if not obj(registration_output) or not txt(registration_ref):
                e.append("same-run host formal_registration output required")
                registrations=[]
            else:
                registrations=registration_output.get("registrations",[])
            if not obj(route_output) or not txt(route_ref):
                e.append("same-run host candidate_route_accounting output required")
                routes=[]
            else:
                routes=route_output.get("routes",[])
            if d.get("formal_registration_output_ref") != registration_ref:
                e.append("formal_registration_output_ref must equal host registration artifact")
            if d.get("candidate_route_accounting_output_ref") != route_ref:
                e.append("candidate_route_accounting_output_ref must equal host route accounting artifact")
            registered={}
            for receipt in registrations if isinstance(registrations,list) else []:
                if not obj(receipt): continue
                rid,mid=receipt.get("registration_id"),receipt.get("mechanism_id")
                if txt(rid) and txt(mid):
                    if rid in registered and registered[rid]!=mid:
                        e.append(f"registration_id {rid} maps to multiple mechanism identities")
                    registered[rid]=mid
            emitted_routes={x.get("route_id") for x in routes
                            if obj(x) and x.get("outcome")=="candidate_emitted"}
            rows=d.get("candidate_rows")
            if not isinstance(rows,list):
                e.append("candidate_rows must be an explicit list"); rows=[]
            row_ids=set()
            g1_cells=set()
            main_count=0
            main_capacity=d.get("main_capacity")
            if not isinstance(main_capacity,int) or isinstance(main_capacity,bool) or main_capacity<1:
                e.append("main_capacity must be a positive host-declared integer")
            for ri,row in enumerate(rows):
                rp=f"candidate_rows[{ri}]"
                if not obj(row):
                    e.append(f"{rp}: malformed candidate row"); continue
                row_id=row.get("candidate_row_id")
                if not txt(row_id) or row_id in row_ids:
                    e.append(f"{rp}: candidate_row_id missing or duplicated")
                row_ids.add(row_id)
                if not txt(row.get("hypothesis")) or not txt(row.get("source_statement")):
                    e.append(f"{rp}: hypothesis and source_statement are both required")
                if not txt(row.get("row_state")):
                    e.append(f"{rp}: initial row_state is required")
                seat=row.get("seat")
                if seat not in ("main","bench"):
                    e.append(f"{rp}: seat must be main or bench")
                if seat=="main": main_count+=1
                cell=row.get("g1_cell")
                if cell not in ("unit_self_drive","external_continuous_source","other_source_maintains_display_after_unit_stopped"):
                    e.append(f"{rp}: invalid G1 three-cell category")
                if cell in ("unit_self_drive","external_continuous_source","other_source_maintains_display_after_unit_stopped"):
                    if seat=="main": g1_cells.add(cell)
                if row.get("layer") not in ("self_decay","continuous_external_source",
                                             "other_source_display_maintenance",
                                             "display_measurement_distortion","structural","other"):
                    e.append(f"{rp}: invalid G2 layer")
                # G1 occupancy is a cell-level main-seat requirement, not a
                # one-row-per-cell restriction. Bench rows and independent
                # hypotheses can share the cell without replacing its main seat.
                route_id=row.get("route_id")
                if not txt(route_id) or route_id not in emitted_routes:
                    e.append(f"{rp}: route_id must reference a candidate_emitted host route")
                members=row.get("member_registrations")
                if not isinstance(members,list) or not members:
                    e.append(f"{rp}: member_registrations must be non-empty"); members=[]
                composition=row.get("composition_type")
                if composition not in ("single_mechanism","jointly_required"):
                    e.append(f"{rp}: composition_type must be single_mechanism or jointly_required")
                elif composition=="single_mechanism" and len(members)!=1:
                    e.append(f"{rp}: single_mechanism requires exactly one member")
                elif composition=="jointly_required" and len(members)<2:
                    e.append(f"{rp}: jointly_required requires at least two members")
                member_ids=set()
                for mi,member in enumerate(members):
                    mp=f"{rp}.member_registrations[{mi}]"
                    if not obj(member):
                        e.append(f"{mp}: malformed member"); continue
                    mid,rid=member.get("mechanism_id"),member.get("registration_id")
                    if not txt(mid) or not txt(rid) or rid in member_ids:
                        e.append(f"{mp}: mechanism_id/unique registration_id required")
                    member_ids.add(rid)
                    if registered.get(rid)!=mid:
                        e.append(f"{mp}: member must bind a host formal-registration receipt")
                credential=row.get("g8_credential")
                if not obj(credential):
                    e.append(f"{rp}: G8 credential object required"); credential={}
                kind=credential.get("kind")
                if kind=="alpha_structure":
                    # L0 G8 alpha is an OR of three complete coordinates,
                    # never a demand to fill every coordinate family:
                    # direction card OR position class+subclass OR chain+segment.
                    alternatives = {
                        "direction_card": {"direction_card_id"},
                        "position_subclass": {"position_class", "position_subclass"},
                        "chain_segment": {"chain", "segment"},
                    }
                    locator_fields=set().union(*alternatives.values())
                    present={key for key in locator_fields if txt(credential.get(key))}
                    matching=[name for name,fields in alternatives.items() if present==fields]
                    if len(matching)!=1:
                        e.append(
                            f"{rp}: alpha must use exactly one complete G8 structural coordinate "
                            "(direction_card_id OR position_class+position_subclass OR chain+segment)"
                        )
                    elif matching[0]=="direction_card":
                        cards=self.inv.get("direction_cards",[])
                        if not isinstance(cards,list) or credential.get("direction_card_id") not in cards:
                            e.append(f"{rp}: alpha direction_card_id is not in the host-pinned direction-card inventory")
                    elif matching[0]=="position_subclass":
                        position_class=credential.get("position_class")
                        if position_class not in POSITIONS:
                            e.append(f"{rp}: alpha position_class is not one of the nine canonical position classes")
                        subclass_map=self.inv.get("position_subclasses",{})
                        allowed=subclass_map.get(position_class,[]) if obj(subclass_map) else []
                        if not isinstance(allowed,list) or credential.get("position_subclass") not in allowed:
                            e.append(f"{rp}: alpha position_subclass is not in the host-pinned L1 Appendix 7 subclass inventory for this class")
                    elif matching[0]=="chain_segment":
                        chain_ids=self.inv.get("chain_ids",[])
                        if not isinstance(chain_ids,list) or credential.get("chain") not in chain_ids:
                            e.append(f"{rp}: alpha chain is not in the host-pinned five-chain inventory")
                        if credential.get("segment") not in SEGMENTS:
                            e.append(f"{rp}: alpha segment is not source/middle/receiver/symptom_exit")
                    self.refs(credential.get("evidence_refs"),rp+".alpha",e)
                    if isinstance(credential.get("evidence_refs"),list): refs.extend(credential["evidence_refs"])
                elif kind=="beta_retrieval":
                    for key in ("search_area","query_original","retrieved_at"):
                        if not txt(credential.get(key)): e.append(f"{rp}: beta credential missing {key}")
                    allowed_areas=self.inv.get("beta_search_areas",[])
                    if not isinstance(allowed_areas,list) or credential.get("search_area") not in allowed_areas:
                        e.append(f"{rp}: beta search_area must match one of the six host-pinned L0 §0.9.10 areas")
                    if credential.get("source_level") not in ("S1","S2","S3","S4"):
                        e.append(f"{rp}: beta source_level must be S1-S4")
                    self.refs(credential.get("evidence_refs"),rp+".beta",e)
                    if isinstance(credential.get("evidence_refs"),list): refs.extend(credential["evidence_refs"])
                    self.refs(row.get("independent_case_basis_refs"),rp+".independent_case_basis",e)
                    if isinstance(row.get("independent_case_basis_refs"),list): refs.extend(row["independent_case_basis_refs"])
                elif kind=="gamma_fact_backfill":
                    e.append(f"{rp}: gamma backfill may update an existing legal row but cannot instantiate a new candidate row")
                else:
                    e.append(f"{rp}: G8 credential kind must be alpha_structure/beta_retrieval/gamma_fact_backfill")
                if seat=="main":
                    self.refs(row.get("positive_support_refs"),rp+".positive_support",e)
                    if isinstance(row.get("positive_support_refs"),list): refs.extend(row["positive_support_refs"])
                elif seat=="bench":
                    demotion=row.get("bench_demotion")
                    if not obj(demotion):
                        e.append(f"{rp}: bench row requires complete G5 demotion record"); demotion={}
                    for key in ("exclusion_enumeration_refs","mechanism_incompatibility_refs"):
                        self.refs(demotion.get(key),rp+".bench_demotion."+key,e)
                        if isinstance(demotion.get(key),list): refs.extend(demotion[key])
                    if not txt(demotion.get("destination")) or not txt(demotion.get("promotion_condition")):
                        e.append(f"{rp}: bench demotion requires destination and promotion_condition")
                    if row.get("positive_support_refs") not in ([],None):
                        e.append(f"{rp}: bench seat requires zero positive support in this round")
            interaction_review=d.get("interaction_review")
            e.extend(validate_candidate_interaction_review(rows,interaction_review))
            if isinstance(rows,list):
                for ri,row in enumerate(rows):
                    if not obj(row) or row.get("composition_type") != "jointly_required":
                        continue
                    explanation=row.get("joint_explanation",{})
                    members=row.get("member_registrations",[])
                    boundary=explanation.get("evidence_boundary",{}) if obj(explanation) else {}
                    for mi,member in enumerate(members if isinstance(members,list) else []):
                        if not obj(member): continue
                        for field in ("role_basis_ref","necessity_basis_ref","falsification_axis_ref"):
                            value=member.get(field)
                            if txt(value):
                                self.refs([value],f"candidate_rows[{ri}].member_registrations[{mi}].{field}",e)
                                refs.append(value)
                    if obj(explanation):
                        links=explanation.get("causal_links",[])
                        for li,link in enumerate(links if isinstance(links,list) else []):
                            if obj(link) and txt(link.get("causal_basis_ref")):
                                self.refs([link["causal_basis_ref"]],f"candidate_rows[{ri}].joint_explanation.causal_links[{li}]",e)
                                refs.append(link["causal_basis_ref"])
                    if obj(boundary):
                        for field in ("direct_support_refs","counterevidence_refs"):
                            values=boundary.get(field,[])
                            if isinstance(values,list) and values:
                                self.refs(values,f"candidate_rows[{ri}].joint_explanation.evidence_boundary.{field}",e)
                                refs.extend(values)
            if obj(interaction_review):
                pair_reviews=interaction_review.get("pair_reviews",[])
                if isinstance(pair_reviews,list):
                    for ii,item in enumerate(pair_reviews):
                        if obj(item):
                            self.refs(item.get("basis_refs"),f"interaction_review.pair_reviews[{ii}]",e)
                            if isinstance(item.get("basis_refs"),list): refs.extend(item["basis_refs"])
            required_g1={"unit_self_drive","external_continuous_source",
                         "other_source_maintains_display_after_unit_stopped"}
            if rows and g1_cells!=required_g1:
                e.append(f"G1 main-zone three-cell coverage mismatch missing={sorted(required_g1-g1_cells)}")
            if isinstance(main_capacity,int) and main_count>main_capacity:
                e.append("main candidate count exceeds host-declared G6 main_capacity")
            g7=d.get("g7_credential_receipt")
            if not obj(g7):
                e.append("G7 credential receipt required")
            else:
                for zone in ("main","bench"):
                    z=g7.get(zone)
                    expected=sorted(x.get("candidate_row_id") for x in rows
                                    if obj(x) and x.get("seat")==zone and txt(x.get("candidate_row_id")))
                    if not obj(z) or z.get("status")!="complete" or z.get("candidate_row_ids")!=expected:
                        e.append(f"G7 {zone} receipt must enumerate exactly its zone rows and status complete")
            if not rows and not txt(d.get("empty_reason")):
                e.append("empty candidate pool requires empty_reason")
            proof_fields={
                "candidate_row_ids":sorted(x for x in row_ids if txt(x)),
                "g1_cells_covered":sorted(g1_cells),
                "main_candidate_count":main_count,
                "formal_registration_output_ref":registration_ref,
                "candidate_route_accounting_output_ref":route_ref,
                "interaction_review_id": (
                    interaction_review.get("review_id") if obj(interaction_review) else None
                ),
                "interaction_pair_count": (
                    len(interaction_review.get("pair_reviews",[]))
                    if obj(interaction_review) and isinstance(interaction_review.get("pair_reviews"),list)
                    else 0
                ),
            }
        elif stage_id=="candidate_pool_state_update":
            prior=context.get("prior_contract_outputs",{})
            pool=prior.get("candidate_pool_generation")
            pool_ref=context.get("host_contract_output_refs",{}).get("candidate_pool_generation")
            normalized=prior.get("input_normalization")
            if not obj(pool) or not txt(pool_ref):
                e.append("same-run host candidate_pool_generation output required")
                base_rows=[]
            else:
                base_rows=pool.get("candidate_rows",[])
            if not obj(normalized):
                e.append("same-run host input_normalization output required")
                fact_ids=set()
            else:
                facts=normalized.get("facts",[])
                fact_ids={x.get("fact_id") for x in facts if obj(x) and txt(x.get("fact_id"))}
            if d.get("base_candidate_pool_output_ref") != pool_ref:
                e.append("base_candidate_pool_output_ref must equal host candidate pool artifact")
            row_map={x.get("candidate_row_id"):x for x in base_rows
                     if obj(x) and txt(x.get("candidate_row_id"))}
            updates=d.get("updates")
            if not isinstance(updates,list):
                e.append("updates must be an explicit list"); updates=[]
            seen_events=set()
            seen_rows=set()
            resulting_states={rid:row.get("row_state") for rid,row in row_map.items()}
            for ui,update in enumerate(updates):
                up=f"updates[{ui}]"
                if not obj(update):
                    e.append(f"{up}: malformed update"); continue
                event_id=update.get("event_id")
                if not txt(event_id) or event_id in seen_events:
                    e.append(f"{up}: event_id missing or duplicated")
                seen_events.add(event_id)
                row_id=update.get("candidate_row_id")
                if row_id not in row_map:
                    e.append(f"{up}: update cannot create a new candidate row; candidate_row_id must exist in base pool")
                    continue
                if row_id in seen_rows:
                    e.append(f"{up}: at most one consolidated state update per row in this stage")
                seen_rows.add(row_id)
                if update.get("from_state") != resulting_states.get(row_id):
                    e.append(f"{up}: from_state must equal host base row_state")
                if not txt(update.get("to_state")) or update.get("to_state")==update.get("from_state"):
                    e.append(f"{up}: to_state must be a distinct non-empty state")
                if not txt(update.get("state_change_reason")):
                    e.append(f"{up}: state_change_reason missing")
                fact_id=update.get("fact_id")
                if not txt(fact_id) or fact_id not in fact_ids:
                    e.append(f"{up}: fact_id must reference same-run host input fact")
                if not txt(update.get("round_id")):
                    e.append(f"{up}: round_id missing")
                credential=update.get("g8_credential")
                if not obj(credential) or credential.get("kind")!="gamma_fact_backfill":
                    e.append(f"{up}: state update requires G8 gamma_fact_backfill credential")
                else:
                    if credential.get("fact_id")!=fact_id or credential.get("round_id")!=update.get("round_id"):
                        e.append(f"{up}: gamma credential must bind exact fact_id and round_id")
                    if credential.get("existing_candidate_row_id")!=row_id:
                        e.append(f"{up}: gamma credential must bind the existing candidate row")
                self.refs(update.get("evidence_refs"),up,e)
                if isinstance(update.get("evidence_refs"),list): refs.extend(update["evidence_refs"])
                if txt(update.get("event_ref")):
                    if not self.exists(update["event_ref"]):
                        e.append(f"{up}: unresolved append-only state event ref")
                    else: refs.append(update["event_ref"])
                else:
                    e.append(f"{up}: append-only state event ref required")
                resulting_states[row_id]=update.get("to_state")
            if not updates and not txt(d.get("no_update_reason")):
                e.append("empty state update requires no_update_reason")
            proof_fields={
                "base_candidate_pool_output_ref":pool_ref,
                "updated_candidate_row_ids":sorted(x for x in seen_rows if txt(x)),
                "state_update_event_ids":sorted(x for x in seen_events if txt(x)),
                "resulting_row_states":resulting_states,
            }
        elif stage_id=="candidate_route_accounting":
            routes=d.get("routes")
            if not isinstance(routes,list) or not routes: e.append("routes must be non-empty list")
            else:
                ids=set()
                for x in routes:
                    if not obj(x) or not txt(x.get("route_id")): e.append("route_id missing"); continue
                    rid=x["route_id"]
                    if rid in ids: e.append(f"duplicate route {rid}")
                    ids.add(rid)
                    if x.get("outcome") not in ("candidate_emitted","ruled_out"): e.append(f"{rid}: invalid outcome")
                    if not txt(x.get("basis_ref")): e.append(f"{rid}: basis_ref missing")
                    else:
                        if not self.exists(x["basis_ref"]): e.append(f"{rid}: unresolved basis_ref")
                        refs.append(x["basis_ref"])
                    self.refs(x.get("evidence_refs"),rid,e)
                    if isinstance(x.get("evidence_refs"),list): refs.extend(x["evidence_refs"])
                    if x.get("outcome")=="ruled_out":
                        self.refs(x.get("falsification_refs"),rid+".falsification",e)
                        if isinstance(x.get("falsification_refs"),list): refs.extend(x["falsification_refs"])
        else: return {"contract_verified":False,"semantic_verified":False,"semantic_assessment":"not_assessed","reason":f"no deterministic contract for {stage_id}"}
        if not rules or not all(txt(x) for x in rules): e.append(f"host rule_refs missing for {stage_id}")
        else:
            for rule_ref in rules:
                if not self.exists(rule_ref): e.append(f"unresolved host rule_ref {rule_ref}")
        if e: return {"contract_verified":False,"semantic_verified":False,"semantic_assessment":"not_assessed","reason":"; ".join(e)}
        return {"contract_verified":True,"semantic_verified":False,"semantic_assessment":"not_assessed","rule_refs":list(rules),"evidence_refs":sorted(set(refs)),**locals().get("proof_fields",{}),"validation_class":"structure_and_reference_only","semantic_truth":"not_assessed"}

def make_contract_verifier(*,inventory,artifact_exists):
    validator=StageContractValidator(inventory=inventory,artifact_exists=artifact_exists)
    return lambda stage_id,input_bytes,output_bytes,context: validator.validate(
        stage_id, input_bytes, output_bytes, context
    )
