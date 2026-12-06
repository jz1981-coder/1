from __future__ import annotations
import json, tempfile, unittest
from pathlib import Path
from engine_build_coordinator import EngineBuildCoordinator, EngineBuildError, EngineStageOrderError, EngineStageRejected
from runtime_execution_gateway import create_contract_gateway
from runtime_event_store import SQLiteRuntimeEventStore

KEY=b"engine-build-test-signing-key-at-least-32-bytes"

class EngineBuildCoordinatorTests(unittest.TestCase):
    def _gateway(self, tmp):
        artifacts={"rule://input","rule://five-step","evidence://pump-vibration","evidence://five-step"}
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
            coordinator=EngineBuildCoordinator(gateway=gateway,engine_stage_backend=backend)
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

    def test_six_candidate_view_rows_fail_without_truncation(self):
        snapshot={"snapshot_id":"CV-6","case_id":"CASE-6","candidate_count":6,"sigma":0.6,
                  "rows":[{"view_row_id":f"ROW-{i}"} for i in range(1,7)]}
        from candidate_view_contract import validate_candidate_payload
        errors=validate_candidate_payload(snapshot)
        self.assertTrue(any("main candidate rows exceed L0 |C|<=5" in x for x in errors))
        self.assertEqual(6,len(snapshot["rows"]))

if __name__=="__main__":
    unittest.main()
