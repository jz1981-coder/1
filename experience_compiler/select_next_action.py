"""Deterministic, fail-closed Knife next-action selector (experimental).

The selector ranks already-generated atomic actions. It does not create or kill
Engine candidates, settle evidence, or authorize work. Safety/feasibility and
measurement validity are hard gates. Among admissible actions it minimizes the
worst-case unresolved Engine-mechanism group, then maximizes measurement
reliability, then minimizes elapsed time and intrusion. No probabilities are
invented.
"""
from __future__ import annotations

from typing import Any


def _err(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def _action_ambiguity(action: dict[str, Any], mechanism_ids: list[str]) -> int:
    """Worst-case indistinguishable mechanisms across modeled valid outcomes.

    Missing/irrelevant mechanism predictions are treated as unknown wildcards,
    not as a unique signature. Otherwise a one-mechanism measurement could
    falsely appear to distinguish itself from every unmeasured candidate.
    """
    matrix = action.get("prediction_matrix")
    relevant = action.get("relevant_mechanism_ids")
    if not isinstance(matrix, list) or len(matrix) < 2:
        return len(mechanism_ids)
    if not isinstance(relevant, list) or not relevant:
        return len(mechanism_ids)

    worst_case = 0
    modeled_branch_count = 0
    for branch in matrix:
        if not isinstance(branch, dict):
            return len(mechanism_ids)
        # A model-miss outcome is not a predicted physical signature. It
        # triggers Engine model review and must not be mistaken for evidence
        # against any current mechanism. Rank discrimination over modeled
        # valid outcomes, while surfacing this contingency separately.
        if branch.get("outcome_type") == "model_miss":
            continue
        modeled_branch_count += 1
        effects = branch.get("mechanism_effects")
        if not isinstance(effects, list):
            return len(mechanism_ids)
        effect_map = {
            item.get("mechanism_id"): item.get("interpretation")
            for item in effects if isinstance(item, dict)
        }
        known_buckets: dict[str, int] = {}
        unknown_count = 0
        for cid in mechanism_ids:
            interpretation = effect_map.get(cid) if cid in relevant else None
            if not isinstance(interpretation, str) or not interpretation.strip() or interpretation.lower() in ("unknown", "unresolved", "not_applicable"):
                unknown_count += 1
            else:
                known_buckets[interpretation] = known_buckets.get(interpretation, 0) + 1
        largest_known_group = max(known_buckets.values(), default=0)
        # Unknown candidates could share the largest known interpretation, or
        # could all remain mutually indistinguishable if no prediction is known.
        remaining = unknown_count + largest_known_group
        worst_case = max(worst_case, remaining)
    return worst_case if modeled_branch_count else len(mechanism_ids)


def _model_miss_outcomes(action: dict[str, Any]) -> list[str]:
    matrix = action.get("prediction_matrix")
    if not isinstance(matrix, list):
        return []
    return [
        str(branch.get("outcome", "unnamed_model_miss"))
        for branch in matrix
        if isinstance(branch, dict) and branch.get("outcome_type") == "model_miss"
    ]


def select_next_action(
    action_pool: dict[str, Any],
    *,
    global_safety_status: str,
    site_reviews: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Select one next action from an assembled pool using explicit hard gates."""
    if not isinstance(action_pool, dict) or action_pool.get("status") != "assembled":
        return _err("action_pool must be a successful assemble_action_pool result")
    plan = action_pool.get("plan")
    if not isinstance(plan, dict):
        return _err("action_pool.plan is missing")
    mechanism_ids = plan.get("engine_mechanism_ids")
    actions = plan.get("actions")
    if (not isinstance(mechanism_ids, list) or not mechanism_ids
            or any(not isinstance(x, str) or not x for x in mechanism_ids)):
        return _err("Engine mechanism table IDs must be a non-empty list of non-empty IDs")
    if len(mechanism_ids) != len(set(mechanism_ids)):
        return _err("Engine mechanism table IDs must be unique")
    if not isinstance(actions, list) or not actions:
        return {"status": "no_action", "reason": "No generated diagnostic actions exist."}
    if global_safety_status != "pass":
        return {
            "status": "no_action",
            "reason": "Fail-closed: global site safety/authorization gate is not pass.",
            "selection_state": "NOT_SELECTED",
        }
    if not isinstance(site_reviews, dict):
        return _err("site_reviews must map each action_id to a site review")

    admissible: list[dict[str, Any]] = []
    rejected: list[dict[str, str]] = []
    seen: set[str] = set()
    for action in actions:
        if not isinstance(action, dict):
            return _err("every action must be an object")
        aid = action.get("action_id")
        if not isinstance(aid, str) or not aid or aid in seen:
            return _err("every action must have a unique non-empty action_id")
        seen.add(aid)
        review = site_reviews.get(aid)
        if not isinstance(review, dict):
            rejected.append({"action_id": aid, "reason": "missing site-specific review"})
            continue
        hard_requirements = {
            "safety_status": "pass",
            "feasibility_status": "pass",
            "measurement_validity": "pass",
        }
        failed = [f"{field}={review.get(field)!r}" for field, expected in hard_requirements.items()
                  if review.get(field) != expected]
        if review.get("reversible") is not True:
            failed.append("reversible is not true")
        if review.get("fault_window_preserved") is not True:
            failed.append("fault_window_preserved is not true")
        if failed:
            rejected.append({"action_id": aid, "reason": "; ".join(failed)})
            continue
        reliability = review.get("measurement_reliability")
        duration = review.get("estimated_minutes")
        intrusion = review.get("intrusion_level")
        if (not isinstance(reliability, (int, float)) or isinstance(reliability, bool)
                or not 0 <= reliability <= 1):
            rejected.append({"action_id": aid, "reason": "measurement_reliability must be 0..1"})
            continue
        if (not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration < 0):
            rejected.append({"action_id": aid, "reason": "estimated_minutes must be non-negative"})
            continue
        if (not isinstance(intrusion, int) or isinstance(intrusion, bool) or not 0 <= intrusion <= 5):
            rejected.append({"action_id": aid, "reason": "intrusion_level must be integer 0..5"})
            continue
        ambiguity = _action_ambiguity(action, mechanism_ids)
        model_miss_outcomes = _model_miss_outcomes(action)
        admissible.append({
            "action_id": aid,
            "worst_case_remaining_candidates": ambiguity,
            "model_miss_possible": bool(model_miss_outcomes),
            "model_miss_outcomes": model_miss_outcomes,
            "measurement_reliability": float(reliability),
            "estimated_minutes": float(duration),
            "intrusion_level": intrusion,
        })

    if not admissible:
        return {
            "status": "no_action",
            "reason": "No action passed all site safety, feasibility, measurement-validity, reversibility and fault-window gates.",
            "rejected_actions": rejected,
            "selection_state": "NOT_SELECTED",
        }

    # Pareto dominance: no worse on all four dimensions, strictly better on >=1.
    def dominates(a: dict[str, Any], b: dict[str, Any]) -> bool:
        no_worse = (
            a["worst_case_remaining_candidates"] <= b["worst_case_remaining_candidates"]
            and a["measurement_reliability"] >= b["measurement_reliability"]
            and a["estimated_minutes"] <= b["estimated_minutes"]
            and a["intrusion_level"] <= b["intrusion_level"]
        )
        strictly = (
            a["worst_case_remaining_candidates"] < b["worst_case_remaining_candidates"]
            or a["measurement_reliability"] > b["measurement_reliability"]
            or a["estimated_minutes"] < b["estimated_minutes"]
            or a["intrusion_level"] < b["intrusion_level"]
        )
        return no_worse and strictly

    dominated_by: dict[str, list[str]] = {}
    for b in admissible:
        winners = [a["action_id"] for a in admissible if a["action_id"] != b["action_id"] and dominates(a, b)]
        if winners:
            dominated_by[b["action_id"]] = winners
    frontier = [a for a in admissible if a["action_id"] not in dominated_by]
    # Minimax discrimination first; then trustworthy measurement; then speed; then lower intrusion.
    winner = min(
        frontier,
        key=lambda x: (
            x["worst_case_remaining_candidates"],
            -x["measurement_reliability"],
            x["estimated_minutes"],
            x["intrusion_level"],
            x["action_id"],
        ),
    )
    return {
        "status": "selected",
        "selected_action_id": winner["action_id"],
        "selection_state": "SELECTED_FOR_ENGINE_REVIEW_AND_SITE_AUTHORIZATION",
        "selection_basis": [
            "passed all hard site gates",
            "minimized worst-case number of indistinguishable Engine mechanisms across modeled valid outcomes",
            "any model-miss outcome remains unresolved and is returned to Engine for model review; it is not evidence against current mechanisms",
            "maximized measurement reliability among the non-dominated frontier",
            "minimized estimated elapsed time, then intrusion",
        ],
        "selected_metrics": winner,
        "pareto_frontier": frontier,
        "dominated_actions": dominated_by,
        "rejected_actions": rejected,
        "authority_notice": (
            "This is a diagnostic planning recommendation only. It does not authorize field work, "
            "change Engine candidate states, or settle evidence. Engine must interpret returned results "
            "and retain authority over candidate lifecycle."
        ),
    }
