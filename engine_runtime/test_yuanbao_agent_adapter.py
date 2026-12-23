import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from engine_runtime.yuanbao_agent_adapter import (
    ENDPOINT,
    PROVIDER_ID,
    YuanbaoSearchAgentAdapter,
)


class FakeResponse:
    status = 200

    def __init__(self, payload, headers=None):
        self.payload = payload
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def sample_request():
    return {
        "status": "ready_for_model",
        "request_id": "engine-req-456",
        "system_prompt": "Generate 2-6 competing physical hypotheses; do not state a final root cause.",
        "input_payload": {
            "equipment_context": {"asset_type": "pump"},
            "engine_facts": [{"fact_id": "F1", "statement": "pump flow is low"}],
        },
    }


class YuanbaoAgentAdapterTests(unittest.TestCase):
    def test_missing_credentials_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "YUANBAO_AGENT_API_KEY"):
            YuanbaoSearchAgentAdapter(api_key="", agent_id="agent")
        with self.assertRaisesRegex(ValueError, "YUANBAO_AGENT_ID"):
            YuanbaoSearchAgentAdapter(api_key="key", agent_id="")

    def test_configuration_values_are_validated(self):
        with self.assertRaisesRegex(ValueError, "thinking"):
            YuanbaoSearchAgentAdapter(api_key="key", agent_id="agent", thinking="maybe")
        with self.assertRaisesRegex(ValueError, "search_mode"):
            YuanbaoSearchAgentAdapter(api_key="key", agent_id="agent", search_mode="off")

    def test_request_uses_documented_endpoint_headers_and_nonstreaming_body(self):
        payload = {
            "id": "chatcmpl-engine-req-456",
            "model": "hunyuan-turbos-latest",
            "choices": [{
                "message": {
                    "role": "assistant",
                    "content": json.dumps({"status": "insufficient_evidence", "reason": "Need load-state readings"}),
                    "references": [],
                },
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
            "timing": {"total_ms": 800},
        }
        with tempfile.TemporaryDirectory() as directory:
            audit_path = Path(directory) / "audit.jsonl"
            adapter = YuanbaoSearchAgentAdapter(
                api_key="secret-api-key", agent_id="agent-123",
                audit_path=str(audit_path), thinking="enabled",
            )
            with patch("engine_runtime.yuanbao_agent_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(
                           json.dumps(payload).encode("utf-8"),
                           {"X-Request-Id": "provider-req", "X-Trace-Id": "trace-789"},
                       )) as mocked:
                result = adapter(sample_request())
            self.assertIn("insufficient_evidence", result)
            request = mocked.call_args.args[0]
            self.assertEqual(request.full_url, ENDPOINT)
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(request.get_header("X-agent-id"), "agent-123")
            self.assertEqual(request.get_header("Authorization"), "Bearer secret-api-key")
            body = json.loads(request.data.decode("utf-8"))
            self.assertFalse(body["stream"])
            self.assertEqual(body["thinking"], {"type": "enabled"})
            self.assertEqual(body["citation"], {"enabled": False})
            self.assertEqual(body["messages"][0]["role"], "user")
            self.assertIn("ENGINE CONTROL INSTRUCTIONS", body["messages"][0]["content"])
            self.assertIn('"asset_type":"pump"', body["messages"][0]["content"])
            record = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(record["provider_id"], PROVIDER_ID)
            self.assertEqual(record["model_id"], "hunyuan-turbos-latest")
            self.assertEqual(record["provider_request_id"], "provider-req")
            self.assertEqual(record["trace_id"], "trace-789")
            self.assertEqual(record["usage"]["total_tokens"], 120)
            self.assertEqual(record["outcome"], "response_received")
            self.assertNotIn("secret-api-key", audit_path.read_text(encoding="utf-8"))
            self.assertNotIn("Need load-state readings", audit_path.read_text(encoding="utf-8"))

    def test_optional_search_mode_is_explicit(self):
        adapter = YuanbaoSearchAgentAdapter(
            api_key="key", agent_id="agent", search_mode="force",
            audit_path=tempfile.mktemp(),
        )
        with patch("engine_runtime.yuanbao_agent_adapter.urllib.request.urlopen",
                   return_value=FakeResponse(
                       b'{"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}]}'
                   )) as mocked:
            adapter(sample_request())
        body = json.loads(mocked.call_args.args[0].data.decode("utf-8"))
        self.assertEqual(body["web_search_options"], {"search_mode": "force"})

    def test_request_body_limit_is_enforced_before_network(self):
        adapter = YuanbaoSearchAgentAdapter(
            api_key="key", agent_id="agent", audit_path=tempfile.mktemp(),
        )
        request = sample_request()
        request["input_payload"]["large"] = "x" * 1_000_100
        with patch("engine_runtime.yuanbao_agent_adapter.urllib.request.urlopen") as mocked:
            with self.assertRaisesRegex(ValueError, "1 MB"):
                adapter(request)
        mocked.assert_not_called()

    def test_http_429_is_not_silently_retried(self):
        adapter = YuanbaoSearchAgentAdapter(
            api_key="key", agent_id="agent", audit_path=tempfile.mktemp(),
        )
        error = urllib.error.HTTPError(
            ENDPOINT, 429, "rate limited", {"Retry-After": "2"}, None
        )
        with patch("engine_runtime.yuanbao_agent_adapter.urllib.request.urlopen", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "429.*2 seconds"):
                adapter(sample_request())


if __name__ == "__main__":
    unittest.main()
