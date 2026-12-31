"""Knife plan contract bound to Knife predictions, discrimination and G0-G7 gates."""
from __future__ import annotations
from typing import Any

class KnifePlanError(ValueError):
    pass

FORBIDDEN_FIELDS = {
    "candidate_state", "registration_state", "mechanism_state", "death_decision",
    "kill_candidate", "promote_candidate", "demote_candidate", "formal_state_changed",
    "candidate_disposition", "engine_adjudication",
}

def validate_knife_plan(*, prediction_set: dict[str, Any],
                        discrimination: dict[str, Any],
                        plan: dict[str, Any],
                        safety_authorization_receipt: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(prediction_set, dict) or prediction_set.get("contract_status") != "structurally_valid":
        raise KnifePlanError("validated Knife prediction set required")
    if not isinstance(discrimination, dict) or discrimination.get("authority") != "Knife":
        raise KnifePlanError("Knife discrimination analysis required")
    if (discrimination.get("knife_prediction_set_digest") != prediction_set.get("prediction_set_digest")
            or discrimination.get("candidate_snapshot_ref") != prediction_set.get("candidate_snapshot_ref")
            or discrimination.get("formal_candidate_state_mutated") is not False):
        raise KnifePlanError("discrimination analysis does not match this immutable prediction set")
    if not isinstance(plan, dict):
        raise KnifePlanError("plan must be an object")
    forbidden = sorted(FORBIDDEN_FIELDS & set(plan))
    if forbidden:
        raise KnifePlanError(f"Knife cannot author Engine state fields: {forbidden}")
    required = ("action_id", "action_plan_receipt_id", "target_identity_snapshot",
                "knife_prediction_ids", "unknown_to_distinguish", "discrimination_mode",
                "discrimination_axis_keys", "stage", "atomic_operation",
                "observation_target", "physical_quantity", "measurement_point_or_node",
                "trigger_window", "machine_state", "instrument_and_quality",
                "threshold_source", "result_branches", "coverage_requirement",
                "recovery_boundary", "localization_assessment", "limitations")
    missing = [k for k in required if k not in plan]
    if missing:
        raise KnifePlanError(f"plan missing fields: {missing}")
    for key in ("action_id", "action_plan_receipt_id", "unknown_to_distinguish",
                "atomic_operation", "observation_target", "physical_quantity",
                "measurement_point_or_node", "trigger_window", "machine_state",
                "instrument_and_quality", "coverage_requirement", "recovery_boundary"):
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            raise KnifePlanError(f"{key} must be non-empty text")
    if plan.get("stage") not in ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7"):
        raise KnifePlanError("stage must be one of existing G0-G7")
    if (not isinstance(safety_authorization_receipt, dict)
            or safety_authorization_receipt.get("authorization_status") != "host_verified"
            or safety_authorization_receipt.get("model_safety_claim_ignored") is not True):
        raise KnifePlanError("independently host-verified safety authorization receipt required")
    if not isinstance(plan.get("threshold_source"), str) or not plan["threshold_source"].strip():
        raise KnifePlanError("threshold_source must be explicit; use 'not_applicable: qualitative' when no numeric threshold applies")
    ids = plan.get("knife_prediction_ids")
    if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)):
        raise KnifePlanError("knife_prediction_ids must be a non-empty unique list")
    known = {p["knife_prediction_id"]: p for p in prediction_set["knife_predictions"]}
    if any(pid not in known for pid in ids):
        raise KnifePlanError("plan references unknown Knife prediction")
    selected = [known[pid] for pid in ids]
    for prediction in selected:
        if prediction.get("prediction_status") != "derived" or prediction.get("observability_status") != "observable":
            raise KnifePlanError("plan may only consume derived, observable Knife predictions")
    target = plan.get("target_identity_snapshot")
    if not isinstance(target, dict) or not all(isinstance(target.get(k), str) and target[k].strip()
                                               for k in ("mechanism_id", "registration_id", "revision_id")):
        raise KnifePlanError("complete target identity snapshot required")
    if not any(p["identity_snapshot"] == target for p in selected):
        raise KnifePlanError("plan target identity does not match referenced prediction")

    # A plan that claims to distinguish candidates must bind the actual
    # discriminating pair and axis, not merely cite one candidate's prediction.
    mode = plan.get("discrimination_mode")
    axis_keys = plan.get("discrimination_axis_keys")
    if not isinstance(axis_keys, list) or len(axis_keys) != len(set(axis_keys)) or any(
        not isinstance(x, str) or not x.strip() for x in axis_keys
    ):
        raise KnifePlanError("discrimination_axis_keys must be a unique text list")
    candidate_refs = {p["candidate_ref"] for p in selected}
    uncovered = prediction_set.get("uncovered_candidate_members", [])
    if any(isinstance(item, dict) and item.get("candidate_ref") in candidate_refs
           for item in uncovered):
        raise KnifePlanError("plan targets a candidate whose member prediction set is incomplete")
    if mode == "distinguish_candidates":
        if len(candidate_refs) < 2 or not axis_keys:
            raise KnifePlanError("candidate discrimination plan must reference at least two candidates and an axis")
        valid_axes = set()
        for pair in discrimination.get("pairwise_comparisons", []):
            if pair.get("status") != "discriminating":
                continue
            pair_refs = {pair.get("left_candidate_ref"), pair.get("right_candidate_ref")}
            if not pair_refs.issubset(candidate_refs):
                continue
            valid_axes.update(
                item.get("axis_semantics_key")
                for item in pair.get("discriminating_axes", [])
                if isinstance(item, dict)
            )
        if not set(axis_keys).issubset(valid_axes):
            raise KnifePlanError("plan axes are not supported by a discriminating candidate pair")
        for axis in axis_keys:
            if not any(p.get("axis_semantics_key") == axis for p in selected):
                raise KnifePlanError("selected discrimination axis is not represented by a referenced prediction")
    elif mode == "single_candidate_validation":
        if len(candidate_refs) != 1 or axis_keys:
            raise KnifePlanError("single-candidate validation must reference one candidate and no discrimination axes")
    else:
        raise KnifePlanError("discrimination_mode must be distinguish_candidates or single_candidate_validation")

    branches = plan.get("result_branches")
    if not isinstance(branches, list) or len(branches) < 3:
        raise KnifePlanError("result_branches must cover supporting, contrary, and invalid/unresolved outcomes")
    labels = {b.get("branch_type") for b in branches if isinstance(b, dict)}
    if not {"supports_prediction", "contradicts_prediction", "invalid_or_unresolved"}.issubset(labels):
        raise KnifePlanError("result branches omit support/contrary/invalid outcomes")
    if any(not isinstance(b.get("description"), str) or not b["description"].strip()
           for b in branches if isinstance(b, dict)):
        raise KnifePlanError("each result branch needs an explicit description")
    if not isinstance(plan.get("localization_assessment"), dict):
        raise KnifePlanError("explicit localization_assessment required; use unlocalized when topology is unavailable")
    if not isinstance(plan.get("limitations"), list) or any(not isinstance(x, str) or not x.strip() for x in plan["limitations"]):
        raise KnifePlanError("limitations must be explicit text list")
    return {
        "plan_contract_status": "structurally_valid",
        "action_id": plan["action_id"],
        "action_plan_receipt_id": plan["action_plan_receipt_id"],
        "target_identity_snapshot": dict(target),
        "knife_prediction_ids": list(ids),
        "discrimination_mode": mode,
        "discrimination_axis_keys": list(axis_keys),
        "stage": plan["stage"],
        "safety_authorization": dict(safety_authorization_receipt),
        "formal_candidate_state_mutated": False,
        "engine_adjudication": "not_performed",
        "physical_safety_status": "not_verified_by_contract",
    }
