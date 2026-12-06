"""Knife plan contract bound to Knife predictions and existing G0-G7 gates."""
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
                        plan: dict[str, Any]) -> dict[str, Any]:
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
                "knife_prediction_ids", "unknown_to_distinguish", "stage",
                "atomic_operation", "observation_target", "physical_quantity",
                "measurement_point_or_node", "trigger_window", "machine_state",
                "instrument_and_quality", "threshold_source", "result_branches",
                "coverage_requirement", "safety_gate", "recovery_boundary",
                "limitations")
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
    if plan.get("safety_gate") != "passed":
        raise KnifePlanError("G0 safety/authority gate has not passed")
    if not isinstance(plan.get("threshold_source"), str) or not plan["threshold_source"].strip():
        raise KnifePlanError("threshold_source must be explicit; use 'not_applicable: qualitative' when no numeric threshold applies")
    if not isinstance(plan.get("knife_prediction_ids"), list) or not plan["knife_prediction_ids"]:
        raise KnifePlanError("knife_prediction_ids must be non-empty")
    known = {p["knife_prediction_id"]: p for p in prediction_set["knife_predictions"]}
    if any(pid not in known for pid in plan["knife_prediction_ids"]):
        raise KnifePlanError("plan references unknown Knife prediction")
    for pid in plan["knife_prediction_ids"]:
        prediction = known[pid]
        if prediction.get("prediction_status") != "derived" or prediction.get("observability_status") != "observable":
            raise KnifePlanError("plan may only consume derived, observable Knife predictions")
    target = plan.get("target_identity_snapshot")
    if not isinstance(target, dict) or not all(isinstance(target.get(k), str) and target[k].strip()
                                               for k in ("mechanism_id", "registration_id", "revision_id")):
        raise KnifePlanError("complete target identity snapshot required")
    if not any(known[pid]["identity_snapshot"] == target for pid in plan["knife_prediction_ids"]):
        raise KnifePlanError("plan target identity does not match referenced prediction")
    referenced_candidates = {known[pid]["candidate_ref"] for pid in plan["knife_prediction_ids"]}
    uncovered = prediction_set.get("uncovered_candidate_members", [])
    if any(isinstance(row, dict) and row.get("candidate_ref") in referenced_candidates for row in uncovered):
        raise KnifePlanError("plan targets a candidate whose member prediction set is incomplete")
    branches = plan.get("result_branches")
    if not isinstance(branches, list) or len(branches) < 3:
        raise KnifePlanError("result_branches must cover supporting, contrary, and invalid/unresolved outcomes")
    labels = {b.get("branch_type") for b in branches if isinstance(b, dict)}
    if not {"supports_prediction", "contradicts_prediction", "invalid_or_unresolved"}.issubset(labels):
        raise KnifePlanError("result branches omit support/contrary/invalid outcomes")
    if any(not isinstance(b.get("description"), str) or not b["description"].strip()
           for b in branches if isinstance(b, dict)):
        raise KnifePlanError("each result branch needs an explicit description")
    if not isinstance(plan.get("limitations"), list) or any(not isinstance(x, str) or not x.strip() for x in plan["limitations"]):
        raise KnifePlanError("limitations must be explicit text list")
    return {
        "plan_contract_status": "structurally_valid",
        "action_id": plan["action_id"],
        "action_plan_receipt_id": plan["action_plan_receipt_id"],
        "target_identity_snapshot": dict(target),
        "knife_prediction_ids": list(plan["knife_prediction_ids"]),
        "stage": plan["stage"],
        "safety_gate": "passed",
        "formal_candidate_state_mutated": False,
        "engine_adjudication": "not_performed",
        "physical_safety_status": "not_verified_by_contract",
    }
