#!/usr/bin/env python3
"""Deterministic structural gate for Knife EC (Experience-to-Strategy Compiler).

This validator checks whether a proposed diagnostic plan contains the required
evidence, mappings, predictions, action comparisons and safety gates. It does
NOT verify physical truth or prove that the selected action is optimal.
Standard-library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _list(value: Any) -> bool:
    return isinstance(value, list)


def _mapping(value: Any) -> bool:
    return isinstance(value, dict)


def validate_plan(plan: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    required_top = [
        "case_id", "run_id", "engine_mechanism_ids", "facts", "unknowns",
        "safety", "target_model", "experiences", "mechanism_predictions",
        "actions", "dominance", "pairwise_comparisons", "generation_audit", "selected_action_id",
        "counterfactual_challenge", "experience_contribution",
    ]
    for key in required_top:
        if key not in plan:
            errors.append(f"missing top-level field: {key}")

    if errors:
        return errors

    if not _nonempty(plan["case_id"]):
        errors.append("case_id must be a non-empty string")
    if not _nonempty(plan["run_id"]):
        errors.append("run_id must be a non-empty string")

    engine_ids = plan["engine_mechanism_ids"]
    if not _list(engine_ids) or any(not _nonempty(x) for x in engine_ids):
        errors.append("engine_mechanism_ids must be a list of non-empty IDs")
        engine_ids = []
    if len(engine_ids) > 5:
        errors.append("Engine candidate limit exceeded: more than 5 IDs")

    for key in ("facts", "unknowns"):
        if not _list(plan[key]):
            errors.append(f"{key} must be a list")
    if not _mapping(plan["safety"]):
        errors.append("safety must be an object")
        safety_status = "unknown"
    else:
        safety_status = plan["safety"].get("status")
        if safety_status not in ("pass", "blocked", "unknown"):
            errors.append("safety.status must be pass, blocked or unknown")

    model = plan["target_model"]
    if not _mapping(model):
        errors.append("target_model must be an object")
    else:
        if not _list(model.get("nodes")) or not _list(model.get("edges")):
            errors.append("target_model.nodes and target_model.edges must be lists")
        if not _nonempty(model.get("coverage_limit")):
            errors.append("target_model.coverage_limit must state what remains unknown")

        # A target model must explicitly inspect shared resources and state-specific loads.
        coupling = model.get("cross_path_coupling_scan")
        if not _mapping(coupling):
            errors.append("target_model.cross_path_coupling_scan is required")
        else:
            if coupling.get("reviewed") is not True:
                errors.append("cross_path_coupling_scan.reviewed must be true")
            reviewed_types = coupling.get("shared_resource_types_reviewed")
            if not _list(reviewed_types) or not reviewed_types:
                errors.append("cross_path_coupling_scan.shared_resource_types_reviewed must be a non-empty list")
            if not isinstance(coupling.get("mode_difference_present"), bool):
                errors.append("cross_path_coupling_scan.mode_difference_present must be boolean")
            if coupling.get("mode_specific_loads_reviewed") is not True:
                errors.append("cross_path_coupling_scan.mode_specific_loads_reviewed must be true")
            if not _list(coupling.get("mode_specific_loads")):
                errors.append("cross_path_coupling_scan.mode_specific_loads must be a list")
            if not _list(coupling.get("findings")):
                errors.append("cross_path_coupling_scan.findings must be a list")
            if not _list(coupling.get("unresolved")):
                errors.append("cross_path_coupling_scan.unresolved must be a list")
            if not _nonempty(coupling.get("conclusion")):
                errors.append("cross_path_coupling_scan.conclusion is required")
            if not coupling.get("findings") and not _nonempty(coupling.get("no_finding_reason")):
                errors.append("empty coupling findings require no_finding_reason")

        # Explicitly search for same-system / same-type healthy peer comparators.
        peer_scan = model.get("peer_comparison_scan")
        if not _mapping(peer_scan):
            errors.append("target_model.peer_comparison_scan is required")
        else:
            if peer_scan.get("reviewed") is not True:
                errors.append("peer_comparison_scan.reviewed must be true")
            if peer_scan.get("peer_status") not in ("present", "possible", "none", "unknown"):
                errors.append("peer_comparison_scan.peer_status is invalid")
            if not _nonempty(peer_scan.get("screening_basis")):
                errors.append("peer_comparison_scan.screening_basis is required")
            if peer_scan.get("peer_status") in ("present", "possible") and not _nonempty(peer_scan.get("trigger_basis")):
                errors.append("present/possible peer status requires an explicit trigger_basis")
            for field in ("peer_candidates", "comparison_dimensions", "findings", "unresolved"):
                if not _list(peer_scan.get(field)):
                    errors.append(f"peer_comparison_scan.{field} must be a list")
            if not _nonempty(peer_scan.get("conclusion")):
                errors.append("peer_comparison_scan.conclusion is required")
            if peer_scan.get("peer_status") == "none" and not _nonempty(peer_scan.get("no_peer_reason")):
                errors.append("no peers requires no_peer_reason")
            if peer_scan.get("peer_status") == "present" and not peer_scan.get("peer_candidates"):
                errors.append("present peer_status requires peer_candidates")

        # Rotating machinery may have different cold/static and hot/dynamic geometry.
        thermal = model.get("thermal_dynamic_scan")
        if not _mapping(thermal):
            errors.append("target_model.thermal_dynamic_scan is required")
        else:
            if thermal.get("reviewed") is not True:
                errors.append("thermal_dynamic_scan.reviewed must be true")
            if thermal.get("relevance") not in ("relevant", "not_indicated", "unknown"):
                errors.append("thermal_dynamic_scan.relevance is invalid")
            if not _nonempty(thermal.get("trigger_basis")):
                errors.append("thermal_dynamic_scan.trigger_basis is required")
            if not isinstance(thermal.get("cold_hot_comparison_considered"), bool):
                errors.append("thermal_dynamic_scan.cold_hot_comparison_considered must be boolean")
            for field in ("dynamic_observables", "findings", "unresolved"):
                if not _list(thermal.get(field)):
                    errors.append(f"thermal_dynamic_scan.{field} must be a list")
            if not _nonempty(thermal.get("conclusion")):
                errors.append("thermal_dynamic_scan.conclusion is required")
            if thermal.get("relevance") == "not_indicated" and not _nonempty(thermal.get("no_relevance_reason")):
                errors.append("not_indicated thermal scan requires no_relevance_reason")

        # Different operating states may select different physical transmission paths.
        state_path = model.get("state_dependent_path_scan")
        if not _mapping(state_path):
            errors.append("target_model.state_dependent_path_scan is required")
        else:
            if state_path.get("reviewed") is not True:
                errors.append("state_dependent_path_scan.reviewed must be true")
            for field in ("operating_states", "path_differences", "unresolved"):
                if not _list(state_path.get(field)):
                    errors.append(f"state_dependent_path_scan.{field} must be a list")
            if not _nonempty(state_path.get("conclusion")):
                errors.append("state_dependent_path_scan.conclusion is required")
            if not state_path.get("operating_states") and not _nonempty(state_path.get("no_state_difference_reason")):
                errors.append("no operating states requires no_state_difference_reason")

        # Distinguish primary fracture from secondary damage caused by fragments/debris.
        fracture = model.get("fracture_damage_scan")
        if not _mapping(fracture):
            errors.append("target_model.fracture_damage_scan is required")
        else:
            if fracture.get("reviewed") is not True:
                errors.append("fracture_damage_scan.reviewed must be true")
            for field in ("fracture_or_breakage_present", "fragments_or_debris_possible",
                          "secondary_damage_possible", "material_structure_reviewed"):
                if not isinstance(fracture.get(field), bool):
                    errors.append(f"fracture_damage_scan.{field} must be boolean")
            for field in ("material_structure_checks", "damage_sequence_hypotheses", "unresolved"):
                if not _list(fracture.get(field)):
                    errors.append(f"fracture_damage_scan.{field} must be a list")
            if not _nonempty(fracture.get("conclusion")):
                errors.append("fracture_damage_scan.conclusion is required")
            fracture_relevant = (
                fracture.get("fracture_or_breakage_present") is True
                or fracture.get("fragments_or_debris_possible") is True
                or fracture.get("secondary_damage_possible") is True
            )
            if not fracture_relevant and not _nonempty(fracture.get("no_fracture_reason")):
                errors.append("no fracture/debris evidence requires no_fracture_reason")
    experiences = plan["experiences"]
    exp_by_id: dict[str, dict[str, Any]] = {}
    if not _list(experiences):
        errors.append("experiences must be a list")
        experiences = []
    for i, exp in enumerate(experiences):
        if not _mapping(exp):
            errors.append(f"experiences[{i}] must be an object")
            continue
        exp_id = exp.get("experience_id")
        if not _nonempty(exp_id):
            errors.append(f"experiences[{i}].experience_id is required")
            continue
        if exp_id in exp_by_id:
            errors.append(f"duplicate experience_id: {exp_id}")
        exp_by_id[exp_id] = exp
        for field in (
            "source_id", "source_grade", "source_domain", "source_observation",
            "causal_invariant", "trigger_match", "mapping_status",
            "transferable_part", "nontransferable_part", "misuse_boundary",
        ):
            if not _nonempty(exp.get(field)):
                errors.append(f"experience {exp_id}: {field} must be non-empty")
        if exp.get("source_grade") not in ("A", "B", "C", "D", "U"):
            errors.append(f"experience {exp_id}: invalid source_grade")
        if exp.get("trigger_match") not in ("match", "partial", "reject"):
            errors.append(f"experience {exp_id}: invalid trigger_match")
        if exp.get("mapping_status") not in ("pass", "partial", "reject"):
            errors.append(f"experience {exp_id}: invalid mapping_status")
        target_mapping = exp.get("target_mapping")
        if not _list(target_mapping):
            errors.append(f"experience {exp_id}: target_mapping must be a list")
            target_mapping = []
        if exp.get("mapping_status") == "pass" and not target_mapping:
            errors.append(f"experience {exp_id}: passing mapping requires at least one target mapping")
        for j, mapping in enumerate(target_mapping):
            if not _mapping(mapping):
                errors.append(f"experience {exp_id}: target_mapping[{j}] must be a structured object")
                continue
            for field in ("source_role", "target_role", "evidence", "target_object",
                          "target_measure", "state_window", "expected", "contrary"):
                if not _nonempty(mapping.get(field)):
                    errors.append(f"experience {exp_id}: target_mapping[{j}].{field} is required")
            mapped_ids = mapping.get("covered_prediction_ids")
            if not _list(mapped_ids) or not mapped_ids:
                errors.append(f"experience {exp_id}: target_mapping[{j}].covered_prediction_ids must be a non-empty list")

    predictions = plan["mechanism_predictions"]
    prediction_ids: set[str] = set()
    prediction_by_id: dict[str, dict[str, Any]] = {}
    if not _list(predictions):
        errors.append("mechanism_predictions must be a list")
        predictions = []
    for i, item in enumerate(predictions):
        if not _mapping(item):
            errors.append(f"mechanism_predictions[{i}] must be an object")
            continue
        prediction_id = item.get("prediction_id")
        if not _nonempty(prediction_id):
            errors.append(f"mechanism_predictions[{i}].prediction_id is required")
        elif prediction_id in prediction_by_id:
            errors.append(f"duplicate prediction_id: {prediction_id}")
        else:
            prediction_by_id[prediction_id] = item
        mid = item.get("mechanism_id")
        if mid not in engine_ids:
            errors.append(f"mechanism prediction {mid!r} is not an Engine-owned candidate ID")
        prediction_ids.add(mid)
        if not _list(item.get("preconditions")) or not item.get("preconditions"):
            errors.append(f"mechanism {mid}: preconditions must be a non-empty list")
        if not _list(item.get("predictions")) or not item.get("predictions"):
            errors.append(f"mechanism {mid}: predictions must be a non-empty list")
        else:
            for j, pred in enumerate(item["predictions"]):
                if not _mapping(pred):
                    errors.append(f"mechanism {mid}: prediction[{j}] must be an object")
                    continue
                for field in ("object", "measure", "state_window", "expected", "contrary"):
                    if not _nonempty(pred.get(field)):
                        errors.append(f"mechanism {mid}: prediction[{j}].{field} is required")
    if set(engine_ids) - prediction_ids:
        errors.append("one or more Engine candidates have no explicit testable prediction")

    actions = plan["actions"]
    action_by_id: dict[str, dict[str, Any]] = {}
    if not _list(actions):
        errors.append("actions must be a list")
        actions = []
    for i, action in enumerate(actions):
        if not _mapping(action):
            errors.append(f"actions[{i}] must be an object")
            continue
        aid = action.get("action_id")
        if not _nonempty(aid):
            errors.append(f"actions[{i}].action_id is required")
            continue
        if aid in action_by_id:
            errors.append(f"duplicate action_id: {aid}")
        action_by_id[aid] = action

        for field in (
            "origin", "purpose", "goal", "target_boundary", "state_window",
            "measure", "instrument_or_source", "safety_status", "feasibility",
            "cost", "blind_spots", "recovery", "decision_basis",
        ):
            if not _nonempty(action.get(field)):
                errors.append(f"action {aid}: {field} must be non-empty")
        if action.get("origin") not in ("experience", "physical_model", "existing_evidence", "natural_comparator"):
            errors.append(f"action {aid}: invalid origin")
        if action.get("purpose") not in ("discriminating", "preservation", "topology_resolution"):
            errors.append(f"action {aid}: invalid purpose")
        if action.get("atomic") is not True:
            errors.append(f"action {aid}: must be atomic; bundled or unverified actions are rejected")
        if action.get("safety_status") not in ("pass", "blocked", "unknown"):
            errors.append(f"action {aid}: invalid safety_status")
        if not isinstance(action.get("covers_cross_path_coupling"), bool):
            errors.append(f"action {aid}: covers_cross_path_coupling must be boolean")
        if not isinstance(action.get("covers_peer_comparison"), bool):
            errors.append(f"action {aid}: covers_peer_comparison must be boolean")
        if not isinstance(action.get("covers_thermal_dynamic"), bool):
            errors.append(f"action {aid}: covers_thermal_dynamic must be boolean")
        if not isinstance(action.get("covers_state_dependent_path"), bool):
            errors.append(f"action {aid}: covers_state_dependent_path must be boolean")
        if not isinstance(action.get("covers_fracture_material"), bool):
            errors.append(f"action {aid}: covers_fracture_material must be boolean")
        covered_predictions = action.get("covered_prediction_ids")
        if not _list(covered_predictions) or not covered_predictions:
            errors.append(f"action {aid}: covered_prediction_ids must be a non-empty list")
        else:
            for pid in covered_predictions:
                prediction = prediction_by_id.get(pid)
                if not prediction:
                    errors.append(f"action {aid}: references unknown prediction_id {pid!r}")
                elif prediction.get("mechanism_id") not in action.get("relevant_mechanism_ids", []):
                    errors.append(f"action {aid}: covered prediction {pid} belongs to a mechanism not listed as relevant")
        if action.get("origin") == "natural_comparator" and not _nonempty(action.get("peer_basis")):
            errors.append(f"action {aid}: natural_comparator origin requires peer_basis")

        if action.get("origin") == "experience":
            exp_id = action.get("experience_id")
            exp = exp_by_id.get(exp_id)
            if not exp:
                errors.append(f"action {aid}: experience-derived action references unknown experience_id")
            elif exp.get("mapping_status") != "pass" or exp.get("trigger_match") != "match":
                errors.append(f"action {aid}: cannot derive an action from partial/rejected experience mapping")

        relevant = action.get("relevant_mechanism_ids")
        if not _list(relevant) or not relevant:
            errors.append(f"action {aid}: relevant_mechanism_ids must be a non-empty list")
            relevant = []
        elif any(mid not in engine_ids for mid in relevant):
            errors.append(f"action {aid}: references a mechanism not owned by Engine")

        matrix = action.get("prediction_matrix")
        if not _list(matrix) or len(matrix) < 2:
            errors.append(f"action {aid}: prediction_matrix must contain at least two possible outcomes")
            continue
        paths: set[str] = set()
        for j, outcome in enumerate(matrix):
            if not _mapping(outcome):
                errors.append(f"action {aid}: matrix outcome[{j}] must be an object")
                continue
            if not _nonempty(outcome.get("outcome")):
                errors.append(f"action {aid}: matrix outcome[{j}].outcome is required")
            if not _nonempty(outcome.get("next_path")):
                errors.append(f"action {aid}: matrix outcome[{j}].next_path is required")
            else:
                paths.add(outcome["next_path"])
            effects = outcome.get("mechanism_effects")
            if not _list(effects):
                errors.append(f"action {aid}: matrix outcome[{j}].mechanism_effects must be a list")
                continue
            effect_ids = {e.get("mechanism_id") for e in effects if _mapping(e)}
            if set(relevant) - effect_ids:
                errors.append(f"action {aid}: outcome[{j}] does not account for every relevant Engine mechanism")
            for e in effects:
                if not _mapping(e) or not _nonempty(e.get("interpretation")):
                    errors.append(f"action {aid}: every mechanism effect needs an interpretation")
        if action.get("purpose") == "discriminating" and len(paths) < 2:
            errors.append(f"action {aid}: discriminating action does not change the next diagnostic path")
        if action.get("purpose") == "preservation" and not _nonempty(action.get("preservation_value")):
            errors.append(f"action {aid}: preservation action must explain what evidence may be lost")

    # If the topology audit found cross-path coupling or unresolved shared paths,
    # at least one candidate must explicitly address that possibility.
    if _mapping(model):
        coupling = model.get("cross_path_coupling_scan")
        if _mapping(coupling):
            coupling_relevant = bool(coupling.get("findings")) or bool(coupling.get("unresolved")) or bool(coupling.get("mode_specific_loads"))
            if coupling_relevant and not any(a.get("covers_cross_path_coupling") is True
                                             for a in action_by_id.values()):
                errors.append("cross-path coupling was found/left unresolved but no action addresses it")

    # Relevant/unknown thermal or dynamic geometry must affect the action set.
    if _mapping(model):
        thermal = model.get("thermal_dynamic_scan")
        if _mapping(thermal) and thermal.get("relevance") in ("relevant", "unknown"):
            if not any(a.get("covers_thermal_dynamic") is True for a in action_by_id.values()):
                errors.append("thermal/dynamic geometry is relevant or unresolved but no action addresses it")

    # A speed/mode/load state change with unresolved path topology must be tested.
    if _mapping(model):
        state_path = model.get("state_dependent_path_scan")
        if _mapping(state_path):
            state_path_relevant = (
                bool(state_path.get("path_differences"))
                or bool(state_path.get("unresolved"))
                or len(state_path.get("operating_states", [])) > 1
            )
            if state_path_relevant and not any(a.get("covers_state_dependent_path") is True
                                               for a in action_by_id.values()):
                errors.append("state-dependent operating path differs/is unresolved but no action addresses it")

    # Fracture, fragments or secondary damage require an action that tests the primary failure/material sequence.
    if _mapping(model):
        fracture = model.get("fracture_damage_scan")
        if _mapping(fracture):
            fracture_relevant = (
                fracture.get("fracture_or_breakage_present") is True
                or fracture.get("fragments_or_debris_possible") is True
                or fracture.get("secondary_damage_possible") is True
            )
            if fracture_relevant and not any(a.get("covers_fracture_material") is True
                                             for a in action_by_id.values()):
                errors.append("fracture/secondary damage is relevant but no action tests material or damage sequence")

    dominance = plan["dominance"]
    if not _list(dominance):
        errors.append("dominance must be a list")
        dominance = []
    dominated_ids: set[str] = set()
    for i, relation in enumerate(dominance):
        if not _mapping(relation):
            errors.append(f"dominance[{i}] must be an object")
            continue
        loser, winner = relation.get("dominated_action_id"), relation.get("dominating_action_id")
        if loser not in action_by_id or winner not in action_by_id:
            errors.append(f"dominance[{i}] references an unknown action")
        if not _nonempty(relation.get("reason")):
            errors.append(f"dominance[{i}].reason is required")
        dominated_ids.add(loser)

    # Require an explicit pairwise comparison for every pair of safe actions.
    pairwise = plan["pairwise_comparisons"]
    if not _list(pairwise):
        errors.append("pairwise_comparisons must be a list")
        pairwise = []
    safe_ids = sorted(aid for aid, action in action_by_id.items()
                      if action.get("safety_status") == "pass")
    expected_pairs = {
        (safe_ids[i], safe_ids[j])
        for i in range(len(safe_ids))
        for j in range(i + 1, len(safe_ids))
    }
    seen_pairs: set[tuple[str, str]] = set()
    pairwise_dominated: set[str] = set()
    for i, relation in enumerate(pairwise):
        if not _mapping(relation):
            errors.append(f"pairwise_comparisons[{i}] must be an object")
            continue
        a_id, b_id = relation.get("action_a_id"), relation.get("action_b_id")
        if a_id not in action_by_id or b_id not in action_by_id or a_id == b_id:
            errors.append(f"pairwise_comparisons[{i}] references invalid actions")
            continue
        pair = tuple(sorted((a_id, b_id)))
        if pair in seen_pairs:
            errors.append(f"duplicate pairwise comparison: {pair}")
        seen_pairs.add(pair)
        result = relation.get("result")
        if result not in ("a_dominates_b", "b_dominates_a", "neither", "incomparable"):
            errors.append(f"pairwise_comparisons[{i}].result is invalid")
        if not _nonempty(relation.get("reason")):
            errors.append(f"pairwise_comparisons[{i}].reason is required")
        if result == "a_dominates_b":
            pairwise_dominated.add(b_id)
        elif result == "b_dominates_a":
            pairwise_dominated.add(a_id)
    if expected_pairs - seen_pairs:
        errors.append(f"missing pairwise comparisons: {sorted(expected_pairs - seen_pairs)}")
    if seen_pairs - expected_pairs:
        errors.append("pairwise comparison includes actions that are not both safety-qualified")

    # Candidate generation must expose both sources and account for every action.
    generation = plan["generation_audit"]
    if not _mapping(generation):
        errors.append("generation_audit must be an object")
    else:
        origin_fields = {
            "experience_action_ids": "experience",
            "physical_model_action_ids": "physical_model",
            "existing_evidence_action_ids": "existing_evidence",
            "natural_comparator_action_ids": "natural_comparator",
        }
        accounted: set[str] = set()
        for field, expected_origin in origin_fields.items():
            ids = generation.get(field)
            if not _list(ids):
                errors.append(f"generation_audit.{field} must be a list")
                continue
            for aid in ids:
                action = action_by_id.get(aid)
                if not action:
                    errors.append(f"generation_audit.{field} references unknown action {aid!r}")
                elif action.get("origin") != expected_origin:
                    errors.append(f"generation_audit: action {aid} has mismatched origin")
                if aid in accounted:
                    errors.append(f"generation_audit duplicates action {aid}")
                accounted.add(aid)
        if set(action_by_id) - accounted:
            errors.append(f"generation_audit omits actions: {sorted(set(action_by_id) - accounted)}")
        if accounted - set(action_by_id):
            errors.append("generation_audit contains unknown action IDs")
        if not generation.get("experience_action_ids") and not _nonempty(generation.get("no_experience_action_reason")):
            errors.append("no experience-derived action requires no_experience_action_reason")
        if not generation.get("physical_model_action_ids") and not _nonempty(generation.get("no_physical_model_action_reason")):
            errors.append("no physical-model action requires no_physical_model_action_reason")
        if not generation.get("natural_comparator_action_ids") and not _nonempty(generation.get("no_natural_comparator_action_reason")):
            errors.append("no natural-comparator action requires no_natural_comparator_action_reason")

    # Every Engine prediction must be linked to at least one concrete action.
    covered_prediction_ids = {
        pid for action in action_by_id.values()
        for pid in action.get("covered_prediction_ids", [])
        if isinstance(pid, str)
    }
    missing_prediction_ids = set(prediction_by_id) - covered_prediction_ids
    if missing_prediction_ids:
        errors.append(f"Engine predictions without an action: {sorted(missing_prediction_ids)}")

    # Every passing experience mapping must compile into at least one action,
    # and the action must cover a prediction named by that mapping.
    for exp_id, exp in exp_by_id.items():
        if exp.get("mapping_status") == "pass" and exp.get("trigger_match") == "match":
            derived = [a for a in action_by_id.values()
                       if a.get("origin") == "experience" and a.get("experience_id") == exp_id]
            if not derived:
                errors.append(f"passing experience {exp_id} has no derived action")
            else:
                mapped_ids = {
                    pid
                    for mapping in exp.get("target_mapping", [])
                    if _mapping(mapping)
                    for pid in mapping.get("covered_prediction_ids", [])
                }
                if not any(mapped_ids.intersection(a.get("covered_prediction_ids", [])) for a in derived):
                    errors.append(f"experience {exp_id} derived action does not cover its mapped Engine prediction")

    if not _mapping(plan["experience_contribution"]):
        errors.append("experience_contribution must be an object")
    else:
        contribution_ids = plan["experience_contribution"].get("action_ids")
        if not _list(contribution_ids):
            errors.append("experience_contribution.action_ids must be a list")
        else:
            for aid in contribution_ids:
                if aid not in action_by_id:
                    errors.append(f"experience_contribution references unknown action {aid!r}")
        if plan["experience_contribution"].get("changed_decision") is True and not contribution_ids:
            errors.append("changed experience contribution requires at least one action_id")

    # A possible/present peer group must become an explicit comparator action.
    if _mapping(model):
        peer_scan = model.get("peer_comparison_scan")
        if _mapping(peer_scan):
            peer_relevant = (
                peer_scan.get("peer_status") in ("present", "possible")
                or bool(peer_scan.get("peer_candidates"))
                or bool(peer_scan.get("unresolved"))
            )
            if peer_relevant:
                if not any(a.get("covers_peer_comparison") is True for a in action_by_id.values()):
                    errors.append("peer comparator identified/possible but no action compares peer equipment")
                if _mapping(generation) and not generation.get("natural_comparator_action_ids"):
                    errors.append("peer comparator identified/possible but no natural_comparator action was generated")

    selected = plan["selected_action_id"]
    if selected is None:
        if not _nonempty(plan.get("no_action_reason")):
            errors.append("no selected action requires no_action_reason")
    else:
        action = action_by_id.get(selected)
        if not action:
            errors.append("selected_action_id does not reference a listed action")
        else:
            if safety_status != "pass":
                errors.append("fail-closed: cannot select an action when global safety status is not pass")
            if action.get("safety_status") != "pass":
                errors.append("fail-closed: selected action safety_status must be pass")
            if selected in dominated_ids or selected in pairwise_dominated:
                errors.append("selected action is dominated by another action")
            if not _nonempty(action.get("decision_basis")):
                errors.append("selected action requires an explicit non-dominance decision_basis")

    challenge = plan["counterfactual_challenge"]
    if not _mapping(challenge):
        errors.append("counterfactual_challenge must be an object")
    else:
        for field in ("better_direct_measurement", "lower_intrusion_alternative",
                      "negative_result_exclusion_power", "omitted_action_check"):
            if not _nonempty(challenge.get(field)):
                errors.append(f"counterfactual_challenge.{field} is required")

    contribution = plan["experience_contribution"]
    if not _mapping(contribution):
        errors.append("experience_contribution must be an object")
    else:
        if not isinstance(contribution.get("changed_decision"), bool):
            errors.append("experience_contribution.changed_decision must be boolean")
        if not _nonempty(contribution.get("details")):
            errors.append("experience_contribution.details is required")
        if contribution.get("changed_decision") is False and contribution.get("claimed_success") is True:
            errors.append("cannot claim successful experience integration when experience changed no decision")

    # Minimum-information gate: one concrete, low-burden request must target
    # a single unknown and produce different next paths.
    request = plan.get("minimum_information_request")
    if not _mapping(request):
        errors.append("minimum_information_request is required")
    else:
        for field in ("request_id", "target_unknown", "question", "source_type", "availability", "access_status", "burden"):
            if not _nonempty(request.get(field)):
                errors.append(f"minimum_information_request.{field} is required")
        if request.get("one_unknown") is not True:
            errors.append("minimum_information_request.one_unknown must be true")
        if request.get("source_type") not in ("operator_question", "external_visual", "existing_record", "photo", "approved_measurement", "OEM_document", "other"):
            errors.append("minimum_information_request.source_type is invalid")
        if request.get("availability") not in ("confirmed", "unknown", "unavailable"):
            errors.append("minimum_information_request.availability is invalid")
        if request.get("access_status") not in ("pass", "unknown", "blocked"):
            errors.append("minimum_information_request.access_status is invalid")
        outcomes = request.get("expected_outcomes")
        if not _list(outcomes) or len(outcomes) < 2:
            errors.append("minimum_information_request.expected_outcomes needs at least two branches")
        else:
            labels, paths = set(), set()
            for i, outcome in enumerate(outcomes):
                if not _mapping(outcome):
                    errors.append(f"minimum_information_request.expected_outcomes[{i}] must be an object")
                    continue
                if not _nonempty(outcome.get("outcome")) or not _nonempty(outcome.get("next_path")):
                    errors.append(f"minimum_information_request.expected_outcomes[{i}] needs outcome and next_path")
                labels.add(outcome.get("outcome"))
                paths.add(outcome.get("next_path"))
                effects = outcome.get("mechanism_effects")
                if not _list(effects):
                    errors.append(f"minimum_information_request.expected_outcomes[{i}].mechanism_effects must be a list")
                    continue
                effect_ids = {e.get("mechanism_id") for e in effects if _mapping(e)}
                if set(engine_ids) - effect_ids:
                    errors.append(f"minimum_information_request.expected_outcomes[{i}] must account for every Engine mechanism")
                for effect in effects:
                    if not _mapping(effect) or effect.get("interpretation") not in ("supports", "conflicts", "unresolved"):
                        errors.append("minimum-information mechanism effects must be supports/conflicts/unresolved")
            if len(labels) < 2:
                errors.append("minimum_information_request outcomes must be distinct")
            if len(paths) < 2:
                errors.append("minimum_information_request must change the next diagnostic path")
        alternatives = request.get("alternatives_considered")
        if not _list(alternatives):
            errors.append("minimum_information_request.alternatives_considered must be a list")
            alternatives = []
        for i, alternative in enumerate(alternatives):
            if not _mapping(alternative) or not _nonempty(alternative.get("source_type")) or not _nonempty(alternative.get("reason_rejected")):
                errors.append(f"minimum_information_request.alternatives_considered[{i}] needs source_type and reason_rejected")
        if request.get("source_type") == "OEM_document":
            lower_burden = {"operator_question", "external_visual", "existing_record", "photo"}
            if request.get("availability") != "confirmed":
                errors.append("OEM-document request cannot be selected unless document availability is confirmed")
            if request.get("access_status") != "pass":
                errors.append("OEM-document request requires confirmed access_status=pass")
            if not any(_mapping(a) and a.get("source_type") in lower_burden for a in alternatives):
                errors.append("OEM-document request must compare lower-burden field/record alternatives")
        selected_request_action = request.get("selected_action_id")
        if selected_request_action != selected:
            errors.append("minimum_information_request.selected_action_id must match selected_action_id")
        if selected is not None:
            selected_action = action_by_id.get(selected)
            if not selected_action or selected_action.get("minimum_information_request_id") != request.get("request_id"):
                errors.append("selected action must reference the minimum_information_request_id")
            if request.get("access_status") != "pass":
                errors.append("selected information request requires access_status=pass")
            if request.get("source_type") in ("external_visual", "photo", "approved_measurement") and safety_status != "pass":
                errors.append("field information request cannot be selected without global safety pass")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Knife EC diagnostic plan JSON.")
    parser.add_argument("plan", type=Path, help="path to a JSON plan")
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"INVALID JSON/FILE: {exc}", file=sys.stderr)
        return 2
    if not isinstance(plan, dict):
        print("REJECTED: top-level JSON must be an object", file=sys.stderr)
        return 2
    errors = validate_plan(plan)
    if errors:
        print("REJECTED")
        for error in errors:
            print(f"- {error}")
        return 1
    print("STRUCTURE PASS — semantic/physical correctness is NOT certified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
