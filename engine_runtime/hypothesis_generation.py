"""Target-model request boundary for Engine physical hypothesis generation.

This module prepares a constrained request and validates the model response. It
does not contain a local LLM or make network calls; deployment supplies the
target-model callable through the adapter seam.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable

from engine_runtime.causal_model_compiler import compile_physical_causal_hypotheses

FACT_FIELDS = (
    "fact_id", "epistemic_status", "fact_type", "statement", "value",
    "unit", "source", "observed_at", "window_id",
)
CONTEXT_FIELDS = (
    "asset_type", "equipment_name", "function", "subsystems",
    "operating_mode", "normal_sequence", "current_state", "constraints",
)
FORBIDDEN_KEYS = {
    "root_cause", "rootcause", "correct_answer", "answer_key",
    "final_diagnosis", "diagnosis_result", "repair_result", "repair_action",
    "actual_fault", "known_solution", "resolution", "solution",
}
MAX_FACTS = 100
MAX_HYPOTHESES = 6


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _contains_forbidden_key(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_").replace(" ", "_")
            if normalized in FORBIDDEN_KEYS or _contains_forbidden_key(child):
                return True
    elif isinstance(value, list):
        return any(_contains_forbidden_key(item) for item in value)
    return False


def _safe_context(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("equipment_context must be an object")
    result = {}
    for field in CONTEXT_FIELDS:
        if field not in value:
            continue
        item = value[field]
        if isinstance(item, str):
            result[field] = item[:2000]
        elif isinstance(item, list):
            if len(item) > 50 or any(not isinstance(x, str) for x in item):
                raise ValueError(f"equipment_context.{field} must be a list of plain strings")
            result[field] = [x[:1000] for x in item]
        else:
            raise ValueError(f"equipment_context.{field} must be plain text or a list of plain strings")
    if not result:
        raise ValueError("at least one allowlisted equipment_context field is required")
    if _contains_forbidden_key(result):
        raise ValueError("answer-bearing fields are prohibited in model context")
    return result


def build_physical_hypothesis_request(packet: dict[str, Any]) -> dict[str, Any]:
    """Build a target-model request using only current context and Engine facts."""
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        raise ValueError("Engine-owned packet required")
    if _contains_forbidden_key(packet):
        raise ValueError("answer-bearing fields detected; refusing to expose them to the model")
    facts = packet.get("engine_fact_registry")
    if not isinstance(facts, list) or not facts or len(facts) > MAX_FACTS:
        raise ValueError(f"engine_fact_registry must contain 1..{MAX_FACTS} facts")
    safe_facts = []
    seen = set()
    for index, fact in enumerate(facts):
        if not isinstance(fact, dict):
            raise ValueError(f"engine_fact_registry[{index}] must be an object")
        fact_id = fact.get("fact_id")
        status = fact.get("epistemic_status")
        if not isinstance(fact_id, str) or not fact_id.strip() or fact_id in seen:
            raise ValueError("fact IDs must be unique non-empty text")
        if status not in ("observed", "inferred", "unknown"):
            raise ValueError(f"fact {fact_id} has invalid epistemic_status")
        seen.add(fact_id)
        row = {field: fact[field] for field in FACT_FIELDS if field in fact}
        if not isinstance(row.get("statement"), str) or not row["statement"].strip():
            raise ValueError(f"fact {fact_id} requires a factual statement")
        for field, value in row.items():
            if field in ("fact_id", "epistemic_status"):
                continue
            if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                raise ValueError(f"fact {fact_id}.{field} must be a scalar value")
            if isinstance(value, str):
                row[field] = value[:2000]
        safe_facts.append(row)

    context = _safe_context(packet.get("equipment_context"))
    identity_rows = packet.get("mechanism_identity_snapshots", [])
    if not isinstance(identity_rows, list):
        raise ValueError("mechanism_identity_snapshots must be a list")
    safe_identities = []
    seen_mechanisms = set()
    for index, identity in enumerate(identity_rows):
        if not isinstance(identity, dict):
            raise ValueError(f"mechanism_identity_snapshots[{index}] must be an object")
        row = {
            "mechanism_id": identity.get("mechanism_id"),
            "registration_id": identity.get("registration_id"),
            "revision_id": identity.get("revision_id"),
        }
        if any(not isinstance(value, str) or not value.strip() for value in row.values()):
            raise ValueError("Engine mechanism identities require non-empty mechanism, registration and revision IDs")
        if row["mechanism_id"] in seen_mechanisms:
            raise ValueError("Engine mechanism identity snapshots contain duplicate mechanism IDs")
        seen_mechanisms.add(row["mechanism_id"])
        safe_identities.append(row)
    declared_mechanisms = packet.get("engine_mechanism_ids")
    if declared_mechanisms is not None:
        if (not isinstance(declared_mechanisms, list)
                or any(not isinstance(mid, str) or not mid.strip() for mid in declared_mechanisms)
                or len(set(declared_mechanisms)) != len(declared_mechanisms)):
            raise ValueError("engine_mechanism_ids must be a unique list of non-empty text")
        if safe_identities and set(declared_mechanisms) != seen_mechanisms:
            raise ValueError("Engine identity snapshots must exactly cover declared mechanism IDs")

    input_payload = {
        "equipment_context": context,
        "engine_facts": safe_facts,
        "allowed_mechanism_identities": safe_identities,
        "generation_constraints": {
            "minimum_competing_hypotheses": 2,
            "maximum_hypotheses": MAX_HYPOTHESES,
            "no_answer_or_repair_context": True,
            "unknown_facts_must_not_ground_causal_edges": True,
            "do_not_invent_thresholds_or_measurements": True,
        },
    }
    system_prompt = (
        "You are the physical-causal hypothesis generator for an industrial equipment diagnostic Engine. "
        "Use only the supplied equipment context and Engine facts. Generate 2 to 6 genuinely competing "
        "specific failure-mechanism hypotheses, not symptom restatements and not a single guessed answer. "
        "For each hypothesis, construct a directed causal chain from an initiating variable to a measurable "
        "target variable. Each causal edge must cite one or more supplied fact_id values in basis_fact_ids; "
        "never cite unknown facts as causal support. Do not invent components, wiring, topology, thresholds, "
        "measurements, manufacturer specifications, or field observations. If a threshold is unavailable, "
        "do not fabricate one: return an explicit insufficient_evidence response instead of a fake numeric "
        "predicate. Distinguish necessary conditions from supporting observations. Provide at least two "
        "mutually exclusive machine-evaluable outcome predicates only when a real threshold/baseline is "
        "present in the supplied facts; otherwise mark the hypothesis unsupported and do not include it. "
        "Do not output a final root cause, ranking, repair instruction, or certainty claim. "
        "Return only JSON matching {\"hypotheses\":[...]} or "
        "{\"status\":\"insufficient_evidence\",\"reason\":\"...\"}. "
        "Use only mechanism_id, registration_id and revision_id tuples from allowed_mechanism_identities; "
        "never invent or revise Engine registration identities. Each hypothesis must match the "
        "physical_causal_hypotheses proposal shape expected by the Engine."
    )
    canonical_input = _canonical(input_payload)
    request_id = _digest(canonical_input)
    return {
        "status": "ready_for_model",
        "request_id": request_id,
        "system_prompt": system_prompt,
        "input_payload": input_payload,
        "response_contract": {
            "success_shape": {"hypotheses": "array with 2..6 physical_causal_hypothesis proposals"},
            "insufficient_shape": {"status": "insufficient_evidence", "reason": "non-empty string"},
            "compiler": "compile_physical_causal_hypotheses",
        },
        "provider_invocation": "external_target_model_adapter_required",
    }


def validate_physical_hypothesis_response(
    packet: dict[str, Any], response: str | dict[str, Any]
) -> dict[str, Any]:
    """Validate model output and compile every proposed hypothesis before Engine use."""
    request = build_physical_hypothesis_request(packet)
    if isinstance(response, str):
        try:
            parsed = json.loads(response)
        except json.JSONDecodeError as exc:
            return {"status": "rejected", "errors": [f"model response is not valid JSON: {exc.msg}"]}
    elif isinstance(response, dict):
        parsed = response
    else:
        return {"status": "rejected", "errors": ["model response must be JSON text or object"]}

    if _contains_forbidden_key(parsed):
        return {"status": "rejected", "errors": ["model response contains prohibited answer/repair fields"]}
    if parsed.get("status") == "insufficient_evidence":
        reason = parsed.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            return {"status": "rejected", "errors": ["insufficient_evidence requires a non-empty reason"]}
        return {"status": "insufficient_evidence", "reason": reason, "request_id": request["request_id"]}

    proposals = parsed.get("hypotheses")
    if not isinstance(proposals, list) or not 2 <= len(proposals) <= MAX_HYPOTHESES:
        return {"status": "rejected", "errors": [f"model must return 2..{MAX_HYPOTHESES} competing hypotheses"]}
    mechanism_ids = [row.get("mechanism_id") if isinstance(row, dict) else None for row in proposals]
    failure_modes = [
        row.get("failure_mode", "").strip().casefold()
        for row in proposals if isinstance(row, dict) and isinstance(row.get("failure_mode"), str)
    ]
    if len(set(mechanism_ids)) != len(mechanism_ids):
        return {"status": "rejected", "errors": ["hypothesis mechanism_id values must be unique"]}
    if len(failure_modes) != len(proposals) or len(set(failure_modes)) != len(failure_modes):
        return {"status": "rejected", "errors": ["hypotheses must describe distinct explicit failure modes"]}

    compilation_packet = dict(packet)
    compilation_packet["physical_causal_hypotheses"] = proposals
    compilation = compile_physical_causal_hypotheses(compilation_packet)
    if compilation.get("status") != "compiled":
        return {"status": "rejected", "errors": compilation.get("errors", ["causal compilation blocked"]),
                "request_id": request["request_id"]}
    return {
        "status": "validated",
        "request_id": request["request_id"],
        "hypothesis_count": len(proposals),
        "mechanism_physical_models": compilation["mechanism_physical_models"],
        "mechanism_predictions": compilation["mechanism_predictions"],
        "mechanism_falsification_policies": compilation["mechanism_falsification_policies"],
        "provenance": {
            "owner": "Engine",
            "generation_source": "target_model_response",
            "request_id": request["request_id"],
            "compiler": compilation["provenance"]["compiler"],
            "notice": "Model proposals are hypotheses, not established root causes. Structural validation does not prove physical-law truth or threshold calibration.",
        },
    }


def invoke_physical_hypothesis_model(
    packet: dict[str, Any], model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]]
) -> dict[str, Any]:
    """Invoke an injected target-model adapter, then validate its response."""
    if not callable(model_adapter):
        raise ValueError("a configured target-model adapter callable is required")
    request = build_physical_hypothesis_request(packet)
    raw_response = model_adapter(request)
    result = validate_physical_hypothesis_response(packet, raw_response)
    result["request_id"] = request["request_id"]
    result["provider_invocation"] = "adapter_called"
    return result
