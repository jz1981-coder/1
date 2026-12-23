"""Synthesize atomic diagnostic actions from Engine-owned testable predictions.

This module translates explicit, structured Engine predictions into comparable
measurement experiments. It does not infer physical facts from prose, create
mechanisms, decide evidence status, or authorize field work.
"""
from __future__ import annotations

import copy
import math
import re
from typing import Any


SPEC_FIELDS = (
    "test_key", "purpose", "goal", "target_boundary", "state_window",
    "measure", "instrument_or_source", "method", "feasibility", "cost",
    "blind_spots", "recovery", "decision_basis", "outcomes",
)
ADJUDICATION_SELECTOR_FIELDS = ("kind", "source", "unit", "window_id")
PREDICATE_OPERATORS = {"eq", "ne", "gt", "gte", "lt", "lte", "between"}


def _error(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def synthesize_engine_prediction_actions(
    mechanisms: list[str],
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Group matching Engine test specs and compile each into one atomic action."""
    if not isinstance(mechanisms, list) or not mechanisms:
        return _error("mechanisms must be a non-empty Engine-owned list")
    mechanism_set = set(mechanisms)
    if len(mechanism_set) != len(mechanisms):
        return _error("mechanism IDs must be unique")
    if not isinstance(predictions, list):
        return _error("predictions must be a list")
    predictions = copy.deepcopy(predictions)

    groups: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {}
    for index, prediction in enumerate(predictions):
        if not isinstance(prediction, dict):
            return _error(f"predictions[{index}] must be an object")
        pid, mid = prediction.get("prediction_id"), prediction.get("mechanism_id")
        if not isinstance(pid, str) or not pid.strip():
            return _error(f"predictions[{index}].prediction_id is required")
        if mid not in mechanism_set:
            return _error(f"predictions[{index}] has a mechanism outside Engine-owned IDs")
        specs = prediction.get("diagnostic_tests", [])
        if not isinstance(specs, list):
            return _error(f"predictions[{index}].diagnostic_tests must be a list")
        for spec_index, spec in enumerate(specs):
            if not isinstance(spec, dict):
                return _error(f"predictions[{index}].diagnostic_tests[{spec_index}] must be an object")
            missing = [field for field in SPEC_FIELDS if field not in spec]
            if missing:
                return _error(
                    f"prediction {pid} test spec missing required fields: {missing}"
                )
            key = spec.get("test_key")
            if not isinstance(key, str) or not key.strip():
                return _error(f"prediction {pid} test_key must be non-empty")
            for field in SPEC_FIELDS[1:-1]:
                if not isinstance(spec.get(field), str) or not spec[field].strip():
                    return _error(f"prediction {pid} test spec {field} must be non-empty")
            outcomes = spec.get("outcomes")
            if not isinstance(outcomes, list) or len(outcomes) < 2:
                return _error(f"prediction {pid} test spec requires at least two outcomes")
            outcome_map = {}
            for outcome in outcomes:
                if not isinstance(outcome, dict):
                    return _error(f"prediction {pid} outcomes must be objects")
                label, next_path, interpretation = (
                    outcome.get("outcome"), outcome.get("next_path"),
                    outcome.get("interpretation"),
                )
                if not all(isinstance(x, str) and x.strip()
                           for x in (label, next_path, interpretation)):
                    return _error(f"prediction {pid} outcomes require outcome, next_path and interpretation")
                if label in outcome_map:
                    return _error(f"prediction {pid} has duplicate outcome label {label}")
                outcome_map[label] = (next_path, interpretation)
            selector = spec.get("observation_selector")
            predicates = spec.get("outcome_predicates")
            if (selector is None) != (predicates is None):
                return _error(f"prediction {pid} test spec must provide observation_selector and outcome_predicates together")
            if selector is not None:
                interpretation_map = {
                    "supports": "supports",
                    "conflicts": "contradicts",
                    "contradicts": "contradicts",
                    "unresolved": "unresolved",
                }
                if any(outcome["interpretation"] not in interpretation_map for outcome in outcomes):
                    return _error(f"prediction {pid} has an interpretation that cannot be mapped to the adjudicator vocabulary")
                if not isinstance(selector, dict) or any(
                    not isinstance(selector.get(field), str) or not selector[field].strip()
                    for field in ADJUDICATION_SELECTOR_FIELDS
                ):
                    return _error(f"prediction {pid} observation_selector must define kind, source, unit and window_id")
                if not isinstance(predicates, list) or len(predicates) != len(outcomes):
                    return _error(f"prediction {pid} outcome_predicates must cover every outcome exactly once")
                predicate_map = {}
                for predicate_row in predicates:
                    if not isinstance(predicate_row, dict):
                        return _error(f"prediction {pid} outcome_predicates entries must be objects")
                    outcome_id, predicate = predicate_row.get("outcome_id"), predicate_row.get("predicate")
                    if outcome_id not in outcome_map or outcome_id in predicate_map:
                        return _error(f"prediction {pid} outcome_predicates contain unknown or duplicate outcome_id")
                    if not isinstance(predicate, dict) or predicate.get("operator") not in PREDICATE_OPERATORS:
                        return _error(f"prediction {pid} has an invalid outcome predicate")
                    op, value = predicate["operator"], predicate.get("value")
                    if op in {"gt", "gte", "lt", "lte", "between"} and (
                        not isinstance(value, (int, float)) or isinstance(value, bool)
                        or not math.isfinite(value)
                    ):
                        return _error(f"prediction {pid} numeric predicate value must be finite")
                    if op == "between":
                        upper = predicate.get("upper")
                        if (not isinstance(upper, (int, float)) or isinstance(upper, bool)
                                or not math.isfinite(upper) or upper < value):
                            return _error(f"prediction {pid} between upper must be finite and >= value")
                    elif "upper" in predicate:
                        return _error(f"prediction {pid} predicate upper is only valid for between")
                    predicate_map[outcome_id] = copy.deepcopy(predicate)
                if set(predicate_map) != set(outcome_map):
                    return _error(f"prediction {pid} outcome_predicates must cover each outcome exactly once")
                spec["_validated_adjudication"] = {
                    "observation_selector": copy.deepcopy(selector),
                    "predicates": predicate_map,
                }
            groups.setdefault(key, []).append((prediction, spec))

    actions = []
    skipped = []
    for key, entries in groups.items():
        mids = [p["mechanism_id"] for p, _ in entries]
        pids = [p["prediction_id"] for p, _ in entries]
        if len(set(mids)) < 2:
            skipped.append({"test_key": key, "reason": "test is not cross-mechanism discriminating"})
            continue
        if len(mids) != len(set(mids)):
            return _error(f"test_key {key} has multiple predictions from the same mechanism; split or reconcile them in Engine")
        if len(pids) != len(set(pids)):
            return _error(f"test_key {key} contains duplicate prediction IDs")
        first = entries[0][1]
        comparable_fields = SPEC_FIELDS[1:-1]
        for _, spec in entries[1:]:
            differences = [field for field in comparable_fields if spec[field] != first[field]]
            if differences:
                return _error(
                    f"test_key {key} has conflicting action definition fields: {differences}"
                )
        labels = set(first["outcomes"][i]["outcome"] for i in range(len(first["outcomes"])))
        if len(labels) < 2:
            return _error(f"test_key {key} must define at least two distinct outcomes")
        outcome_maps = {}
        for prediction, spec in entries:
            mapping = {o["outcome"]: (o["next_path"], o["interpretation"])
                       for o in spec["outcomes"]}
            if set(mapping) != labels:
                return _error(f"test_key {key} outcome labels differ across Engine mechanisms")
            outcome_maps[prediction["mechanism_id"]] = mapping

        safe_key = re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-")
        if not safe_key:
            return _error(f"test_key {key} cannot form a stable action ID")
        adjudication_predictions = []
        adjudication_specs = [
            (prediction, spec, spec.get("_validated_adjudication"))
            for prediction, spec in entries
        ]
        if any(item[2] is not None for item in adjudication_specs):
            if not all(item[2] is not None for item in adjudication_specs):
                return _error(f"test_key {key} must provide machine-evaluable predicates for every mechanism or none")
            first_adjudication = adjudication_specs[0][2]
            for _, _, adjudication in adjudication_specs[1:]:
                if adjudication != first_adjudication:
                    return _error(f"test_key {key} has conflicting observation selectors or predicates")
            for prediction, spec, adjudication in adjudication_specs:
                adjudication_predictions.append({
                    "prediction_id": prediction["prediction_id"],
                    "mechanism_id": prediction["mechanism_id"],
                    "observation_selector": copy.deepcopy(adjudication["observation_selector"]),
                    "outcomes": [
                        {
                            "outcome_id": label,
                            "predicate": copy.deepcopy(adjudication["predicates"][label]),
                            "interpretation": interpretation_map[outcome_maps[prediction["mechanism_id"]][label][1]],
                        }
                        for label in sorted(labels)
                    ],
                })

        matrix = []
        for label in sorted(labels):
            paths = {outcome_maps[mid][label][0] for mid in outcome_maps}
            next_path = " | ".join(sorted(paths))
            matrix.append({
                "outcome": label,
                "next_path": next_path,
                "mechanism_effects": [
                    {"mechanism_id": mid, "interpretation": outcome_maps[mid][label][1]}
                    for mid in sorted(outcome_maps)
                ],
            })
        actions.append({
            "action_id": f"ENG-{safe_key}",
            "origin": "engine_prediction",
            "safety_status": "unknown",
            "purpose": first["purpose"],
            "goal": first["goal"],
            "target_boundary": first["target_boundary"],
            "state_window": first["state_window"],
            "measure": first["measure"],
            "instrument_or_source": first["instrument_or_source"],
            "measurement_method": first["method"],
            "feasibility": first["feasibility"],
            "cost": first["cost"],
            "blind_spots": first["blind_spots"],
            "recovery": first["recovery"],
            "decision_basis": first["decision_basis"],
            "atomic": True,
            "relevant_mechanism_ids": sorted(set(mids)),
            "covered_prediction_ids": sorted(pids),
            "prediction_matrix": matrix,
            "adjudication_predictions": adjudication_predictions,
            "synthesis_provenance": {
                "owner": "Engine",
                "test_key": key,
                "source_prediction_ids": sorted(pids),
                "note": "Structured Engine predictions compiled into one atomic diagnostic experiment; no evidence adjudication performed.",
            },
        })

    ids = [a["action_id"] for a in actions]
    if len(ids) != len(set(ids)):
        return _error("test_key values collide after action ID normalization")
    return {
        "status": "synthesized",
        "actions": actions,
        "action_count": len(actions),
        "skipped_non_discriminating": skipped,
        "authority_notice": (
            "Synthesized actions are proposals only. Site safety/feasibility review is still required. "
            "Engine retains ownership of mechanisms, predictions and evidence adjudication."
        ),
    }
