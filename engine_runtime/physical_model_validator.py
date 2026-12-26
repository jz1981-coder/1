"""Validation gate for Engine-authored physical mechanism-to-prediction chains.

This module validates explicit causal-model structure and traceability. It does
not discover mechanisms from symptoms, supply engineering facts, or infer
thresholds. Missing or incoherent links fail closed.
"""
from __future__ import annotations

from typing import Any


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_engine_physical_models(packet: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return {"status": "blocked", "errors": ["Engine-owned packet required"], "validated_mechanism_ids": []}

    predictions = packet.get("mechanism_predictions")
    models = packet.get("mechanism_physical_models")
    if not isinstance(predictions, list) or not predictions:
        return {"status": "blocked", "errors": ["mechanism_predictions missing"], "validated_mechanism_ids": []}
    if not isinstance(models, list) or not models:
        return {"status": "blocked", "errors": ["mechanism_physical_models missing"], "validated_mechanism_ids": []}

    prediction_by_id = {}
    errors = []
    for index, prediction in enumerate(predictions):
        if not isinstance(prediction, dict):
            errors.append(f"prediction[{index}] must be an object")
            continue
        pid, mid = prediction.get("prediction_id"), prediction.get("mechanism_id")
        if not _nonempty(pid) or not _nonempty(mid):
            errors.append(f"prediction[{index}] needs prediction_id and mechanism_id")
            continue
        if pid in prediction_by_id:
            errors.append(f"duplicate prediction_id {pid}")
        prediction_by_id[pid] = prediction

    model_by_id = {}
    for index, model in enumerate(models):
        if not isinstance(model, dict) or not _nonempty(model.get("mechanism_id")):
            errors.append(f"physical_model[{index}] needs mechanism_id")
            continue
        mid = model["mechanism_id"]
        if mid in model_by_id:
            errors.append(f"duplicate physical model for {mid}")
        model_by_id[mid] = model
        for field in ("initiating_condition", "physical_process", "failure_mode", "affected_variable"):
            if not _nonempty(model.get(field)):
                errors.append(f"{mid}.{field} must be explicit")
        conditions = model.get("necessary_conditions")
        if not isinstance(conditions, list) or not conditions or any(not _nonempty(x) for x in conditions):
            errors.append(f"{mid}.necessary_conditions must be a non-empty list of explicit conditions")
        if not _nonempty(model.get("predicted_direction")):
            errors.append(f"{mid}.predicted_direction must be explicit")

    for pid, prediction in prediction_by_id.items():
        mid = prediction["mechanism_id"]
        model = model_by_id.get(mid)
        if model is None:
            errors.append(f"{pid} has no physical model for mechanism {mid}")
            continue
        link = prediction.get("causal_link")
        if not isinstance(link, dict):
            errors.append(f"{pid}.causal_link is required")
            continue
        for field in ("physical_step", "variable", "expected_direction", "necessity"):
            if not _nonempty(link.get(field)):
                errors.append(f"{pid}.causal_link.{field} must be explicit")
        if link.get("variable") != model.get("affected_variable"):
            errors.append(f"{pid} causal variable does not match model affected_variable")
        if link.get("expected_direction") != model.get("predicted_direction"):
            errors.append(f"{pid} expected direction does not match model predicted_direction")
        if link.get("necessity") not in ("necessary_condition", "supporting_observation"):
            errors.append(f"{pid} necessity must identify necessary_condition or supporting_observation")
        selector = prediction.get("observation_selector")
        if not isinstance(selector, dict) or any(not _nonempty(selector.get(k)) for k in ("kind", "source", "unit", "window_id")):
            errors.append(f"{pid} requires an exact measurable observation_selector")
        outcomes = prediction.get("outcomes")
        if not isinstance(outcomes, list) or len(outcomes) < 2:
            errors.append(f"{pid} requires at least two testable outcome branches")

    if errors:
        return {"status": "blocked", "errors": errors, "validated_mechanism_ids": []}
    return {
        "status": "validated",
        "errors": [],
        "validated_mechanism_ids": sorted(model_by_id),
        "prediction_count": len(prediction_by_id),
        "authority": "Engine_authored_physical_model_structure",
        "notice": "Structural traceability validation only; physical correctness and threshold calibration still require engineering validation.",
    }
