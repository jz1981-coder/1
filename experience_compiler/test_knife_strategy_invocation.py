import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from engine_runtime.engine_authority_store import EngineAuthorityStore
from test_knife_runtime_entry import packet as runtime_packet

from knife_strategy_invocation import (
    build_knife_strategy_model_request,
    invoke_knife_strategy_model,
    invoke_configured_knife_strategy_model,
    execute_knife_strategy,
    execute_knife_strategy_from_engine_authority,
    validate_knife_strategy_model_response,
)


class KnifeStrategyInvocationTests(unittest.TestCase):
    def setUp(self):
        self.prompt = "Knife executor instructions\\n\\n" + json.dumps({
            "executor_contract": {"contract_version": "test"},
            "response_requirements": {"required_response_shape": ["strategy_reasoning"]},
        })

    def test_request_matches_configured_provider_adapter_contract(self):
        request = build_knife_strategy_model_request(self.prompt)
        self.assertEqual(request["status"], "ready_for_model")
        self.assertEqual(len(request["request_id"]), 64)
        self.assertEqual(request["input_payload"]["knife_executor_prompt"], self.prompt)
        self.assertIn("strategy_reasoning", request["response_contract"]["success_shape"])

    def test_empty_non_json_and_oversized_prompts_fail_closed(self):
        for value in ("", "not-json"):
            with self.assertRaises(ValueError):
                build_knife_strategy_model_request(value)
        with self.assertRaisesRegex(ValueError, "900 KB"):
            build_knife_strategy_model_request("{" + (" " * 900_001) + "}")

    def test_valid_response_is_returned_as_strategy_reasoning(self):
        def adapter(request):
            self.assertEqual(request["status"], "ready_for_model")
            return json.dumps({"strategy_reasoning": {"information_requests": []}})
        result = invoke_knife_strategy_model(self.prompt, adapter)
        self.assertEqual(result["status"], "validated")
        self.assertEqual(result["strategy_reasoning"], {"information_requests": []})
        self.assertEqual(result["provider_invocation"], "adapter_called")
        self.assertEqual(result["provenance"]["validation_scope"], "response_envelope_only")

    def test_invalid_json_and_missing_strategy_are_rejected(self):
        digest = build_knife_strategy_model_request(self.prompt)["request_id"]
        self.assertEqual(
            validate_knife_strategy_model_response("not-json", digest)["status"],
            "rejected",
        )
        self.assertEqual(
            validate_knife_strategy_model_response({"other": {}}, digest)["status"],
            "rejected",
        )

    def test_answer_bearing_fields_are_rejected(self):
        digest = build_knife_strategy_model_request(self.prompt)["request_id"]
        result = validate_knife_strategy_model_response(
            {"strategy_reasoning": {"information_requests": [], "answer_key": "hidden"}},
            digest,
        )
        self.assertEqual(result["status"], "rejected")

    def test_configured_provider_selection_fails_closed_without_provider(self):
        with self.assertRaisesRegex(ValueError, "ENGINE_MODEL_PROVIDER"):
            invoke_configured_knife_strategy_model(self.prompt, environ={})
        with self.assertRaisesRegex(ValueError, "unsupported ENGINE_MODEL_PROVIDER"):
            invoke_configured_knife_strategy_model(self.prompt, environ={"ENGINE_MODEL_PROVIDER": "unknown"})

    def test_adapter_errors_are_not_hidden(self):
        def adapter(_request):
            raise RuntimeError("provider unavailable")
        with self.assertRaisesRegex(RuntimeError, "provider unavailable"):
            invoke_knife_strategy_model(self.prompt, adapter)


    def test_model_response_is_handed_to_knife_assembler_with_matching_snapshot(self):
        prompt_payload = {
            "snapshot_id": "P95-C1348-R0",
            "engine_snapshot": {"snapshot_id": "P95-C1348-R0", "case_id": "C1348"},
            "response_requirements": {},
        }
        prompt = "Knife instructions\\n" + json.dumps(prompt_payload)
        engine_packet = {
            "owner": "Engine",
            "case_id": "C1348",
            "run_id": "RUN-C1348",
            "state_version": 1,
            "state_sequence": 1,
            "engine_mechanism_ids": [],
            "candidate_views": {"snapshot_id": "P95-C1348-R0"},
            "mechanism_identity_snapshots": [],
            "mechanism_predictions": [],
            "experiences": [],
            "actions": [],
        }
        response = {"strategy_reasoning": {"information_requests": []}}
        with patch("knife_runtime_entry.assemble_action_pool") as assemble:
            assemble.return_value = {"status": "assembled", "selection_state": "NOT_SELECTED"}
            result = execute_knife_strategy(prompt, engine_packet, lambda _request: response)
        self.assertEqual(result["status"], "model_strategy_handed_to_knife")
        self.assertEqual(result["knife_assembly"]["status"], "assembled")
        self.assertEqual(assemble.call_args.args[0]["strategy_reasoning"], response["strategy_reasoning"])
        self.assertNotIn("strategy_reasoning", engine_packet)

    def test_incomplete_engine_packet_is_rejected_before_model_call(self):
        prompt = "Knife instructions\\n" + json.dumps({
            "engine_snapshot": {"snapshot_id": "P95-C1348-R0", "case_id": "C1348"},
        })
        packet = {
            "case_id": "C1348",
            "candidate_views": {"snapshot_id": "P95-C1348-R0"},
        }
        called = []
        result = execute_knife_strategy(prompt, packet, lambda request: called.append(request))
        self.assertEqual(result["status"], "engine_packet_incomplete")
        self.assertIn("owner", result["errors"][0])
        self.assertEqual(called, [])


    def test_authority_store_state_reaches_real_knife_assembler_without_mock(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = runtime_packet()
            installed = store.install_initial_state(packet)
            self.assertEqual(installed["status"], "installed")
            prompt = "Knife instructions\\n" + json.dumps({
                "engine_snapshot": {"snapshot_id": "SNAP-1", "case_id": "RT-01"},
            })
            calls = []
            result = execute_knife_strategy_from_engine_authority(
                prompt, store, "RT-01", "RUN-01",
                lambda request: calls.append(request) or {
                    "strategy_reasoning": {"information_requests": []}
                },
            )
            self.assertEqual(len(calls), 1)
            self.assertEqual(result["status"], "model_strategy_handed_to_knife")
            self.assertEqual(result["knife_assembly"]["status"], "assembled")
            self.assertEqual(
                result["knife_assembly"]["selection_state"],
                "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT",
            )
            self.assertEqual(
                result["knife_assembly"]["plan"]["strategy_evaluation"]["status"],
                "blocked",
            )

    def test_authority_store_missing_state_fails_before_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            calls = []
            result = execute_knife_strategy_from_engine_authority(
                "not used", store, "MISSING", "RUN-MISSING",
                lambda request: calls.append(request),
            )
            self.assertEqual(result["status"], "engine_state_not_found")
            self.assertEqual(calls, [])

    def test_authority_store_snapshot_mismatch_fails_before_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            store.install_initial_state(runtime_packet())
            prompt = "Knife instructions\\n" + json.dumps({
                "engine_snapshot": {"snapshot_id": "STALE-SNAPSHOT", "case_id": "RT-01"},
            })
            calls = []
            result = execute_knife_strategy_from_engine_authority(
                prompt, store, "RT-01", "RUN-01",
                lambda request: calls.append(request),
            )
            self.assertEqual(result["status"], "rejected")
            self.assertEqual(calls, [])


    def test_incomplete_candidate_snapshot_is_rejected_before_model_call(self):
        packet = runtime_packet()
        packet["candidate_views"] = {"snapshot_id": "SNAP-1", "rows": []}
        prompt = "Knife instructions\\n" + json.dumps({
            "engine_snapshot": {"snapshot_id": "SNAP-1", "case_id": "RT-01"},
        })
        calls = []
        result = execute_knife_strategy(
            prompt, packet, lambda request: calls.append(request)
        )
        self.assertEqual(result["status"], "engine_packet_invalid")
        self.assertTrue(any("candidate_views.candidate_count" in error for error in result["errors"]))
        self.assertEqual(calls, [])

    def test_handoff_rejects_stale_snapshot_or_preinjected_strategy(self):
        prompt = "Knife instructions\\n" + json.dumps({
            "snapshot_id": "P95-C1348-R0",
            "engine_snapshot": {"snapshot_id": "P95-C1348-R0", "case_id": "C1348"},
        })
        packet = {"case_id": "C1348", "candidate_views": {"snapshot_id": "P95-C1348-R1"}}
        result = execute_knife_strategy(prompt, packet, lambda _request: {})
        self.assertEqual(result["status"], "rejected")
        self.assertIn("snapshot_id", result["errors"][0])
        packet["strategy_reasoning"] = {"information_requests": []}
        result = execute_knife_strategy(prompt, packet, lambda _request: {})
        self.assertEqual(result["status"], "rejected")
        self.assertIn("caller-supplied", result["errors"][0])

    def test_assembler_rejection_is_not_reported_as_successful_handoff(self):
        prompt = "Knife instructions\\n" + json.dumps({
            "engine_snapshot": {"snapshot_id": "P95-C1348-R0", "case_id": "C1348"},
        })
        packet = {
            "owner": "Engine", "case_id": "C1348", "run_id": "RUN-C1348",
            "state_version": 1, "state_sequence": 1, "engine_mechanism_ids": [],
            "candidate_views": {"snapshot_id": "P95-C1348-R0"},
            "mechanism_identity_snapshots": [], "mechanism_predictions": [],
            "experiences": [], "actions": [],
        }
        with patch("knife_runtime_entry.assemble_action_pool") as assemble:
            assemble.return_value = {"status": "error", "errors": ["fixture rejected"]}
            result = execute_knife_strategy(
                prompt, packet, lambda _request: {"strategy_reasoning": {"information_requests": []}}
            )
        self.assertEqual(result["status"], "knife_assembly_rejected")
        self.assertEqual(result["knife_assembly"]["status"], "error")

    def test_handoff_rejects_model_envelope_before_runtime(self):
        prompt = "Knife instructions\\n" + json.dumps({
            "snapshot_id": "P95-C1348-R0",
            "engine_snapshot": {"snapshot_id": "P95-C1348-R0", "case_id": "C1348"},
        })
        packet = {
            "owner": "Engine", "case_id": "C1348", "run_id": "RUN-C1348",
            "state_version": 1, "state_sequence": 1, "engine_mechanism_ids": [],
            "candidate_views": {"snapshot_id": "P95-C1348-R0"},
            "mechanism_identity_snapshots": [], "mechanism_predictions": [],
            "experiences": [], "actions": [],
        }
        with patch("knife_runtime_entry.assemble_action_pool") as assemble:
            result = execute_knife_strategy(prompt, packet, lambda _request: {"unexpected": {}})
        self.assertEqual(result["status"], "model_response_rejected")
        assemble.assert_not_called()


if __name__ == "__main__":
    unittest.main()
