"""Knife-owned analysis of jointly-required candidate member relationships."""
from __future__ import annotations
from typing import Any

class KnifeJointAnalysisError(ValueError):
    pass

REQUIRED_FIELDS = (
    "joint_analysis_id", "candidate_ref", "member_registration_ids",
    "causal_link", "interaction_sequence", "shared_preconditions",
    "joint_expected_outcome_signature", "single_member_insufficiency",
    "falsifying_joint_result", "basis_refs", "analysis_status",
)

def analyze_joint_candidate_relationships(context: dict[str, Any],
                                          prediction_set: dict[str, Any],
                                          analyses: Any) -> dict[str, Any]:
    if not isinstance(context, dict) or not isinstance(context.get("members"), list):
        raise KnifeJointAnalysisError("validated Engine-to-Knife context required")
    if not isinstance(prediction_set, dict) or prediction_set.get("contract_status") != "structurally_valid":
        raise KnifeJointAnalysisError("validated Knife prediction set required")
    if not isinstance(analyses, list):
        raise KnifeJointAnalysisError("joint_candidate_analyses must be an explicit list")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for member in context["members"]:
        grouped.setdefault(member["candidate_ref"], []).append(member)
    joint_refs = {
        ref for ref, members in grouped.items()
        if any(m.get("composition_type") == "jointly_required" for m in members)
    }
    if any(
        any(m.get("composition_type") != "jointly_required" for m in members)
        for ref, members in grouped.items() if ref in joint_refs
    ):
        raise KnifeJointAnalysisError("candidate composition type is inconsistent across members")
    if any(
        m.get("composition_type") not in ("single_mechanism", "jointly_required")
        for members in grouped.values() for m in members
    ):
        raise KnifeJointAnalysisError("unknown candidate composition_type")
    allowed_basis_refs = {p.get("knife_prediction_id") for p in prediction_set["knife_predictions"]}
    for member in context["members"]:
        allowed_basis_refs.add(member.get("definition_source_ref"))
        allowed_basis_refs.update(member.get("axis_sources", {}).values())
        allowed_basis_refs.update(member.get("knowledge_refs", []))
    by_ref: dict[str, dict[str, Any]] = {}
    seen_ids = set()
    for index, item in enumerate(analyses):
        if not isinstance(item, dict):
            raise KnifeJointAnalysisError(f"joint analyses[{index}] must be an object")
        missing = [k for k in REQUIRED_FIELDS if k not in item]
        if missing:
            raise KnifeJointAnalysisError(f"joint analyses[{index}] missing fields: {missing}")
        jid, ref = item["joint_analysis_id"], item["candidate_ref"]
        if not isinstance(jid, str) or not jid.strip() or jid in seen_ids:
            raise KnifeJointAnalysisError("joint_analysis_id must be non-empty and unique")
        seen_ids.add(jid)
        if ref not in joint_refs or ref in by_ref:
            raise KnifeJointAnalysisError("joint analysis must resolve to one unique jointly_required candidate")
        expected_members = sorted(
            m["identity_snapshot"]["registration_id"] for m in grouped[ref]
        )
        actual_members = item.get("member_registration_ids")
        if (not isinstance(actual_members, list) or len(actual_members) != len(set(actual_members))
                or sorted(actual_members) != expected_members):
            raise KnifeJointAnalysisError("joint analysis must cover every exact member registration once")
        for field in ("causal_link", "interaction_sequence", "falsifying_joint_result"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise KnifeJointAnalysisError(f"{field} must be explicit")
        if not isinstance(item.get("shared_preconditions"), list) or not item["shared_preconditions"] or any(
            not isinstance(x, str) or not x.strip() for x in item["shared_preconditions"]
        ):
            raise KnifeJointAnalysisError("shared_preconditions must be explicit")
        signature = item.get("joint_expected_outcome_signature")
        if not isinstance(signature, dict) or not signature:
            raise KnifeJointAnalysisError("joint_expected_outcome_signature must be structured")
        insufficiency = item.get("single_member_insufficiency")
        if not isinstance(insufficiency, dict) or set(insufficiency) != set(expected_members) or any(
            not isinstance(v, str) or not v.strip() for v in insufficiency.values()
        ):
            raise KnifeJointAnalysisError("each member needs an explicit single-member insufficiency statement")
        if not isinstance(item.get("basis_refs"), list) or not item["basis_refs"] or len(item["basis_refs"]) != len(set(item["basis_refs"])) or any(
            not isinstance(x, str) or not x.strip() for x in item["basis_refs"]
        ):
            raise KnifeJointAnalysisError("basis_refs must be non-empty unique traceable references")
        unknown_refs = sorted(set(item["basis_refs"]) - allowed_basis_refs)
        if unknown_refs:
            raise KnifeJointAnalysisError(f"joint analysis basis_refs contain references outside trusted Engine/Knife context: {unknown_refs}")
        if item.get("analysis_status") not in ("derived", "partial", "blocked", "needs_engine_review"):
            raise KnifeJointAnalysisError("invalid joint analysis status")
        predicted_members = {
            p["identity_snapshot"]["registration_id"]
            for p in prediction_set["knife_predictions"] if p.get("candidate_ref") == ref
        }
        if item["analysis_status"] == "derived" and predicted_members != set(expected_members):
            raise KnifeJointAnalysisError("derived joint analysis requires a prediction for every member")
        by_ref[ref] = dict(item)
    missing_refs = sorted(joint_refs - set(by_ref))
    if missing_refs:
        raise KnifeJointAnalysisError(f"joint candidate analyses missing: {missing_refs}")
    return {
        "case_id": context["case_id"],
        "state_packet_ref": context["state_packet_ref"],
        "candidate_snapshot_ref": context["candidate_snapshot_ref"],
        "joint_analyses": [by_ref[k] for k in sorted(by_ref)],
        "contract_status": "structurally_valid",
        "physical_validity_status": "not_assessed_by_contract",
        "formal_candidate_state_mutated": False,
    }
