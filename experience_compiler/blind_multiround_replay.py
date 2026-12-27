"""Source-bound, fail-closed multi-round blind replay gate.

This module validates replay data; it does not invent missing field observations,
run a language model, or claim that a source case is a complete diagnostic trace.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

_FORBIDDEN_ANSWER_KEYS = {
    "answer", "answer_key", "root_cause", "root_cause_text", "revealed_cause",
    "final_cause", "solution", "repair_conclusion", "correct_mechanism",
}
_REQUIRED_ACTION_FIELDS = (
    "action_id", "safety_status", "feasibility_status",
    "worst_case_compatible_candidates", "measurement_reliability",
    "estimated_minutes", "intrusion_level",
)


def _contains_forbidden_answer_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            str(key).lower() in _FORBIDDEN_ANSWER_KEYS
            or _contains_forbidden_answer_key(child)
            for key, child in value.items()
        )
    if isinstance(value, list):
        return any(_contains_forbidden_answer_key(item) for item in value)
    return False


def audit_multiround_source(case_record: dict[str, Any]) -> dict[str, Any]:
    """Check whether a source record supports a real, chronological blind replay."""
    errors: list[str] = []
    case_id = case_record.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        errors.append("case_id is required")
    initial = case_record.get("initial_state")
    if not isinstance(initial, dict) or not initial:
        errors.append("initial_state must contain the source symptom-only starting state")
    rounds = case_record.get("rounds")
    if not isinstance(rounds, list) or len(rounds) < 2:
        errors.append("at least two source-backed chronological rounds are required")
        rounds = rounds if isinstance(rounds, list) else []

    for index, row in enumerate(rounds, start=1):
        prefix = f"rounds[{index - 1}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if row.get("round_no") != index:
            errors.append(f"{prefix}.round_no must equal {index}")
        if not isinstance(row.get("revealed_facts"), list) or not row["revealed_facts"]:
            errors.append(f"{prefix}.revealed_facts must contain facts available before the action")
        candidates = row.get("action_candidates")
        if not isinstance(candidates, list) or not candidates:
            errors.append(f"{prefix}.action_candidates must contain the contemporaneous action pool")
            candidates = []
        candidate_ids: set[str] = set()
        for ci, action in enumerate(candidates):
            if not isinstance(action, dict):
                errors.append(f"{prefix}.action_candidates[{ci}] must be an object")
                continue
            for field in _REQUIRED_ACTION_FIELDS:
                if field not in action:
                    errors.append(f"{prefix}.action_candidates[{ci}].{field} is required for efficiency scoring")
            aid = action.get("action_id")
            if isinstance(aid, str):
                if aid in candidate_ids:
                    errors.append(f"{prefix} has duplicate action_id {aid}")
                candidate_ids.add(aid)
            if action.get("safety_status") != "pass" or action.get("feasibility_status") != "pass":
                continue
            for field in ("worst_case_compatible_candidates", "measurement_reliability",
                          "estimated_minutes", "intrusion_level"):
                value = action.get(field)
                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    errors.append(f"{prefix}.action_candidates[{ci}].{field} must be numeric")
        selected = row.get("selected_action_id")
        if not isinstance(selected, str) or selected not in candidate_ids:
            errors.append(f"{prefix}.selected_action_id must identify an action in that round's pool")
        result = row.get("observed_result")
        if not isinstance(result, dict) or not result:
            errors.append(f"{prefix}.observed_result must contain the actual post-action observation")
        refs = row.get("source_refs")
        if not isinstance(refs, list) or not refs or not all(isinstance(x, str) and x for x in refs):
            errors.append(f"{prefix}.source_refs must cite the source of the round result")
        if index < len(rounds):
            next_row = rounds[index]
            if isinstance(next_row, dict):
                current_fact_ids = {
                    fact.get("fact_id") for fact in row.get("revealed_facts", [])
                    if isinstance(fact, dict) and isinstance(fact.get("fact_id"), str)
                }
                next_fact_ids = {
                    fact.get("fact_id") for fact in next_row.get("revealed_facts", [])
                    if isinstance(fact, dict) and isinstance(fact.get("fact_id"), str)
                }
                if current_fact_ids and not current_fact_ids.issubset(next_fact_ids):
                    errors.append(f"round {index + 1} does not preserve prior revealed facts")

    if _contains_forbidden_answer_key(case_record.get("initial_state", {})):
        errors.append("initial_state contains a root-cause/answer field")
    return {
        "status": "ready" if not errors else "blocked",
        "case_id": case_id,
        "round_count": len(rounds),
        "errors": errors,
        "efficiency_scoreable": not errors,
    }


def build_blind_replay_view(case_record: dict[str, Any]) -> dict[str, Any]:
    """Project only the symptom state and round-local information; never include answer key."""
    audit = audit_multiround_source(case_record)
    if audit["status"] != "ready":
        return {"status": "blocked", "audit": audit, "blind_view": None}
    view = {
        "case_id": case_record["case_id"],
        "initial_state": deepcopy(case_record["initial_state"]),
        "rounds": [],
        "answer_hidden": True,
    }
    for row in case_record["rounds"]:
        view["rounds"].append({
            "round_no": row["round_no"],
            "revealed_facts": deepcopy(row["revealed_facts"]),
            "action_candidates": deepcopy(row["action_candidates"]),
            "selected_action_id": row["selected_action_id"],
            "observed_result": deepcopy(row["observed_result"]),
            "source_refs": list(row["source_refs"]),
        })
    if _contains_forbidden_answer_key(view):
        return {"status": "blocked", "audit": {
            "status": "blocked", "errors": ["blind projection contains answer leakage"]
        }, "blind_view": None}
    return {"status": "ready", "audit": audit, "blind_view": view}



def audit_source_trace_steps(case_record: dict[str, Any]) -> dict[str, Any]:
    """Validate ordered investigation narrative without pretending it is a full field log."""
    errors: list[str] = []
    case_id = case_record.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        errors.append("case_id is required")
    source_line = case_record.get("source_answer_table_line")
    if not isinstance(source_line, int) or isinstance(source_line, bool) or source_line <= 0:
        errors.append("source_answer_table_line must be a positive source line")
    steps = case_record.get("source_process_steps")
    if not isinstance(steps, list) or len(steps) < 2:
        errors.append("at least two source process steps are required")
        steps = steps if isinstance(steps, list) else []
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            errors.append(f"source_process_steps[{index - 1}] must be an object")
            continue
        if step.get("round_no") != index:
            errors.append(f"source_process_steps[{index - 1}].round_no must equal {index}")
        if not isinstance(step.get("historical_action"), str) or not step["historical_action"].strip():
            errors.append(f"source_process_steps[{index - 1}].historical_action is required")
        if not isinstance(step.get("observed_result"), str) or not step["observed_result"].strip():
            errors.append(f"source_process_steps[{index - 1}].observed_result is required")
    return {
        "status": "ready" if not errors else "blocked",
        "case_id": case_id,
        "source_step_count": len(steps),
        "numeric_efficiency_scoreable": False,
        "errors": errors,
    }


def build_source_trace_blind_view(case_record: dict[str, Any]) -> dict[str, Any]:
    """Hide the answer-key field while preserving only source process steps."""
    audit = audit_source_trace_steps(case_record)
    if audit["status"] != "ready":
        return {"status": "blocked", "audit": audit, "blind_view": None}
    view = {
        "case_id": case_record["case_id"],
        "source_process_steps": deepcopy(case_record["source_process_steps"]),
        "answer_hidden": True,
    }
    if _contains_forbidden_answer_key(view):
        return {"status": "blocked", "audit": {
            "status": "blocked", "errors": ["source trace projection contains answer leakage"]
        }, "blind_view": None}
    return {"status": "ready", "audit": audit, "blind_view": view}


def rank_efficiency_eligible_actions(actions: list[dict[str, Any]]) -> list[str]:
    """Rank feasible actions by discrimination, reliability, time, then intrusion."""
    eligible = [
        row for row in actions
        if isinstance(row, dict)
        and row.get("safety_status") == "pass"
        and row.get("feasibility_status") == "pass"
        and all(isinstance(row.get(key), (int, float)) and not isinstance(row.get(key), bool)
                for key in ("worst_case_compatible_candidates", "measurement_reliability",
                            "estimated_minutes", "intrusion_level"))
    ]
    eligible.sort(key=lambda row: (
        row["worst_case_compatible_candidates"],
        -row["measurement_reliability"],
        row["estimated_minutes"],
        row["intrusion_level"],
        row["action_id"],
    ))
    return [row["action_id"] for row in eligible]


def score_replay_efficiency(case_record: dict[str, Any]) -> dict[str, Any]:
    """Score selected actions only after a source-backed multi-round audit passes."""
    audit = audit_multiround_source(case_record)
    if audit["status"] != "ready":
        return {"status": "unscorable", "audit": audit, "round_scores": []}
    scores = []
    for row in case_record["rounds"]:
        ranked = rank_efficiency_eligible_actions(row["action_candidates"])
        selected = row["selected_action_id"]
        if not ranked or selected not in ranked:
            return {"status": "unscorable", "audit": audit, "round_scores": scores,
                    "error": f"round {row['round_no']} selected action is not efficiency-eligible"}
        scores.append({
            "round_no": row["round_no"],
            "selected_action_id": selected,
            "ranked_action_ids": ranked,
            "selected_rank": ranked.index(selected) + 1,
            "highest_efficiency_action_selected": ranked[0] == selected,
        })
    return {"status": "scored", "audit": audit, "round_scores": scores}
