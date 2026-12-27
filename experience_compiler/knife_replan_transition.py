"""Validate the hand-off from an executed Knife request to a new Engine snapshot.

This module does not interpret raw readings or mutate Engine state. It verifies
that an execution receipt is tied to an action from the prior frozen pool and
that the next planning input is a genuinely advanced Engine-owned snapshot
whose referenced result facts are registered as observed.
"""
from __future__ import annotations

from typing import Any


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_replan_transition(
    previous_action_pool: dict[str, Any],
    updated_engine_state: dict[str, Any],
    execution_receipt: dict[str, Any],
) -> dict[str, Any]:
    if not isinstance(previous_action_pool, dict) or previous_action_pool.get("status") != "assembled":
        return {"status": "error", "errors": ["previous_action_pool must be assembled"]}
    previous_plan = previous_action_pool.get("plan")
    if not isinstance(previous_plan, dict):
        return {"status": "error", "errors": ["previous action pool plan is missing"]}
    if not isinstance(updated_engine_state, dict) or updated_engine_state.get("owner") != "Engine":
        return {"status": "error", "errors": ["updated_engine_state must be Engine-owned"]}
    if not isinstance(execution_receipt, dict):
        return {"status": "error", "errors": ["execution_receipt must be an object"]}

    for field in ("case_id", "run_id"):
        old_value = previous_plan.get(field)
        new_value = updated_engine_state.get(field)
        receipt_value = execution_receipt.get(field)
        if not _text(old_value) or not _text(new_value) or not _text(receipt_value):
            return {"status": "error", "errors": [f"{field} must be present in pool, receipt and updated Engine state"]}
        if old_value != new_value or old_value != receipt_value:
            return {"status": "mismatch", "reason": f"{field} does not match across execution and Engine snapshots"}

    if execution_receipt.get("execution_status") != "completed":
        return {"status": "blocked", "reason": "Only a completed, actually executed request can advance the diagnostic round"}

    action_id, request_id = execution_receipt.get("action_id"), execution_receipt.get("request_id")
    if not _text(action_id) or not _text(request_id):
        return {"status": "error", "errors": ["execution receipt requires action_id and request_id"]}
    actions = previous_plan.get("actions")
    if not isinstance(actions, list):
        return {"status": "error", "errors": ["previous action pool actions must be a list"]}
    matches = [
        row for row in actions
        if isinstance(row, dict) and row.get("action_id") == action_id and row.get("request_id") == request_id
    ]
    if len(matches) != 1:
        return {"status": "mismatch", "reason": "execution receipt does not identify exactly one request in the prior frozen action pool"}

    raw_observations = execution_receipt.get("raw_observations")
    if not isinstance(raw_observations, list) or not raw_observations:
        return {"status": "blocked", "reason": "actual raw observations are required; a conclusion or interpretation alone is not execution evidence"}
    for index, observation in enumerate(raw_observations):
        if not isinstance(observation, dict) or not _text(observation.get("observation_id")) or not _text(observation.get("raw_value")):
            return {"status": "error", "errors": [f"raw_observations[{index}] requires observation_id and raw_value"]}
        if observation.get("epistemic_status") not in ("observed", "unknown"):
            return {"status": "error", "errors": [f"raw_observations[{index}] must remain observed or unknown; interpretations are not raw readings"]}
    observation_ids = [row["observation_id"] for row in raw_observations]
    if len(observation_ids) != len(set(observation_ids)):
        return {"status": "error", "errors": ["raw observation IDs must be unique"]}

    fact_ids = execution_receipt.get("observation_fact_ids")
    if not isinstance(fact_ids, list) or not fact_ids or any(not _text(fid) for fid in fact_ids):
        return {"status": "blocked", "reason": "Engine-registered observed fact IDs are required before replanning"}
    if len(fact_ids) != len(set(fact_ids)):
        return {"status": "error", "errors": ["observation_fact_ids must be unique"]}
    registry = updated_engine_state.get("engine_fact_registry")
    if not isinstance(registry, list):
        return {"status": "blocked", "reason": "updated Engine snapshot has no engine_fact_registry; result cannot be verified as Engine-observed"}
    facts = {
        row.get("fact_id"): row for row in registry
        if isinstance(row, dict) and _text(row.get("fact_id"))
    }
    missing = sorted(set(fact_ids) - set(facts))
    if missing:
        return {"status": "blocked", "reason": f"observation facts are not registered in the updated Engine snapshot: {missing}"}
    non_observed = sorted(fid for fid in fact_ids if facts[fid].get("epistemic_status") != "observed")
    if non_observed:
        return {"status": "blocked", "reason": f"result facts are not Engine-observed facts: {non_observed}"}

    for old_field, new_field in (("engine_state_version", "state_version"), ("engine_state_sequence", "state_sequence")):
        old_value, new_value = previous_plan.get(old_field), updated_engine_state.get(new_field)
        if (not isinstance(old_value, int) or isinstance(old_value, bool)
                or not isinstance(new_value, int) or isinstance(new_value, bool)):
            return {"status": "error", "errors": [f"{old_field}/{new_field} must be integers"]}
        if new_value <= old_value:
            return {"status": "stale", "reason": f"Engine {new_field} did not advance after the completed request"}

    old_views, new_views = previous_plan.get("candidate_views"), updated_engine_state.get("candidate_views")
    if not isinstance(old_views, dict) or not isinstance(new_views, dict):
        return {"status": "error", "errors": ["candidate_views are required in both snapshots"]}
    old_snapshot, new_snapshot = old_views.get("snapshot_id"), new_views.get("snapshot_id")
    if not _text(old_snapshot) or not _text(new_snapshot) or old_snapshot == new_snapshot:
        return {"status": "stale", "reason": "Engine must publish a new candidate snapshot after recording execution evidence"}

    predictions = updated_engine_state.get("mechanism_predictions")
    mechanisms = updated_engine_state.get("engine_mechanism_ids")
    if not isinstance(mechanisms, list) or not mechanisms or not isinstance(predictions, list) or not predictions:
        return {"status": "blocked", "reason": "updated Engine snapshot must include current mechanisms and their predictions before Knife replans"}
    prediction_ids = [row.get("prediction_id") for row in predictions if isinstance(row, dict)]
    prediction_mechanisms = [row.get("mechanism_id") for row in predictions if isinstance(row, dict)]
    if len(prediction_ids) != len(predictions) or any(not _text(pid) for pid in prediction_ids):
        return {"status": "error", "errors": ["updated Engine predictions must each have a prediction_id"]}
    if len(prediction_ids) != len(set(prediction_ids)):
        return {"status": "error", "errors": ["updated Engine prediction IDs must be unique"]}
    if set(prediction_mechanisms) != set(mechanisms):
        return {"status": "blocked", "reason": "updated Engine predictions do not cover the current Engine mechanism set"}

    return {
        "status": "ready_for_replan",
        "case_id": previous_plan["case_id"],
        "run_id": previous_plan["run_id"],
        "completed_action_id": action_id,
        "completed_request_id": request_id,
        "raw_observation_ids": observation_ids,
        "engine_observation_fact_ids": fact_ids,
        "previous_snapshot_id": old_snapshot,
        "current_snapshot_id": new_snapshot,
        "current_engine_state_version": updated_engine_state["state_version"],
        "current_engine_state_sequence": updated_engine_state["state_sequence"],
        "instruction": "Discard all previous rankings and predictions as selection inputs. Reconstruct the physical causal chain, re-evaluate method triggers, and generate a new action pool exclusively from this updated Engine snapshot.",
        "authority_notice": "This validator does not interpret readings, settle evidence, or modify Engine candidates. Engine owns all evidence and candidate updates.",
    }
