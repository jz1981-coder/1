import unittest
import tempfile
from pathlib import Path

from runtime_execution_gateway import RuntimeExecutionGateway, verify_receipt_chain, create_contract_gateway
from durable_stage_receipt_store import StageReceiptStoreError
from runtime_event_store import SQLiteRuntimeEventStore
from stage_contracts import make_contract_verifier
from execution_completeness import REQUIRED_BUILD_STEPS


KEY = b"test-only-secret-key-that-is-at-least-32-bytes-long"


def trusted_test_verifier(stage_id, input_bytes, output_bytes, context):
    # Synthetic verifier for gateway contract tests only. Not a production
    # semantic verifier and must never be represented as one.
    return {
        "contract_verified": True,
        "semantic_verified": True,
        "rule_refs": [f"fixture://rules/{stage_id}"],
        "evidence_refs": [f"fixture://evidence/{stage_id}"],
    }


class RuntimeGatewayTests(unittest.TestCase):
    def test_without_trusted_verifier_remains_unverified(self):
        gateway = RuntimeExecutionGateway(run_id="R1", signing_key=KEY)
        gateway.capture_stage(
            stage_id=REQUIRED_BUILD_STEPS[0], input_bytes=b"prompt",
            output_bytes=b"model response", input_ref="host://in/1",
            output_ref="host://out/1",
        )
        manifest = gateway.build_manifest()
        self.assertEqual(manifest["execution_coverage"][0]["status"], "unverified")

    def test_host_capture_receipt_is_signed_and_chain_verifies(self):
        gateway = RuntimeExecutionGateway(run_id="R2", signing_key=KEY)
        receipt = gateway.capture_stage(
            stage_id=REQUIRED_BUILD_STEPS[0], input_bytes=b"prompt",
            output_bytes=b"response", input_ref="host://in/2",
            output_ref="host://out/2",
        )
        self.assertTrue(gateway.verify_receipt(receipt))
        self.assertEqual(verify_receipt_chain([receipt], KEY), [])

    def test_receipt_tampering_is_detected(self):
        gateway = RuntimeExecutionGateway(run_id="R3", signing_key=KEY)
        receipt = gateway.capture_stage(
            stage_id=REQUIRED_BUILD_STEPS[0], input_bytes=b"prompt",
            output_bytes=b"response", input_ref="host://in/3",
            output_ref="host://out/3",
        )
        tampered = dict(receipt.body)
        tampered["output_sha256"] = "0" * 64
        from runtime_execution_gateway import Receipt
        self.assertFalse(gateway.verify_receipt(Receipt(tampered, receipt.signature)))

    def test_missing_stage_blocks_finalization_even_with_model_claims(self):
        gateway = RuntimeExecutionGateway(
            run_id="R4", signing_key=KEY, verifier=trusted_test_verifier
        )
        gateway.capture_stage(
            stage_id=REQUIRED_BUILD_STEPS[0], input_bytes=b"prompt",
            output_bytes=b"response", input_ref="host://in/4",
            output_ref="host://out/4",
        )
        errors = gateway.finalize_candidates(
            {"rows": [], "candidate_count": 0, "sigma": 0,
             "empty_result_reason": "all_routes_ruled_out",
             "finalization_evidence_ref": "fixture://final"},
            [{"route_id": "R1", "outcome": "ruled_out", "basis_ref": "fixture://basis",
              "falsification_or_exclusion_ref": "fixture://exclude"}],
            "completed",
        )
        self.assertTrue(any("required step missing" in e or "status" in e for e in errors))

    def test_verified_capture_maps_to_manifest_but_is_only_fixture(self):
        gateway = RuntimeExecutionGateway(
            run_id="R5", signing_key=KEY, verifier=trusted_test_verifier
        )
        gateway.capture_stage(
            stage_id=REQUIRED_BUILD_STEPS[0], input_bytes=b"prompt",
            output_bytes=b"response", input_ref="host://in/5",
            output_ref="host://out/5",
        )
        item = gateway.build_manifest()["execution_coverage"][0]
        self.assertEqual(item["status"], "completed")
        self.assertTrue(item["evidence_refs"])

    def test_five_step_state_model_uses_only_host_verified_input_facts(self):
        import json
        inventory = {
            "rule_refs": {
                "input_normalization": ["rule://input"],
                "five_step_model_rebuild": ["rule://five-step"],
            }
        }
        artifacts = {"rule://input", "rule://five-step", "evidence://five-step", "host://interface-requirements"}
        gateway = create_contract_gateway(
            run_id="R-STATE-1", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref: ref in artifacts,
        )
        input_bytes = b"reported high-temperature trip and shutdown"
        normalized = {
            "stage_id": "input_normalization",
            "facts": [{
                "fact_id": "F-REAL", "raw_quote": "high-temperature trip and shutdown",
                "normalized_fact": "high-temperature trip and shutdown",
                "source_ref": "evidence://five-step",
            }],
        }
        receipt = gateway.capture_stage(
            stage_id="input_normalization", input_bytes=input_bytes,
            output_bytes=json.dumps(normalized).encode(),
            input_ref="host://input/raw", output_ref="host://input/normalized",
        )
        self.assertEqual(receipt.body["contract_status"], "verified")

        substeps = [
            {"substep_id": sid, "model_statement": sid, "evidence_refs": ["evidence://five-step"]}
            for sid in (
                "equipment_boundary", "energy_and_material_flow", "control_and_signal",
                "mechanical_and_process_structure", "symptom_and_timeline",
            )
        ]
        model = {
            "input_fact_output_ref": "host://input/normalized",
            "review_scope": "run-to-trip state transition review",
            "states": [
                {"state_id": "hot_running", "state_label": "high-temperature condition before stop",
                 "status": "observed", "fact_refs": ["F-REAL"], "rationale": "captured input states high-temperature trip"},
                {"state_id": "stopped", "state_label": "stopped after trip",
                 "status": "observed", "fact_refs": ["F-REAL"], "rationale": "captured input states shutdown"},
                {"state_id": "post_stop_oil_path", "state_label": "post-stop oil migration",
                 "status": "unknown", "needed_evidence": ["post-stop oil routing", "shutoff valve sealing"],
                 "rationale": "not stated in captured symptom"},
            ],
            "transitions": [
                {"transition_id": "TRIP", "from_state_id": "hot_running", "to_state_id": "stopped",
                 "trigger": "over-temperature trip", "status": "observed", "fact_refs": ["F-REAL"],
                 "rationale": "captured input states a trip and shutdown"},
                {"transition_id": "OIL", "from_state_id": "stopped", "to_state_id": "post_stop_oil_path",
                 "trigger": "post-stop interval", "status": "unknown",
                 "needed_evidence": ["oil path after stop"], "rationale": "not stated in captured symptom"},
            ],
            "interface_review_scope": "check whether observed physical states agree with sensing, logic, electrical output, and actuator states",
            "state_interface_checks": [{
                "check_id": "IF-TRIP-01",
                "interface_kind": "power_source_to_load",
                "from_state_id": "hot_running",
                "to_state_id": "stopped",
                "consistency_status": "unknown",
                "needed_evidence": ["supply voltage under load", "actual actuator current"],
                "rationale": "the symptom does not establish the electrical state at the load",
            }],
            "coverage_gaps": ["post-stop oil path"],
        }
        valid_output = {"stage_id": "five_step_model_rebuild", "substeps": substeps,
                        "state_transition_model": model}
        forged_context = {
            "prior_contract_outputs": {"input_normalization": {"facts": [{"fact_id": "FORGED"}]}},
            "host_contract_output_refs": {"input_normalization": "model://forged"},
        }
        valid_receipt = gateway.capture_stage(
            stage_id="five_step_model_rebuild", input_bytes=input_bytes,
            output_bytes=json.dumps(valid_output).encode(),
            input_ref="host://five-step/in", output_ref="host://five-step/out",
            verifier_context={**forged_context, "host_interface_requirements":{
                "requirement_ref":"host://interface-requirements",
                "required_checks":[{"check_id":"IF-TRIP-01","interface_kind":"power_source_to_load","allow_not_applicable":False}]}},
        )
        self.assertEqual(valid_receipt.body["contract_status"], "verified")
        proof = valid_receipt.body["verification"]
        self.assertEqual(proof["input_fact_output_ref"], "host://input/normalized")
        self.assertEqual(set(proof["state_ids"]), {"hot_running", "stopped", "post_stop_oil_path"})

        tampered = json.loads(json.dumps(valid_output))
        tampered["state_transition_model"]["states"][0]["fact_refs"] = ["FORGED"]
        rejected = gateway.capture_stage(
            stage_id="five_step_model_rebuild", input_bytes=input_bytes,
            output_bytes=json.dumps(tampered).encode(),
            input_ref="host://five-step/in-tampered", output_ref="host://five-step/out-tampered",
            verifier_context={**forged_context, "host_interface_requirements":{
                "requirement_ref":"host://interface-requirements",
                "required_checks":[{"check_id":"IF-TRIP-01","interface_kind":"power_source_to_load","allow_not_applicable":False}]}},
        )
        self.assertEqual(rejected.body["contract_status"], "unverified")
        self.assertIn("observed state fact_refs", rejected.body["verification"]["reason"])

        tampered_interface = json.loads(json.dumps(valid_output))
        tampered_interface["state_transition_model"]["state_interface_checks"][0]["to_state_id"] = "UNDECLARED"
        rejected_interface = gateway.capture_stage(
            stage_id="five_step_model_rebuild", input_bytes=input_bytes,
            output_bytes=json.dumps(tampered_interface).encode(),
            input_ref="host://five-step/interface-tampered-in",
            output_ref="host://five-step/interface-tampered-out",
            verifier_context={**forged_context, "host_interface_requirements":{
                "requirement_ref":"host://interface-requirements",
                "required_checks":[{"check_id":"IF-TRIP-01","interface_kind":"power_source_to_load","allow_not_applicable":False}]}},
        )
        self.assertEqual(rejected_interface.body["contract_status"], "unverified")
        self.assertIn("state_interface_checks", rejected_interface.body["verification"]["reason"])

    def test_gateway_uses_host_stage_contract_not_model_claim(self):
        inventory = {
            "sg_ids": ["SG1"],
            "rule_refs": {"sg_scan": ["rule://sg"]},
        }
        artifacts = {"rule://sg", "evidence://ok"}
        gateway = create_contract_gateway(
            run_id="R6", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref: ref in artifacts,
        )
        import json
        valid = json.dumps({
            "stage_id": "sg_scan",
            "items": [{"item_id": "SG1", "result": "no_hit",
                       "evidence_refs": ["evidence://ok"]}],
        }).encode()
        receipt = gateway.capture_stage(
            stage_id="sg_scan", input_bytes=b"symptom",
            output_bytes=valid, input_ref="host://in/6",
            output_ref="host://out/6",
        )
        self.assertEqual(receipt.body["contract_status"], "verified")
        self.assertEqual(receipt.body["semantic_status"], "not_assessed")
        invalid = json.dumps({
            "stage_id": "sg_scan",
            "items": [{"item_id": "SG1", "result": "no_hit",
                       "evidence_refs": ["model://invented"]}],
        }).encode()
        rejected = gateway.capture_stage(
            stage_id="sg_scan", input_bytes=b"symptom",
            output_bytes=invalid, input_ref="host://in/7",
            output_ref="host://out/7",
        )
        self.assertEqual(rejected.body["contract_status"], "unverified")
        self.assertEqual(rejected.body["semantic_status"], "unverified")


    def test_gateway_chains_only_its_own_contract_validated_first_direction_pass(self):
        inventory = {
            "direction_cards": [f"D{i:02d}" for i in range(1, 15)],
            "rule_refs": {
                "direction_scan_pass_1": ["rule://pass1"],
                "direction_scan_pass_2": ["rule://pass2"],
            },
        }
        artifacts = {"rule://pass1", "rule://pass2"}
        artifacts.update(f"evidence://p1/{i:02d}" for i in range(1, 15))
        artifacts.add("evidence://p2/D02")
        gateway = create_contract_gateway(
            run_id="R7", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref: ref in artifacts,
        )
        import json
        first = {
            "stage_id": "direction_scan_pass_1",
            "items": [
                {"item_id": f"D{i:02d}",
                 "result": "hit" if i == 2 else "no_hit",
                 "evidence_refs": [f"evidence://p1/{i:02d}"]}
                for i in range(1, 15)
            ],
        }
        first_receipt = gateway.capture_stage(
            stage_id="direction_scan_pass_1", input_bytes=b"first pass prompt",
            output_bytes=json.dumps(first).encode(),
            input_ref="host://in/pass1", output_ref="host://out/pass1",
        )
        self.assertEqual(first_receipt.body["contract_status"], "verified")
        self.assertEqual(first_receipt.body["semantic_status"], "not_assessed")

        second = {
            "stage_id": "direction_scan_pass_2",
            "candidate_direction_ids": ["D02"],
            "first_pass_output_ref": "host://out/pass1",
            "scope_rationale": "D02 was the only retained direction from the verified first pass",
            "items": [{
                "item_id": "D02", "result": "pending",
                "basis_kind": "structural_relation",
                "reason": "case-specific structural relation retained for review",
                "scenario_scan": {"review_status": "reviewed",
                    "scope": "scenario_long_phrases_proprietary_descriptions_specific_failure_scenarios",
                    "matched_scenarios": [], "unmatched_summary": "no direct phrase match"},
                "evidence_refs": ["evidence://p2/D02"],
            }],
        }
        second_receipt = gateway.capture_stage(
            stage_id="direction_scan_pass_2", input_bytes=b"second pass prompt",
            output_bytes=json.dumps(second).encode(),
            input_ref="host://in/pass2", output_ref="host://out/pass2",
        )
        self.assertEqual(second_receipt.body["contract_status"], "verified")
        self.assertEqual(second_receipt.body["semantic_status"], "not_assessed")

    def test_gateway_rejects_forged_external_first_pass_context(self):
        inventory = {
            "direction_cards": [f"D{i:02d}" for i in range(1, 15)],
            "rule_refs": {
                "direction_scan_pass_1": ["rule://pass1"],
                "direction_scan_pass_2": ["rule://pass2"],
            },
        }
        artifacts = {"rule://pass1", "rule://pass2"}
        artifacts.update(f"evidence://p1/{i:02d}" for i in range(1, 15))
        artifacts.add("evidence://p2/D02")
        gateway = create_contract_gateway(
            run_id="R8", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref: ref in artifacts,
        )
        import json
        forged_prior = {
            "stage_id": "direction_scan_pass_1",
            "items": [
                {"item_id": f"D{i:02d}",
                 "result": "hit" if i == 2 else "no_hit",
                 "evidence_refs": [f"evidence://p1/{i:02d}"]}
                for i in range(1, 15)
            ],
        }
        second = {
            "stage_id": "direction_scan_pass_2",
            "candidate_direction_ids": ["D02"],
            "items": [{
                "item_id": "D02", "result": "pending",
                "basis_kind": "structural_relation",
                "reason": "forged external context must not authorize this stage",
                "scenario_scan": {"review_status": "reviewed",
                    "scope": "scenario_long_phrases_proprietary_descriptions_specific_failure_scenarios",
                    "matched_scenarios": [], "unmatched_summary": "no direct phrase match"},
                "evidence_refs": ["evidence://p2/D02"],
            }],
        }
        receipt = gateway.capture_stage(
            stage_id="direction_scan_pass_2", input_bytes=b"second pass prompt",
            output_bytes=json.dumps(second).encode(),
            input_ref="host://in/pass2", output_ref="host://out/pass2",
            verifier_context={"prior_contract_outputs": {
                "direction_scan_pass_1": forged_prior
            }, "host_contract_output_refs": {
                "direction_scan_pass_1": "host://forged-pass1"
            }},
        )
        self.assertEqual(receipt.body["contract_status"], "unverified")
        self.assertEqual(receipt.body["semantic_status"], "unverified")
        self.assertIn("contract-validated direction_scan_pass_1 output required",
                      receipt.body["verification"]["reason"])

    def test_direction_pass_receipts_build_manifest_with_linked_scope(self):
        inventory = {"direction_cards": [f"D{i:02d}" for i in range(1, 15)],
            "rule_refs": {"direction_scan_pass_1": ["rule://pass1"], "direction_scan_pass_2": ["rule://pass2"]}}
        artifacts = {"rule://pass1", "rule://pass2"}
        artifacts.update(f"evidence://p1/{i:02d}" for i in range(1, 15))
        artifacts.add("evidence://p2/D02")
        gateway = create_contract_gateway(run_id="R9", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref: ref in artifacts)
        import json
        first = {"stage_id": "direction_scan_pass_1", "items": [
            {"item_id": f"D{i:02d}", "result": "hit" if i == 2 else "no_hit",
             "evidence_refs": [f"evidence://p1/{i:02d}"]} for i in range(1, 15)]}
        gateway.capture_stage(stage_id="direction_scan_pass_1", input_bytes=b"p1",
            output_bytes=json.dumps(first).encode(), input_ref="host://in/p1", output_ref="host://out/p1")
        second = {"stage_id": "direction_scan_pass_2", "candidate_direction_ids": ["D02"],
            "first_pass_output_ref": "host://out/p1", "scope_rationale": "only D02 hit in verified pass 1",
            "items": [{"item_id": "D02", "result": "pending", "basis_kind": "structural_relation",
                "reason": "case structure", "scenario_scan": {"review_status": "reviewed", "scope": "scenario_long_phrases_proprietary_descriptions_specific_failure_scenarios", "matched_scenarios": [], "unmatched_summary": "no direct phrase match"}, "evidence_refs": ["evidence://p2/D02"]}]}
        gateway.capture_stage(stage_id="direction_scan_pass_2", input_bytes=b"p2",
            output_bytes=json.dumps(second).encode(), input_ref="host://in/p2", output_ref="host://out/p2")
        manifest = gateway.build_manifest()
        by_id = {x["step_id"]: x for x in manifest["execution_coverage"]}
        self.assertEqual(by_id["direction_scan_pass_1"]["covered_card_ids"], [f"D{i:02d}" for i in range(1, 15)])
        self.assertEqual(by_id["direction_scan_pass_2"]["status"], "unverified")
        self.assertEqual(by_id["direction_scan_pass_2"]["contract_status"], "verified")
        self.assertEqual(by_id["direction_scan_pass_2"]["candidate_direction_ids"], ["D02"])
        self.assertEqual(by_id["direction_scan_pass_2"]["first_pass_output_ref"], "host://out/p1")
        self.assertTrue(by_id["direction_scan_pass_2"]["scope_rationale"])

    def test_gateway_contract_checks_morphology_not_triggered_receipt(self):
        inventory = {"morphology_hook_ids": ["M1"], "rule_refs": {"morphology_scan": ["rule://morphology"]}}
        artifacts = {"rule://morphology", "evidence://morphology", "host://trigger-check"}
        gateway = create_contract_gateway(run_id="R10", signing_key=KEY, inventory=inventory,
            artifact_exists=lambda ref: ref in artifacts)
        import json
        output = {"stage_id": "morphology_scan", "status": "not_triggered",
            "trigger_evaluation_ref": "host://trigger-check",
            "rationale": "no qualifying morphology trigger in captured facts",
            "evidence_refs": ["evidence://morphology"]}
        receipt = gateway.capture_stage(stage_id="morphology_scan", input_bytes=b"facts",
            output_bytes=json.dumps(output).encode(), input_ref="host://in/morphology",
            output_ref="host://out/morphology")
        self.assertEqual(receipt.body["contract_status"], "verified")
        self.assertEqual(receipt.body["semantic_status"], "not_assessed")
        row = {x["step_id"]: x for x in gateway.build_manifest()["execution_coverage"]}["morphology_scan"]
        self.assertEqual(row["status"], "unverified")
        self.assertEqual(row["contract_status"], "verified")
        self.assertEqual(row["trigger_evaluation_ref"], "host://trigger-check")

    def test_semantic_verifier_cannot_promote_stage_without_contract_validation(self):
        def invalid_semantic_verifier(stage_id, input_bytes, output_bytes, context):
            return {"contract_verified": False, "semantic_verified": True,
                    "semantic_assessment": "attempted", "reason": "contract missing"}
        gateway = RuntimeExecutionGateway(run_id="R11", signing_key=KEY,
                                          verifier=invalid_semantic_verifier)
        receipt = gateway.capture_stage(
            stage_id=REQUIRED_BUILD_STEPS[0], input_bytes=b"prompt",
            output_bytes=b"response", input_ref="host://in/11",
            output_ref="host://out/11",
        )
        self.assertEqual(receipt.body["contract_status"], "unverified")
        self.assertEqual(receipt.body["semantic_status"], "unverified")
        row = gateway.build_manifest()["execution_coverage"][0]
        self.assertEqual(row["status"], "unverified")

    def test_formal_registration_is_host_only_and_fails_closed_without_store(self):
        gateway = RuntimeExecutionGateway(run_id="R-FORMAL-1", signing_key=KEY)
        with self.assertRaises(RuntimeError):
            gateway.register_formal_identity(
                case_id="CASE-01", claim_id="CL-01", idempotency_key="idem-1",
                input_ref="host://registration/input",
            )

    def test_host_registration_passes_exact_claim_and_captures_store_receipt(self):
        from types import SimpleNamespace
        import json

        class Store:
            def __init__(self):
                self.kwargs = None
            def register(self, **kwargs):
                self.kwargs = kwargs
                return SimpleNamespace(
                    receipt_id="REG-HOST-1", idempotency_key=kwargs["idempotency_key"],
                    request_digest="a" * 64, action="created",
                    mechanism_id="MECH-HOST-1", registration_id="REGI-HOST-1",
                    claim_id=kwargs["claim_id"],
                    claim_revision_id="CL-02-R3",
                    case_id=kwargs["case_id"],
                    registration_revision_id="REG-REV-1",
                    registration_created=True,
                    resolution_artifact_ref=kwargs["resolution_artifact_ref"],
                    created_at="2026-12-06T00:00:00+00:00",
                )

        store = Store()
        gateway = RuntimeExecutionGateway(
            run_id="R-FORMAL-3", signing_key=KEY,
            verifier=trusted_test_verifier, registration_store=store,
        )
        e8 = {"stage_id": "identity_resolution", "decisions": [{
            "claim_id": "CL-02", "claim_revision_id": "CL-02-R3",
            "status": "create_new",
        }]}
        gateway.capture_stage(
            stage_id="identity_resolution", input_bytes=b"E8 prompt",
            output_bytes=json.dumps(e8).encode(),
            input_ref="host://e8/input", output_ref="host://e8/output",
        )
        receipt = gateway.register_formal_identity(
            case_id="CASE-01", claim_id="CL-02", idempotency_key="idem-CL-02",
            input_ref="host://formal/input",
        )
        self.assertEqual(store.kwargs["claim_id"], "CL-02")
        self.assertEqual(store.kwargs["case_id"], "CASE-01")
        self.assertEqual(store.kwargs["resolution_artifact_ref"], "host://e8/output")
        self.assertEqual(receipt.body["stage_id"], "formal_registration")
        self.assertEqual(receipt.body["contract_status"], "verified")

    def test_gateway_persists_new_case_registration_into_runtime_event_stream(self):
        import json
        from types import SimpleNamespace
        from runtime_event_store import SQLiteRuntimeEventStore
        from lifecycle_materializer import IdentityLifecycleMaterializer

        with tempfile.TemporaryDirectory() as tmp:
            class Store:
                path = str(Path(tmp) / "gateway.sqlite")
                def list_receipts(self):
                    return []
                def register(self, **kwargs):
                    return SimpleNamespace(
                        receipt_id="REG-HOST-CASE-1",
                        idempotency_key=kwargs["idempotency_key"],
                        request_digest="b" * 64,
                        action="created",
                        mechanism_id="MECH-CASE-1",
                        registration_id="REGI-CASE-1",
                        registration_revision_id="REV-CASE-1",
                        registration_created=True,
                        case_id=kwargs["case_id"],
                        claim_id=kwargs["claim_id"],
                        claim_revision_id="CL-CASE-1-R1",
                        resolution_artifact_ref=kwargs["resolution_artifact_ref"],
                        created_at="2026-12-06T00:00:00+00:00",
                    )

            gateway = RuntimeExecutionGateway(
                run_id="R-CASE-1", signing_key=KEY,
                verifier=trusted_test_verifier, registration_store=Store(),
            )
            e8 = {"stage_id": "identity_resolution", "decisions": [{
                "claim_id": "CL-CASE-1", "claim_revision_id": "CL-CASE-1-R1",
                "status": "create_new",
            }]}
            gateway.capture_stage(
                stage_id="identity_resolution", input_bytes=b"E8 prompt",
                output_bytes=json.dumps(e8).encode(),
                input_ref="host://e8/case-input", output_ref="host://e8/case-output",
            )
            gateway.register_formal_identity(
                case_id="CASE-1", claim_id="CL-CASE-1",
                idempotency_key="idem-case-1", input_ref="host://formal/case-input",
            )
            events = SQLiteRuntimeEventStore(Store.path).list_events()
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["event_type"], "registration_created")
            self.assertEqual(events[0]["payload"]["case_id"], "CASE-1")
            self.assertEqual(events[0]["identity_snapshot"]["revision_id"], "REV-CASE-1")
            projected = IdentityLifecycleMaterializer(Store.path).get_case("CASE-1")
            self.assertEqual(projected["registrations"]["REGI-CASE-1"]["state"], "pending")

    def test_gateway_restart_repairs_registration_commit_without_event_append(self):
        from types import SimpleNamespace
        from runtime_event_store import SQLiteRuntimeEventStore
        from lifecycle_materializer import IdentityLifecycleMaterializer

        with tempfile.TemporaryDirectory() as tmp:
            class Store:
                path = str(Path(tmp) / "recovery.sqlite")
                def list_receipts(self):
                    return [SimpleNamespace(
                        receipt_id="RCPT-RECOVERY",
                        idempotency_key="register-before-crash",
                        request_digest="c" * 64,
                        action="created",
                        mechanism_id="MECH-RECOVERY",
                        registration_id="REGI-RECOVERY",
                        registration_revision_id="REV-RECOVERY",
                        registration_created=True,
                        case_id="CASE-RECOVERY",
                        claim_id="CLAIM-RECOVERY",
                        claim_revision_id="CLAIM-REV-1",
                        resolution_artifact_ref="host://e8/recovery",
                        created_at="2026-12-06T00:00:00+00:00",
                    )]

            gateway = RuntimeExecutionGateway(
                run_id="R-RECOVERY", signing_key=KEY,
                verifier=trusted_test_verifier, registration_store=Store(),
            )
            events = SQLiteRuntimeEventStore(Store.path).list_events()
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["payload"]["registration_id"], "REGI-RECOVERY")
            projection = IdentityLifecycleMaterializer(Store.path).get_case("CASE-RECOVERY")
            self.assertEqual(projection["registrations"]["REGI-RECOVERY"]["state"], "pending")

            # A second restart must be idempotent and must not duplicate the event.
            RuntimeExecutionGateway(
                run_id="R-RECOVERY-2", signing_key=KEY,
                verifier=trusted_test_verifier, registration_store=Store(),
            )
            self.assertEqual(len(SQLiteRuntimeEventStore(Store.path).list_events()), 1)

    def test_formal_registration_requires_same_run_host_validated_e8(self):
        class Store:
            def register(self, **kwargs):
                raise AssertionError("store must not be called before E8 validation")
        gateway = RuntimeExecutionGateway(
            run_id="R-FORMAL-2", signing_key=KEY, registration_store=Store()
        )
        with self.assertRaises(RuntimeError):
            gateway.register_formal_identity(
                case_id="CASE-01", claim_id="CL-01", idempotency_key="idem-1",
                input_ref="host://registration/input",
            )


    def test_stage_receipts_and_verified_context_survive_gateway_restart(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "host-runtime.sqlite")
            store = SQLiteRuntimeEventStore(db_path)
            inventory = {"rule_refs": {"input_normalization": ["rule://input-normalization"]}}
            artifacts = {"rule://input-normalization", "evidence://fact-1"}
            verifier = make_contract_verifier(
                inventory=inventory, artifact_exists=lambda ref: ref in artifacts
            )
            output = {
                "stage_id": "input_normalization",
                "facts": [{
                    "fact_id": "F-1", "raw_quote": "pump shakes",
                    "normalized_fact": "reported pump vibration",
                    "source_ref": "evidence://fact-1",
                }],
            }
            raw_input = b"operator reports: pump shakes"
            encoded_output = json.dumps(output, ensure_ascii=False).encode("utf-8")
            first = RuntimeExecutionGateway(
                run_id="PERSIST-RUN-1", signing_key=KEY, verifier=verifier,
                runtime_event_store=store,
            )
            receipt = first.capture_stage(
                stage_id="input_normalization", input_bytes=raw_input,
                output_bytes=encoded_output, input_ref="host://raw/input-1",
                output_ref="host://normalized/input-1",
            )
            self.assertEqual(receipt.body["contract_status"], "verified")
            self.assertEqual(first._sequence, 1)
            self.assertEqual(len(first._contract_validated_stage_outputs), 1)

            restarted = RuntimeExecutionGateway(
                run_id="PERSIST-RUN-1", signing_key=KEY, verifier=verifier,
                runtime_event_store=SQLiteRuntimeEventStore(db_path),
            )
            self.assertEqual(restarted._sequence, 1)
            self.assertEqual(len(restarted._receipts), 1)
            self.assertEqual(restarted._contract_validated_stage_outputs["input_normalization"], output)
            self.assertEqual(
                restarted._contract_validated_stage_output_refs["input_normalization"],
                "host://normalized/input-1",
            )
            self.assertEqual(
                restarted.build_manifest()["execution_coverage"][0]["status"],
                "unverified",
            )
            second = restarted.capture_stage(
                stage_id="input_normalization", input_bytes=raw_input,
                output_bytes=encoded_output, input_ref="host://raw/input-2",
                output_ref="host://normalized/input-2",
            )
            self.assertEqual(second.body["sequence"], 2)
            self.assertEqual(len(restarted._receipts), 2)
            self.assertEqual([], restarted._execution_receipt_store.verify_run("PERSIST-RUN-1"))

    def test_durable_stage_receipt_corruption_fails_closed(self):
        import sqlite3
        import json
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "host-runtime.sqlite")
            store = SQLiteRuntimeEventStore(db_path)
            gateway = RuntimeExecutionGateway(
                run_id="PERSIST-RUN-2", signing_key=KEY,
                verifier=trusted_test_verifier, runtime_event_store=store,
            )
            gateway.capture_stage(
                stage_id="input_normalization", input_bytes=b"prompt",
                output_bytes=json.dumps({"stage_id": "input_normalization"}).encode(),
                input_ref="host://raw/corrupt", output_ref="host://out/corrupt",
            )
            with sqlite3.connect(db_path) as db:
                db.execute("DROP TRIGGER runtime_stage_receipt_no_update")
                db.execute(
                    "UPDATE runtime_stage_receipt SET output_bytes=? WHERE run_id=?",
                    (b'{"stage_id":"tampered"}', "PERSIST-RUN-2"),
                )
            with self.assertRaises(StageReceiptStoreError):
                RuntimeExecutionGateway(
                    run_id="PERSIST-RUN-2", signing_key=KEY,
                    verifier=trusted_test_verifier,
                    runtime_event_store=SQLiteRuntimeEventStore(db_path),
                )

    def test_rerunning_earlier_stage_invalidates_stale_downstream_manifest_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "host-runtime.sqlite")
            gateway = RuntimeExecutionGateway(
                run_id="INVALIDATE-DOWNSTREAM-1", signing_key=KEY,
                verifier=trusted_test_verifier,
                runtime_event_store=SQLiteRuntimeEventStore(db_path),
            )
            gateway.capture_stage(
                stage_id="input_normalization", input_bytes=b"initial symptom",
                output_bytes=b'{"stage_id":"input_normalization"}',
                input_ref="host://input/first", output_ref="host://output/first",
            )
            gateway.capture_stage(
                stage_id="five_step_model_rebuild", input_bytes=b"model first",
                output_bytes=b'{"stage_id":"five_step_model_rebuild"}',
                input_ref="host://model/first", output_ref="host://model/first-out",
            )
            before = {
                item["step_id"]: item
                for item in gateway.build_manifest()["execution_coverage"]
            }
            self.assertEqual(before["five_step_model_rebuild"]["status"], "completed")

            gateway.capture_stage(
                stage_id="input_normalization", input_bytes=b"corrected symptom",
                output_bytes=b'{"stage_id":"input_normalization","revision":2}',
                input_ref="host://input/second", output_ref="host://output/second",
            )
            after = {
                item["step_id"]: item
                for item in gateway.build_manifest()["execution_coverage"]
            }
            self.assertEqual(after["input_normalization"]["status"], "completed")
            self.assertEqual(after["input_normalization"]["output_ref"], "host://output/second")
            self.assertEqual(after["five_step_model_rebuild"]["status"], "not_started")

            gateway.capture_stage(
                stage_id="five_step_model_rebuild", input_bytes=b"model rerun",
                output_bytes=b'{"stage_id":"five_step_model_rebuild","revision":2}',
                input_ref="host://model/second", output_ref="host://model/second-out",
            )
            final = {
                item["step_id"]: item
                for item in gateway.build_manifest()["execution_coverage"]
            }
            self.assertEqual(final["five_step_model_rebuild"]["status"], "completed")
            self.assertEqual(final["five_step_model_rebuild"]["output_ref"], "host://model/second-out")

    def test_formal_registration_stage_receipt_rehydrates_event_refs_after_restart(self):
        import json
        from formal_registration_store import SQLiteRegistrationStore

        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "host-runtime.sqlite")
            resolution_ref = "host://same-run/identity-resolution"
            projection = {
                "causal_subject": "relay coil",
                "causal_process": "intermittent winding open circuit",
                "operating_preconditions": ["relay energized"],
                "result_boundary": "relay releases",
                "falsifiable_axis": ["winding continuity"],
                "counterfactual_prediction": "continuous winding continuity falsifies the claim",
            }
            resolution = {
                "host_verified": True,
                "resolution_artifact_ref": resolution_ref,
                "decision": {
                    "claim_id": "CL-1", "claim_revision_id": "CL-1-R1",
                    "status": "create_new",
                },
                "claim": {
                    "claim_id": "CL-1", "claim_revision_id": "CL-1-R1",
                    "definition_projection": projection,
                },
            }
            def resolver(ref, claim_id=None):
                if ref != resolution_ref or (claim_id is not None and claim_id != "CL-1"):
                    return {"host_verified": False}
                return resolution

            from formal_registration_store import SQLiteRegistrationStore
            store = SQLiteRegistrationStore(db_path, resolver)
            first = RuntimeExecutionGateway(
                run_id="REGISTRATION-RESTORE-1", signing_key=KEY,
                verifier=trusted_test_verifier, registration_store=store,
            )
            identity_output = {
                "stage_id": "identity_resolution",
                "decisions": [{
                    "claim_id": "CL-1", "claim_revision_id": "CL-1-R1",
                    "status": "create_new",
                }],
            }
            first.capture_stage(
                stage_id="identity_resolution",
                input_bytes=b"identity resolution request",
                output_bytes=json.dumps(identity_output).encode("utf-8"),
                input_ref="host://identity/input",
                output_ref=resolution_ref,
            )
            registration_stage = first.register_formal_identity(
                case_id="CASE-REG-1", claim_id="CL-1",
                idempotency_key="register-claim-CL-1",
                input_ref="host://registration/action",
            )
            self.assertEqual(registration_stage.body["contract_status"], "verified")
            matching_receipts = [
                item for item in first._host_registration_receipts.values()
                if item.get("claim_id") == "CL-1"
                and item.get("resolution_artifact_ref") == resolution_ref
            ]
            self.assertEqual(len(matching_receipts), 1)
            original_receipt = matching_receipts[0]
            self.assertIn("identity_event_ref", original_receipt)
            self.assertIn("runtime_event_ref", original_receipt)

            restarted = RuntimeExecutionGateway(
                run_id="REGISTRATION-RESTORE-1", signing_key=KEY,
                verifier=trusted_test_verifier,
                registration_store=SQLiteRegistrationStore(db_path, resolver),
            )
            restored = restarted._contract_validated_stage_outputs["formal_registration"]
            restored_receipt = restored["registrations"][0]
            host_receipt = restarted._host_registration_receipts[restored_receipt["receipt_id"]]
            self.assertEqual(restored_receipt, host_receipt)
            self.assertEqual(
                restored_receipt["identity_event_ref"],
                original_receipt["identity_event_ref"],
            )
            self.assertEqual(
                restored_receipt["runtime_event_ref"],
                original_receipt["runtime_event_ref"],
            )
            self.assertEqual(restored["identity_resolution_output_ref"], resolution_ref)

    def test_durable_stage_receipts_are_bound_to_the_host_signing_key(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "host-runtime.sqlite")
            store = SQLiteRuntimeEventStore(db_path)
            gateway = RuntimeExecutionGateway(
                run_id="PERSIST-RUN-3", signing_key=KEY,
                verifier=trusted_test_verifier, runtime_event_store=store,
            )
            gateway.capture_stage(
                stage_id="input_normalization", input_bytes=b"prompt",
                output_bytes=json.dumps({"stage_id": "input_normalization"}).encode(),
                input_ref="host://raw/key", output_ref="host://out/key",
            )
            with self.assertRaises(StageReceiptStoreError):
                RuntimeExecutionGateway(
                    run_id="PERSIST-RUN-3",
                    signing_key=b"different-key-that-is-also-at-least-32-bytes-long",
                    verifier=trusted_test_verifier,
                    runtime_event_store=SQLiteRuntimeEventStore(db_path),
                )

if __name__ == "__main__":
    unittest.main()
