import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine_runtime.tokenhub_model_adapter import (
    PROVIDER_ID,
    TencentTokenHubAdapter,
    _safe_endpoint,
)


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def sample_request():
    return {
        "status": "ready_for_model",
        "request_id": "req-123",
        "system_prompt": "Return competing physical hypotheses as JSON.",
        "input_payload": {"equipment_context": {"asset_type": "pump"}, "engine_facts": []},
    }


class TokenHubAdapterTests(unittest.TestCase):
    def test_endpoint_is_https_and_allowlisted(self):
        self.assertEqual(
            _safe_endpoint("https://tokenhub.tencentmaas.com/v1"),
            "https://tokenhub.tencentmaas.com/v1",
        )
        with self.assertRaises(ValueError):
            _safe_endpoint("http://tokenhub.tencentmaas.com/v1")
        self.assertEqual(
            _safe_endpoint("https://tokenhub-intl.tencentmaas.cn/v1"),
            "https://tokenhub-intl.tencentmaas.cn/v1",
        )
        with self.assertRaises(ValueError):
            _safe_endpoint("https://attacker.example/v1")

    def test_missing_key_or_model_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "TOKENHUB_API_KEY"):
            TencentTokenHubAdapter(api_key="", model="hy4")
        with self.assertRaisesRegex(ValueError, "TOKENHUB_MODEL"):
            TencentTokenHubAdapter(api_key="test-secret", model="")

    def test_real_http_adapter_parses_response_and_writes_audit(self):
        payload = {
            "id": "chatcmpl-test",
            "model": "hy4",
            "choices": [{"message": {"role": "assistant", "content": json.dumps({"status": "insufficient_evidence", "reason": "need a baseline"})}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 8},
        }
        raw = json.dumps(payload).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            audit_path = Path(directory) / "audit.jsonl"
            adapter = TencentTokenHubAdapter(
                api_key="test-secret", model="hy4",
                audit_path=audit_path, timeout_seconds=15,
            )
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(raw)) as mocked:
                result = adapter(sample_request())
            self.assertIn("insufficient_evidence", result)
            request = mocked.call_args.args[0]
            self.assertEqual(request.full_url, "https://tokenhub.tencentmaas.com/v1/chat/completions")
            self.assertEqual(request.get_header("X-request-id"), "req-123")
            records = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records), 1)
            record = records[0]
            self.assertEqual(record["provider_id"], PROVIDER_ID)
            self.assertEqual(record["model_id"], "hy4")
            self.assertEqual(record["returned_model_id"], "hy4")
            self.assertEqual(record["provider_response_id"], "chatcmpl-test")
            self.assertEqual(record["usage"]["prompt_tokens"], 10)
            self.assertEqual(record["outcome"], "response_received")
            self.assertEqual(record["http_status"], 200)
            self.assertTrue(record["request_payload_sha256"])
            self.assertTrue(record["response_body_sha256"])
            self.assertNotIn("test-secret", audit_path.read_text(encoding="utf-8"))
            self.assertNotIn("need a baseline", audit_path.read_text(encoding="utf-8"))

    def test_audit_chain_detects_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            audit_path = Path(directory) / "audit.jsonl"
            adapter = TencentTokenHubAdapter(
                api_key="test-secret", model="hy4", audit_path=audit_path,
            )
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(b'{"choices":[{"message":{"content":"ok"}}]}')):
                adapter(sample_request())
                adapter(sample_request())
            lines = audit_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            second = json.loads(lines[1])
            self.assertEqual(second["previous_record_hash"], json.loads(lines[0])["record_hash"])
            first = json.loads(lines[0])
            first["model_id"] = "tampered"
            audit_path.write_text(json.dumps(first) + "\n" + lines[1] + "\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "integrity"):
                adapter.audit.append({"schema": "test"})

    def test_provider_errors_are_audited_without_leaking_credentials(self):
        import urllib.error
        with tempfile.TemporaryDirectory() as directory:
            audit_path = Path(directory) / "audit.jsonl"
            adapter = TencentTokenHubAdapter(
                api_key="secret-value", model="hy4", audit_path=audit_path,
            )
            error = urllib.error.HTTPError("https://tokenhub.tencentmaas.com", 429, "limited", {}, None)
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen", side_effect=error):
                with self.assertRaisesRegex(RuntimeError, "HTTP status 429"):
                    adapter(sample_request())
            record = json.loads(audit_path.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(record["http_status"], 429)
            self.assertEqual(record["outcome"], "error")
            self.assertNotIn("secret-value", audit_path.read_text(encoding="utf-8"))

    def test_model_discovery_and_preflight_use_account_catalog(self):
        catalog = {
            "object": "list",
            "data": [
                {"id": "hy4", "name": "Hy4", "status": "online"},
                {"id": "hy3", "name": "Hy3", "status": "pre-offline"},
                {"id": "hy4", "name": "duplicate", "status": "online"},
                {"name": "missing id", "status": "online"},
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            adapter = TencentTokenHubAdapter(
                api_key="test-secret", model="hy4",
                audit_path=Path(directory) / "audit.jsonl",
            )
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(json.dumps(catalog).encode("utf-8"))) as mocked:
                models = adapter.discover_models()
            self.assertEqual(models, [
                {"id": "hy4", "name": "Hy4", "status": "online"},
                {"id": "hy3", "name": "Hy3", "status": "pre-offline"},
            ])
            self.assertEqual(mocked.call_args.args[0].full_url,
                             "https://tokenhub.tencentmaas.com/v1/models")
            self.assertEqual(mocked.call_args.args[0].get_method(), "GET")

    def test_preflight_rejects_missing_or_non_online_model(self):
        catalog = {"data": [{"id": "hy3", "name": "Hy3", "status": "pre-offline"}]}
        with tempfile.TemporaryDirectory() as directory:
            adapter = TencentTokenHubAdapter(
                api_key="test-secret", model="hy4",
                audit_path=Path(directory) / "audit.jsonl",
            )
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(json.dumps(catalog).encode("utf-8"))):
                with self.assertRaisesRegex(ValueError, "not present"):
                    adapter.preflight()
            adapter.model = "hy3"
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(json.dumps(catalog).encode("utf-8"))):
                with self.assertRaisesRegex(ValueError, "not online"):
                    adapter.preflight()

    def test_preflight_returns_exact_online_model(self):
        catalog = {"data": [{"id": "hy4", "name": "Hy4", "status": "online"}]}
        with tempfile.TemporaryDirectory() as directory:
            adapter = TencentTokenHubAdapter(
                api_key="test-secret", model="hy4",
                audit_path=Path(directory) / "audit.jsonl",
            )
            with patch("engine_runtime.tokenhub_model_adapter.urllib.request.urlopen",
                       return_value=FakeResponse(json.dumps(catalog).encode("utf-8"))):
                self.assertEqual(adapter.preflight(),
                                 {"id": "hy4", "name": "Hy4", "status": "online"})


if __name__ == "__main__":
    unittest.main()
