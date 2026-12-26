"""Fail-closed multi-round freshness and action-reuse guard for Knife.

The low-level selector ranks a frozen action pool. This wrapper is the required
entry point when selection occurs after a field observation or across turns.
It verifies that the pool still matches the current Engine snapshot and removes
already-attempted actions before delegating selection. It never updates Engine
state or interprets field evidence.
"""
from __future__ import annotations

import copy
from typing import Any

from select_next_action import select_next_action


def _is_nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _unique_text_list(value: Any, field: str) -> tuple[list[str] | None, str | None]:
    if not isinstance(value, list) or any(not _is_nonempty_text(item) for item in value):
        return None, f"execution_ledger.{field} must be a list of non-empty strings"
    if len(value) != len(set(value)):
        return None, f"execution_ledger.{field} must not contain duplicates"
    return value, None


def validate_round_freshness(
    action_pool: dict[str, Any],
    current_engine_state: dict[str, Any],
    execution_ledger: dict[str, Any],
) -> dict[str, Any]:
    """Validate pool freshness and execution history without changing Engine state."""
    if not isinstance(action_pool, dict) or action_pool.get("status") != "assembled":
        return {"status": "error", "errors": ["action_pool must be assembled"]}
    plan = action_pool.get("plan")
    if not isinstance(plan, dict):
        return {"status": "error", "errors": ["action_pool.plan is required"]}
    if not isinstance(current_engine_state, dict) or current_engine_state.get("owner") != "Engine":
        return {"status": "error", "errors": ["current_engine_state must be an Engine-owned state packet"]}
    if not isinstance(execution_ledger, dict):
        return {"status": "error", "errors": ["execution_ledger must be an object"]}

    identity_fields = ("case_id", "run_id")
    for field in identity_fields:
        if not _is_nonempty_text(plan.get(field)) or not _is_nonempty_text(current_engine_state.get(field)):
            return {"status": "error", "errors": [f"{field} must be non-empty in pool and current Engine state"]}
        if plan[field] != current_engine_state[field]:
            return {"status": "stale", "reason": f"{field} changed; discard the old action pool"}

    for field in ("engine_state_version", "engine_state_sequence"):
        value = plan.get(field)
        current_field = "state_version" if field == "engine_state_version" else "state_sequence"
        current_value = current_engine_state.get(current_field)
        if (not isinstance(value, int) or isinstance(value, bool) or value < 1
                or not isinstance(current_value, int) or isinstance(current_value, bool) or current_value < 1):
            return {"status": "error", "errors": [f"{field}/{current_field} must be positive Engine-issued integers"]}
        if value != current_value:
            return {"status": "stale", "reason": f"Engine state advanced ({field} != {current_field}); regenerate strategy"}

    pool_views = plan.get("candidate_views")
    current_views = current_engine_state.get("candidate_views")
    if not isinstance(pool_views, dict) or not isinstance(current_views, dict):
        return {"status": "error", "errors": ["candidate_views are required in both pool and current Engine state"]}
    for field in ("snapshot_id", "candidate_count"):
        if pool_views.get(field) != current_views.get(field):
            return {"status": "stale", "reason": f"candidate_views.{field} changed; regenerate strategy"}
    pool_rows, current_rows = pool_views.get("rows"), current_views.get("rows")
    if not isinstance(pool_rows, list) or not isinstance(current_rows, list):
        return {"status": "error", "errors": ["candidate_views.rows must be lists"]}
    pool_row_ids = [row.get("view_row_id") for row in pool_rows if isinstance(row, dict)]
    current_row_ids = [row.get("view_row_id") for row in current_rows if isinstance(row, dict)]
    if len(pool_row_ids) != len(pool_rows) or len(current_row_ids) != len(current_rows):
        return {"status": "error", "errors": ["candidate_views.rows contain malformed rows"]}
    if pool_row_ids != current_row_ids:
        return {"status": "stale", "reason": "Engine candidate row identity/order changed; regenerate strategy"}
    # Snapshot IDs are identifiers, not proof that payloads are unchanged.
    # Compare the complete candidate view to fail closed if an upstream writer
    # accidentally reuses a snapshot ID after changing candidate content.
    if pool_rows != current_rows:
        return {"status": "stale", "reason": "Engine candidate row content changed under the same snapshot ID; regenerate strategy"}
    if pool_views.get("sigma") != current_views.get("sigma"):
        return {"status": "stale", "reason": "Engine candidate aggregate changed under the same snapshot ID; regenerate strategy"}

    for field in identity_fields:
        if execution_ledger.get(field) != plan[field]:
            return {"status": "error", "errors": [f"execution_ledger.{field} must match the current case/run"]}

    attempted, error = _unique_text_list(execution_ledger.get("attempted_action_ids"), "attempted_action_ids")
    if error:
        return {"status": "error", "errors": [error]}
    attempted_requests, error = _unique_text_list(execution_ledger.get("attempted_request_ids"), "attempted_request_ids")
    if error:
        return {"status": "error", "errors": [error]}
    completed, error = _unique_text_list(execution_ledger.get("completed_request_ids"), "completed_request_ids")
    if error:
        return {"status": "error", "errors": [error]}

    consumed_actions = set(attempted)
    consumed_requests = set(attempted_requests) | set(completed)
    actions = plan.get("actions")
    if not isinstance(actions, list):
        return {"status": "error", "errors": ["action_pool.plan.actions must be a list"]}
    eligible = []
    excluded = []
    seen_action_ids = set()
    for action in actions:
        if not isinstance(action, dict) or not _is_nonempty_text(action.get("action_id")):
            return {"status": "error", "errors": ["every action must have a non-empty action_id"]}
        action_id = action["action_id"]
        if action_id in seen_action_ids:
            return {"status": "error", "errors": [f"duplicate action_id in pool: {action_id}"]}
        seen_action_ids.add(action_id)
        request_id = action.get("request_id")
        if action_id in consumed_actions or (isinstance(request_id, str) and request_id in consumed_requests):
            excluded.append(action_id)
        else:
            eligible.append(action)
    if not eligible:
        return {
            "status": "no_action",
            "reason": "all actions in this frozen pool have already been attempted/completed; regenerate from the latest Engine state",
            "excluded_consumed_action_ids": excluded,
        }
    fresh_pool = copy.deepcopy(action_pool)
    fresh_pool["plan"]["actions"] = eligible
    return {
        "status": "ready",
        "eligible_action_pool": fresh_pool,
        "excluded_consumed_action_ids": excluded,
        "engine_snapshot_id": pool_views["snapshot_id"],
        "engine_state_version": plan["engine_state_version"],
        "engine_state_sequence": plan["engine_state_sequence"],
        "authority_notice": "This guard only checks freshness and duplicate execution. Engine alone interprets observations and changes candidate/evidence state.",
    }


def select_next_action_for_current_state(
    action_pool: dict[str, Any],
    *,
    current_engine_state: dict[str, Any],
    execution_ledger: dict[str, Any],
    global_safety_status: str,
    site_reviews: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Freshness-checked multi-round entry point for action selection."""
    gate = validate_round_freshness(action_pool, current_engine_state, execution_ledger)
    if gate.get("status") != "ready":
        return gate
    selected = select_next_action(
        gate["eligible_action_pool"],
        global_safety_status=global_safety_status,
        site_reviews=site_reviews,
    )
    selected["round_freshness"] = {
        "status": "passed",
        "engine_snapshot_id": gate["engine_snapshot_id"],
        "engine_state_version": gate["engine_state_version"],
        "engine_state_sequence": gate["engine_state_sequence"],
        "excluded_consumed_action_ids": gate["excluded_consumed_action_ids"],
    }
    return selected
