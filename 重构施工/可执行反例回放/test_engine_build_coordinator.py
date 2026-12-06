from __future__ import annotations
import json, tempfile, unittest
from pathlib import Path
from engine_build_coordinator import EngineBuildCoordinator, EngineBuildError, EngineStageOrderError, EngineStageRejected
from runtime_execution_gateway import create_contract_gateway, RuntimeExecutionGateway
from formal_registration_store import SQLiteRegistrationStore
from execution_completeness import REQUIRED_BUILD_STEPS
from runtime_event_store import SQLiteRuntimeEventStore

KEY=b"engine-build-test-signing-key-at-least-32-bytes"

def test_verifier(stage_id, input_bytes, output_bytes, context):
    return {"contract_verified":True,"semantic_verified":False,
            "semantic_assessment":"not_assessed","rule_refs":[f"test://{stage_id}"],
            "evidence_refs":[]}

def definition_projection(name):
    return {
        "causal_subject":name,
        "causal_process":"intermittent causal process",
        "operating_preconditions":["machine operating"],
        "result_boundary":"reported symptom occurs",
        "falsifiable_axis":["direct physical measurement"],
        "counterfactual_prediction":"stable opposite measurement falsifies the claim",
    }

class EngineBuildCoordinatorTests(unittest.TestCase):
    def _gateway(self, tmp):
        artifacts={"rule://input","rule://five-step","evidence://pump-vibration","evidence://five-step","host://interface-requirements"}
        inventory={"rule_refs":{
            "input_normalization":["rule://input"],
            "five_step_model_rebuild":["rule://five-step"],
        }}
        db=str(Path(tmp)/"engine-build.sqlite")
        return create_contract_gateway(
            run_id="ENGINE-BUILD-TEST", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref:ref in artifacts,
            runtime_event_store=SQLiteRuntimeEventStore(db),
        )

    def test_build_stages_are_ordered_and_use_verified_predecessor_refs(self):
        with tempfile.TemporaryDirectory() as tmp:
            gateway=self._gateway(tmp)
            def backend(request):
                stage=request["stage_id"]
                if stage=="input_normalization":
                    result={"stage_id":stage,"facts":[{
                        "fact_id":"F-1","raw_quote":"pump shakes",
                        "normalized_fact":"reported pump vibration",
                        "source_ref":"evidence://pump-vibration"}]}
                else:
                    ref=request["host_contract_output_refs"]["input_normalization"]
                    result={"stage_id":stage,"substeps":[{
                        "substep_id":name,"model_statement":name,
                        "evidence_refs":["evidence://five-step"]}
                        for name in ("equipment_boundary","energy_and_material_flow","control_and_signal",
                                     "mechanical_and_process_structure","symptom_and_timeline")],
                        "state_transition_model":{
                            "input_fact_output_ref":ref,"review_scope":"running-to-vibration state model",
                            "states":[
                                {"state_id":"running","state_label":"running","status":"observed",
                                 "fact_refs":["F-1"],"rationale":"captured input identifies operation"},
                                {"state_id":"vibrating","state_label":"vibrating","status":"observed",
                                 "fact_refs":["F-1"],"rationale":"captured input reports vibration"}],
                            "transitions":[{"transition_id":"T1","from_state_id":"running",
                                "to_state_id":"vibrating","trigger":"machine operation","status":"observed",
                                "fact_refs":["F-1"],"rationale":"captured input links operation and symptom"}],
                            "interface_review_scope":"review physical, sensing, logic and actuator interfaces",
                            "state_interface_checks":[{"check_id":"IF1","interface_kind":"sensor_to_plc_input",
                                "from_state_id":"running","to_state_id":"vibrating",
                                "consistency_status":"unknown","needed_evidence":["sensor signal","controller input"],
                                "rationale":"physical vibration does not establish signal state"}],
                            "coverage_gaps":[]}}
                return json.dumps(result).encode()
            coordinator=EngineBuildCoordinator(gateway=gateway,engine_stage_backend=backend,
                host_interface_requirements={"requirement_ref":"host://interface-requirements",
                    "required_checks":[{"check_id":"IF1","interface_kind":"sensor_to_plc_input","allow_not_applicable":False}]})
            self.assertEqual("input_normalization",coordinator.next_stage)
            with self.assertRaises(EngineStageOrderError):
                coordinator.run_stage(stage_id="five_step_model_rebuild",task_input={})
            first=coordinator.run_stage(stage_id="input_normalization",task_input={"raw_symptom":"pump shakes"})
            self.assertEqual("verified",first.body["contract_status"])
            self.assertEqual("five_step_model_rebuild",coordinator.next_stage)
            second=coordinator.run_stage(stage_id="five_step_model_rebuild",task_input={"review":"five-step model"})
            self.assertEqual("verified",second.body["contract_status"])
            self.assertEqual("direction_scan_pass_1",coordinator.next_stage)
            self.assertEqual("host://ENGINE-BUILD-TEST/stage/000001/input_normalization/response",
                             coordinator.verified_output_refs["input_normalization"])

    def test_run_build_pipeline_drives_all_stages_and_keeps_registration_host_owned(self):
        with tempfile.TemporaryDirectory() as tmp:
            gateway=RuntimeExecutionGateway(
                run_id="ENGINE-PIPELINE-TEST",signing_key=KEY,
                verifier=test_verifier,
                runtime_event_store=SQLiteRuntimeEventStore(str(Path(tmp)/"pipeline.sqlite")),
            )
            backend_calls=[]
            provider_calls=[]
            def backend(request):
                stage=request["stage_id"]
                backend_calls.append(stage)
                if stage=="direction_scan_pass_1":
                    self.assertIn("input_normalization",request["prior_contract_outputs"])
                    self.assertIn("five_step_model_rebuild",request["prior_contract_outputs"])
                if stage=="identity_resolution":
                    body={"stage_id":stage,"decisions":[]}
                else:
                    body={"stage_id":stage}
                return json.dumps(body).encode()
            coordinator=EngineBuildCoordinator(gateway=gateway,engine_stage_backend=backend)
            def provider(stage_id,outputs,refs):
                provider_calls.append(stage_id)
                # Provider receives detached copies; mutating them cannot alter
                # the coordinator's trusted predecessor context.
                if stage_id=="five_step_model_rebuild":
                    self.assertIn("input_normalization",outputs)
                    outputs.clear()
                return {"case_id":"CASE-PIPELINE","task":"execute "+stage_id}
            result=coordinator.run_build_pipeline(
                case_id="CASE-PIPELINE",
                idempotency_key_prefix="pipeline-registration",
                task_input_provider=provider,
            )
            self.assertEqual("structural_pipeline_complete",result["build_status"])
            self.assertEqual("not_assessed",result["semantic_status"])
            self.assertIsNone(result["next_stage"])
            self.assertEqual(list(REQUIRED_BUILD_STEPS),backend_calls[:12]+["formal_registration"]+backend_calls[12:])
            self.assertNotIn("formal_registration",backend_calls)
            self.assertNotIn("formal_registration",provider_calls)
            self.assertEqual("candidate_view_pending",result["candidate_view_status"])
            self.assertEqual("blocked_until_candidate_view_commit",result["knife_handoff_status"])
            self.assertEqual(16,len(result["manifest"]["execution_coverage"]))
            self.assertEqual("not_assessed",result["manifest"]["execution_coverage"][0]["semantic_status"])
            self.assertTrue(result["registration_receipt_ids"])

    def test_failed_stage_contract_does_not_advance(self):
        with tempfile.TemporaryDirectory() as tmp:
            gateway=self._gateway(tmp)
            backend=lambda _request:json.dumps({"stage_id":"input_normalization","facts":[{
                "fact_id":"F-1","raw_quote":"fabricated quote","normalized_fact":"fake",
                "source_ref":"evidence://pump-vibration"}]}).encode()
            coordinator=EngineBuildCoordinator(gateway=gateway,engine_stage_backend=backend)
            with self.assertRaises(EngineStageRejected):
                coordinator.run_stage(stage_id="input_normalization",task_input={"raw_symptom":"pump shakes"})
            self.assertEqual("input_normalization",coordinator.next_stage)

    def test_model_backend_cannot_execute_formal_registration(self):
        with tempfile.TemporaryDirectory() as tmp:
            coordinator=EngineBuildCoordinator(
                gateway=self._gateway(tmp),engine_stage_backend=lambda _request:b"{}")
            with self.assertRaises(EngineStageOrderError):
                coordinator.run_stage(stage_id="formal_registration",task_input={})

    def test_formal_registration_runs_every_eligible_e8_decision_through_sqlite_host_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            # identity_resolution is stage 12 (1-based), so its exact
            # host response ref is derived by the coordinator, not caller text.
            resolution_ref="host://ENGINE-BUILD-REG/stage/000012/identity_resolution/response"
            definitions={cid:definition_projection(cid) for cid in ("CL-1","CL-2")}
            decisions={
                cid:{"claim_id":cid,"claim_revision_id":cid+"-R1",
                     "status":"create_new"}
                for cid in definitions
            }
            def resolver(ref, claim_id=None):
                if ref!=resolution_ref or claim_id not in definitions:
                    return {"host_verified":False}
                return {
                    "host_verified":True,"resolution_artifact_ref":ref,
                    "decision":decisions[claim_id],
                    "claim":{"claim_id":claim_id,"claim_revision_id":claim_id+"-R1",
                             "definition_projection":definitions[claim_id]},
                }
            db=str(Path(tmp)/"registration.sqlite")
            store=SQLiteRegistrationStore(db,resolver)
            gateway=RuntimeExecutionGateway(
                run_id="ENGINE-BUILD-REG",signing_key=KEY,
                verifier=test_verifier,registration_store=store,
            )
            def backend(request):
                stage=request["stage_id"]
                if stage=="identity_resolution":
                    body={"stage_id":stage,"decisions":[decisions["CL-1"],decisions["CL-2"]]}
                    return json.dumps(body).encode()
                return json.dumps({"stage_id":stage}).encode()
            coordinator=EngineBuildCoordinator(gateway=gateway,engine_stage_backend=backend)
            for stage_id in REQUIRED_BUILD_STEPS[:12]:
                coordinator.run_stage(stage_id=stage_id,task_input={"fixture_stage":stage_id})
            receipts=coordinator.register_formal_identities(
                case_id="CASE-REG",
                idempotency_key_prefix="build-registration",
            )
            self.assertEqual(2,len(receipts))
            self.assertEqual("verified",receipts[-1].body["contract_status"])
            self.assertEqual(2,len(store.list_receipts()))
            registered=gateway._contract_validated_stage_outputs["formal_registration"]["registrations"]
            self.assertEqual({"CL-1","CL-2"},{x["claim_id"] for x in registered})
            self.assertEqual("candidate_route_accounting",coordinator.next_stage)

    def test_all_blocked_identity_decisions_produce_explicit_empty_registration_stage(self):
        with tempfile.TemporaryDirectory() as tmp:
            gateway=RuntimeExecutionGateway(
                run_id="ENGINE-BUILD-EMPTY-REG",signing_key=KEY,
                verifier=test_verifier,
            )
            def backend(request):
                stage=request["stage_id"]
                if stage=="identity_resolution":
                    body={"stage_id":stage,"decisions":[{
                        "claim_id":"CL-BLOCKED","claim_revision_id":"CL-BLOCKED-R1",
                        "status":"blocked_unknown"}]}
                    return json.dumps(body).encode()
                return json.dumps({"stage_id":stage}).encode()
            coordinator=EngineBuildCoordinator(gateway=gateway,engine_stage_backend=backend)
            for stage_id in REQUIRED_BUILD_STEPS[:12]:
                coordinator.run_stage(stage_id=stage_id,task_input={"fixture_stage":stage_id})
            receipts=coordinator.register_formal_identities(
                case_id="CASE-EMPTY",
                idempotency_key_prefix="empty-registration",
            )
            self.assertEqual(1,len(receipts))
            self.assertEqual("verified",receipts[0].body["contract_status"])
            output=gateway._contract_validated_stage_outputs["formal_registration"]
            self.assertEqual([],output["registrations"])
            self.assertTrue(output["empty_reason"])
            self.assertEqual("candidate_route_accounting",coordinator.next_stage)

    def test_c1422_sealed_six_hypotheses_are_preserved_and_knife_is_blocked(self):
        import hashlib
        from engine_build_coordinator import CandidateCapacityConflict
        fixture_path=Path(__file__).parent/"fixtures"/"C1422_engine_capacity_conflict_v0.1.json"
        fixture=json.loads(fixture_path.read_text(encoding="utf-8"))
        case_id=fixture["case_id"]
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"c1422-capacity.sqlite")
            gateway=RuntimeExecutionGateway(
                run_id="C1422-SEALED-REPLAY",signing_key=KEY,
                verifier=test_verifier,runtime_event_store=SQLiteRuntimeEventStore(db),
            )
            pool_rows=[]
            for source in fixture["source_hypotheses"]:
                pool_rows.append({
                    "candidate_row_id":source["candidate_row_id"],
                    "hypothesis":source["hypothesis"],
                    "seat":"main",
                    "member_registrations":[{
                        "mechanism_id":source["mechanism_id"],
                        "registration_id":source["registration_id"],
                    }],
                })
            pool={"stage_id":"candidate_pool_generation",
                  "main_capacity":fixture["declared_main_capacity"],
                  "candidate_rows":pool_rows}
            updates={"stage_id":"candidate_pool_state_update","updates":[]}
            for stage_id in REQUIRED_BUILD_STEPS:
                gateway._contract_validated_stage_outputs[stage_id]=(
                    pool if stage_id=="candidate_pool_generation" else
                    updates if stage_id=="candidate_pool_state_update" else
                    {"stage_id":stage_id}
                )
                gateway._contract_validated_stage_output_refs[stage_id]=f"host://c1422/{stage_id}"
            coordinator=EngineBuildCoordinator(
                gateway=gateway,engine_stage_backend=lambda _request:b"{}")
            view_rows=[]
            for source in fixture["source_hypotheses"]:
                view_rows.append({
                    "view_row_id":"VIEW-"+source["candidate_row_id"],
                    "row_no":source["row_no"],"row_status":"active",
                    "explanation_claim":source["hypothesis"],
                    "score_owner":"candidate_hypothesis","score_inherited":False,
                    "confidence_value":source["fixture_confidence_value"],
                    "score_basis_refs":[fixture["symptom_evidence_ref"]],
                    "member_registrations":[{
                        "mechanism_id":source["mechanism_id"],
                        "registration_id":source["registration_id"],
                        "revision_id":source["registration_revision_id"],
                        "registration_state":"pending",
                    }],
                    "composition_type":"single_mechanism",
                    "canonical_mechanism_id":source["mechanism_id"],
                    "alias_mechanism_ids":[],
                    "display_payload":{"label":source["candidate_row_id"]},
                })
            snapshot={
                "snapshot_id":"C1422-VIEW-OVER-CAP",
                "case_id":case_id,
                "candidate_count":len(view_rows),
                "sigma":sum(x["confidence_value"] for x in view_rows),
                "rows":view_rows,
                "source_candidate_pool_row_ids":fixture["source_candidate_row_ids"],
                "source_bench_candidate_row_ids":[],
            }
            proposed=[
                {"actor_module":"engine","event_type":"state_re_evaluated",
                 "payload":{"re_evaluation_id":"C1422-REPLAY-1","evaluation_result":"changed"}},
                {"actor_module":"engine","event_type":"candidate_view_snapshot_created",
                 "payload":snapshot},
            ]
            persisted=[]
            def recorder(actual_pool,actual_updates,actual_case):
                payload={"case_id":actual_case,"candidate_pool_generation":actual_pool,
                         "candidate_pool_state_update":actual_updates}
                digest=hashlib.sha256(json.dumps(
                    payload,ensure_ascii=False,sort_keys=True,separators=(",",":"),
                    allow_nan=False).encode("utf-8")).hexdigest()
                persisted.append(payload)
                return {
                    "artifact_ref":"host://c1422/full-candidate-pool/1",
                    "pool_payload_sha256":digest,
                    "main_candidate_row_ids":fixture["source_candidate_row_ids"],
                    "bench_candidate_row_ids":[],
                }
            result=coordinator.commit_candidate_view_snapshot(
                case_id=case_id,candidate_view_builder=lambda *_:proposed,
                capacity_conflict_recorder=recorder,idempotency_key="C1422-capacity",
            )
            self.assertEqual("candidate_capacity_conflict",result["candidate_view_status"])
            self.assertTrue(result["candidate_capacity_conflict"])
            self.assertIsNone(result["candidate_snapshot_ref"])
            self.assertEqual(6,result["main_candidate_count"])
            self.assertEqual(fixture["source_candidate_row_ids"],result["main_candidate_row_ids"])
            self.assertEqual(6,len(persisted[0]["candidate_pool_generation"]["candidate_rows"]))
            self.assertEqual([],gateway._runtime_event_store.list_events())
            with self.assertRaises(CandidateCapacityConflict):
                coordinator.build_knife_handoff(
                    state_packet_ref="host://c1422/state-packet",
                    resolve_state_packet=lambda _ref:{},
                    resolve_axis_source=lambda _identity,_axis:"",
                    resolve_knowledge_refs=lambda _identity:[],
                )

    def test_candidate_capacity_conflict_preserves_full_pool_and_blocks_knife(self):
        import hashlib
        from engine_build_coordinator import CandidateCapacityConflict
        with tempfile.TemporaryDirectory() as tmp:
            db=str(Path(tmp)/"capacity-conflict.sqlite")
            gateway=RuntimeExecutionGateway(
                run_id="CAPACITY-CONFLICT-1",signing_key=KEY,
                verifier=test_verifier,runtime_event_store=SQLiteRuntimeEventStore(db),
            )
            main_rows=[]
            for i in range(1,7):
                main_rows.append({
                    "candidate_row_id":f"POOL-{i}","seat":"main",
                    "member_registrations":[{
                        "mechanism_id":f"MECH-{i}","registration_id":f"REG-{i}"}],
                })
            pool={"stage_id":"candidate_pool_generation","main_capacity":6,
                  "candidate_rows":main_rows}
            updates={"stage_id":"candidate_pool_state_update","updates":[]}
            for stage_id in REQUIRED_BUILD_STEPS:
                gateway._contract_validated_stage_outputs[stage_id]=(
                    pool if stage_id=="candidate_pool_generation" else
                    updates if stage_id=="candidate_pool_state_update" else
                    {"stage_id":stage_id}
                )
                gateway._contract_validated_stage_output_refs[stage_id]=f"host://{stage_id}"
            coordinator=EngineBuildCoordinator(
                gateway=gateway,engine_stage_backend=lambda _request:b"{}")
            view_rows=[]
            for i in range(1,7):
                view_rows.append({
                    "view_row_id":f"VIEW-{i}","row_no":i,"row_status":"active",
                    "explanation_claim":f"complete independent explanation {i}",
                    "score_owner":"candidate_hypothesis","score_inherited":False,
                    "confidence_value":0.1,"score_basis_refs":[f"e://score/{i}"],
                    "member_registrations":[{
                        "mechanism_id":f"MECH-{i}","registration_id":f"REG-{i}",
                        "revision_id":f"REV-{i}","registration_state":"pending"}],
                    "composition_type":"single_mechanism",
                })
            snapshot={
                "snapshot_id":"VIEW-CAPACITY-6","case_id":"CASE-CAPACITY",
                "candidate_count":6,"sigma":0.6,"rows":view_rows,
                "source_candidate_pool_row_ids":[f"POOL-{i}" for i in range(1,7)],
                "source_bench_candidate_row_ids":[],
            }
            events=[
                {"actor_module":"engine","event_type":"state_re_evaluated",
                 "payload":{"re_evaluation_id":"RE-CAP-1","evaluation_result":"changed"}},
                {"actor_module":"engine","event_type":"candidate_view_snapshot_created",
                 "payload":snapshot},
            ]
            saved=[]
            def recorder(actual_pool,actual_updates,case_id):
                saved.append((case_id,actual_pool,actual_updates))
                payload={"case_id":case_id,"candidate_pool_generation":actual_pool,
                         "candidate_pool_state_update":actual_updates}
                digest=hashlib.sha256(json.dumps(
                    payload,ensure_ascii=False,sort_keys=True,separators=(",",":"),
                    allow_nan=False).encode()).hexdigest()
                return {
                    "artifact_ref":"host://capacity-conflict/full-pool/1",
                    "pool_payload_sha256":digest,
                    "main_candidate_row_ids":[f"POOL-{i}" for i in range(1,7)],
                    "bench_candidate_row_ids":[],
                }
            result=coordinator.commit_candidate_view_snapshot(
                case_id="CASE-CAPACITY",candidate_view_builder=lambda *_:events,
                capacity_conflict_recorder=recorder,idempotency_key="view-capacity",
            )
            self.assertTrue(result["candidate_capacity_conflict"])
            self.assertIsNone(result["candidate_snapshot_ref"])
            self.assertEqual(6,result["main_candidate_count"])
            self.assertEqual([f"POOL-{i}" for i in range(1,7)],result["main_candidate_row_ids"])
            self.assertEqual(6,len(saved[0][1]["candidate_rows"]))
            self.assertEqual([],gateway._runtime_event_store.list_events())
            with self.assertRaises(CandidateCapacityConflict):
                coordinator.build_knife_handoff(
                    state_packet_ref="host://state/1",
                    resolve_state_packet=lambda _ref:{},
                    resolve_axis_source=lambda _identity,_axis:"",
                    resolve_knowledge_refs=lambda _identity:[],
                )

    def test_six_candidate_view_rows_fail_without_truncation(self):
        snapshot={"snapshot_id":"CV-6","case_id":"CASE-6","candidate_count":6,"sigma":0.6,
                  "rows":[{"view_row_id":f"ROW-{i}"} for i in range(1,7)]}
        from candidate_view_contract import validate_candidate_payload
        errors=validate_candidate_payload(snapshot)
        self.assertTrue(any("main candidate rows exceed L0 |C|<=5" in x for x in errors))
        self.assertEqual(6,len(snapshot["rows"]))

if __name__=="__main__":
    unittest.main()
