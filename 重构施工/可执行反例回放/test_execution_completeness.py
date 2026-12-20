from __future__ import annotations
import unittest
from execution_completeness import REQUIRED_BUILD_STEPS, validate_candidate_finalization, validate_execution_completeness
from candidate_view_contract import validate_candidate_view_events

def valid_manifest():
    coverage = []
    for step in REQUIRED_BUILD_STEPS:
        item = {"step_id":step,"status":"completed","rule_refs":["L0:test"],
                "input_refs":["input:1"],"evidence_refs":["evidence:"+step],
                "output_ref":"output:"+step}
        if step=="direction_scan_pass_1":
            item["covered_card_ids"]=[f"D{i:02d}" for i in range(1,15)]
        if step=="direction_scan_pass_2":
            item["candidate_direction_ids"]=["D02","D08"]
            item["first_pass_output_ref"]="output:direction_scan_pass_1"
            item["scope_rationale"]="all retained directions from first pass reviewed"
        if step=="five_step_model_rebuild":
            item["completed_substeps"]=["equipment_boundary","energy_and_material_flow",
                "control_and_signal","mechanical_and_process_structure","symptom_and_timeline"]
            item["state_ids"]=["running","stopped"]
            item["transition_ids"]=["T-STOP"]
            item["input_fact_output_ref"]="host://input-normalization"
            item["state_transition_model_digest"]="a"*64
        if step=="mechanism_claim_definition":
            item["claim_ids"]=[]
            item["empty_reason"]="synthetic fixture has no candidate claims"
        if step=="mechanism_evidence_assessment":
            item["assessed_claim_ids"]=[]
            item["claim_definition_output_ref"]="output:mechanism_claim_definition"
            item["empty_reason"]="synthetic fixture has no claims to assess"
        if step=="structure_coverage":
            item["covered_positions"]=[f"P{i}" for i in range(1,10)]
        coverage.append(item)
    return {"execution_coverage":coverage,
      "candidate_route_accounting":[{"route_id":"route-A","outcome":"ruled_out",
        "basis_ref":"basis:A","falsification_or_exclusion_ref":"exclude:A"}],
      "candidate_pipeline":{"candidate_generation_status":"completed"}}

class ExecutionCompletenessTests(unittest.TestCase):
    def empty_payload(self):
        return {"rows":[],"candidate_count":0,"sigma":0,
          "empty_result_reason":"all_routes_ruled_out","finalization_evidence_ref":"audit:final"}
    def test_complete_empty_candidate_pool_is_permitted(self):
        self.assertEqual([],validate_candidate_finalization(valid_manifest(),self.empty_payload()))
    def test_required_build_steps_match_the_complete_engine_order(self):
        self.assertEqual(
            (
                "input_normalization", "five_step_model_rebuild",
                "direction_scan_pass_1", "direction_scan_pass_2",
                "morphology_scan", "sg_scan", "structure_coverage",
                "stop_condition_review", "mechanism_claim_definition",
                "claim_admissibility", "mechanism_evidence_assessment",
                "identity_resolution", "formal_registration",
                "candidate_route_accounting", "candidate_pool_generation",
                "candidate_pool_state_update",
            ),
            REQUIRED_BUILD_STEPS,
        )

    def test_route_accounting_before_formal_registration_is_rejected(self):
        m=valid_manifest()
        ids=[x["step_id"] for x in m["execution_coverage"]]
        route=ids.index("candidate_route_accounting")
        formal=ids.index("formal_registration")
        self.assertGreater(route, formal)
        m["execution_coverage"][route],m["execution_coverage"][formal] = (
            m["execution_coverage"][formal],m["execution_coverage"][route])
        self.assertTrue(any("out of order" in e for e in validate_execution_completeness(m)))

    def test_claim_admissibility_is_a_required_distinct_stage(self):
        m=valid_manifest()
        m["execution_coverage"]=[x for x in m["execution_coverage"] if x["step_id"]!="claim_admissibility"]
        self.assertTrue(any("required step missing: claim_admissibility" in e
                            for e in validate_execution_completeness(m)))

    def test_candidate_pool_generation_and_state_update_are_both_required(self):
        for missing in ("candidate_pool_generation","candidate_pool_state_update"):
            with self.subTest(missing=missing):
                m=valid_manifest()
                m["execution_coverage"]=[x for x in m["execution_coverage"] if x["step_id"]!=missing]
                self.assertTrue(any(f"required step missing: {missing}" in e
                                    for e in validate_execution_completeness(m)))

    def test_candidate_pool_state_update_must_follow_generation(self):
        m=valid_manifest()
        rows=m["execution_coverage"]
        generation=next(i for i,x in enumerate(rows) if x["step_id"]=="candidate_pool_generation")
        update=next(i for i,x in enumerate(rows) if x["step_id"]=="candidate_pool_state_update")
        rows[generation],rows[update]=rows[update],rows[generation]
        self.assertTrue(any("out of order" in e for e in validate_execution_completeness(m)))

    def test_missing_direction_pass_blocks_empty_pool(self):
        m=valid_manifest(); m["execution_coverage"]=[x for x in m["execution_coverage"] if x["step_id"]!="direction_scan_pass_2"]
        self.assertTrue(any("required step missing" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_only_first_direction_pass_requires_fourteen_cards(self):
        m=valid_manifest(); next(x for x in m["execution_coverage"] if x["step_id"]=="direction_scan_pass_1")["covered_card_ids"]=["D01"]*14
        self.assertTrue(any("14 distinct" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_second_direction_pass_is_scoped_to_candidate_directions(self):
        m=valid_manifest()
        second=next(x for x in m["execution_coverage"] if x["step_id"]=="direction_scan_pass_2")
        second["candidate_direction_ids"]=["D02","D02"]
        self.assertTrue(any("unique list" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_second_direction_pass_can_have_no_candidates(self):
        m=valid_manifest()
        second=next(x for x in m["execution_coverage"] if x["step_id"]=="direction_scan_pass_2")
        second["candidate_direction_ids"]=[]
        self.assertEqual([],validate_candidate_finalization(m,self.empty_payload()))
    def test_morphology_scan_may_be_not_triggered_with_receipt(self):
        m=valid_manifest(); x=next(x for x in m["execution_coverage"] if x["step_id"]=="morphology_scan")
        x.update(status="not_triggered",trigger_evaluation_ref="trigger:morphology",rationale="no morphology cue in supplied facts",evidence_refs=["evidence:morphology"])
        self.assertEqual([],validate_execution_completeness(m))
    def test_five_step_rebuild_requires_all_substeps(self):
        m=valid_manifest(); next(x for x in m["execution_coverage"] if x["step_id"]=="five_step_model_rebuild").pop("completed_substeps")
        self.assertTrue(any("five named substeps" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_five_step_rebuild_requires_verified_state_transition_proof(self):
        mutations = (
            ("state_ids", "verified state_ids"),
            ("transition_ids", "verified transition_ids"),
            ("input_fact_output_ref", "host input_fact_output_ref"),
            ("state_transition_model_digest", "state_transition_model_digest"),
        )
        for field, expected_error in mutations:
            with self.subTest(field=field):
                m=valid_manifest()
                next(x for x in m["execution_coverage"] if x["step_id"]=="five_step_model_rebuild").pop(field)
                self.assertTrue(any(expected_error in e
                                    for e in validate_candidate_finalization(m,self.empty_payload())))

    def test_structure_coverage_requires_nine_distinct_positions(self):
        m=valid_manifest(); next(x for x in m["execution_coverage"] if x["step_id"]=="structure_coverage")["covered_positions"]=["P1"]*9
        self.assertTrue(any("nine distinct" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_unverified_stage_blocks_finalization(self):
        m=valid_manifest(); next(x for x in m["execution_coverage"] if x["step_id"]=="morphology_scan")["status"]="unverified"
        self.assertTrue(validate_candidate_finalization(m,self.empty_payload()))
    def test_ruled_out_route_requires_exclusion_reference(self):
        m=valid_manifest(); m["candidate_route_accounting"][0].pop("falsification_or_exclusion_ref")
        self.assertTrue(any("falsification_or_exclusion_ref" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_blocked_route_blocks_finalization(self):
        m=valid_manifest(); m["candidate_route_accounting"][0]={"route_id":"route-A","outcome":"blocked","basis_ref":"basis:A","limitation":"missing input"}
        self.assertTrue(any("blocked route" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_completed_requires_output_reference(self):
        m=valid_manifest(); next(x for x in m["execution_coverage"] if x["step_id"]=="morphology_scan").pop("output_ref")
        self.assertTrue(any("output_ref missing" in e for e in validate_candidate_finalization(m,self.empty_payload())))
    def test_empty_pool_requires_finalization_receipt(self):
        p=self.empty_payload(); p.pop("finalization_evidence_ref")
        self.assertTrue(any("finalization_evidence_ref" in e for e in validate_candidate_finalization(valid_manifest(),p)))
    def _empty_snapshot_events(self, manifest=None):
        projection = {"rows": [], "candidate_count": 0, "sigma": 0}
        payload = {
            "snapshot_id": "S-EMPTY", "previous_snapshot_id": None,
            "rebuild_reason": "initial_build", "source_state_ref": "state:1",
            "re_evaluation_id": "RE-EMPTY", "candidate_count": 0, "sigma": 0,
            "rows": [], "empty_result_reason": "all_routes_ruled_out",
            "finalization_evidence_ref": "audit:final",
        }
        if manifest is not None:
            payload["execution_manifest"] = manifest
        return [
            {"event_type": "state_re_evaluated", "payload": {
                "re_evaluation_id": "RE-EMPTY", "cycle_id": "CYCLE-EMPTY",
                "diagnostic_state_ref": "state:1", "base_snapshot_id": None,
                "evaluation_reason": "initial build",
                "semantic_view_projection": projection, "evaluation_result": "changed"}},
            {"event_type": "candidate_view_snapshot_created", "payload": payload},
        ]

    def test_candidate_view_replay_rejects_empty_snapshot_without_manifest(self):
        errors = validate_candidate_view_events(self._empty_snapshot_events())
        self.assertTrue(any("manifest must be an object" in e for e in errors))

    def test_candidate_view_replay_accepts_empty_snapshot_with_complete_manifest(self):
        errors = validate_candidate_view_events(self._empty_snapshot_events(valid_manifest()))
        self.assertEqual([], errors)

    def test_state_transition_proof_rejects_non_text_ids_without_crashing(self):
        m=valid_manifest()
        item=next(x for x in m["execution_coverage"] if x["step_id"]=="five_step_model_rebuild")
        item["state_ids"]=[{}]
        errors=validate_candidate_finalization(m,self.empty_payload())
        self.assertTrue(any("verified state_ids missing/invalid" in e for e in errors))

    def test_not_triggered_requires_trigger_evidence_and_reason(self):
        m=valid_manifest(); x=next(x for x in m["execution_coverage"] if x["step_id"]=="sg_scan")
        x.update(status="not_triggered",trigger_evaluation_ref="trigger:sg",rationale="trigger absent",evidence_refs=["evidence:sg"])
        self.assertEqual([],validate_execution_completeness(m))
if __name__=="__main__": unittest.main()
