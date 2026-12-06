"""Host adapter for the Knife-owned prediction -> discrimination -> plan path.

The adapter is intentionally separate from Engine adjudication. It validates
Knife outputs and records a Knife plan; it never changes candidate state.
"""
from __future__ import annotations
from typing import Any

from knife_prediction_derivation import (
    build_knife_prediction_context, validate_knife_predictions,
)
from knife_discrimination_analysis import analyze_knife_discrimination
from knife_plan_contract import validate_knife_plan
from knife_action_authorization import validate_host_action_authorization
from knife_component_localization import validate_component_localization
from knife_joint_candidate_analysis import analyze_joint_candidate_relationships
from knife_candidate_gap_review import review_candidate_coverage

class KnifeSubmissionError(ValueError):
    pass

def submit_knife_plan(*, coordinator: Any, engine_handoff: dict[str, Any],
                      knife_predictions: list[dict[str, Any]],
                      coverage_assessments: list[dict[str, Any]],
                      plan: dict[str, Any], idempotency_key: str,
                      safety_authorization: dict[str, Any] | None = None,
                      safety_authorization_verifier: Any | None = None,
                      joint_candidate_analyses: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Validate a complete Knife plan before the coordinator persists it."""
    if not callable(getattr(coordinator, "record_knife_plan", None)):
        raise TypeError("coordinator must expose record_knife_plan")
    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        raise ValueError("idempotency_key required")
    context = build_knife_prediction_context(engine_handoff)
    prediction_set = validate_knife_predictions(context, knife_predictions)
    discrimination = analyze_knife_discrimination(prediction_set)
    joint_analysis = analyze_joint_candidate_relationships(
        context, prediction_set, joint_candidate_analyses if joint_candidate_analyses is not None else []
    )
    allowed_coverage_refs = {p["knife_prediction_id"] for p in prediction_set["knife_predictions"]}
    candidate_prediction_refs = {ref: [] for ref in context["candidate_refs"]}
    for prediction in prediction_set["knife_predictions"]:
        candidate_prediction_refs[prediction["candidate_ref"]].append(prediction["knife_prediction_id"])
    allowed_coverage_refs.update(f["source_ref"] for f in context["symptom_facts"])
    allowed_coverage_refs.update(ref for member in context["members"] for ref in member["knowledge_refs"])
    topology_snapshot = engine_handoff.get("asset_topology_snapshot")
    if isinstance(topology_snapshot, dict):
        for node in topology_snapshot.get("nodes", []):
            if isinstance(node, dict) and isinstance(node.get("source_ref"), str):
                allowed_coverage_refs.add(node["source_ref"])
    selected_ids = set(plan.get("knife_prediction_ids", [])) if isinstance(plan, dict) else set()
    selected_candidate_refs = {
        p["candidate_ref"] for p in prediction_set["knife_predictions"]
        if p["knife_prediction_id"] in selected_ids
    }
    joint_by_candidate = {x["candidate_ref"]: x for x in joint_analysis["joint_analyses"]}
    selected_prediction_ids = set(plan.get("knife_prediction_ids", [])) if isinstance(plan, dict) else set()
    required_member_roles = {}
    for candidate_ref in selected_candidate_refs:
        joint = joint_by_candidate.get(candidate_ref)
        if joint is not None and joint.get("analysis_status") != "derived":
            raise KnifeSubmissionError("jointly_required candidate relationship is not fully derived; return to Engine/Knife review")
        if joint is not None:
            selected_members = {
                p["identity_snapshot"]["registration_id"]
                for p in prediction_set["knife_predictions"]
                if p.get("candidate_ref") == candidate_ref
                and p["knife_prediction_id"] in selected_prediction_ids
            }
            if selected_members != set(joint["member_registration_ids"]):
                raise KnifeSubmissionError("a jointly_required field plan must select every member prediction")
            for member in context["members"]:
                if member.get("candidate_ref") == candidate_ref:
                    rid = member["identity_snapshot"]["registration_id"]
                    required_member_roles[rid] = {
                        "causal_role": member.get("causal_role"),
                        "causal_role_type": member.get("causal_role_type"),
                    }
    coverage_review = review_candidate_coverage(
        candidate_snapshot_ref=context["candidate_snapshot_ref"],
        state_packet_ref=context["state_packet_ref"],
        candidate_refs=context["candidate_refs"],
        symptom_facts=context["symptom_facts"],
        assessments=coverage_assessments,
        candidate_prediction_refs=candidate_prediction_refs,
        allowed_basis_refs=sorted(allowed_coverage_refs),
    )
    if coverage_review["review_status"] != "candidate_coverage_sufficient":
        raise KnifeSubmissionError("Engine candidate review required before Knife may submit a field plan")
    localization_receipt = validate_component_localization(
        assessment=plan.get("localization_assessment"),
        topology_snapshot=topology_snapshot,
        allowed_basis_refs=sorted(allowed_coverage_refs),
        required_member_roles=required_member_roles,
    )
    authorization_receipt = validate_host_action_authorization(
        plan=plan, authorization=safety_authorization,
        verifier=safety_authorization_verifier,
    )
    plan_receipt = validate_knife_plan(
        prediction_set=prediction_set,
        discrimination=discrimination,
        plan=plan,
        safety_authorization_receipt=authorization_receipt,
    )
    # Preserve the submitted plan verbatim except for append-only audit receipts.
    payload = dict(plan)
    payload["knife_prediction_set"] = prediction_set
    payload["knife_discrimination_analysis"] = discrimination
    payload["knife_candidate_coverage_review"] = coverage_review
    payload["knife_joint_candidate_analysis"] = joint_analysis
    payload["knife_plan_contract_receipt"] = plan_receipt
    payload["host_safety_authorization_receipt"] = authorization_receipt
    payload["knife_component_localization_receipt"] = localization_receipt
    payload["engine_handoff_ref"] = context["state_packet_ref"]
    stored = coordinator.record_knife_plan(payload, idempotency_key=idempotency_key)
    return {
        "stored_event": stored,
        "prediction_set_digest": prediction_set["prediction_set_digest"],
        "discrimination": discrimination,
        "coverage_review": coverage_review,
        "joint_candidate_analysis": joint_analysis,
        "plan_contract_receipt": plan_receipt,
        "host_safety_authorization_receipt": authorization_receipt,
        "component_localization_receipt": localization_receipt,
        "formal_candidate_state_mutated": False,
        "engine_adjudication": "not_performed",
    }
