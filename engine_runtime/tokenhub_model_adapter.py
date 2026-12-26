"""Real Tencent TokenHub OpenAI-compatible adapter for physical-hypothesis generation.

This adapter is NOT the Yuanbao consumer app/model. It calls a specifically
configured TokenHub model ID. Provider identity is recorded explicitly so a
TokenHub/Hunyuan run can never be mislabeled as a Yuanbao run.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from engine_runtime.invocation_audit_store import SQLiteInvocationAudit
from typing import Any
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
# Product 1823 API docs (updated 2026-12-23) list primary and backup endpoints.
ALLOWED_HOSTS = {
    "tokenhub.tencentmaas.com",
    "tokenhub-intl.tencentmaas.com",
    "tokenhub.tencentmaas.cn",
    "tokenhub-intl.tencentmaas.cn",
}
PROVIDER_ID = "tencent_tokenhub_openai_compatible"


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _safe_endpoint(base_url: str) -> str:
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("TokenHub base URL is required")
    normalized = base_url.rstrip("/")
    parsed = urlparse(normalized)
    if (parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise ValueError("TokenHub endpoint must be an approved HTTPS host")
    if parsed.path not in ("", "/v1"):
        raise ValueError("TokenHub base URL path must be empty or /v1")
    return normalized + ("/v1" if parsed.path in ("", "/") else "")


class JsonlInvocationAudit:
    """Append-only hash-chained metadata audit; never stores API keys or raw prompts."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, record: dict[str, Any]) -> dict[str, Any]:
        previous_hash = "GENESIS"
        if self.path.exists() and self.path.stat().st_size:
            with self.path.open("rb") as stream:
                lines = stream.read().splitlines()
            for line in lines:
                previous = json.loads(line.decode("utf-8"))
                stored_hash = previous.get("record_hash", "")
                unsigned_previous = {k: v for k, v in previous.items() if k != "record_hash"}
                if (previous.get("previous_record_hash") != previous_hash
                        or not stored_hash
                        or _sha256(_canonical(unsigned_previous).encode("utf-8")) != stored_hash):
                    raise RuntimeError("model invocation audit chain integrity check failed")
                previous_hash = stored_hash
        unsigned = dict(record)
        unsigned["previous_record_hash"] = previous_hash
        record_hash = _sha256(_canonical(unsigned).encode("utf-8"))
        final = dict(unsigned, record_hash=record_hash)
        encoded = (_canonical(final) + "\n").encode("utf-8")
        descriptor = os.open(str(self.path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(descriptor, encoded)
        finally:
            os.close(descriptor)
        return final


class TencentTokenHubAdapter:
    """Callable adapter compatible with invoke_physical_hypothesis_model()."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout_seconds: int = 120,
        audit_path: str | Path | None = None,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("TOKENHUB_API_KEY", "")
        self.model = model if model is not None else os.getenv("TOKENHUB_MODEL", "")
        raw_base = base_url if base_url is not None else os.getenv("TOKENHUB_BASE_URL", DEFAULT_BASE_URL)
        self.base_url = _safe_endpoint(raw_base)
        self.timeout_seconds = timeout_seconds
        self.audit = SQLiteInvocationAudit(
            audit_path or os.getenv("ENGINE_MODEL_AUDIT_PATH", "data/model_invocations.sqlite3")
        )
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            raise ValueError("TOKENHUB_API_KEY is not configured")
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("TOKENHUB_MODEL is not configured; set an exact model ID from TokenHub /v1/models")
        if not isinstance(timeout_seconds, int) or timeout_seconds < 1 or timeout_seconds > 600:
            raise ValueError("timeout_seconds must be an integer between 1 and 600")

    def discover_models(self) -> list[dict[str, str]]:
        """Query account-scoped /v1/models; never guess model IDs."""
        started = time.time()
        started_at = datetime.now(timezone.utc).isoformat()
        response_bytes = b""
        http_status = None
        outcome = "error"
        try:
            request = urllib.request.Request(
                self.base_url + "/models",
                headers={"Authorization": "Bearer " + self.api_key, "Accept": "application/json"},
                method="GET",
            )
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                http_status = response.status
                response_bytes = response.read()
            decoded = json.loads(response_bytes.decode("utf-8"))
            rows = decoded.get("data") if isinstance(decoded, dict) else None
            if not isinstance(rows, list):
                raise ValueError("TokenHub /v1/models response must contain a data list")
            models = []
            seen = set()
            for row in rows:
                if not isinstance(row, dict):
                    continue
                model_id = row.get("id")
                if not isinstance(model_id, str) or not model_id.strip() or model_id in seen:
                    continue
                seen.add(model_id)
                models.append({
                    "id": model_id,
                    "name": row.get("name") if isinstance(row.get("name"), str) else model_id,
                    "status": row.get("status") if isinstance(row.get("status"), str) else "unknown",
                })
            outcome = "model_catalog_received"
            return models
        except urllib.error.HTTPError as exc:
            http_status = exc.code
            raise RuntimeError("TokenHub model discovery failed with HTTP status " + str(exc.code)) from None
        except urllib.error.URLError:
            raise RuntimeError("TokenHub model discovery failed at transport layer") from None
        finally:
            self.audit.append({
                "schema": "engine_model_catalog_audit_v1",
                "provider_id": PROVIDER_ID,
                "endpoint_host": urlparse(self.base_url).hostname,
                "configured_model_id": self.model,
                "response_body_sha256": _sha256(response_bytes) if response_bytes else None,
                "http_status": http_status,
                "outcome": outcome,
                "started_at": started_at,
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": round((time.time() - started) * 1000, 3),
            })

    def preflight(self) -> dict[str, str]:
        """Require exact configured model ID to be present and online."""
        models = self.discover_models()
        match = next((item for item in models if item["id"] == self.model), None)
        if match is None:
            raise ValueError("configured TOKENHUB_MODEL is not present in this API key's model catalog")
        if match["status"].lower() != "online":
            raise ValueError("configured TOKENHUB_MODEL is not online in the account model catalog")
        return match

    def __call__(self, request: dict[str, Any]) -> str:
        if not isinstance(request, dict) or request.get("status") != "ready_for_model":
            raise ValueError("a ready_for_model request is required")
        request_id = request.get("request_id")
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("request_id is required")
        messages = [
            {"role": "system", "content": request["system_prompt"]},
            {"role": "user", "content": _canonical(request["input_payload"])},
        ]
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": 0,
            "stream": False,
        }
        encoded_body = _canonical(body).encode("utf-8")
        started = time.time()
        started_at = datetime.now(timezone.utc).isoformat()
        response_bytes = b""
        http_status = None
        outcome = "error"
        response_id = None
        returned_model = None
        finish_reason = None
        usage = None
        try:
            http_request = urllib.request.Request(
                self.base_url + "/chat/completions",
                data=encoded_body,
                headers={
                    "Authorization": "Bearer " + self.api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "X-Request-ID": request_id,
                },
                method="POST",
            )
            with urllib.request.urlopen(http_request, timeout=self.timeout_seconds) as response:
                http_status = response.status
                response_bytes = response.read()
            decoded = json.loads(response_bytes.decode("utf-8"))
            if not isinstance(decoded, dict):
                raise ValueError("provider response must be a JSON object")
            response_id = decoded.get("id") if isinstance(decoded.get("id"), str) else None
            returned_model = decoded.get("model") if isinstance(decoded.get("model"), str) else None
            usage = decoded.get("usage") if isinstance(decoded.get("usage"), dict) else None
            choices = decoded.get("choices")
            if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
                raise ValueError("provider response has no chat completion choice")
            finish_reason = choices[0].get("finish_reason")
            message = choices[0].get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if not isinstance(content, str) or not content.strip():
                raise ValueError("provider response content must be non-empty text")
            outcome = "response_received"
            return content
        except urllib.error.HTTPError as exc:
            http_status = exc.code
            raise RuntimeError("TokenHub request failed with HTTP status " + str(exc.code)) from None
        except urllib.error.URLError:
            raise RuntimeError("TokenHub request failed at transport layer") from None
        finally:
            self.audit.append({
                "schema": "engine_model_invocation_audit_v1",
                "provider_id": PROVIDER_ID,
                "model_id": self.model,
                "returned_model_id": returned_model,
                "provider_response_id": response_id,
                "finish_reason": finish_reason,
                "usage": usage,
                "endpoint_host": urlparse(self.base_url).hostname,
                "request_id": request_id,
                "request_payload_sha256": _sha256(encoded_body),
                "response_body_sha256": _sha256(response_bytes) if response_bytes else None,
                "http_status": http_status,
                "outcome": outcome,
                "started_at": started_at,
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": round((time.time() - started) * 1000, 3),
            })
