"""Experimental Knife execution-result ledger and Engine hand-back protocol.

Knife records observations and execution quality only. It never adjudicates evidence,
changes Engine candidates, or interprets a result branch as support/refutation.
"""
from __future__ import annotations

import copy
import sqlite3
from datetime import datetime
from typing import Any

from select_next_action import select_next_action
from knife_ledger_store import KnifeLedgerStore
from prediction_identity import prediction_identity_digest


def _error(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def _aware_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _validate_observation(item: Any, index: int) -> list[str]:
    errors: list[str] = []
    if not isinstance(item, dict):
        return [f"observations[{index}] must be an object"]
    for field in ("observation_id", "kind", "value", "source", "method", "observed_at", "window_id"):
        if field not in item or item[field] in (None, ""):
            errors.append(f"observations[{index}].{field} is required")
    if not _aware_timestamp(item.get("observed_at")):
        errors.append(f"observations[{index}].observed_at must be an offset-aware ISO-8601 timestamp")
    # Numeric measurements need traceable metrology; qualitative observations do not invent units.
    value = item.get("value")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        for field in ("unit", "instrument_id", "range", "calibration_status", "measurement_status"):
            if item.get(field) in (None, ""):
                errors.append(f"observations[{index}].{field} is required for numeric measurements")
        if item.get("calibration_status") not in ("valid", "not_applicable_with_reason"):
            errors.append(f"observations[{index}].calibration_status must be valid or explicitly justified")
        if (item.get("calibration_status") == "not_applicable_with_reason"
                and not isinstance(item.get("calibration_reason"), str)):
            errors.append(f"observations[{index}].calibration_reason is required when calibration is not applicable")
        if item.get("measurement_status") not in ("valid", "saturated", "out_of_range", "invalid", "uncertain"):
            errors.append(f"observations[{index}].measurement_status is invalid")
    return errors


def record_action_result(
    engine_packet: dict[str, Any],
    action_pool: dict[str, Any],
    selection: dict[str, Any],
    execution: dict[str, Any],
) -> dict[str, Any]:
    """Validate and freeze one selected action's raw execution facts for Engine review."""
    if not isinstance(engine_packet, dict) or engine_packet.get("owner") != "Engine":
        return _error("engine_packet must be explicitly Engine-owned")
    if not isinstance(action_pool, dict) or action_pool.get("status") != "assembled":
        return _error("action_pool must be an assembled Knife action pool")
    plan = action_pool.get("plan")
    if not isinstance(plan, dict):
        return _error("action_pool.plan is missing")
    plan_receipt_id = plan.get("action_plan_receipt_id")
    if not isinstance(plan_receipt_id, str) or not plan_receipt_id.strip():
        return _error("action pool has no Engine-issued action_plan_receipt_id; Knife cannot create one")
    receipts = engine_packet.get("action_plan_receipts")
    if not isinstance(receipts, list):
        return _error("Engine packet action_plan_receipts list is required to verify the frozen plan receipt")
    matching_receipts = [
        item for item in receipts
        if isinstance(item, dict)
        and item.get("owner") == "Engine"
        and item.get("action_plan_receipt_id") == plan_receipt_id
        and item.get("case_id") == engine_packet.get("case_id")
        and item.get("run_id") == engine_packet.get("run_id")
        and item.get("state_version") == engine_packet.get("state_version")
        and item.get("state_sequence") == engine_packet.get("state_sequence")
        and item.get("candidate_view_snapshot_id") == engine_packet.get("candidate_views", {}).get("snapshot_id")
    ]
    if len(matching_receipts) != 1:
        return _error("action-plan receipt is absent, stale, or not uniquely verifiable in the Engine packet")
    try:
        current_prediction_refs = [
            {field: row.get(field) for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id")}
            for row in engine_packet.get("mechanism_predictions", [])
            if isinstance(row, dict)
        ]
        current_prediction_digest = prediction_identity_digest(current_prediction_refs)
    except (TypeError, ValueError) as exc:
        return _error("Engine prediction identity set is invalid: " + str(exc))
    if (matching_receipts[0].get("prediction_identity_digest") != current_prediction_digest
            or plan.get("prediction_identity_digest") != current_prediction_digest):
        return _error("action-plan receipt does not bind the exact Engine prediction revision set")
    if (plan.get("case_id") != engine_packet.get("case_id")
            or plan.get("run_id") != engine_packet.get("run_id")
            or plan.get("engine_state_version") != engine_packet.get("state_version")
            or plan.get("engine_state_sequence") != engine_packet.get("state_sequence")
            or plan.get("engine_mechanism_identity_snapshots") != engine_packet.get("mechanism_identity_snapshots")
            or plan.get("candidate_views") != engine_packet.get("candidate_views")):
        return _error("action pool is stale or belongs to a different Engine identity snapshot or candidate view snapshot")
    if not isinstance(selection, dict) or selection.get("status") != "selected":
        return _error("a successful single-action selection is required")
    action_id = selection.get("selected_action_id")
    actions = plan.get("actions")
    matches = [a for a in actions if isinstance(a, dict) and a.get("action_id") == action_id]
    if len(matches) != 1:
        return _error("selected action is not uniquely present in the action pool")
    mechanism_refs = matches[0].get("mechanism_refs")
    prediction_refs = matches[0].get("prediction_refs")
    if not isinstance(mechanism_refs, list) or not mechanism_refs or not isinstance(prediction_refs, list) or not prediction_refs:
        return _error("selected action is missing frozen Engine mechanism/prediction identity references")
    engine_prediction_by_id = {
        row.get("prediction_id"): row for row in engine_packet.get("mechanism_predictions", [])
        if isinstance(row, dict)
    }
    for ref in prediction_refs if isinstance(prediction_refs, list) else []:
        source = engine_prediction_by_id.get(ref.get("prediction_id")) if isinstance(ref, dict) else None
        if (not isinstance(source, dict)
                or any(source.get(field) != ref.get(field)
                       for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id"))):
            return _error("selected action prediction revision does not exactly match the current Engine packet")
    plan_snapshots = plan.get("engine_mechanism_identity_snapshots")
    if not isinstance(plan_snapshots, list):
        return _error("action pool is missing Engine mechanism identity snapshots")
    snapshot_by_id = {item.get("mechanism_id"): item for item in plan_snapshots if isinstance(item, dict)}
    for ref in mechanism_refs:
        if not isinstance(ref, dict) or snapshot_by_id.get(ref.get("mechanism_id")) != ref:
            return _error("selected action mechanism identity reference does not match the frozen Engine snapshot")
    ref_by_id = {ref["mechanism_id"]: ref for ref in mechanism_refs}
    for ref in prediction_refs:
        if (not isinstance(ref, dict)
                or ref.get("mechanism_id") not in ref_by_id
                or ref_by_id[ref["mechanism_id"]].get("registration_id") != ref.get("registration_id")
                or ref_by_id[ref["mechanism_id"]].get("revision_id") != ref.get("revision_id")):
            return _error("selected action prediction identity reference does not match its mechanism snapshot")
    if not isinstance(execution, dict):
        return _error("execution must be an object")
    required = (
        "action_result_id", "execution_status", "executed_at", "observations",
        "fault_window_status", "deviations", "operator_qualification",
        "restoration_status", "raw_notes",
    )
    missing = [field for field in required if field not in execution]
    if missing:
        return _error(f"execution is missing required fields: {missing}")
    if execution.get("execution_status") not in ("executed", "partially_executed"):
        return {
            "status": "not_admissible",
            "reason": "An action that was not executed cannot be submitted as an action result.",
            "execution_status": execution.get("execution_status"),
        }
    if not isinstance(execution.get("action_result_id"), str) or not execution["action_result_id"].strip():
        return _error("action_result_id must be a non-empty unique identifier")
    if execution["action_result_id"] in engine_packet.get("processed_action_result_ids", []):
        return _error("replayed action_result_id is rejected")
    if not _aware_timestamp(execution.get("executed_at")):
        return _error("executed_at must be an offset-aware ISO-8601 timestamp")
    if execution.get("fault_window_status") not in ("preserved", "lost", "unknown"):
        return _error("fault_window_status must be preserved, lost, or unknown")
    if not isinstance(execution.get("deviations"), list):
        return _error("deviations must be a list")
    if not isinstance(execution.get("observations"), list) or not execution["observations"]:
        return _error("at least one raw observation is required")
    errors = []
    for i, item in enumerate(execution["observations"]):
        errors.extend(_validate_observation(item, i))
    if errors:
        return {"status": "error", "errors": errors}
    if not isinstance(execution.get("operator_qualification"), str) or not execution["operator_qualification"].strip():
        return _error("operator_qualification must identify the executor's qualification")
    if execution.get("restoration_status") not in ("restored", "not_required", "pending", "failed"):
        return _error("restoration_status is invalid")
    if not isinstance(execution.get("raw_notes"), str):
        return _error("raw_notes must be a string")

    quality_flags = []
    if execution["execution_status"] == "partially_executed":
        quality_flags.append("partial_execution")
    if any(
        isinstance(item, dict)
        and isinstance(item.get("value"), (int, float))
        and not isinstance(item.get("value"), bool)
        and item.get("measurement_status") != "valid"
        for item in execution["observations"]
    ):
        quality_flags.append("measurement_quality_not_valid")
    if execution["fault_window_status"] != "preserved":
        quality_flags.append("fault_window_not_preserved")
    if execution["deviations"]:
        quality_flags.append("execution_deviation")
    if execution["restoration_status"] in ("pending", "failed"):
        quality_flags.append("restoration_not_confirmed")
    # Matrix matching is deliberately not adjudicated here. Engine receives facts and may interpret.
    result_record = {
        "record_type": "KnifeExecutionFactRecord",
        "action_result_id": execution["action_result_id"],
        "case_id": engine_packet["case_id"],
        "run_id": engine_packet["run_id"],
        "engine_state_version_at_selection": engine_packet["state_version"],
        "engine_state_sequence_at_selection": engine_packet["state_sequence"],
        "action_id": action_id,
        "action_plan_receipt_id": plan.get("action_plan_receipt_id"),
        "action_origin": matches[0].get("origin"),
        "candidate_view_snapshot_id": plan["candidate_views"]["snapshot_id"],
        "candidate_view_row_ids": [row["view_row_id"] for row in plan["candidate_views"]["rows"]],
        "mechanism_identity_refs": copy.deepcopy(mechanism_refs),
        "prediction_identity_refs": copy.deepcopy(prediction_refs),
        "prediction_identity_digest": current_prediction_digest,
        "pre_registered_prediction_matrix": copy.deepcopy(matches[0].get("prediction_matrix")),
        "execution_status": execution["execution_status"],
        "executed_at": execution["executed_at"],
        "observations": copy.deepcopy(execution["observations"]),
        "fault_window_status": execution["fault_window_status"],
        "deviations": copy.deepcopy(execution["deviations"]),
        "operator_qualification": execution["operator_qualification"],
        "restoration_status": execution["restoration_status"],
        "raw_notes": execution["raw_notes"],
        "quality_flags": quality_flags,
        "interpretation_authority": "Engine_only",
        "knife_evidence_adjudication": "PROHIBITED",
    }
    if quality_flags:
        return {
            "status": "facts_recorded_engine_review_required",
            "result_record": result_record,
            "next_step": "Submit raw facts and quality flags to Engine; do not settle evidence in Knife.",
        }
    return {
        "status": "facts_recorded",
        "result_record": result_record,
        "next_step": "Submit raw facts to Engine; wait for a newer Engine-owned state packet.",
    }



def record_and_persist_action_result(
    engine_packet: dict[str, Any],
    action_pool: dict[str, Any],
    selection: dict[str, Any],
    execution: dict[str, Any],
    *,
    ledger_store: KnifeLedgerStore,
) -> dict[str, Any]:
    """Validate a field execution and durably append its raw facts to the Knife ledger."""
    if not isinstance(ledger_store, KnifeLedgerStore):
        return _error("an explicit durable KnifeLedgerStore is required")
    result = record_action_result(engine_packet, action_pool, selection, execution)
    if result.get("status") not in ("facts_recorded", "facts_recorded_engine_review_required"):
        return result
    try:
        persisted = ledger_store.append_execution_fact(result["result_record"])
    except (ValueError, TypeError, sqlite3.IntegrityError) as exc:
        return _error(f"Knife ledger rejected execution facts: {exc}")
    return {
        **result,
        "ledger_event_id": persisted["ledger_event_id"],
        "ledger_event_hash": persisted["event_hash"],
        "ledger_sequence": persisted["sequence"],
        "persistence_status": "durable_append_confirmed",
        "next_step": "Build an Engine hand-off using this persisted ledger_event_id; Engine retains all evidence interpretation authority.",
    }


def accept_engine_update(
    previous_engine_packet: dict[str, Any],
    result_record: dict[str, Any],
    updated_engine_packet: dict[str, Any],
) -> dict[str, Any]:
    """Accept only a newer Engine-owned packet explicitly linked to this action result."""
    for name, packet in (("previous", previous_engine_packet), ("updated", updated_engine_packet)):
        if not isinstance(packet, dict) or packet.get("owner") != "Engine":
            return _error(f"{name} packet must be explicitly Engine-owned")
    if not isinstance(result_record, dict) or result_record.get("record_type") != "KnifeExecutionFactRecord":
        return _error("result_record is not a Knife execution fact record")
    if not isinstance(result_record.get("mechanism_identity_refs"), list) or not result_record["mechanism_identity_refs"]:
        return _error("result record is missing selected mechanism identity snapshots")
    if not isinstance(result_record.get("prediction_identity_refs"), list) or not result_record["prediction_identity_refs"]:
        return _error("result record is missing selected prediction identity snapshots")
    previous_views = previous_engine_packet.get("candidate_views")
    if (not isinstance(previous_views, dict)
            or result_record.get("candidate_view_snapshot_id") != previous_views.get("snapshot_id")):
        return _error("result record candidate view snapshot does not match the selected Engine state")
    previous_snapshots = previous_engine_packet.get("mechanism_identity_snapshots")
    if not isinstance(previous_snapshots, list):
        return _error("previous Engine packet is missing mechanism identity snapshots")
    previous_by_id = {item.get("mechanism_id"): item for item in previous_snapshots if isinstance(item, dict)}
    for ref in result_record["mechanism_identity_refs"]:
        if not isinstance(ref, dict) or previous_by_id.get(ref.get("mechanism_id")) != ref:
            return _error("result record mechanism identity does not match the selected Engine state")
    prediction_rows = previous_engine_packet.get("mechanism_predictions")
    if isinstance(prediction_rows, list):
        prediction_by_id = {item.get("prediction_id"): item for item in prediction_rows if isinstance(item, dict)}
        for ref in result_record["prediction_identity_refs"]:
            source = prediction_by_id.get(ref.get("prediction_id")) if isinstance(ref, dict) else None
            if (not isinstance(source, dict)
                    or any(source.get(key) != ref.get(key) for key in ("prediction_id", "mechanism_id", "registration_id", "revision_id"))):
                return _error("result record prediction identity does not match the selected Engine state")
    if previous_engine_packet.get("case_id") != updated_engine_packet.get("case_id"):
        return _error("Engine update changed case identity")
    if previous_engine_packet.get("run_id") != updated_engine_packet.get("run_id"):
        return _error("Engine update changed run identity")
    if result_record.get("case_id") != previous_engine_packet.get("case_id"):
        return _error("result record belongs to a different case")
    if result_record.get("run_id") != previous_engine_packet.get("run_id"):
        return _error("result record belongs to a different run")
    old_version, new_version = previous_engine_packet.get("state_version"), updated_engine_packet.get("state_version")
    old_sequence, new_sequence = previous_engine_packet.get("state_sequence"), updated_engine_packet.get("state_sequence")
    if not isinstance(old_version, int) or not isinstance(new_version, int) or new_version <= old_version:
        return _error("updated Engine state_version must strictly increase")
    if not isinstance(old_sequence, int) or not isinstance(new_sequence, int) or new_sequence <= old_sequence:
        return _error("updated Engine state_sequence must strictly increase")
    result_id = result_record.get("action_result_id")
    if (result_record.get("engine_state_version_at_selection") != old_version
            or result_record.get("engine_state_sequence_at_selection") != old_sequence):
        return _error("result record was captured against a different Engine state version/sequence")
    if updated_engine_packet.get("triggering_action_result_id") != result_id:
        return _error("updated Engine packet is not linked to this action_result_id")
    processed = updated_engine_packet.get("processed_action_result_ids")
    if not isinstance(processed, list) or result_id not in processed:
        return _error("updated Engine packet must mark this action_result_id as processed")
    if result_id in previous_engine_packet.get("processed_action_result_ids", []):
        return _error("action_result_id has already been processed in the previous state")
    if updated_engine_packet.get("supersedes_state_version") != old_version:
        return _error("updated Engine packet must explicitly supersede the selected state version")
    return {
        "status": "engine_update_accepted",
        "accepted_state_version": new_version,
        "accepted_state_sequence": new_sequence,
        "triggering_action_result_id": result_id,
        "authority": "Engine",
        "next_step": "Reassemble actions from this exact updated packet, then run Knife selection.",
    }


def replan_after_engine_update(
    accepted_update: dict[str, Any],
    updated_engine_packet: dict[str, Any],
    assembled_action_pool: dict[str, Any],
    *,
    global_safety_status: str,
    site_reviews: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Select again only from a pool assembled against the accepted new Engine state."""
    if not isinstance(accepted_update, dict) or accepted_update.get("status") != "engine_update_accepted":
        return _error("a validated Engine update is required before replanning")
    if (not isinstance(updated_engine_packet, dict)
            or updated_engine_packet.get("owner") != "Engine"
            or updated_engine_packet.get("state_version") != accepted_update.get("accepted_state_version")
            or updated_engine_packet.get("state_sequence") != accepted_update.get("accepted_state_sequence")):
        return _error("updated Engine packet does not match the accepted update")
    if not isinstance(assembled_action_pool, dict) or assembled_action_pool.get("status") != "assembled":
        return _error("a newly assembled action pool is required")
    plan = assembled_action_pool.get("plan")
    if (not isinstance(plan, dict)
            or plan.get("case_id") != updated_engine_packet.get("case_id")
            or plan.get("run_id") != updated_engine_packet.get("run_id")
            or plan.get("engine_state_version") != updated_engine_packet.get("state_version")
            or plan.get("engine_state_sequence") != updated_engine_packet.get("state_sequence")):
        return _error("replanning refused: action pool was not assembled from the exact updated Engine state")
    selection = select_next_action(
        assembled_action_pool,
        global_safety_status=global_safety_status,
        site_reviews=site_reviews,
    )
    return {
        "status": "replanned",
        "engine_state_version": updated_engine_packet["state_version"],
        "engine_state_sequence": updated_engine_packet["state_sequence"],
        "selection": selection,
        "authority_notice": "Knife selects an action only; Engine retains evidence and candidate-state authority.",
    }
