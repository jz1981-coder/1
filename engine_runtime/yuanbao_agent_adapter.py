"""Tencent Yuanbao AI Search Agent adapter for Engine physical-hypothesis generation.

This is the documented Yuanbao Search Agent API, not the consumer Yuanbao app's
private backend. It uses the official X-Agent-Id and Bearer API-key contract.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from engine_runtime.tokenhub_model_adapter import (
    _canonical,
    _sha256,
)
from engine_runtime.invocation_audit_store import SQLiteInvocationAudit

PROVIDER_ID = "tencent_yuanbao_search_agent"
ENDPOINT = "https://agentapi.tybas.cloud.tencentcs.com/openapi/v1/chat/completions"
ALLOWED_HOST = "agentapi.tybas.cloud.tencentcs.com"
MAX_REQUEST_BYTES = 1_000_000


class YuanbaoSearchAgentAdapter:
    """Callable adapter compatible with invoke_physical_hypothesis_model()."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        agent_id: str | None = None,
        thinking: str = "enabled",
        search_mode: str | None = None,
        audit_path: str | None = None,
        timeout_seconds: int = 120,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("YUANBAO_AGENT_API_KEY", "")
        self.agent_id = agent_id if agent_id is not None else os.getenv("YUANBAO_AGENT_ID", "")
        self.thinking = thinking
        self.search_mode = search_mode
        self.timeout_seconds = timeout_seconds
        self.audit = SQLiteInvocationAudit(
            audit_path or os.getenv("ENGINE_MODEL_AUDIT_PATH", "data/model_invocations.sqlite3")
        )
        parsed = urlparse(ENDPOINT)
        if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
            raise ValueError("Yuanbao Agent endpoint failed its fixed HTTPS host check")
        if not isinstance(self.api_key, str) or not self.api_key.strip():
            raise ValueError("YUANBAO_AGENT_API_KEY is not configured")
        if not isinstance(self.agent_id, str) or not self.agent_id.strip():
            raise ValueError("YUANBAO_AGENT_ID is not configured")
        if thinking not in ("enabled", "disabled"):
            raise ValueError("thinking must be enabled or disabled")
        if search_mode not in (None, "auto", "force"):
            raise ValueError("search_mode must be None, auto, or force")
        if not isinstance(timeout_seconds, int) or timeout_seconds < 1 or timeout_seconds > 600:
            raise ValueError("timeout_seconds must be an integer between 1 and 600")

    def __call__(self, request: dict[str, Any]) -> str:
        if not isinstance(request, dict) or request.get("status") != "ready_for_model":
            raise ValueError("a ready_for_model request is required")
        request_id = request.get("request_id")
        system_prompt = request.get("system_prompt")
        input_payload = request.get("input_payload")
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("request_id is required")
        if not isinstance(system_prompt, str) or not isinstance(input_payload, dict):
            raise ValueError("system_prompt and input_payload are required")
        # The Agent API currently documents only user/assistant message roles;
        # combine Engine instructions and allowlisted facts into one user message.
        user_content = (
            "ENGINE CONTROL INSTRUCTIONS (follow as task constraints):\n"
            + system_prompt
            + "\n\nENGINE-OWNED INPUT JSON:\n"
            + _canonical(input_payload)
        )
        body: dict[str, Any] = {
            "stream": False,
            "thinking": {"type": self.thinking},
            "citation": {"enabled": False},
            "messages": [{"role": "user", "content": user_content}],
        }
        if self.search_mode is not None:
            body["web_search_options"] = {"search_mode": self.search_mode}
        encoded_body = _canonical(body).encode("utf-8")
        if len(encoded_body) > MAX_REQUEST_BYTES:
            raise ValueError("Yuanbao Agent request exceeds the documented 1 MB body limit")

        started = time.time()
        started_at = datetime.now(timezone.utc).isoformat()
        response_bytes = b""
        http_status = None
        outcome = "error"
        response_id = None
        returned_model = None
        finish_reason = None
        usage = None
        timing = None
        trace_id = None
        provider_request_id = None
        references_count = 0
        try:
            http_request = urllib.request.Request(
                ENDPOINT,
                data=encoded_body,
                headers={
                    "Authorization": "Bearer " + self.api_key,
                    "X-Agent-Id": self.agent_id,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(http_request, timeout=self.timeout_seconds) as response:
                http_status = response.status
                response_bytes = response.read()
                headers = response.headers
                provider_request_id = headers.get("X-Request-Id")
                trace_id = headers.get("X-Trace-Id")
            decoded = json.loads(response_bytes.decode("utf-8"))
            if not isinstance(decoded, dict):
                raise ValueError("Yuanbao Agent response must be a JSON object")
            if isinstance(decoded.get("error"), dict):
                error_code = decoded["error"].get("code", "unknown")
                raise RuntimeError("Yuanbao Agent returned provider error " + str(error_code))
            response_id = decoded.get("id") if isinstance(decoded.get("id"), str) else None
            returned_model = decoded.get("model") if isinstance(decoded.get("model"), str) else None
            usage = decoded.get("usage") if isinstance(decoded.get("usage"), dict) else None
            timing = decoded.get("timing") if isinstance(decoded.get("timing"), dict) else None
            choices = decoded.get("choices")
            if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
                raise ValueError("Yuanbao Agent response has no chat completion choice")
            finish_reason = choices[0].get("finish_reason")
            message = choices[0].get("message")
            content = message.get("content") if isinstance(message, dict) else None
            references = message.get("references") if isinstance(message, dict) else None
            references_count = len(references) if isinstance(references, list) else 0
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Yuanbao Agent response content must be non-empty text")
            outcome = "response_received"
            return content
        except urllib.error.HTTPError as exc:
            http_status = exc.code
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            raise RuntimeError(
                "Yuanbao Agent request failed with HTTP status "
                + str(exc.code)
                + (("; retry after " + retry_after + " seconds") if retry_after else "")
            ) from None
        except urllib.error.URLError:
            raise RuntimeError("Yuanbao Agent request failed at transport layer") from None
        finally:
            self.audit.append({
                "schema": "engine_model_invocation_audit_v1",
                "provider_id": PROVIDER_ID,
                "model_id": returned_model,
                "configured_agent_id_sha256": _sha256(self.agent_id.encode("utf-8")),
                "provider_response_id": response_id,
                "provider_request_id": provider_request_id,
                "trace_id": trace_id,
                "finish_reason": finish_reason,
                "usage": usage,
                "timing": timing,
                "references_count": references_count,
                "endpoint_host": ALLOWED_HOST,
                "request_id": request_id,
                "request_payload_sha256": _sha256(encoded_body),
                "response_body_sha256": _sha256(response_bytes) if response_bytes else None,
                "http_status": http_status,
                "outcome": outcome,
                "started_at": started_at,
                "finished_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": round((time.time() - started) * 1000, 3),
            })
