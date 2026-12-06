import unittest

from runtime_execution_gateway import RuntimeExecutionGateway, verify_receipt_chain
from execution_completeness import REQUIRED_BUILD_STEPS


KEY = b"test-only-secret-key-that-is-at-least-32-bytes-long"


def trusted_test_verifier(stage_id, input_bytes, output_bytes, context):
    # Synthetic verifier for gateway contract tests only. Not a production
    # semantic verifier and must never be represented as one.
    return {
        "verified": True,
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


if __name__ == "__main__":
    unittest.main()
