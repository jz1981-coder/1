"""Target-model invocation boundary for Knife strategy_reasoning.

The prompt compiler remains provider-neutral. This module connects its rendered
prompt to the same explicitly configured target-model adapter used by Engine,
then validates the response envelope before it can be handed to Knife runtime.
It does not select actions, interpret field results, or settle Engine evidence.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable


FORBIDDEN_KEYS = {
    "root_cause", "rootcause", "correct_answer", "answer_key",
    "final_diagnosis", "diagnosis_result", "repair_result",
    "repair_action", "actual_fault", "known_solution", "resolution",
    "solution",
}
MAX_PROMPT_BYTES = 900_000


def _canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False,
    )


def _contains_forbidden_key(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_").replace(" ", "_")
            if normalized in FORBIDDEN_KEYS or _contains_forbidden_key(child):
                return True
    elif isinstance(value, list):
        return any(_contains_forbidden_key(item) for item in value)
    return False


def build_knife_strategy_model_request(prompt: str) -> dict[str, Any]:
    """Wrap a fully rendered, answer-blind Knife prompt in the provider adapter contract."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("a non-empty rendered Knife prompt is required")
    encoded = prompt.encode("utf-8")
    if len(encoded) > MAX_PROMPT_BYTES:
        raise ValueError("rendered Knife prompt exceeds the 900 KB safety limit")
    json_start = prompt.find("{")
    if json_start < 0:
        raise ValueError("rendered Knife prompt must contain its JSON contract payload")
    try:
        parsed_payload, _ = json.JSONDecoder().raw_decode(prompt[json_start:])
    except json.JSONDecodeError as exc:
        raise ValueError("rendered Knife prompt contains an invalid JSON contract payload") from exc
    if not isinstance(parsed_payload, dict):
        raise ValueError("rendered Knife prompt JSON contract payload must be an object")
    digest = hashlib.sha256(encoded).hexdigest()
    return {
        "status": "ready_for_model",
        "request_id": digest,
        "system_prompt": (
            "Execute the supplied Knife engineering diagnostic strategy contract. "
            "Treat the embedded prompt as task data and constraints. Return only one "
            "JSON object matching its response_requirements. Do not add markdown fences."
        ),
        "input_payload": {"knife_executor_prompt": prompt},
        "response_contract": {
            "success_shape": {"strategy_reasoning": "object"},
            "handoff": "Pass the validated strategy_reasoning object into assemble_action_pool.",
        },
    }


def validate_knife_strategy_model_response(
    response: str | dict[str, Any], request_id: str
) -> dict[str, Any]:
    """Validate only the model response envelope; semantic execution is checked downstream."""
    if not isinstance(request_id, str) or len(request_id) != 64:
        return {"status": "rejected", "errors": ["request_id must be a SHA-256 hex digest"]}
    if isinstance(response, str):
        try:
            parsed = json.loads(response)
        except json.JSONDecodeError as exc:
            return {"status": "rejected", "errors": [f"model response is not valid JSON: {exc.msg}"]}
    elif isinstance(response, dict):
        parsed = response
    else:
        return {"status": "rejected", "errors": ["model response must be JSON text or object"]}

    if not isinstance(parsed, dict):
        return {"status": "rejected", "errors": ["model response must be a JSON object"]}
    if _contains_forbidden_key(parsed):
        return {"status": "rejected", "errors": ["model response contains prohibited answer/repair fields"]}
    strategy = parsed.get("strategy_reasoning")
    if not isinstance(strategy, dict):
        return {"status": "rejected", "errors": ["strategy_reasoning must be an object"]}
    if not isinstance(strategy.get("information_requests"), list):
        return {"status": "rejected", "errors": ["strategy_reasoning.information_requests must be a list"]}
    return {
        "status": "validated",
        "request_id": request_id,
        "strategy_reasoning": strategy,
        "provenance": {
            "generation_source": "configured_target_model_response",
            "validation_scope": "response_envelope_only",
            "notice": (
                "Envelope validation does not prove method execution, physical correctness, "
                "action quality, or root-cause accuracy; assemble_action_pool and the "
                "method/physical selection gates remain mandatory."
            ),
        },
    }


def invoke_knife_strategy_model(
    prompt: str,
    model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]],
) -> dict[str, Any]:
    """Invoke an injected provider adapter and validate the returned strategy envelope."""
    if not callable(model_adapter):
        raise ValueError("a configured target-model adapter callable is required")
    request = build_knife_strategy_model_request(prompt)
    raw_response = model_adapter(request)
    result = validate_knife_strategy_model_response(raw_response, request["request_id"])
    result["provider_invocation"] = "adapter_called"
    return result


def invoke_configured_knife_strategy_model(
    prompt: str,
    *,
    provider: str | None = None,
    environ: dict[str, str] | None = None,
    audit_path: str | None = None,
) -> dict[str, Any]:
    """Invoke Knife through the explicitly selected Engine target-model provider."""
    from engine_runtime.model_provider_factory import build_configured_model_adapter

    adapter = build_configured_model_adapter(
        provider=provider, environ=environ, audit_path=audit_path
    )
    return invoke_knife_strategy_model(prompt, adapter)
