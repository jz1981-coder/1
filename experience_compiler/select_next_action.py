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


def _branch_candidate_effects(branch: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> dict[str, str]:
    raw_effects = branch.get("mechanism_effects")
    mechanism_effects = {
        effect.get("mechanism_id"): effect.get("interpretation")
        for effect in raw_effects if isinstance(effect, dict)
    } if isinstance(raw_effects, list) else {}
    result: dict[str, str] = {}
    for row in candidate_rows:
        row_id = row.get("view_row_id")
        members = row.get("member_registrations", [])
        member_effects = [mechanism_effects.get(member.get("mechanism_id"), "unresolved")
                          for member in members if isinstance(member, dict)]
        if row.get("composition_type") == "single_mechanism":
            raw = member_effects[0] if len(member_effects) == 1 else "unresolved"
            normalized = "supports" if raw in ("supports", "consistent") else (
                "conflicts" if raw in ("conflicts", "inconsistent") else "unresolved"
            )
        elif row.get("composition_type") == "jointly_required":
            normalized_effects = [
                "supports" if effect in ("supports", "consistent") else (
                    "conflicts" if effect in ("conflicts", "inconsistent") else "unresolved"
                )
                for effect in member_effects
            ]
            if normalized_effects and all(effect == "supports" for effect in normalized_effects):
                normalized = "supports"
            elif any(effect == "conflicts" for effect in normalized_effects):
                normalized = "conflicts"
            else:
                normalized = "unresolved"
        else:
            normalized = "unresolved"
        result[row_id] = normalized
    return result


def _candidate_effects(action: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> dict[str, str]:
    matrix = action.get("prediction_matrix")
    if not isinstance(matrix, list):
        return {}
    result: dict[str, str] = {}
    for branch in matrix:
        if not isinstance(branch, dict) or branch.get("outcome_type") == "model_miss":
            continue
        for row_id, effect in _branch_candidate_effects(branch, candidate_rows).items():
            result[f"{branch.get('outcome')}::{row_id}"] = effect
    return result


def _action_ambiguity(action: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> int:
    """Worst-case number of candidate explanations still compatible with modeled outcomes.

    Conflicting predictions are incompatible for this action-scoring calculation;
    unresolved members remain compatible. This never changes Engine candidate state.
    """
    matrix = action.get("prediction_matrix")
    if not isinstance(matrix, list) or not candidate_rows:
        return len(candidate_rows)
    worst_case = 0
    modeled_branch_count = 0
    for branch in matrix:
        if not isinstance(branch, dict):
            return len(candidate_rows)
        if branch.get("outcome_type") == "model_miss":
            continue
        modeled_branch_count += 1
        effects = _branch_candidate_effects(branch, candidate_rows)
        compatible_count = sum(effect != "conflicts" for effect in effects.values())
        worst_case = max(worst_case, compatible_count)
    return worst_case if modeled_branch_count else len(candidate_rows)


def _action_information_metrics(action: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> dict[str, int]:
    """Measure candidate separation directly from Engine candidate effects."""
    matrix = action.get("prediction_matrix")
    if not isinstance(matrix, list):
        return {"pairwise_separated_candidates": 0, "distinct_outcome_signatures": 0,
                "discriminating_branches": 0}
    branch_signatures = []
    profiles = {row.get("view_row_id"): [] for row in candidate_rows}
    discriminating_branches = 0
    for branch in matrix:
        if not isinstance(branch, dict) or branch.get("outcome_type") == "model_miss":
            continue
        effects = _branch_candidate_effects(branch, candidate_rows)
        signature = tuple(effects.get(row_id, "unresolved") for row_id in profiles)
        branch_signatures.append(signature)
        if len(set(signature)) > 1:
            discriminating_branches += 1
        for row_id in profiles:
            profiles[row_id].append(effects.get(row_id, "unresolved"))
    row_ids = list(profiles)
    pairwise_separated = sum(
        profiles[left] != profiles[right]
        for index, left in enumerate(row_ids)
        for right in row_ids[index + 1:]
    )
    return {
        "pairwise_separated_candidates": pairwise_separated,
        "distinct_outcome_signatures": len(set(branch_signatures)),
        "discriminating_branches": discriminating_branches,
    }


def _model_miss_outcomes(action: dict[str, Any]) -> list[str]:
    matrix = action.get("prediction_matrix")
    if not isinstance(matrix, list):
        return []
    return [
        str(branch.get("outcome", "unnamed_model_miss"))
        for branch in matrix
        if isinstance(branch, dict) and branch.get("outcome_type") == "model_miss"
    ]



def _branch_context_rejection(action: dict[str, Any], plan: dict[str, Any]) -> str | None:
    """Require observed prior outcomes before offering a branch-contingent follow-up."""
    prerequisites = action.get("requires_observed_outcomes")
    if prerequisites is not None:
        if not isinstance(prerequisites, list) or not prerequisites:
            return "requires_observed_outcomes must be a non-empty list when supplied"
        results = plan.get("engine_action_outcome_registry")
        registry = plan.get("engine_fact_registry")
        if not isinstance(results, list) or not isinstance(registry, list):
            return "branch-contingent action requires Engine-issued engine_action_outcome_registry and engine_fact_registry"
        facts_by_id = {
            row.get("fact_id"): row for row in registry
            if isinstance(row, dict) and isinstance(row.get("fact_id"), str)
            and row.get("epistemic_status") == "observed"
        }
        for index, requirement in enumerate(prerequisites):
            if (not isinstance(requirement, dict)
                    or not isinstance(requirement.get("action_id"), str)
                    or not requirement.get("action_id")
                    or not isinstance(requirement.get("outcome_id"), str)
                    or not requirement.get("outcome_id")):
                return f"requires_observed_outcomes[{index}] must name action_id and outcome_id"
            candidates = [
                row for row in results if isinstance(row, dict)
                and row.get("action_id") == requirement["action_id"]
                and row.get("outcome_id") == requirement["outcome_id"]
                and row.get("epistemic_status") == "observed"
            ]
            if not candidates:
                return (
                    "branch-contingent action is inactive: required observed outcome "
                    f"{requirement['action_id']}::{requirement['outcome_id']} is not present in the Engine fact registry"
                )
            for field in ("case_id", "run_id"):
                expected = plan.get(field)
                if expected is not None and all(row.get(field) != expected for row in candidates):
                    return f"branch result {requirement['action_id']}::{requirement['outcome_id']} has mismatched {field}"
            valid_matches = []
            for row in candidates:
                fact = facts_by_id.get(row.get("result_fact_id"))
                if not isinstance(fact, dict):
                    continue
                if fact.get("case_id") != row.get("case_id") or fact.get("run_id") != row.get("run_id"):
                    continue
                if fact.get("action_id") != row.get("action_id"):
                    continue
                if any(
                    plan.get(field) is not None and row.get(field) != plan.get(field)
                    for field in ("case_id", "run_id")
                ):
                    continue
                valid_matches.append(row)
            if not valid_matches:
                return (
                    "branch result exists but is not bound to an observed fact in the current "
                    f"Engine case/run: {requirement['action_id']}::{requirement['outcome_id']}"
                )
    observation_key = action.get("observation_key")
    completed_keys = plan.get("completed_observation_keys", [])
    if observation_key is not None:
        if not isinstance(observation_key, str) or not observation_key.strip():
            return "observation_key must be non-empty text"
        if not isinstance(completed_keys, list):
            return "completed_observation_keys must be a list"
        if observation_key in completed_keys:
            return f"observation already completed; repeating it is not a new diagnostic action: {observation_key}"
    return None




def _shared_resource_context_rejection(action: dict[str, Any], plan: dict[str, Any]) -> str | None:
    """Require Engine-observed shared-resource scope before a cross-member follow-up."""
    requirement = action.get("requires_verified_shared_resource")
    if requirement is None:
        return None
    if (not isinstance(requirement, dict)
            or not isinstance(requirement.get("resource_id"), str)
            or not requirement["resource_id"].strip()
            or not isinstance(requirement.get("alarm_display_member"), str)
            or not requirement["alarm_display_member"].strip()):
        return "requires_verified_shared_resource must name resource_id and alarm_display_member"
    registry = plan.get("engine_shared_resource_scope_registry")
    if not isinstance(registry, list):
        return "cross-member follow-up requires Engine-issued engine_shared_resource_scope_registry"
    matches = [
        row for row in registry if isinstance(row, dict)
        and row.get("status") == "shared_resource_scope_verified"
        and row.get("resource_id") == requirement["resource_id"]
        and row.get("alarm_display_member") == requirement["alarm_display_member"]
        and row.get("epistemic_status") == "observed"
        and row.get("fault_owner") == "unresolved_within_shared_resource"
    ]
    if not matches:
        return (
            "cross-member follow-up is inactive: no Engine-observed verified shared-resource "
            f"scope for {requirement['resource_id']} / {requirement['alarm_display_member']}"
        )
    for row in matches:
        if any(plan.get(field) is not None and row.get(field) != plan.get(field)
               for field in ("case_id", "run_id")):
            continue
        members = row.get("members")
        if (isinstance(members, list) and len(members) >= 2
                and requirement["alarm_display_member"] in members):
            return None
    return "shared-resource scope is not bound to the current case/run or does not contain two verified members"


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
    candidate_views = plan.get("candidate_views")
    actions = plan.get("actions")
    strategy = plan.get("strategy_evaluation")
    if not isinstance(strategy, dict) or strategy.get("status") != "selected":
        return {
            "status": "no_action",
            "reason": "Fail-closed: mandatory method-driven strategy reasoning is missing or did not select an executable information request.",
            "selection_state": "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT",
        }
    gate = strategy.get("selection_gate")
    if (not isinstance(gate, dict)
            or gate.get("status") != "passed"
            or gate.get("gate_version") != "method_physical_selection_gate_v1"
            or gate.get("method_execution_audited") is not True
            or gate.get("physical_backtrace_audited") is not True):
        return {
            "status": "no_action",
            "reason": "Fail-closed: final selector requires a passed method-execution and physical-backtrace audit marker from the public strategy gate.",
            "selection_state": "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT",
        }
    strategy_action_ids = strategy.get("ranked_action_ids")
    if not isinstance(strategy_action_ids, list) or not strategy_action_ids:
        return _err("strategy_evaluation.ranked_action_ids must be a non-empty list")
    if (not isinstance(mechanism_ids, list) or not mechanism_ids
            or any(not isinstance(x, str) or not x for x in mechanism_ids)):
        return _err("Engine mechanism table IDs must be a non-empty list of non-empty IDs")
    if len(mechanism_ids) != len(set(mechanism_ids)):
        return _err("Engine mechanism table IDs must be unique")
    if not isinstance(candidate_views, dict) or not isinstance(candidate_views.get("rows"), list):
        return _err("Engine candidate_views with rows are required for candidate-level action comparison")
    candidate_rows = candidate_views["rows"]
    if (not isinstance(candidate_views.get("snapshot_id"), str)
            or not candidate_views["snapshot_id"].strip()
            or candidate_views.get("candidate_count") != len(candidate_rows)):
        return _err("Engine candidate view snapshot_id/candidate_count is invalid")
    if not candidate_rows:
        return {"status": "no_action", "reason": "Engine candidate view has no active explanation rows"}
    if len(candidate_rows) > 5:
        return _err("Engine candidate view exceeds the five-row limit")
    row_ids = []
    for row in candidate_rows:
        if (not isinstance(row, dict)
                or row.get("composition_type") not in ("single_mechanism", "jointly_required")
                or not isinstance(row.get("view_row_id"), str) or not row["view_row_id"].strip()
                or not isinstance(row.get("member_registrations"), list)
                or not row["member_registrations"]):
            return _err("Engine candidate view rows are malformed")
        row_ids.append(row["view_row_id"])
        member_ids = [
            member.get("mechanism_id") for member in row["member_registrations"]
            if isinstance(member, dict)
        ]
        if (len(member_ids) != len(row["member_registrations"])
                or any(mid not in set(mechanism_ids) for mid in member_ids)
                or len(member_ids) != len(set(member_ids))):
            return _err("Engine candidate view contains invalid mechanism members")
        if row["composition_type"] == "single_mechanism" and len(member_ids) != 1:
            return _err("single_mechanism candidate rows must have exactly one member")
        if row["composition_type"] == "jointly_required" and len(member_ids) < 2:
            return _err("jointly_required candidate rows must have at least two members")
    if len(row_ids) != len(set(row_ids)):
        return _err("Engine candidate view row IDs must be unique")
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

    strategy_rank = {action_id: index for index, action_id in enumerate(strategy_action_ids)}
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
        if aid not in strategy_action_ids:
            rejected.append({"action_id": aid, "reason": "not generated by the mandatory method-driven strategy request set"})
            continue
        branch_rejection = _branch_context_rejection(action, plan)
        if branch_rejection:
            rejected.append({"action_id": aid, "reason": branch_rejection})
            continue
        shared_scope_rejection = _shared_resource_context_rejection(action, plan)
        if shared_scope_rejection:
            rejected.append({"action_id": aid, "reason": shared_scope_rejection})
            continue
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
        ambiguity = _action_ambiguity(action, candidate_rows)
        information_metrics = _action_information_metrics(action, candidate_rows)
        model_miss_outcomes = _model_miss_outcomes(action)
        candidate_effects = _candidate_effects(action, candidate_rows)
        admissible.append({
            "action_id": aid,
            "strategy_rank": strategy_rank[aid],
            "worst_case_compatible_candidates": ambiguity,
            **information_metrics,
            "model_miss_possible": bool(model_miss_outcomes),
            "model_miss_outcomes": model_miss_outcomes,
            "candidate_effects_by_outcome": candidate_effects,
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

    # Pareto dominance across minimax, information separation and field-execution dimensions.
    def dominates(a: dict[str, Any], b: dict[str, Any]) -> bool:
        no_worse = (
            a["worst_case_compatible_candidates"] <= b["worst_case_compatible_candidates"]
            and a["pairwise_separated_candidates"] >= b["pairwise_separated_candidates"]
            and a["distinct_outcome_signatures"] >= b["distinct_outcome_signatures"]
            and a["discriminating_branches"] >= b["discriminating_branches"]
            and a["measurement_reliability"] >= b["measurement_reliability"]
            and a["estimated_minutes"] <= b["estimated_minutes"]
            and a["intrusion_level"] <= b["intrusion_level"]
        )
        strictly = (
            a["worst_case_compatible_candidates"] < b["worst_case_compatible_candidates"]
            or a["pairwise_separated_candidates"] > b["pairwise_separated_candidates"]
            or a["distinct_outcome_signatures"] > b["distinct_outcome_signatures"]
            or a["discriminating_branches"] > b["discriminating_branches"]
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
            x["worst_case_compatible_candidates"],
            -x["pairwise_separated_candidates"],
            -x["distinct_outcome_signatures"],
            -x["discriminating_branches"],
            -x["measurement_reliability"],
            x["estimated_minutes"],
            x["intrusion_level"],
            x["strategy_rank"],
            x["action_id"],
        ),
    )
    return {
        "status": "selected",
        "selected_action_id": winner["action_id"],
        "strategy_rank": winner["strategy_rank"],
        "selection_state": "SELECTED_FOR_ENGINE_REVIEW_AND_SITE_AUTHORIZATION",
        "selection_basis": [
            "passed all hard site gates",
            "minimized worst-case number of Engine candidate explanations whose predictions remain compatible with each modeled outcome",
            "among equal minimax results, maximized directly computed pairwise candidate separation, distinct outcome signatures and discriminating branches",
            "unresolved candidate members remain compatible; conflicting predictions are used only for action scoring and do not change Engine candidate state",
            "any model-miss outcome remains unresolved and is returned to Engine for model review; it is not evidence against current mechanisms",
            "maximized measurement reliability among the non-dominated frontier",
            "minimized estimated elapsed time, then intrusion; audited strategy rank breaks a complete tie",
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
