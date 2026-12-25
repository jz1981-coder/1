import json
import unittest

from knife_strategy_invocation import (
    build_knife_strategy_model_request,
    invoke_knife_strategy_model,
    invoke_configured_knife_strategy_model,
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


if __name__ == "__main__":
    unittest.main()
