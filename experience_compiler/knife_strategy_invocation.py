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

# Keep aligned with knife_runtime_entry.assemble_action_pool's Engine-owned
# packet contract. Validate before spending a target-model call.
REQUIRED_ENGINE_PACKET_FIELDS = (
    "owner", "case_id", "run_id", "state_version", "state_sequence",
    "engine_mechanism_ids", "candidate_views", "mechanism_identity_snapshots",
    "mechanism_predictions", "experiences", "actions",
)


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



def execute_knife_strategy(
    prompt: str,
    engine_packet: dict[str, Any],
    model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]],
) -> dict[str, Any]:
    """Run model reasoning and hand its validated strategy into the Knife assembler.

    This is the first complete invocation-to-runtime bridge. It still does not
    select or authorize a field action: assemble_action_pool returns an
    unselected pool and retains the method/physical selection gates.
    """
    if not isinstance(engine_packet, dict):
        return {"status": "rejected", "errors": ["engine_packet must be an object"]}
    if "strategy_reasoning" in engine_packet:
        return {
            "status": "rejected",
            "errors": ["engine_packet must not contain caller-supplied strategy_reasoning"],
        }
    try:
        request = build_knife_strategy_model_request(prompt)
        json_start = prompt.find("{")
        prompt_payload, _ = json.JSONDecoder().raw_decode(prompt[json_start:])
    except (ValueError, json.JSONDecodeError) as exc:
        return {"status": "rejected", "errors": [str(exc)]}

    prompt_snapshot = prompt_payload.get("engine_snapshot")
    if not isinstance(prompt_snapshot, dict):
        return {"status": "rejected", "errors": ["rendered prompt must contain engine_snapshot"]}
    prompt_snapshot_id = prompt_snapshot.get("snapshot_id")
    packet_views = engine_packet.get("candidate_views")
    packet_snapshot_id = packet_views.get("snapshot_id") if isinstance(packet_views, dict) else None
    if not isinstance(prompt_snapshot_id, str) or prompt_snapshot_id != packet_snapshot_id:
        return {
            "status": "rejected",
            "errors": ["rendered prompt snapshot_id does not match the current Engine candidate snapshot"],
        }
    prompt_case_id = prompt_snapshot.get("case_id")
    if prompt_case_id is not None and prompt_case_id != engine_packet.get("case_id"):
        return {"status": "rejected", "errors": ["rendered prompt case_id does not match Engine packet"]}

    missing_packet_fields = [
        field for field in REQUIRED_ENGINE_PACKET_FIELDS if field not in engine_packet
    ]
    if missing_packet_fields:
        return {
            "status": "engine_packet_incomplete",
            "errors": [
                "Engine packet is missing fields required by Knife runtime: "
                + ", ".join(missing_packet_fields)
            ],
        }

    mechanisms = engine_packet.get("engine_mechanism_ids")
    identities = engine_packet.get("mechanism_identity_snapshots")
    if (not isinstance(mechanisms, list) or not mechanisms
            or any(not isinstance(mid, str) or not mid.strip() for mid in mechanisms)
            or len(set(mechanisms)) != len(mechanisms)):
        return {"status": "engine_packet_invalid", "errors": ["engine_mechanism_ids must be unique non-empty Engine mechanism IDs"]}
    if not isinstance(identities, list):
        return {"status": "engine_packet_invalid", "errors": ["mechanism_identity_snapshots must be a list"]}
    identity_by_mechanism = {}
    for row in identities:
        if not isinstance(row, dict):
            return {"status": "engine_packet_invalid", "errors": ["mechanism identity snapshot rows must be objects"]}
        mid = row.get("mechanism_id")
        if mid in identity_by_mechanism:
            return {"status": "engine_packet_invalid", "errors": ["duplicate mechanism identity snapshot"]}
        if (not isinstance(mid, str) or not isinstance(row.get("registration_id"), str)
                or not row["registration_id"].strip() or not isinstance(row.get("revision_id"), str)
                or not row["revision_id"].strip()):
            return {"status": "engine_packet_invalid", "errors": ["mechanism identity snapshots require mechanism_id, registration_id and revision_id"]}
        identity_by_mechanism[mid] = {
            "mechanism_id": mid,
            "registration_id": row["registration_id"],
            "revision_id": row["revision_id"],
        }
    if set(identity_by_mechanism) != set(mechanisms):
        return {"status": "engine_packet_invalid", "errors": ["mechanism identity snapshots must cover the exact Engine mechanism set"]}
    predictions = engine_packet.get("mechanism_predictions")
    if not isinstance(predictions, list) or not predictions:
        return {"status": "engine_packet_invalid", "errors": ["mechanism_predictions must be a non-empty Engine-owned list"]}
    try:
        from knife_runtime_entry import _validate_candidate_views
        _views, view_errors = _validate_candidate_views(
            engine_packet, mechanisms, identity_by_mechanism
        )
    except Exception as exc:
        return {
            "status": "engine_packet_invalid",
            "errors": [f"Engine candidate-view preflight failed: {type(exc).__name__}: {exc}"],
        }
    if view_errors:
        return {"status": "engine_packet_invalid", "errors": view_errors}

    if not callable(model_adapter):
        return {"status": "rejected", "errors": ["a configured target-model adapter callable is required"]}
    try:
        raw_response = model_adapter(request)
    except Exception as exc:
        return {
            "status": "provider_error",
            "request_id": request["request_id"],
            "errors": [f"target-model invocation failed: {type(exc).__name__}: {exc}"],
        }
    validated = validate_knife_strategy_model_response(raw_response, request["request_id"])
    if validated.get("status") != "validated":
        return {
            "status": "model_response_rejected",
            "request_id": request["request_id"],
            "errors": validated.get("errors", ["model response rejected"]),
        }

    runtime_packet = dict(engine_packet)
    runtime_packet["strategy_reasoning"] = validated["strategy_reasoning"]
    try:
        from knife_runtime_entry import assemble_action_pool
        assembled = assemble_action_pool(runtime_packet)
    except Exception as exc:
        return {
            "status": "knife_runtime_error",
            "request_id": request["request_id"],
            "errors": [f"Knife action-pool assembly failed: {type(exc).__name__}: {exc}"],
        }
    assembly_status = assembled.get("status") if isinstance(assembled, dict) else None
    if assembly_status != "assembled":
        return {
            "status": "knife_assembly_rejected",
            "request_id": request["request_id"],
            "model_response_validation": validated["status"],
            "knife_assembly": assembled,
            "selection_authority": "not_selected_not_authorized",
            "errors": (
                assembled.get("errors", ["Knife assembler did not return assembled status"])
                if isinstance(assembled, dict) else
                ["Knife assembler returned a non-object result"]
            ),
        }
    return {
        "status": "model_strategy_handed_to_knife",
        "request_id": request["request_id"],
        "model_response_validation": validated["status"],
        "knife_assembly": assembled,
        "selection_authority": "not_selected_not_authorized",
        "notice": (
            "A successful handoff proves only that the model response reached the Knife "
            "assembler. It does not prove action quality, field execution, physical "
            "correctness, or root-cause accuracy."
        ),
    }



def execute_knife_strategy_from_engine_authority(
    prompt: str,
    authority_store: Any,
    case_id: str,
    run_id: str,
    model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]],
) -> dict[str, Any]:
    """Load the immutable current Engine state before invoking the real Knife entry.

    The caller cannot supply or mutate a substitute packet. The authority store
    verifies the persisted packet hash and restores only Engine-issued receipts.
    """
    if not isinstance(case_id, str) or not case_id.strip():
        return {"status": "rejected", "errors": ["case_id must be non-empty text"]}
    if not isinstance(run_id, str) or not run_id.strip():
        return {"status": "rejected", "errors": ["run_id must be non-empty text"]}
    getter = getattr(authority_store, "get_state_packet", None)
    if not callable(getter):
        return {"status": "rejected", "errors": ["Engine authority store must expose get_state_packet"]}
    try:
        packet = getter(case_id, run_id)
    except Exception as exc:
        return {
            "status": "engine_state_read_error",
            "errors": [f"Engine authority read failed: {type(exc).__name__}: {exc}"],
        }
    if packet is None:
        return {
            "status": "engine_state_not_found",
            "errors": ["no persisted Engine state exists for the requested case_id/run_id"],
        }
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return {"status": "engine_state_rejected", "errors": ["authority store returned a non-Engine state packet"]}
    if packet.get("case_id") != case_id or packet.get("run_id") != run_id:
        return {"status": "engine_state_rejected", "errors": ["authority store returned a different case/run identity"]}
    return execute_knife_strategy(prompt, packet, model_adapter)


def execute_configured_knife_strategy_from_engine_authority(
    prompt: str,
    authority_store: Any,
    case_id: str,
    run_id: str,
    *,
    provider: str | None = None,
    environ: dict[str, str] | None = None,
    audit_path: str | None = None,
) -> dict[str, Any]:
    """Configured-provider variant using only the persisted Engine state packet."""
    from engine_runtime.model_provider_factory import build_configured_model_adapter

    try:
        adapter = build_configured_model_adapter(
            provider=provider, environ=environ, audit_path=audit_path
        )
    except Exception as exc:
        return {"status": "provider_configuration_error", "errors": [str(exc)]}
    return execute_knife_strategy_from_engine_authority(
        prompt, authority_store, case_id, run_id, adapter
    )

def execute_configured_knife_strategy(
    prompt: str,
    engine_packet: dict[str, Any],
    *,
    provider: str | None = None,
    environ: dict[str, str] | None = None,
    audit_path: str | None = None,
) -> dict[str, Any]:
    """Use the explicitly configured Engine provider and execute the Knife handoff."""
    from engine_runtime.model_provider_factory import build_configured_model_adapter

    try:
        adapter = build_configured_model_adapter(
            provider=provider, environ=environ, audit_path=audit_path
        )
    except Exception as exc:
        return {"status": "provider_configuration_error", "errors": [str(exc)]}
    return execute_knife_strategy(prompt, engine_packet, adapter)
