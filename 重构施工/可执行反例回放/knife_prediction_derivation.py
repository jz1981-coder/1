"""Knife-owned operational prediction contracts.

This module validates Knife-authored physical predictions against an immutable
Engine handoff. It does not invent measurements, thresholds, or field facts.
Structural validity is not proof of physical correctness.
"""
from __future__ import annotations
import hashlib
import json
from typing import Any

IDENTITY_KEYS = ("mechanism_id", "registration_id", "revision_id")
PROJECTION_FIELDS = ("causal_subject", "causal_process", "operating_preconditions",
                     "result_boundary", "falsifiable_axis", "counterfactual_prediction")
PREDICTION_FIELDS = (
    "knife_prediction_id", "candidate_ref", "identity_snapshot",
    "source_engine_axis_ref", "axis_semantics_key", "knowledge_basis_refs", "operating_preconditions",
    "observation_target", "physical_quantity", "measurement_point_or_node",
    "trigger_window", "machine_state", "expected_if_mechanism_true",
    "expected_outcome_signature", "falsifying_result",
    "falsifying_outcome_signature", "coverage_requirement",
    "measurement_method_constraints", "observability_status",
    "prediction_status", "derivation_basis", "limitations",
)

class KnifePredictionError(ValueError):
    pass

def _text(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip())

def _unique_texts(x: Any) -> bool:
    return isinstance(x, list) and bool(x) and all(_text(v) for v in x) and len(x) == len(set(x))

def _identity(x: Any) -> bool:
    return isinstance(x, dict) and all(_text(x.get(k)) for k in IDENTITY_KEYS)

def _canonical(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def build_knife_prediction_context(engine_handoff: dict[str, Any]) -> dict[str, Any]:
    """Build read-only per-member context from Engine's sealed definitions.

    Expected handoff keys: case_id, state_packet_ref, candidate_snapshot,
    mechanism_definitions. Each definition is keyed by registration_id and
    contains identity_snapshot, definition_projection, definition_source_ref,
    and axis_sources mapping formal axis labels to immutable source refs.
    """
    if not isinstance(engine_handoff, dict):
        raise KnifePredictionError("Engine handoff must be an object")
    for key in ("case_id", "state_packet_ref"):
        if not _text(engine_handoff.get(key)):
            raise KnifePredictionError(f"{key} missing")
    symptom_facts = engine_handoff.get("symptom_facts")
    if not isinstance(symptom_facts, list) or not symptom_facts:
        raise KnifePredictionError("Engine symptom_facts must be explicit and non-empty")
    fact_ids = set()
    for fact in symptom_facts:
        if not isinstance(fact, dict) or not _text(fact.get("fact_id")) or fact["fact_id"] in fact_ids:
            raise KnifePredictionError("symptom fact IDs must be unique and non-empty")
        fact_ids.add(fact["fact_id"])
        if not _text(fact.get("description")) or not _text(fact.get("source_ref")):
            raise KnifePredictionError(f'{fact["fact_id"]}: symptom description/source_ref required')
        if fact.get("materiality") not in ("critical", "normal"):
            raise KnifePredictionError(f'{fact["fact_id"]}: invalid symptom materiality')
    snapshot = engine_handoff.get("candidate_snapshot")
    definitions = engine_handoff.get("mechanism_definitions")
    if not isinstance(snapshot, dict) or not _text(snapshot.get("snapshot_id")):
        raise KnifePredictionError("candidate_snapshot with snapshot_id required")
    if snapshot.get("case_id") != engine_handoff["case_id"] or not isinstance(snapshot.get("rows"), list):
        raise KnifePredictionError("candidate snapshot case/rows mismatch")
    if not isinstance(definitions, dict):
        raise KnifePredictionError("trusted mechanism_definitions mapping required")
    members = []
    seen_candidates = set()
    for row in snapshot["rows"]:
        if not isinstance(row, dict) or not _text(row.get("view_row_id")):
            raise KnifePredictionError("candidate row identity missing")
        candidate_ref = row["view_row_id"]
        if candidate_ref in seen_candidates:
            raise KnifePredictionError("duplicate candidate row identity")
        seen_candidates.add(candidate_ref)
        registrations = row.get("member_registrations")
        if not isinstance(registrations, list) or not registrations:
            raise KnifePredictionError(f"{candidate_ref}: member registrations missing")
        seen_members = set()
        for member in registrations:
            if not _identity(member):
                raise KnifePredictionError(f"{candidate_ref}: complete member identity required")
            identity = {k: member[k] for k in IDENTITY_KEYS}
            rid = identity["registration_id"]
            if rid in seen_members:
                raise KnifePredictionError(f"{candidate_ref}: duplicate registration member")
            seen_members.add(rid)
            definition = definitions.get(rid)
            if not isinstance(definition, dict):
                raise KnifePredictionError(f"{rid}: trusted Engine definition unavailable")
            if definition.get("identity_snapshot") != identity:
                raise KnifePredictionError(f"{rid}: definition identity/revision mismatch")
            projection = definition.get("definition_projection")
            if not isinstance(projection, dict) or set(projection) != set(PROJECTION_FIELDS):
                raise KnifePredictionError(f"{rid}: exact six-field formal definition required")
            for field in ("causal_subject", "causal_process", "result_boundary", "counterfactual_prediction"):
                if not _text(projection.get(field)):
                    raise KnifePredictionError(f"{rid}: {field} missing")
            for field in ("operating_preconditions", "falsifiable_axis"):
                if not _unique_texts(projection.get(field)):
                    raise KnifePredictionError(f"{rid}: {field} must be non-empty unique text list")
            axis_sources = definition.get("axis_sources")
            if not isinstance(axis_sources, dict) or any(
                axis not in axis_sources or not _text(axis_sources[axis])
                for axis in projection["falsifiable_axis"]
            ):
                raise KnifePredictionError(f"{rid}: every formal axis needs a source reference")
            if not _text(definition.get("definition_source_ref")):
                raise KnifePredictionError(f"{rid}: definition source reference missing")
            knowledge_refs = definition.get("knowledge_refs")
            if not _unique_texts(knowledge_refs):
                raise KnifePredictionError(f"{rid}: trusted knowledge_refs must be non-empty unique references")
            member_context = {
                "candidate_ref": candidate_ref,
                "composition_type": row.get("composition_type"),
                "identity_snapshot": identity,
                "definition_projection": projection,
                "definition_source_ref": definition["definition_source_ref"],
                "axis_sources": dict(axis_sources),
                "knowledge_refs": list(knowledge_refs),
            }
            if row.get("composition_type") == "jointly_required":
                joint = row.get("joint_explanation")
                if not isinstance(joint, dict):
                    raise KnifePredictionError(f"{candidate_ref}: Engine joint_explanation is missing")
                for field in ("causal_role", "causal_role_type", "role_basis_ref",
                              "role_status", "necessity_basis_ref", "falsification_axis_ref"):
                    if not _text(member.get(field)):
                        raise KnifePredictionError(f"{rid}: Engine joint member {field} is missing")
                member_context.update({
                    "causal_role": member["causal_role"],
                    "causal_role_type": member["causal_role_type"],
                    "role_basis_ref": member["role_basis_ref"],
                    "role_status": member["role_status"],
                    "necessity_basis_ref": member["necessity_basis_ref"],
                    "falsification_axis_ref": member["falsification_axis_ref"],
                    "joint_explanation": dict(joint),
                })
            members.append(member_context)
    return {
        "case_id": engine_handoff["case_id"],
        "state_packet_ref": engine_handoff["state_packet_ref"],
        "candidate_snapshot_ref": snapshot["snapshot_id"],
        "candidate_count": len(snapshot["rows"]),
        "candidate_refs": sorted(seen_candidates),
        "symptom_facts": [dict(x) for x in symptom_facts],
        "members": members,
        "authority": "Knife",
        "formal_candidate_state_mutated": False,
    }

def validate_knife_predictions(context: dict[str, Any], predictions: Any) -> dict[str, Any]:
    """Validate Knife-authored prediction proposals; never infer missing fields."""
    if not isinstance(context, dict) or not isinstance(context.get("members"), list):
        raise KnifePredictionError("validated Knife prediction context required")
    if not isinstance(predictions, list):
        raise KnifePredictionError("predictions must be an explicit list")
    member_index = {
        (m["candidate_ref"], m["identity_snapshot"]["registration_id"]): m
        for m in context["members"]
    }
    seen_ids, covered = set(), set()
    errors = []
    accepted = []
    for i, p in enumerate(predictions):
        where = f"predictions[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{where}: object required")
            continue
        missing = [k for k in PREDICTION_FIELDS if k not in p]
        if missing:
            errors.append(f"{where}: missing fields {missing}")
            continue
        pid = p.get("knife_prediction_id")
        if not _text(pid) or pid in seen_ids:
            errors.append(f"{where}: prediction id missing or duplicated")
            continue
        seen_ids.add(pid)
        ident = p.get("identity_snapshot")
        if not _identity(ident):
            errors.append(f"{where}: complete identity snapshot required")
            continue
        key = (p.get("candidate_ref"), ident.get("registration_id"))
        member = member_index.get(key)
        if member is None or member["identity_snapshot"] != ident:
            errors.append(f"{where}: candidate/member/revision not present in Engine handoff")
            continue
        axis = p.get("source_engine_axis_ref")
        valid_axis_refs = set(member["axis_sources"].values())
        if axis not in valid_axis_refs:
            errors.append(f"{where}: source axis ref is not an Engine formal axis source")
        if p.get("axis_semantics_key") not in member["definition_projection"]["falsifiable_axis"]:
            errors.append(f"{where}: axis_semantics_key must match a formal Engine falsifiable axis")
        if not _unique_texts(p.get("knowledge_basis_refs")):
            errors.append(f"{where}: knowledge_basis_refs must be non-empty unique refs")
        elif not set(p["knowledge_basis_refs"]).issubset(set(member["knowledge_refs"])):
            errors.append(f"{where}: knowledge_basis_refs contain refs not authorized by Engine handoff")
        if not _unique_texts(p.get("operating_preconditions")):
            errors.append(f"{where}: operating_preconditions must be explicit")
        if not set(p.get("operating_preconditions", [])).issubset(
            set(member["definition_projection"]["operating_preconditions"])
        ):
            errors.append(f"{where}: preconditions exceed or contradict Engine definition scope")
        for field in ("observation_target", "physical_quantity", "measurement_point_or_node",
                      "trigger_window", "machine_state", "expected_if_mechanism_true",
                      "falsifying_result", "coverage_requirement",
                      "measurement_method_constraints", "derivation_basis"):
            if not _text(p.get(field)):
                errors.append(f"{where}: {field} must be explicit")
        for field in ("expected_outcome_signature", "falsifying_outcome_signature"):
            if not isinstance(p.get(field), dict) or not p[field]:
                errors.append(f"{where}: {field} must be a structured observable signature")
        if p.get("expected_outcome_signature") == p.get("falsifying_outcome_signature"):
            errors.append(f"{where}: expected and falsifying signatures cannot be identical")
        if p.get("observability_status") not in ("observable", "unknown", "blocked"):
            errors.append(f"{where}: invalid observability_status")
        if p.get("prediction_status") not in ("derived", "partial", "blocked", "needs_engine_review"):
            errors.append(f"{where}: invalid prediction_status")
        if p.get("observability_status") != "observable" and p.get("prediction_status") == "derived":
            errors.append(f"{where}: non-observable prediction cannot be marked derived")
        if not isinstance(p.get("limitations"), list) or any(not _text(x) for x in p["limitations"]):
            errors.append(f"{where}: limitations must be a text list")
        if not errors or not any(e.startswith(where) for e in errors):
            accepted.append(dict(p))
            covered.add(key)
    missing_members = [
        {"candidate_ref": c, "registration_id": r}
        for c, r in member_index if (c, r) not in covered
    ]
    if errors:
        raise KnifePredictionError("; ".join(errors))
    return {
        "case_id": context["case_id"],
        "state_packet_ref": context["state_packet_ref"],
        "candidate_snapshot_ref": context["candidate_snapshot_ref"],
        "candidate_refs": sorted({m["candidate_ref"] for m in context["members"]}),
        "knife_predictions": accepted,
        "uncovered_candidate_members": missing_members,
        "contract_status": "structurally_valid",
        "physical_validity_status": "not_assessed_by_contract",
        "formal_candidate_state_mutated": False,
        "prediction_set_digest": hashlib.sha256(_canonical(accepted).encode("utf-8")).hexdigest(),
    }
