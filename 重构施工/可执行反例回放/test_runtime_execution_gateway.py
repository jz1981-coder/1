import unittest

from runtime_execution_gateway import RuntimeExecutionGateway, verify_receipt_chain, create_contract_gateway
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

if __name__ == "__main__":
    unittest.main()
