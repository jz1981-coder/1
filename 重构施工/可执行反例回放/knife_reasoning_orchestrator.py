"""Host-injected Knife reasoning orchestration.

This module does not call a model provider itself. The host injects a trusted
reasoning backend; this orchestrator builds a bounded request, validates the
backend's structured response, and records only a valid Knife plan.
"""
from __future__ import annotations
import hashlib
import json
from typing import Any, Callable

from knife_prediction_derivation import build_knife_prediction_context
from knife_runtime_adapter import submit_knife_plan

class KnifeReasoningOrchestrationError(ValueError):
    pass

def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

# Explicit allowlist: hidden answer keys, editorial notes and arbitrary handoff
# fields are never forwarded to the reasoning backend.
CASE_CONTEXT_FIELDS = (
    "symptom_facts", "supporting_fact_refs", "counter_fact_refs", "unknowns",
    "knowledge_refs", "prior_action_refs", "safety_constraints",
    "operating_state_facts", "known_observation_refs",
)

def build_knife_reasoning_request(engine_handoff: dict[str, Any]) -> dict[str, Any]:
    context = build_knife_prediction_context(engine_handoff)
    attestation = engine_handoff.get("engine_source_attestation")
    if not isinstance(attestation, dict) or attestation.get("verification_status") != "host_verified":
        raise KnifeReasoningOrchestrationError("Knife reasoning requires a host-verified Engine state/snapshot attestation")
    required_attestation = (
        "state_packet_ref", "state_packet_artifact_ref", "state_packet_event_hash",
        "candidate_snapshot_ref", "candidate_snapshot_event_ref",
        "candidate_snapshot_event_hash", "case_id", "symptom_fact_ids",
        "symptom_facts_digest", "candidate_snapshot_digest", "mechanism_definitions_digest",
    )
    if any(not isinstance(attestation.get(key), (str, list)) for key in required_attestation):
        raise KnifeReasoningOrchestrationError("Engine source attestation is incomplete")
    if (
        attestation.get("state_packet_ref") != context["state_packet_ref"]
        or attestation.get("candidate_snapshot_ref") != context["candidate_snapshot_ref"]
        or attestation.get("case_id") != context["case_id"]
        or attestation.get("event_store_chain_verified") is not True
        or attestation.get("symptom_fact_ids") != [x["fact_id"] for x in context["symptom_facts"]]
        or len(attestation.get("state_packet_event_hash", "")) != 64
        or len(attestation.get("candidate_snapshot_event_hash", "")) != 64
        or any(c not in "0123456789abcdef" for c in (
            attestation.get("state_packet_event_hash", "")
            + attestation.get("candidate_snapshot_event_hash", "")
        ))
    ):
        raise KnifeReasoningOrchestrationError("Engine source attestation does not match this handoff")
    expected_symptom_digest = hashlib.sha256(_canonical(context["symptom_facts"]).encode("utf-8")).hexdigest()
    expected_snapshot_digest = hashlib.sha256(_canonical(engine_handoff["candidate_snapshot"]).encode("utf-8")).hexdigest()
    expected_definitions_digest = hashlib.sha256(_canonical(engine_handoff.get("mechanism_definitions")).encode("utf-8")).hexdigest()
    if (attestation.get("symptom_facts_digest") != expected_symptom_digest
            or attestation.get("candidate_snapshot_digest") != expected_snapshot_digest
            or attestation.get("mechanism_definitions_digest") != expected_definitions_digest):
        raise KnifeReasoningOrchestrationError("Engine attestation digest mismatch")
    case_context = {}
    for key in CASE_CONTEXT_FIELDS:
        value = engine_handoff.get(key)
        if value is None:
            continue
        if not isinstance(value, list):
            raise KnifeReasoningOrchestrationError(f"{key} must be an explicit list")
        if key == "symptom_facts":
            safe_facts = []
            for index, fact in enumerate(value):
                if not isinstance(fact, dict):
                    raise KnifeReasoningOrchestrationError(f"symptom_facts[{index}] must be an object")
                safe_facts.append({
                    "fact_id": fact["fact_id"],
                    "description": fact["description"],
                    "source_ref": fact["source_ref"],
                    "materiality": fact["materiality"],
                })
            case_context[key] = safe_facts
            continue
        if any(not isinstance(item, str) or not item.strip() for item in value):
            raise KnifeReasoningOrchestrationError(
                f"{key} must contain only non-empty text references/constraints"
            )
        case_context[key] = list(value)
    return {
        "request_version": "knife_reasoning_request_v0.1",
        "authority": "Knife",
        "task": "derive_operational_predictions_compare_candidates_and_plan_one_safe_atomic_action",
        "case_id": context["case_id"],
        "state_packet_ref": context["state_packet_ref"],
        "candidate_snapshot_ref": context["candidate_snapshot_ref"],
        "engine_source_attestation": {
            "verification_status": attestation["verification_status"],
            "state_packet_artifact_ref": attestation["state_packet_artifact_ref"],
            "state_packet_event_hash": attestation["state_packet_event_hash"],
            "candidate_snapshot_event_ref": attestation["candidate_snapshot_event_ref"],
            "candidate_snapshot_event_hash": attestation["candidate_snapshot_event_hash"],
            "mechanism_definitions_digest": attestation["mechanism_definitions_digest"],
            "event_store_chain_verified": True,
        },
        "candidate_members": context["members"],
        "case_context": case_context,
        "constraints": [
            "Derive predictions independently from formal mechanism definitions and cited knowledge; do not copy Engine-authored legacy prediction fields.",
            "Do not create, modify, delete, promote, demote, or adjudicate formal candidates.",
            "Do not invent field facts, measurements, thresholds, equipment specifications, or safety permissions.",
            "For every member, report a prediction or explicitly report why it is blocked; preserve jointly_required membership.",
            "For every symptom fact marked covered, cite at least one validated prediction ID belonging to every candidate_ref named for that fact; general knowledge refs alone do not establish candidate coverage.",
            "Do not mark a symptom fact covered by citing a prediction from a different candidate; partial/unexplained/unknown facts require an Engine review request.",
            "Do not claim global candidate coverage merely because pairwise candidate predictions are discriminating; report every material symptom fact independently.",
            "Compare only physically comparable measurement contexts; language differences are not physical differences.",
            "If distinguishing candidates, plan must bind at least two candidates and a real discriminating axis.",
            "If no safe observable discriminating action exists, return no plan and explain the block; never bypass G0.",
            "Predictions and plans are planning outputs, never evidence. Engine alone adjudicates execution facts.",
        ],
        "required_response": {
            "knife_predictions": "list of structured Knife predictions",
            "coverage_assessments": "one coverage assessment for every symptom fact",
            "joint_candidate_analyses": "one causal relationship analysis for every jointly_required candidate; empty list otherwise",
            "plan": "one structured Knife plan; null only when no safe executable plan exists",
            "blocked_reason": "non-empty text when plan is null; otherwise null",
        },
    }

def run_knife_reasoning_cycle(*, coordinator: Any,
                              engine_handoff: dict[str, Any],
                              reasoning_backend: Callable[[dict[str, Any]], dict[str, Any]],
                              idempotency_key: str,
                              safety_authorization: dict[str, Any] | None = None,
                              safety_authorization_verifier: Any | None = None) -> dict[str, Any]:
    if not callable(reasoning_backend):
        raise TypeError("host-injected reasoning_backend callable required")
    request = build_knife_reasoning_request(engine_handoff)
    request_digest = hashlib.sha256(_canonical(request).encode("utf-8")).hexdigest()
    response = reasoning_backend(request)
    if not isinstance(response, dict) or set(response) != {"knife_predictions", "coverage_assessments", "joint_candidate_analyses", "plan", "blocked_reason"}:
        raise KnifeReasoningOrchestrationError(
            "backend response must contain exactly knife_predictions, coverage_assessments, joint_candidate_analyses, plan and blocked_reason"
        )
    if response["coverage_assessments"] is not None and not isinstance(response["coverage_assessments"], list):
        raise KnifeReasoningOrchestrationError("coverage_assessments must be a list or null")
    if response["joint_candidate_analyses"] is not None and not isinstance(response["joint_candidate_analyses"], list):
        raise KnifeReasoningOrchestrationError("joint_candidate_analyses must be a list or null")
    if response["plan"] is None:
        if not isinstance(response["blocked_reason"], str) or not response["blocked_reason"].strip():
            raise KnifeReasoningOrchestrationError("a blocked plan requires an explicit blocked_reason")
        if response["knife_predictions"] is not None and not isinstance(response["knife_predictions"], list):
            raise KnifeReasoningOrchestrationError("knife_predictions must be a list or null")
        return {
            "orchestration_status": "blocked_no_plan",
            "request_digest": request_digest,
            "backend_output_digest": hashlib.sha256(
                _canonical(response).encode("utf-8")
            ).hexdigest(),
            "blocked_reason": response["blocked_reason"],
            # These are unadjudicated Knife proposals returned to the host
            # for Engine review. They are not persisted as plans or evidence.
            "knife_predictions": response["knife_predictions"],
            "coverage_assessments": response["coverage_assessments"],
            "joint_candidate_analyses": response["joint_candidate_analyses"],
            "engine_review_required": True,
            "plan_recorded": False,
            "engine_adjudication": "not_performed",
            "formal_candidate_state_mutated": False,
        }
    if response["blocked_reason"] is not None:
        raise KnifeReasoningOrchestrationError("blocked_reason must be null when a plan is submitted")
    if not isinstance(response["knife_predictions"], list):
        raise KnifeReasoningOrchestrationError("knife_predictions must be an explicit list")
    if not isinstance(response["coverage_assessments"], list):
        raise KnifeReasoningOrchestrationError("coverage_assessments must be an explicit list")
    if not isinstance(response["joint_candidate_analyses"], list):
        raise KnifeReasoningOrchestrationError("joint_candidate_analyses must be an explicit list")
    result = submit_knife_plan(
        coordinator=coordinator,
        engine_handoff=engine_handoff,
        knife_predictions=response["knife_predictions"],
        coverage_assessments=response["coverage_assessments"],
        joint_candidate_analyses=response["joint_candidate_analyses"],
        plan=response["plan"],
        idempotency_key=idempotency_key,
        safety_authorization=safety_authorization,
        safety_authorization_verifier=safety_authorization_verifier,
    )
    return {
        "orchestration_status": "plan_recorded",
        "request_digest": request_digest,
        "backend_output_digest": hashlib.sha256(
            _canonical(response).encode("utf-8")
        ).hexdigest(),
        "submission": result,
        "plan_recorded": True,
        "engine_adjudication": "not_performed",
        "formal_candidate_state_mutated": False,
    }
