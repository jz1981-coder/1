"""Compile a validated experience-to-target mapping into draft Knife actions.

This module does not create or kill Engine candidates, assess physical truth,
select a first action, or authorize field execution. It only turns an already
accepted structured mapping into an auditable action candidate. Safety remains
unknown until assessed against the target site.
"""
from __future__ import annotations

from typing import Any


REQUIRED_MAPPING_FIELDS = (
    "mapping_id",
    "source_role",
    "target_role",
    "evidence",
    "target_object",
    "target_measure",
    "state_window",
    "goal",
    "instrument_or_source",
    "cost",
    "blind_spots",
    "recovery",
    "atomic",
    "mechanism_ids",
    "covered_prediction_ids",
    "outcomes",
)

COVERAGE_FLAGS = (
    "covers_cross_path_coupling",
    "covers_peer_comparison",
    "covers_thermal_dynamic",
    "covers_state_dependent_path",
    "covers_fracture_material",
)


def _is_mapping(value: Any) -> bool:
    return isinstance(value, dict)


def _is_list(value: Any) -> bool:
    return isinstance(value, list)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def compile_experience_actions(
    experience: dict[str, Any],
    engine_mechanism_ids: list[str],
    engine_prediction_ids: list[str],
) -> dict[str, Any]:
    """Compile passing experience mappings into draft action candidates.

    Rejected/partial/unmatched experiences yield no actions. A mapping must
    name target objects, measures, windows, Engine-owned mechanism/prediction
    IDs, and at least two outcome branches with mechanism effects.
    """
    if not _is_mapping(experience):
        return {"status": "error", "actions": [], "errors": ["experience must be an object"]}

    exp_id = experience.get("experience_id")
    if not _nonempty(exp_id):
        return {"status": "error", "actions": [], "errors": ["experience_id is required"]}

    if experience.get("trigger_match") != "match":
        return {"status": "not_compiled", "actions": [], "reason": "experience trigger did not match"}

    if experience.get("mapping_status") != "pass":
        return {"status": "not_compiled", "actions": [], "reason": "experience mapping was not accepted"}

    mappings = experience.get("target_mapping")
    if not _is_list(mappings) or not mappings:
        return {"status": "error", "actions": [], "errors": ["passing experience requires target_mapping"]}

    engine_mechanisms = set(engine_mechanism_ids)
    engine_predictions = set(engine_prediction_ids)
    actions: list[dict[str, Any]] = []
    errors: list[str] = []

    for index, mapping in enumerate(mappings):
        prefix = f"target_mapping[{index}]"
        if not _is_mapping(mapping):
            errors.append(f"{prefix} must be an object")
            continue

        missing = [field for field in REQUIRED_MAPPING_FIELDS
                   if field not in mapping or mapping[field] is None]
        if missing:
            errors.append(f"{prefix} missing required fields: {missing}")
            continue

        for field in ("mapping_id", "source_role", "target_role", "evidence",
                      "target_object", "target_measure", "state_window", "goal",
                      "instrument_or_source", "cost", "blind_spots", "recovery"):
            if not _nonempty(mapping.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty text")

        if mapping.get("atomic") is not True:
            errors.append(f"{prefix}.atomic must be true; split compound actions before compilation")

        mechanism_ids = mapping.get("mechanism_ids")
        prediction_ids = mapping.get("covered_prediction_ids")
        if not _is_list(mechanism_ids) or not mechanism_ids:
            errors.append(f"{prefix}.mechanism_ids must be a non-empty list")
            mechanism_ids = []
        if not _is_list(prediction_ids) or not prediction_ids:
            errors.append(f"{prefix}.covered_prediction_ids must be a non-empty list")
            prediction_ids = []

        unknown_mechanisms = set(mechanism_ids) - engine_mechanisms
        unknown_predictions = set(prediction_ids) - engine_predictions
        if unknown_mechanisms:
            errors.append(f"{prefix} references non-Engine mechanisms: {sorted(unknown_mechanisms)}")
        if unknown_predictions:
            errors.append(f"{prefix} references unknown Engine predictions: {sorted(unknown_predictions)}")

        outcomes = mapping.get("outcomes")
        if not _is_list(outcomes) or len(outcomes) < 2:
            errors.append(f"{prefix}.outcomes must contain at least two branches")
            outcomes = []

        normalized_outcomes: list[dict[str, Any]] = []
        for outcome_index, outcome in enumerate(outcomes):
            oprefix = f"{prefix}.outcomes[{outcome_index}]"
            if not _is_mapping(outcome):
                errors.append(f"{oprefix} must be an object")
                continue
            if not _nonempty(outcome.get("outcome")):
                errors.append(f"{oprefix}.outcome is required")
            if not _nonempty(outcome.get("next_path")):
                errors.append(f"{oprefix}.next_path is required")
            effects = outcome.get("mechanism_effects")
            if not _is_list(effects):
                errors.append(f"{oprefix}.mechanism_effects must be a list")
                effects = []
            effect_ids = {
                effect.get("mechanism_id")
                for effect in effects if _is_mapping(effect)
            }
            if not set(mechanism_ids).issubset(effect_ids):
                errors.append(f"{oprefix} must interpret every mapped Engine mechanism")
            normalized_outcomes.append(outcome)

        if errors:
            continue

        mapping_id = mapping["mapping_id"]
        coverage = mapping.get("coverage_flags", {})
        if not _is_mapping(coverage):
            errors.append(f"{prefix}.coverage_flags must be an object")
            continue

        action = {
            "action_id": f"EXP-{exp_id}-{mapping_id}",
            "origin": "experience",
            "experience_id": exp_id,
            "purpose": "discriminating",
            "goal": mapping["goal"],
            "target_boundary": mapping["target_object"],
            "state_window": mapping["state_window"],
            "measure": mapping["target_measure"],
            "instrument_or_source": mapping["instrument_or_source"],
            "safety_status": "unknown",
            "feasibility": "requires target-site verification",
            "cost": mapping["cost"],
            "blind_spots": mapping["blind_spots"],
            "recovery": mapping["recovery"],
            "decision_basis": (
                f"Experience {exp_id}: {mapping['source_role']} -> "
                f"{mapping['target_role']}; evidence: {mapping['evidence']}"
            ),
            "atomic": True,
            "relevant_mechanism_ids": list(mechanism_ids),
            "covered_prediction_ids": list(prediction_ids),
            "prediction_matrix": normalized_outcomes,
        }
        for flag in COVERAGE_FLAGS:
            value = coverage.get(flag, False)
            if not isinstance(value, bool):
                errors.append(f"{prefix}.coverage_flags.{flag} must be boolean")
                value = False
            action[flag] = value

        actions.append(action)

    if errors:
        return {"status": "error", "actions": [], "errors": errors}

    return {
        "status": "compiled",
        "actions": actions,
        "notice": "Draft candidates only; compare against physical-model and existing-evidence actions. Safety remains unknown.",
    }
