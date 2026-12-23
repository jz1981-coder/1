"""Prototype evaluator for Engine-authored, machine-testable physical predictions.

This module evaluates only explicit observation selectors and value predicates.
It does not invent physical predictions, infer a root cause, aggregate candidate
compatibility, or mutate Engine state. Production integration still requires the
authoritative Engine transaction and domain model.
"""
from __future__ import annotations

import copy
import math
from typing import Any

INTERPRETATIONS = {"supports", "contradicts", "unresolved"}
SELECTOR_FIELDS = ("kind", "source", "unit", "window_id")
NUMERIC_OPERATORS = {"gt", "gte", "lt", "lte", "between"}
ALL_OPERATORS = NUMERIC_OPERATORS | {"eq", "ne"}


def _error(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _predicate_matches(value: Any, predicate: dict[str, Any]) -> bool:
    op = predicate["operator"]
    expected = predicate.get("value")
    if op in NUMERIC_OPERATORS and not _is_number(value):
        return False
    if op in ("eq", "ne"):
        return value == expected if op == "eq" else value != expected
    if op == "gt":
        return value > expected
    if op == "gte":
        return value >= expected
    if op == "lt":
        return value < expected
    if op == "lte":
        return value <= expected
    if op == "between":
        return expected <= value <= predicate["upper"]
    return False


def _validate_prediction(prediction: Any, index: int) -> list[str]:
    where = f"predictions[{index}]"
    errors = []
    if not isinstance(prediction, dict):
        return [f"{where} must be an object"]
    for field in ("prediction_id", "mechanism_id"):
        if not isinstance(prediction.get(field), str) or not prediction[field].strip():
            errors.append(f"{where}.{field} must be non-empty text")
    selector = prediction.get("observation_selector")
    if not isinstance(selector, dict):
        errors.append(f"{where}.observation_selector is required")
    else:
        for field in SELECTOR_FIELDS:
            if not isinstance(selector.get(field), str) or not selector[field].strip():
                errors.append(f"{where}.observation_selector.{field} must be non-empty text")
    outcomes = prediction.get("outcomes")
    if not isinstance(outcomes, list) or len(outcomes) < 2:
        errors.append(f"{where}.outcomes must contain at least two branches")
        return errors
    labels = set()
    for oi, outcome in enumerate(outcomes):
        ow = f"{where}.outcomes[{oi}]"
        if not isinstance(outcome, dict):
            errors.append(f"{ow} must be an object")
            continue
        label = outcome.get("outcome_id")
        if not isinstance(label, str) or not label.strip():
            errors.append(f"{ow}.outcome_id must be non-empty text")
        elif label in labels:
            errors.append(f"{where} outcome_id values must be unique")
        else:
            labels.add(label)
        interpretation = outcome.get("interpretation")
        if interpretation not in INTERPRETATIONS:
            errors.append(f"{ow}.interpretation must be supports, contradicts, or unresolved")
        predicate = outcome.get("predicate")
        if not isinstance(predicate, dict):
            errors.append(f"{ow}.predicate is required")
            continue
        op = predicate.get("operator")
        if op not in ALL_OPERATORS:
            errors.append(f"{ow}.predicate.operator is unsupported")
            continue
        expected = predicate.get("value")
        if op in NUMERIC_OPERATORS and not _is_number(expected):
            errors.append(f"{ow}.predicate.value must be a finite number")
        if op in ("eq", "ne") and (isinstance(expected, (dict, list)) or expected is None):
            errors.append(f"{ow}.predicate.value must be a scalar")
        if op == "between":
            upper = predicate.get("upper")
            if not _is_number(upper) or not _is_number(expected) or upper < expected:
                errors.append(f"{ow}.predicate.upper must be a finite number >= value")
        if op != "between" and "upper" in predicate:
            errors.append(f"{ow}.predicate.upper is only valid for between")
    return errors


def _measurement_quality(observation: dict[str, Any], execution: dict[str, Any]) -> tuple[str, list[str]]:
    reasons = []
    if execution.get("execution_status") != "executed":
        reasons.append("execution_not_fully_completed")
    if execution.get("fault_window_status") != "preserved":
        reasons.append("fault_window_not_preserved")
    if execution.get("quality_flags"):
        reasons.append("execution_quality_flags_present")
    if observation.get("measurement_status") != "valid":
        reasons.append("measurement_status_not_valid")
    value = observation.get("value")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if observation.get("calibration_status") != "valid":
            reasons.append("calibration_not_valid")
        for field in ("unit", "instrument_id", "range"):
            if not isinstance(observation.get(field), str) or not observation[field].strip():
                reasons.append("numeric_measurement_missing_" + field)
    elif observation.get("calibration_status") not in (None, "valid"):
        reasons.append("calibration_not_valid")
    if reasons:
        return "invalid_or_unverified", reasons
    return "valid", []


def evaluate_engine_predictions(
    predictions: list[dict[str, Any]], execution_event: dict[str, Any]
) -> dict[str, Any]:
    """Evaluate predictions against raw observations from one verified ledger payload.

    Caller must obtain execution_event from KnifeLedgerStore.get_verified_event.
    The function is intentionally read-only and returns prediction-level results;
    candidate/root-cause state remains unassessed.
    """
    if not isinstance(predictions, list) or not predictions:
        return _error("predictions must be a non-empty Engine-owned list")
    if not isinstance(execution_event, dict) or not isinstance(execution_event.get("payload"), dict):
        return _error("execution_event must be a verified Knife ledger event")
    payload = execution_event["payload"]
    if payload.get("record_type") != "KnifeExecutionFactRecord":
        return _error("execution_event payload is not a KnifeExecutionFactRecord")
    if (not isinstance(execution_event.get("event_id"), str)
            or not execution_event["event_id"].strip()
            or not isinstance(execution_event.get("event_hash"), str)
            or len(execution_event["event_hash"]) != 64
            or not isinstance(execution_event.get("sequence"), int)
            or isinstance(execution_event.get("sequence"), bool)
            or execution_event["sequence"] < 1):
        return _error("execution_event must include verified ledger identity metadata")
    if (execution_event.get("action_result_id") != payload.get("action_result_id")
            or execution_event.get("case_id") != payload.get("case_id")
            or execution_event.get("run_id") != payload.get("run_id")):
        return _error("verified ledger event identity does not match its payload")
    if not isinstance(payload.get("observations"), list):
        return _error("ledger payload observations must be a list")

    errors = []
    seen_ids = set()
    for index, prediction in enumerate(predictions):
        errors.extend(_validate_prediction(prediction, index))
        if isinstance(prediction, dict):
            pid = prediction.get("prediction_id")
            if isinstance(pid, str) and pid in seen_ids:
                errors.append(f"duplicate prediction_id: {pid}")
            elif isinstance(pid, str):
                seen_ids.add(pid)
    if errors:
        return {"status": "error", "errors": errors}

    results = []
    for prediction in predictions:
        selector = prediction["observation_selector"]
        matches = [
            observation for observation in payload["observations"]
            if isinstance(observation, dict)
            and all(observation.get(field) == selector[field] for field in SELECTOR_FIELDS)
        ]
        if len(matches) != 1:
            results.append({
                "prediction_id": prediction["prediction_id"],
                "mechanism_id": prediction["mechanism_id"],
                "measurement_validity": "unresolved",
                "prediction_result": "unresolved",
                "matched_observation_id": None,
                "reason": "no_matching_observation" if not matches else "ambiguous_matching_observations",
            })
            continue

        observation = matches[0]
        validity, reasons = _measurement_quality(observation, payload)
        if validity != "valid":
            results.append({
                "prediction_id": prediction["prediction_id"],
                "mechanism_id": prediction["mechanism_id"],
                "measurement_validity": validity,
                "prediction_result": "unresolved",
                "matched_observation_id": observation.get("observation_id"),
                "reason": reasons,
            })
            continue

        matched = [
            branch for branch in prediction["outcomes"]
            if _predicate_matches(observation.get("value"), branch["predicate"])
        ]
        if len(matched) != 1:
            results.append({
                "prediction_id": prediction["prediction_id"],
                "mechanism_id": prediction["mechanism_id"],
                "measurement_validity": "valid",
                "prediction_result": "unresolved",
                "matched_observation_id": observation.get("observation_id"),
                "reason": "no_predicate_matched" if not matched else "overlapping_predicates",
            })
            continue

        branch = matched[0]
        results.append({
            "prediction_id": prediction["prediction_id"],
            "mechanism_id": prediction["mechanism_id"],
            "measurement_validity": "valid",
            "prediction_result": branch["interpretation"],
            "matched_outcome_id": branch["outcome_id"],
            "matched_observation_id": observation.get("observation_id"),
            "reason": "exactly_one_engine_authored_predicate_matched",
        })

    return {
        "status": "evaluated",
        "results": results,
        "authority": "Engine_prediction_evaluator_prototype",
        "candidate_compatibility": "not_assessed",
        "root_cause_status": "not_assessed",
        "state_mutation": "none",
        "limitations": [
            "Predictions and numeric thresholds must be authored and owned by Engine; this evaluator does not infer them.",
            "Selector matching requires exact kind, source, unit, and window_id identity.",
            "Measurement validity is distinct from prediction support or contradiction.",
            "No candidate is eliminated and no root cause is declared.",
            "This prototype is not wired to a production Engine transaction or state-packet producer.",
        ],
    }
