"""Blind-safe Engine mechanism drafting and separately reviewed registration.

The target model may propose mechanism drafts, but cannot issue Engine identities,
approve claims, activate registrations, create candidate scores or publish state.
An explicit Engine review record is required before each durable identity is issued.
"""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Callable

FORBIDDEN_KEYS = {
    "root_cause", "rootcause", "correct_answer", "answer_key",
    "final_diagnosis", "diagnosis_result", "repair_result", "repair_action",
    "actual_fault", "known_solution", "resolution", "solution",
}
MAX_FACTS = 100
MAX_DRAFTS = 6
IDENTITY_PAYLOAD_FIELDS = (
    "semantic_claim", "failure_mode", "physical_process",
    "necessary_conditions", "falsification_axes", "source_fact_ids",
)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _forbidden(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_").replace(" ", "_")
            if normalized in FORBIDDEN_KEYS or _forbidden(child):
                return True
    elif isinstance(value, list):
        return any(_forbidden(item) for item in value)
    return False


def _digest(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def build_mechanism_draft_request(packet: dict[str, Any]) -> dict[str, Any]:
    """Build an answer-blind request for competing physical mechanism drafts."""
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        raise ValueError("Engine-owned packet required")
    if _forbidden(packet):
        raise ValueError("answer-bearing fields detected; mechanism drafting blocked")
    case_id, run_id = packet.get("case_id"), packet.get("run_id")
    if not _text(case_id) or not _text(run_id):
        raise ValueError("Engine case_id and run_id are required")
    facts = packet.get("engine_fact_registry")
    if not isinstance(facts, list) or not facts or len(facts) > MAX_FACTS:
        raise ValueError(f"engine_fact_registry must contain 1..{MAX_FACTS} facts")
    safe_facts, seen = [], set()
    for index, fact in enumerate(facts):
        if not isinstance(fact, dict):
            raise ValueError(f"engine_fact_registry[{index}] must be an object")
        fact_id, status, statement = (
            fact.get("fact_id"), fact.get("epistemic_status"), fact.get("statement")
        )
        if not _text(fact_id) or fact_id in seen:
            raise ValueError("Engine fact IDs must be unique non-empty text")
        if status not in ("observed", "inferred", "unknown") or not _text(statement):
            raise ValueError(f"Engine fact {fact_id} has invalid epistemic status or statement")
        seen.add(fact_id)
        row = {"fact_id": fact_id, "epistemic_status": status,
               "statement": statement[:2000]}
        for field in ("fact_type", "value", "unit", "source", "observed_at", "window_id"):
            if field in fact:
                value = fact[field]
                if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                    raise ValueError(f"Engine fact {fact_id}.{field} must be scalar")
                row[field] = value[:2000] if isinstance(value, str) else value
        safe_facts.append(row)

    context = packet.get("equipment_context")
    if not isinstance(context, dict) or not context:
        raise ValueError("structured Engine equipment_context is required")
    safe_context = {}
    for key, value in context.items():
        if key not in ("asset_type", "equipment_name", "function", "subsystems",
                       "operating_mode", "normal_sequence", "current_state", "constraints"):
            continue
        if isinstance(value, str):
            safe_context[key] = value[:2000]
        elif isinstance(value, list) and len(value) <= 50 and all(isinstance(x, str) for x in value):
            safe_context[key] = [x[:1000] for x in value]
        else:
            raise ValueError(f"equipment_context.{key} must be text or a list of text")
    if not safe_context:
        raise ValueError("equipment_context has no supported structural fields")

    payload = {"case_id": case_id, "run_id": run_id,
               "equipment_context": safe_context, "engine_facts": safe_facts}
    return {
        "status": "ready_for_model",
        "request_id": _digest(payload),
        "system_prompt": (
            "Propose 2 to 6 genuinely competing industrial equipment failure-mechanism drafts. "
            "Use only supplied Engine facts and equipment context. For each draft return draft_id, "
            "semantic_claim, failure_mode, physical_process, necessary_conditions, falsification_axes, "
            "and source_fact_ids. Every source_fact_id must cite an observed or inferred supplied fact. "
            "Do not invent components, topology, thresholds, measurements, instrument locations, "
            "safety permissions or manufacturer limits. Unknown facts are not causal support. "
            "Do not emit mechanism_id, registration_id, revision_id, scores, root cause, answer or repair. "
            "These are unapproved proposals for a separate Engine review, not registered mechanisms. "
            "Return only JSON with a drafts array or an insufficient_evidence status and reason."
        ),
        "input_payload": payload,
        "provider_invocation": "external_target_model_adapter_required",
    }


def validate_mechanism_draft_response(
    packet: dict[str, Any], response: str | dict[str, Any]
) -> dict[str, Any]:
    """Validate proposals and return a review queue; never issue identity or approval."""
    try:
        request = build_mechanism_draft_request(packet)
    except ValueError as exc:
        return {"status": "blocked", "errors": [str(exc)]}
    if isinstance(response, str):
        try:
            parsed = json.loads(response)
        except json.JSONDecodeError as exc:
            return {"status": "rejected", "errors": [f"model response is not valid JSON: {exc.msg}"]}
    elif isinstance(response, dict):
        parsed = response
    else:
        return {"status": "rejected", "errors": ["model response must be JSON text or object"]}
    if _forbidden(parsed):
        return {"status": "rejected", "errors": ["answer-bearing model output is prohibited"]}
    if parsed.get("status") == "insufficient_evidence":
        reason = parsed.get("reason")
        if not _text(reason):
            return {"status": "rejected", "errors": ["insufficient_evidence requires a non-empty reason"]}
        return {"status": "insufficient_evidence", "reason": reason,
                "request_id": request["request_id"]}
    drafts = parsed.get("drafts")
    if not isinstance(drafts, list) or not 2 <= len(drafts) <= MAX_DRAFTS:
        return {"status": "rejected", "errors": [f"model must return 2..{MAX_DRAFTS} mechanism drafts"]}
    facts = {row["fact_id"]: row for row in request["input_payload"]["engine_facts"]}
    seen_ids, seen_claims, seen_modes = set(), set(), set()
    review_queue = []
    for index, draft in enumerate(drafts):
        prefix = f"drafts[{index}]"
        if not isinstance(draft, dict):
            return {"status": "rejected", "errors": [f"{prefix} must be an object"]}
        forbidden_identity = {"mechanism_id", "registration_id", "revision_id",
                             "confidence_value", "score", "approved", "review_status"}
        if forbidden_identity.intersection(draft):
            return {"status": "rejected", "errors": [f"{prefix} cannot supply Engine identity, score or review fields"]}
        draft_id = draft.get("draft_id")
        if not _text(draft_id) or draft_id in seen_ids:
            return {"status": "rejected", "errors": ["draft_id values must be unique non-empty text"]}
        seen_ids.add(draft_id)
        for field in IDENTITY_PAYLOAD_FIELDS[:-1]:
            value = draft.get(field)
            if field in ("necessary_conditions", "falsification_axes"):
                if not isinstance(value, list) or not value or any(not _text(item) for item in value):
                    return {"status": "rejected", "errors": [f"{prefix}.{field} must be a non-empty list of text"]}
            elif not _text(value):
                return {"status": "rejected", "errors": [f"{prefix}.{field} must be explicit non-empty text"]}
        claim, mode = draft["semantic_claim"].strip().casefold(), draft["failure_mode"].strip().casefold()
        if claim in seen_claims or mode in seen_modes:
            return {"status": "rejected", "errors": ["mechanism drafts must contain distinct claims and failure modes"]}
        seen_claims.add(claim)
        seen_modes.add(mode)
        source_ids = draft.get("source_fact_ids")
        if (not isinstance(source_ids, list) or not source_ids
                or any(not _text(fid) for fid in source_ids)
                or len(source_ids) != len(set(source_ids))):
            return {"status": "rejected", "errors": [f"{prefix}.source_fact_ids must be unique non-empty fact IDs"]}
        if any(fid not in facts or facts[fid]["epistemic_status"] not in ("observed", "inferred")
               for fid in source_ids):
            return {"status": "rejected", "errors": [f"{prefix} cites missing, unknown or ungrounded Engine facts"]}
        payload = {field: draft[field] for field in IDENTITY_PAYLOAD_FIELDS}
        review_queue.append({
            "draft_id": draft_id,
            "proposed_identity_payload": payload,
            "source_fact_statements": [facts[fid] for fid in source_ids],
            "review_status": "pending_engine_review",
        })
    return {
        "status": "review_required",
        "request_id": request["request_id"],
        "draft_count": len(review_queue),
        "review_queue": review_queue,
        "notice": "No mechanism identity, registration, revision, approval, score or candidate row has been issued.",
    }


def register_reviewed_mechanism_drafts(
    *,
    case_id: str,
    run_id: str,
    review_queue: dict[str, Any],
    review_decisions: dict[str, dict[str, Any]],
    fact_registry: list[dict[str, Any]],
    mechanism_registry: Any,
) -> dict[str, Any]:
    """Issue active identities only for complete, explicitly approved Engine reviews."""
    if not _text(case_id) or not _text(run_id):
        return {"status": "blocked", "errors": ["case_id and run_id are required"]}
    if not isinstance(review_queue, dict) or review_queue.get("status") != "review_required":
        return {"status": "blocked", "errors": ["a validated review_required queue is required"]}
    rows = review_queue.get("review_queue")
    if not isinstance(rows, list) or not rows:
        return {"status": "blocked", "errors": ["review queue is empty"]}
    if not isinstance(review_decisions, dict) or set(review_decisions) != {row.get("draft_id") for row in rows}:
        return {"status": "blocked", "errors": ["exactly one Engine review decision pair is required for every draft"]}
    if not callable(getattr(mechanism_registry, "register_new", None)) or not callable(
        getattr(mechanism_registry, "transition_status", None)
    ):
        return {"status": "blocked", "errors": ["Engine mechanism registry interface is required"]}

    prepared = []
    errors = []
    for row in rows:
        draft_id = row.get("draft_id")
        pair = review_decisions.get(draft_id)
        if not isinstance(pair, dict):
            errors.append(f"{draft_id}: Engine review decision pair is required")
            continue
        registration_decision, activation_decision = pair.get("registration"), pair.get("activation")
        for label, decision in (("registration", registration_decision), ("activation", activation_decision)):
            if (not isinstance(decision, dict) or decision.get("owner") != "Engine"
                    or decision.get("review_status") != "approved"
                    or decision.get("review_scope") != "mechanism_identity_and_physical_claim"
                    or not _text(decision.get("decision_id")) or not _text(decision.get("review_ref"))):
                errors.append(f"{draft_id}: approved Engine {label} decision with scope and review reference is required")
        payload = row.get("proposed_identity_payload")
        if not isinstance(payload, dict) or _forbidden(payload):
            errors.append(f"{draft_id}: proposed identity payload is malformed or answer-bearing")
            continue
        try:
            validator = getattr(mechanism_registry, "_validate_facts", None)
            if not callable(validator):
                raise ValueError("registry fact validator is unavailable")
            validator(payload, fact_registry)
        except (ValueError, TypeError) as exc:
            errors.append(f"{draft_id}: {exc}")
            continue
        prepared.append((draft_id, payload, registration_decision, activation_decision))
    if errors:
        return {"status": "blocked", "errors": errors}
    if len(prepared) != len(rows):
        return {"status": "blocked", "errors": ["not all drafts passed preflight"]}

    issued = []
    try:
        for draft_id, payload, registration_decision, activation_decision in prepared:
            created = mechanism_registry.register_new(
                case_id=case_id, run_id=run_id, decision=registration_decision,
                payload=payload, fact_registry=fact_registry,
            )
            activated = mechanism_registry.transition_status(
                registration_id=created["registration_id"], new_status="active",
                decision=activation_decision,
            )
            issued.append({
                "draft_id": draft_id,
                "mechanism_id": created["mechanism_id"],
                "registration_id": created["registration_id"],
                "revision_id": created["revision_id"],
                "registration_status": activated["status"],
            })
    except (ValueError, RuntimeError, TypeError) as exc:
        return {"status": "partial_registration_failure", "issued": issued,
                "errors": [str(exc)], "notice": "Do not retry blindly; reconcile the append-only registry first."}
    return {
        "status": "registered_active",
        "case_id": case_id,
        "run_id": run_id,
        "registered_count": len(issued),
        "mechanism_identity_snapshots": issued,
        "notice": "Engine review decisions authorized identity issuance; this does not establish physical truth or root-cause correctness.",
    }



def bind_registered_mechanisms_for_physical_generation(
    *,
    packet: dict[str, Any],
    registration_result: dict[str, Any],
    mechanism_registry: Any,
) -> dict[str, Any]:
    """Attach only registry-read active identity snapshots to a physical-model packet."""
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return {"status": "blocked", "errors": ["Engine-owned packet required"]}
    if not isinstance(registration_result, dict) or registration_result.get("status") != "registered_active":
        return {"status": "blocked", "errors": ["registered_active mechanism result is required"]}
    if (registration_result.get("case_id") != packet.get("case_id")
            or registration_result.get("run_id") != packet.get("run_id")):
        return {"status": "blocked", "errors": ["mechanism registration case/run does not match packet"]}
    rows = registration_result.get("mechanism_identity_snapshots")
    if not isinstance(rows, list) or not rows:
        return {"status": "blocked", "errors": ["registered mechanism identity set is empty"]}
    mechanism_ids = [row.get("mechanism_id") if isinstance(row, dict) else None for row in rows]
    if (any(not _text(mid) for mid in mechanism_ids)
            or len(mechanism_ids) != len(set(mechanism_ids))):
        return {"status": "blocked", "errors": ["registered mechanism IDs must be unique non-empty values"]}
    try:
        active_ids = mechanism_registry.active_mechanism_ids(
            case_id=packet["case_id"], run_id=packet["run_id"]
        )
        if sorted(mechanism_ids) != active_ids:
            return {"status": "blocked", "errors": [
                "registered mechanism result does not cover the complete active Engine mechanism set"
            ]}
        identities = mechanism_registry.identity_snapshot(
            case_id=packet["case_id"], run_id=packet["run_id"],
            mechanism_ids=mechanism_ids,
        )
    except (ValueError, RuntimeError, TypeError) as exc:
        return {"status": "blocked", "errors": [str(exc)]}
    supplied = {
        row["mechanism_id"]: {
            key: row.get(key) for key in ("mechanism_id", "registration_id", "revision_id")
        }
        for row in rows
    }
    authoritative = {
        row["mechanism_id"]: {
            key: row.get(key) for key in ("mechanism_id", "registration_id", "revision_id")
        }
        for row in identities
    }
    if supplied != authoritative:
        return {"status": "blocked", "errors": [
            "registration result identity triples differ from current Engine registry"
        ]}
    prepared = copy.deepcopy(packet)
    prepared["engine_mechanism_ids"] = sorted(mechanism_ids)
    prepared["mechanism_identity_snapshots"] = identities
    return {
        "status": "ready_for_physical_hypothesis_generation",
        "packet": prepared,
        "mechanism_count": len(identities),
        "notice": "Only registry-read identity triples were attached; physical graph generation remains a separate target-model step.",
    }

def invoke_mechanism_draft_model(
    packet: dict[str, Any], model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]]
) -> dict[str, Any]:
    if not callable(model_adapter):
        raise ValueError("configured target-model adapter callable is required")
    request = build_mechanism_draft_request(packet)
    result = validate_mechanism_draft_response(packet, model_adapter(request))
    result["request_id"] = request["request_id"]
    result["provider_invocation"] = "adapter_called"
    return result
