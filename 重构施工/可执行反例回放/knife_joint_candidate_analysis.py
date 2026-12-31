"""Knife-owned analysis of jointly-required candidate member relationships."""
from __future__ import annotations
from typing import Any

class KnifeJointAnalysisError(ValueError):
    pass

REQUIRED_FIELDS = (
    "joint_analysis_id", "candidate_ref", "member_registration_ids",
    "causal_link", "interaction_sequence", "shared_preconditions",
    "joint_expected_outcome_signature", "single_member_insufficiency",
    "falsifying_joint_result", "basis_refs", "member_prediction_contrasts", "analysis_status",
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
    # Preserve Engine-owned evidence/causal provenance through the sealed handoff.
    # Knife joint analysis may cite the sources used for member roles, causal links,
    # and the case facts that the Engine passed into this same handoff.
    for fact in context.get("symptom_facts", []):
        if isinstance(fact, dict) and isinstance(fact.get("source_ref"), str):
            allowed_basis_refs.add(fact["source_ref"])
    for member in context["members"]:
        allowed_basis_refs.add(member.get("definition_source_ref"))
        allowed_basis_refs.update(member.get("axis_sources", {}).values())
        allowed_basis_refs.update(member.get("knowledge_refs", []))
        for field in ("role_basis_ref", "necessity_basis_ref", "falsification_axis_ref"):
            value = member.get(field)
            if isinstance(value, str) and value.strip():
                allowed_basis_refs.add(value)
        joint = member.get("joint_explanation")
        if isinstance(joint, dict):
            for link in joint.get("causal_links", []):
                if isinstance(link, dict) and isinstance(link.get("causal_basis_ref"), str):
                    allowed_basis_refs.add(link["causal_basis_ref"])
            boundary = joint.get("evidence_boundary", {})
            if isinstance(boundary, dict):
                for field in ("direct_support_refs", "counterevidence_refs"):
                    refs = boundary.get(field, [])
                    if isinstance(refs, list):
                        allowed_basis_refs.update(
                            ref for ref in refs if isinstance(ref, str) and ref.strip()
                        )
    allowed_basis_refs.discard(None)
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
        candidate_predictions = [
            p for p in prediction_set["knife_predictions"] if p.get("candidate_ref") == ref
        ]
        predicted_members = {p["identity_snapshot"]["registration_id"] for p in candidate_predictions}
        if item["analysis_status"] == "derived" and predicted_members != set(expected_members):
            raise KnifeJointAnalysisError("derived joint analysis requires a prediction for every member")
        if item["analysis_status"] == "derived":
            insufficient_predictions = [
                p["knife_prediction_id"] for p in candidate_predictions
                if p.get("prediction_status") != "derived"
                or p.get("observability_status") != "observable"
            ]
            if insufficient_predictions:
                raise KnifeJointAnalysisError(
                    "derived joint analysis requires every member prediction to be derived and observable; "
                    f"insufficient={sorted(insufficient_predictions)}"
                )
        contrasts = item.get("member_prediction_contrasts")
        if not isinstance(contrasts, list):
            raise KnifeJointAnalysisError("member_prediction_contrasts must be an explicit list")
        prediction_by_id = {p["knife_prediction_id"]: p for p in candidate_predictions}
        selected_pairs: dict[tuple[str, str], dict[str, Any]] = {}
        required_pairs = {
            tuple(sorted((left, right)))
            for i, left in enumerate(expected_members)
            for right in expected_members[i + 1:]
        }
        allowed_distinguishing_fields = {
            "physical_quantity", "measurement_point_or_node", "trigger_window",
            "machine_state", "expected_outcome_signature", "falsifying_outcome_signature",
        }
        for ci, contrast in enumerate(contrasts):
            if not isinstance(contrast, dict):
                raise KnifeJointAnalysisError(f"member_prediction_contrasts[{ci}] must be an object")
            pair_ids = contrast.get("member_registration_ids")
            prediction_ids = contrast.get("knife_prediction_ids")
            if (not isinstance(pair_ids, list) or len(pair_ids) != 2
                    or any(not isinstance(x, str) or not x.strip() for x in pair_ids)
                    or pair_ids != sorted(set(pair_ids))):
                raise KnifeJointAnalysisError("each member prediction contrast needs two sorted unique registration IDs")
            pair_key = tuple(pair_ids)
            if pair_key not in required_pairs or pair_key in selected_pairs:
                raise KnifeJointAnalysisError("member prediction contrast is duplicate or outside the joint member pair set")
            if (not isinstance(prediction_ids, list) or len(prediction_ids) != 2
                    or any(not isinstance(x, str) or x not in prediction_by_id for x in prediction_ids)
                    or len(set(prediction_ids)) != 2):
                raise KnifeJointAnalysisError("each member prediction contrast must reference two known candidate-member predictions")
            linked = {
                prediction_by_id[prediction_ids[0]]["identity_snapshot"]["registration_id"],
                prediction_by_id[prediction_ids[1]]["identity_snapshot"]["registration_id"],
            }
            if linked != set(pair_ids):
                raise KnifeJointAnalysisError("contrast prediction IDs do not bind the named member pair")
            ordered_predictions = [
                next(prediction_by_id[pid] for pid in prediction_ids
                     if prediction_by_id[pid]["identity_snapshot"]["registration_id"] == rid)
                for rid in pair_ids
            ]
            fields = contrast.get("distinguishing_fields")
            if (not isinstance(fields, list) or not fields
                    or len(fields) != len(set(fields))
                    or any(field not in allowed_distinguishing_fields for field in fields)):
                raise KnifeJointAnalysisError("distinguishing_fields must name observable prediction fields")
            actual_differences = {
                field for field in allowed_distinguishing_fields
                if ordered_predictions[0].get(field) != ordered_predictions[1].get(field)
            }
            if not set(fields).issubset(actual_differences):
                raise KnifeJointAnalysisError("claimed distinguishing fields do not differ in the referenced member predictions")
            if not isinstance(contrast.get("explanation"), str) or not contrast["explanation"].strip():
                raise KnifeJointAnalysisError("member prediction contrast needs an explicit causal explanation")
            basis = contrast.get("basis_refs")
            if (not isinstance(basis, list) or not basis
                    or len(basis) != len(set(basis))
                    or any(not isinstance(x, str) or not x.strip() for x in basis)
                    or not set(prediction_ids).issubset(set(basis))):
                raise KnifeJointAnalysisError("contrast basis_refs must cite both referenced Knife predictions")
            if set(basis) - allowed_basis_refs:
                raise KnifeJointAnalysisError("contrast basis_refs include references outside the trusted Engine/Knife context")
            selected_pairs[pair_key] = dict(contrast)
        if item["analysis_status"] == "derived" and set(selected_pairs) != required_pairs:
            raise KnifeJointAnalysisError("derived joint analysis requires a discriminating contrast for every member pair")
        role_rows = []
        for member in grouped[ref]:
            role_rows.append({
                "registration_id": member["identity_snapshot"]["registration_id"],
                "causal_role": member.get("causal_role"),
                "causal_role_type": member.get("causal_role_type"),
                "role_status": member.get("role_status"),
                "role_basis_ref": member.get("role_basis_ref"),
                "necessity_basis_ref": member.get("necessity_basis_ref"),
                "falsification_axis_ref": member.get("falsification_axis_ref"),
            })
        enriched = dict(item)
        enriched["member_roles_from_engine"] = role_rows
        by_ref[ref] = enriched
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
