"""Compile reviewed Engine candidate hypotheses into an immutable view snapshot.

This module does not discover mechanisms, infer missing topology, calculate c0,
or perform the L0 G1-G8 reasoning itself. It validates an Engine-authored,
case-bound generation and score decision, binds current registry identities,
and creates fresh snapshot-local view row IDs. Missing evidence is a hard block.
"""
from __future__ import annotations

import copy
import math
import uuid
from typing import Any

from engine_runtime.candidate_generation_audit import validate_candidate_generation_audit


FORBIDDEN_KEYS = {
    "root_cause", "rootcause", "correct_answer", "answer_key",
    "final_diagnosis", "diagnosis_result", "repair_result", "repair_action",
    "actual_fault", "known_solution", "resolution", "solution",
}
SCORE_DIMENSIONS = ("morphology_hook", "mechanism_similarity", "prior_strength")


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


def _unique_text_list(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not value or any(not _text(item) for item in value):
        raise ValueError(f"{field} must be a non-empty list of non-empty text")
    if len(value) != len(set(value)):
        raise ValueError(f"{field} must contain unique values")
    return value


def _validate_source_credential(credential: Any) -> dict[str, Any]:
    if not isinstance(credential, dict):
        raise ValueError("each new candidate requires an L0 G8 source_credential")
    kind = credential.get("kind")
    if kind == "structure":
        coordinates = (
            _text(credential.get("direction_card_id")),
            _text(credential.get("position_class")) and _text(credential.get("position_subclass")),
            _text(credential.get("five_chain_segment")),
        )
        if sum(bool(value) for value in coordinates) != 1:
            raise ValueError("structure credential must identify exactly one direction card, position class+subclass, or five-chain segment")
        if not _text(credential.get("source_ref")):
            raise ValueError("structure credential requires a replayable library source_ref")
    elif kind == "retrieval":
        required = ("retrieval_zone", "query_text", "retrieved_at", "source_grade", "source_ref")
        if any(not _text(credential.get(field)) for field in required):
            raise ValueError("retrieval credential requires zone, original query, retrieval time, source grade and source_ref")
        if credential["source_grade"] not in ("S1", "S2", "S3", "S4"):
            raise ValueError("retrieval credential source_grade must be S1..S4")
    elif kind == "field_fact":
        raise ValueError("field_fact credential can update an already legal row; it cannot create a new candidate row")
    else:
        raise ValueError("G8 source credential kind must be structure or retrieval")
    return credential


def _validate_score_decision(
    score: Any, case_id: str, facts: dict[str, dict[str, Any]],
    credential: dict[str, Any],
) -> tuple[float, list[str]]:
    if not isinstance(score, dict) or score.get("owner") != "Engine":
        raise ValueError("Engine-owned candidate score decision is required")
    if score.get("review_status") != "approved":
        raise ValueError("candidate c0 requires an approved Engine score decision")
    if score.get("case_id") != case_id:
        raise ValueError("candidate score decision must be bound to the current case_id")
    if not _text(score.get("decision_id")) or not _text(score.get("review_ref")):
        raise ValueError("candidate score decision_id and review_ref are required")
    value = score.get("confidence_value")
    if (not isinstance(value, (int, float)) or isinstance(value, bool)
            or not math.isfinite(value) or value < 0 or value > 1):
        raise ValueError("candidate confidence_value must be finite and within [0,1]")
    tested = score.get("evidence_state")
    if tested not in ("untested", "tested"):
        raise ValueError("candidate score evidence_state must be untested or tested")
    if tested == "untested" and value > 0.5:
        raise ValueError("L0 untested candidate confidence_value cannot exceed 0.5")
    basis = score.get("basis")
    if not isinstance(basis, dict) or set(basis) != set(SCORE_DIMENSIONS):
        raise ValueError("candidate score basis must explicitly cover morphology_hook, mechanism_similarity and prior_strength")
    refs = []
    for dimension in SCORE_DIMENSIONS:
        row = basis[dimension]
        if not isinstance(row, dict) or not _text(row.get("rationale")):
            raise ValueError(f"score basis {dimension} requires a case-specific rationale")
        source_refs = _unique_text_list(row.get("source_refs"), f"score basis {dimension}.source_refs")
        for source_ref in source_refs:
            fact = facts.get(source_ref)
            if fact is not None:
                if fact.get("epistemic_status") not in ("observed", "inferred"):
                    raise ValueError(f"score basis {dimension} cannot cite unknown fact {source_ref}")
            elif source_ref != credential.get("source_ref"):
                raise ValueError(f"score basis {dimension} source_ref is not present in the Engine fact registry or G8 credential")
        refs.extend(source_refs)
    return float(value), list(dict.fromkeys(refs))


def compile_engine_candidate_view(
    *,
    case_id: str,
    run_id: str,
    required_symptom_fact_ids: list[str],
    fact_registry: list[dict[str, Any]],
    mechanism_registry: Any,
    candidate_hypotheses: list[dict[str, Any]],
    capacity_declaration: dict[str, Any],
    generation_audit: dict[str, Any],
    previous_snapshot_id: str | None = None,
) -> dict[str, Any]:
    """Validate Engine-reviewed candidate rows and create a fresh candidate view."""
    if not _text(case_id) or not _text(run_id):
        return {"status": "blocked", "errors": ["Engine case_id and run_id are required"]}
    if not callable(getattr(mechanism_registry, "active_mechanism_ids", None)) or not callable(
        getattr(mechanism_registry, "identity_snapshot", None)
    ):
        return {"status": "blocked", "errors": ["Engine mechanism registry interface is required"]}
    try:
        required_symptoms = _unique_text_list(required_symptom_fact_ids, "required_symptom_fact_ids")
    except ValueError as exc:
        return {"status": "blocked", "errors": [str(exc)]}
    if not isinstance(fact_registry, list):
        return {"status": "blocked", "errors": ["Engine fact registry is required"]}
    facts = {
        row.get("fact_id"): row for row in fact_registry
        if isinstance(row, dict) and _text(row.get("fact_id"))
    }
    for fact_id in required_symptoms:
        if fact_id not in facts or facts[fact_id].get("epistemic_status") != "observed":
            return {"status": "blocked", "errors": [
                f"required symptom fact {fact_id} must exist and be Engine-observed"
            ]}
    if not isinstance(candidate_hypotheses, list) or not candidate_hypotheses:
        return {"status": "blocked", "errors": ["Engine candidate_hypotheses must be a non-empty list"]}
    if (not isinstance(capacity_declaration, dict)
            or capacity_declaration.get("owner") != "Engine"
            or capacity_declaration.get("case_id") != case_id
            or not isinstance(capacity_declaration.get("main_area_capacity"), int)
            or isinstance(capacity_declaration.get("main_area_capacity"), bool)
            or capacity_declaration.get("main_area_capacity") < 1
            or not _text(capacity_declaration.get("decision_id"))
            or not _text(capacity_declaration.get("review_ref"))):
        return {"status": "blocked", "errors": [
            "an Engine-owned, case-bound, positive per-run main-area capacity declaration with decision_id and review_ref is required"
        ]}
    if len(candidate_hypotheses) > capacity_declaration["main_area_capacity"]:
        return {
            "status": "capacity_declaration_exceeded",
            "candidate_count": len(candidate_hypotheses),
            "declared_main_area_capacity": capacity_declaration["main_area_capacity"],
            "errors": ["actual legal candidate count exceeds the declared main-area capacity; no candidate was dropped, demoted or truncated"],
        }
    generation_audit_result = validate_candidate_generation_audit(
        case_id=case_id, candidate_rows=candidate_hypotheses, audit=generation_audit
    )
    if generation_audit_result.get("status") != "structurally_complete":
        return {
            "status": "blocked_candidate_generation_audit",
            "errors": generation_audit_result.get("errors", ["candidate generation audit failed"]),
        }
    audit_capacity = generation_audit.get("g6_capacity_declaration", {})
    if (audit_capacity.get("declared_capacity") != capacity_declaration["main_area_capacity"]
            or audit_capacity.get("decision_id") != capacity_declaration["decision_id"]):
        return {"status": "blocked_candidate_generation_audit", "errors": [
            "G6 audit capacity and decision identity must exactly match the Engine capacity declaration used by the compiler"
        ]}

    try:
        mechanism_ids = mechanism_registry.active_mechanism_ids(case_id=case_id, run_id=run_id)
        if not mechanism_ids:
            raise ValueError("case/run has no active Engine mechanism registrations")
        identities = mechanism_registry.identity_snapshot(
            case_id=case_id, run_id=run_id, mechanism_ids=mechanism_ids
        )
    except (ValueError, RuntimeError, TypeError) as exc:
        return {"status": "blocked", "errors": [str(exc)]}
    identity_by_id = {row["mechanism_id"]: row for row in identities}

    normalized = []
    score_decision_ids = set()
    claims = set()
    for index, candidate in enumerate(candidate_hypotheses):
        prefix = f"candidate_hypotheses[{index}]"
        if not isinstance(candidate, dict) or _forbidden(candidate):
            return {"status": "blocked", "errors": [f"{prefix} is malformed or contains answer-bearing fields"]}
        claim = candidate.get("explanation_claim")
        if not _text(claim) or claim.strip().casefold() in claims:
            return {"status": "blocked", "errors": [f"{prefix}.explanation_claim must be unique non-empty text"]}
        claims.add(claim.strip().casefold())
        g1_layer = candidate.get("l0_g1_layer")
        if g1_layer not in ("unit_self_driven", "external_sustained_source", "display_measurement_distortion"):
            return {"status": "blocked", "errors": [
                f"{prefix}.l0_g1_layer must identify exactly one of the three L0 G1 main-area layers"
            ]}
        composition = candidate.get("composition_type")
        if composition not in ("single_mechanism", "jointly_required"):
            return {"status": "blocked", "errors": [f"{prefix}.composition_type is invalid"]}
        members = candidate.get("mechanism_ids")
        try:
            member_ids = _unique_text_list(members, f"{prefix}.mechanism_ids")
        except ValueError as exc:
            return {"status": "blocked", "errors": [str(exc)]}
        if any(mid not in identity_by_id for mid in member_ids):
            return {"status": "blocked", "errors": [f"{prefix} references a mechanism without an active Engine registration"]}
        if composition == "single_mechanism" and len(member_ids) != 1:
            return {"status": "blocked", "errors": [f"{prefix} single_mechanism requires exactly one member"]}
        if composition == "jointly_required" and len(member_ids) < 2:
            return {"status": "blocked", "errors": [f"{prefix} jointly_required requires at least two members"]}

        coverage = candidate.get("covered_symptom_fact_ids")
        try:
            coverage_ids = _unique_text_list(coverage, f"{prefix}.covered_symptom_fact_ids")
        except ValueError as exc:
            return {"status": "blocked", "errors": [str(exc)]}
        if set(coverage_ids) != set(required_symptoms):
            return {"status": "blocked", "errors": [
                f"{prefix} must explicitly cover every required symptom fact and no unregistered symptom fact"
            ]}

        try:
            credential = _validate_source_credential(candidate.get("source_credential"))
            confidence, score_refs = _validate_score_decision(
                candidate.get("score_decision"), case_id, facts, credential
            )
        except ValueError as exc:
            return {"status": "blocked", "errors": [f"{prefix}: {exc}"]}
        decision_id = candidate["score_decision"]["decision_id"]
        if decision_id in score_decision_ids:
            return {"status": "blocked", "errors": ["candidate score decision IDs must be unique within a snapshot"]}
        score_decision_ids.add(decision_id)

        member_rows = []
        joint = None
        if composition == "jointly_required":
            joint = candidate.get("joint_explanation")
            flags = (
                "full_symptom_coverage", "every_member_necessary",
                "independently_falsifiable", "alternatives_separated",
                "not_multisite_same_mechanism",
            )
            if (not isinstance(joint, dict) or joint.get("joint_relation") != "AND"
                    or any(joint.get(field) is not True for field in flags)
                    or not _text(joint.get("explanation"))):
                return {"status": "blocked", "errors": [
                    f"{prefix} jointly_required lacks the complete D1 AND explanation and qualification flags"
                ]}
            joint_coverage = joint.get("covered_symptom_fact_ids")
            if not isinstance(joint_coverage, list) or set(joint_coverage) != set(required_symptoms):
                return {"status": "blocked", "errors": [f"{prefix} joint explanation does not cover all required symptoms"]}
            links = joint.get("causal_links")
            if not isinstance(links, list) or not links:
                return {"status": "blocked", "errors": [f"{prefix} jointly_required requires causal_links"]}
            adjacency = {mid: set() for mid in member_ids}
            for link in links:
                if (not isinstance(link, dict)
                        or link.get("from_mechanism_id") not in adjacency
                        or link.get("to_mechanism_id") not in adjacency
                        or link.get("from_mechanism_id") == link.get("to_mechanism_id")
                        or not _text(link.get("causal_basis_ref"))
                        or link.get("causal_basis_ref") not in facts
                        or facts[link["causal_basis_ref"]].get("epistemic_status") not in ("observed", "inferred")):
                    return {"status": "blocked", "errors": [f"{prefix} has an ungrounded joint causal link"]}
                adjacency[link["from_mechanism_id"]].add(link["to_mechanism_id"])
                adjacency[link["to_mechanism_id"]].add(link["from_mechanism_id"])
            reached, frontier = {member_ids[0]}, [member_ids[0]]
            while frontier:
                current = frontier.pop()
                for neighbor in adjacency[current] - reached:
                    if neighbor not in reached:
                        reached.add(neighbor)
                        frontier.append(neighbor)
            if reached != set(member_ids):
                return {"status": "blocked", "errors": [f"{prefix} joint causal links do not connect every member"]}
            for mid in member_ids:
                member = candidate.get("member_claims", {}).get(mid) if isinstance(candidate.get("member_claims"), dict) else None
                if not isinstance(member, dict) or not all(_text(member.get(field)) for field in (
                    "causal_role", "necessity_basis_ref", "falsification_axis_ref"
                )):
                    return {"status": "blocked", "errors": [f"{prefix} member {mid} lacks causal role, necessity basis or falsification axis"]}
                if member["necessity_basis_ref"] not in facts or facts[member["necessity_basis_ref"]].get("epistemic_status") not in ("observed", "inferred"):
                    return {"status": "blocked", "errors": [f"{prefix} member {mid} necessity basis is not an Engine fact"]}
                state = mechanism_registry.get_registration(identity_by_id[mid]["registration_id"])
                if not state or member["falsification_axis_ref"] not in state["payload"]["falsification_axes"]:
                    return {"status": "blocked", "errors": [f"{prefix} member {mid} falsification axis does not match its registered Engine axis"]}
                member_rows.append({
                    **identity_by_id[mid],
                    "causal_role": member["causal_role"],
                    "necessity_basis_ref": member["necessity_basis_ref"],
                    "falsification_axis_ref": member["falsification_axis_ref"],
                })
        else:
            member_rows = [identity_by_id[member_ids[0]]]

        normalized.append({
            "explanation_claim": claim,
            "l0_g1_layer": g1_layer,
            "composition_type": composition,
            "mechanism_ids": member_ids,
            "member_registrations": member_rows,
            "joint_explanation": joint,
            "confidence_value": confidence,
            "score_basis_refs": list(dict.fromkeys(score_refs + coverage_ids + [credential["source_ref"]])),
            "source_credential": credential,
            "score_decision_id": decision_id,
        })

    normalized.sort(key=lambda row: row["confidence_value"], reverse=True)
    snapshot_id = "CV-" + uuid.uuid4().hex
    rows = []
    for index, row in enumerate(normalized, start=1):
        view_row_id = "VROW-" + uuid.uuid4().hex
        rendered = {
            "view_row_id": view_row_id,
            "row_no": index,
            "row_status": "active",
            "explanation_claim": row["explanation_claim"],
            "l0_g1_layer": row["l0_g1_layer"],
            "composition_type": row["composition_type"],
            "mechanism_ids": row["mechanism_ids"],
            "member_registrations": row["member_registrations"],
            "confidence_value": row["confidence_value"],
            "score_owner": "candidate_hypothesis",
            "score_basis_refs": row["score_basis_refs"],
            "score_inherited": False,
            "score_decision_id": row["score_decision_id"],
            "source_credential": row["source_credential"],
            "covered_symptom_fact_ids": required_symptoms,
        }
        if row["joint_explanation"] is not None:
            rendered["joint_explanation"] = row["joint_explanation"]
        rows.append(rendered)

    sigma = sum(row["confidence_value"] for row in rows)
    if len(rows) == 1:
        s6_capacity_state = "single_candidate_requires_evidence_chain"
    elif len(rows) > 5 and sigma >= 0.90:
        s6_capacity_state = "original_rule_undefined_for_this_combination"
    elif len(rows) > 1 and sigma >= 0.90 and len(rows) <= 5:
        s6_capacity_state = "candidate_set_branch_capacity_eligible"
    else:
        s6_capacity_state = "not_yet_at_s6_capacity_gate"
    return {
        "status": "compiled",
        "engine_mechanism_ids": mechanism_ids,
        "mechanism_identity_snapshots": identities,
        "candidate_ids": [row["view_row_id"] for row in rows],
        "candidate_views": {
            "snapshot_id": snapshot_id,
            "previous_snapshot_id": previous_snapshot_id,
            "candidate_count": len(rows),
            "sigma": sigma,
            "declared_main_area_capacity": capacity_declaration["main_area_capacity"],
            "capacity_decision_id": capacity_declaration["decision_id"],
            "s6_capacity_state": s6_capacity_state,
            "generation_audit": copy.deepcopy(generation_audit),
            "generation_audit_status": generation_audit_result["status"],
            "rows": rows,
        },
        "score_semantics": "case_specific_reviewed_c0_not_probability_not_normalized",
        "notice": (
            "The compiler validates Engine-reviewed candidate and score decisions; "
            "it does not discover missing mechanisms, execute L0 G1-G8 reasoning, "
            "or calculate c0 from an unstated numeric formula."
        ),
    }
