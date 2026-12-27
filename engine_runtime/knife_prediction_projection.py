"""Strict, provenance-preserving projection from Engine predictions to Knife axes.

This module never synthesizes missing field conditions. Engine must provide a
complete diagnostic contract whose claims are backed by observed Engine facts.
"""
from __future__ import annotations

import copy
from typing import Any


PREDICTION_TEXT_FIELDS = (
    "prediction_axis_id", "mechanism_preconditions", "physical_variable",
    "trigger_window", "work_state", "survival_prediction", "death_prediction",
)
OBSERVABLE_TEXT_FIELDS = (
    "observable_id", "prediction_axis_id", "measurand", "unit",
    "target_boundary", "operating_window", "collection_mode",
    "safe_constraints", "blind_spots",
)
OBSERVABLE_LIST_FIELDS = ("measurement_sources",)
OBSERVABLE_NUMERIC_FIELDS = ("expected_range.lower", "expected_range.upper", "uncertainty")


def _observed_fact_ids(source_map: Any, fact_by_id: dict[str, dict[str, Any]], required: set[str]) -> bool:
    if not isinstance(source_map, dict) or set(source_map) != required:
        return False
    for ids in source_map.values():
        if not isinstance(ids, list) or not ids:
            return False
        for fact_id in ids:
            fact = fact_by_id.get(fact_id) if isinstance(fact_id, str) else None
            if not isinstance(fact, dict) or fact.get("epistemic_status") != "observed":
                return False
    return True


def project_engine_predictions_to_knife(
    packet: dict[str, Any], predictions: list[dict[str, Any]]
) -> dict[str, Any]:
    """Project only explicitly Engine-authored, observed-fact-backed contracts."""
    contracts = packet.get("knife_prediction_contracts")
    if not isinstance(contracts, list) or not contracts:
        return {"status": "blocked", "errors": ["Engine knife_prediction_contracts are required"]}
    facts = packet.get("engine_fact_registry")
    if not isinstance(facts, list):
        return {"status": "blocked", "errors": ["Engine fact registry is required"]}
    fact_by_id = {
        row.get("fact_id"): row for row in facts
        if isinstance(row, dict) and isinstance(row.get("fact_id"), str)
    }
    prediction_by_id = {
        row.get("prediction_id"): row for row in predictions if isinstance(row, dict)
    }
    mechanism_ids = packet.get("engine_mechanism_ids")
    if not isinstance(mechanism_ids, list) or not mechanism_ids:
        return {"status": "blocked", "errors": ["Engine mechanism IDs are required"]}
    if len(contracts) != len(mechanism_ids):
        return {"status": "blocked", "errors": ["one Knife diagnostic contract is required per Engine mechanism"]}

    projected = []
    seen_mechanisms = set()
    seen_predictions = set()
    errors = []
    for index, contract in enumerate(contracts):
        prefix = f"knife_prediction_contracts[{index}]"
        if not isinstance(contract, dict):
            errors.append(f"{prefix} must be an object")
            continue
        mid, pid = contract.get("mechanism_id"), contract.get("prediction_id")
        if mid not in mechanism_ids or mid in seen_mechanisms:
            errors.append(f"{prefix} has an unknown or duplicate Engine mechanism_id")
            continue
        if pid not in prediction_by_id or pid in seen_predictions:
            errors.append(f"{prefix} has an unknown or duplicate Engine prediction_id")
            continue
        prediction = prediction_by_id[pid]
        if prediction.get("mechanism_id") != mid:
            errors.append(f"{prefix} prediction does not belong to its Engine mechanism")
            continue

        for field in PREDICTION_TEXT_FIELDS:
            if not isinstance(contract.get(field), str) or not contract[field].strip():
                errors.append(f"{prefix}.{field} must be explicitly supplied by Engine")
        required_prediction_sources = set(PREDICTION_TEXT_FIELDS)
        if not _observed_fact_ids(contract.get("source_fact_ids"), fact_by_id, required_prediction_sources):
            errors.append(f"{prefix}.source_fact_ids must cite observed Engine facts for every prediction field")

        selector = prediction.get("observation_selector")
        causal_link = prediction.get("causal_link")
        if not isinstance(selector, dict) or not isinstance(causal_link, dict):
            errors.append(f"{prefix} cannot bind to a compiled Engine observation selector and causal link")
        else:
            bindings = (
                (contract.get("physical_variable"), causal_link.get("variable"), "physical_variable"),
                (contract.get("trigger_window"), selector.get("window_id"), "trigger_window"),
            )
            for actual, expected, field in bindings:
                if actual != expected:
                    errors.append(f"{prefix}.{field} does not match the compiled Engine prediction")
            outcomes = {row.get("outcome_id"): row for row in prediction.get("outcomes", [])
                        if isinstance(row, dict)}
            survival_id, death_id = contract.get("survival_outcome_id"), contract.get("death_outcome_id")
            if (survival_id not in outcomes or death_id not in outcomes or survival_id == death_id
                    or outcomes.get(survival_id, {}).get("interpretation") != "supports"
                    or outcomes.get(death_id, {}).get("interpretation") != "contradicts"):
                errors.append(f"{prefix} survival/death outcomes must bind to distinct compiled support/contradiction branches")

        observables = contract.get("observables")
        if not isinstance(observables, list) or not observables:
            errors.append(f"{prefix}.observables must be a non-empty list")
            observables = []
        safe_observables = []
        for obs_index, observable in enumerate(observables):
            oprefix = f"{prefix}.observables[{obs_index}]"
            if not isinstance(observable, dict):
                errors.append(f"{oprefix} must be an object")
                continue
            for field in OBSERVABLE_TEXT_FIELDS:
                if not isinstance(observable.get(field), str) or not observable[field].strip():
                    errors.append(f"{oprefix}.{field} must be explicit")
            if observable.get("collection_mode") not in (
                "retrospective_records", "passive_observation", "instrumented_measurement"
            ):
                errors.append(f"{oprefix}.collection_mode is not a Knife-supported collection mode")
            for field in OBSERVABLE_LIST_FIELDS:
                value = observable.get(field)
                if not isinstance(value, list) or not value or any(not isinstance(x, str) or not x.strip() for x in value):
                    errors.append(f"{oprefix}.{field} must be a non-empty list of explicit sources")
            expected_range = observable.get("expected_range")
            if (not isinstance(expected_range, dict)
                    or not isinstance(expected_range.get("lower"), (int, float))
                    or isinstance(expected_range.get("lower"), bool)
                    or not isinstance(expected_range.get("upper"), (int, float))
                    or isinstance(expected_range.get("upper"), bool)
                    or expected_range.get("lower") >= expected_range.get("upper")
                    or not isinstance(observable.get("uncertainty"), (int, float))
                    or isinstance(observable.get("uncertainty"), bool)
                    or observable.get("uncertainty") < 0):
                errors.append(f"{oprefix} requires a valid expected range and non-negative uncertainty")
            required_observable_sources = set(OBSERVABLE_TEXT_FIELDS) | set(OBSERVABLE_LIST_FIELDS) | set(OBSERVABLE_NUMERIC_FIELDS)
            if not _observed_fact_ids(observable.get("source_fact_ids"), fact_by_id, required_observable_sources):
                errors.append(f"{oprefix}.source_fact_ids must cite observed Engine facts for every observable field")
            if observable.get("prediction_axis_id") != contract.get("prediction_axis_id"):
                errors.append(f"{oprefix} must bind to its parent prediction axis")
            if observable.get("measurand") != contract.get("physical_variable"):
                errors.append(f"{oprefix}.measurand must match the Engine physical variable")
            if isinstance(selector, dict):
                if observable.get("unit") != selector.get("unit"):
                    errors.append(f"{oprefix}.unit must match the compiled Engine selector")
                if observable.get("operating_window") != selector.get("window_id"):
                    errors.append(f"{oprefix}.operating_window must match the compiled Engine selector")
                if selector.get("source") not in observable.get("measurement_sources", []):
                    errors.append(f"{oprefix}.measurement_sources must include the compiled Engine source")
            safe_observables.append(copy.deepcopy(observable))

        seen_mechanisms.add(mid)
        seen_predictions.add(pid)
        projected_row = copy.deepcopy(prediction)
        projected_row.update({
            **{field: contract.get(field) for field in PREDICTION_TEXT_FIELDS},
            "observables": safe_observables,
            "projection_provenance": {
                "owner": "Engine",
                "source": "knife_prediction_contracts",
                "source_fact_ids": sorted({
                    fact_id
                    for source_map in [contract.get("source_fact_ids")] +
                    [obs.get("source_fact_ids", {}) for obs in observables if isinstance(obs, dict)]
                    for ids in source_map.values() if isinstance(ids, list)
                    for fact_id in ids if isinstance(fact_id, str)
                }),
                "survival_outcome_id": contract.get("survival_outcome_id"),
                "death_outcome_id": contract.get("death_outcome_id"),
            },
        })
        projected.append(projected_row)

    if seen_mechanisms != set(mechanism_ids):
        errors.append("Knife diagnostic contracts must cover every Engine mechanism exactly once")
    if errors:
        return {"status": "blocked", "errors": errors}
    return {"status": "projected", "mechanism_predictions": projected}
