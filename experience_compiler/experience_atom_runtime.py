"""Deterministic retrieval and compilation gate for atomic Knife experience units.

This module does not infer target facts, create Engine mechanisms, settle evidence,
or select actions. It only decides whether a versioned experience atom has an
explicit structural trigger and a traceable target-role mapping, then emits a
draft action for the normal Knife comparison pipeline.
"""
from __future__ import annotations

import copy
from typing import Any


def _strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) and x.strip() for x in value)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _unique(values: list[str]) -> bool:
    return len(values) == len(set(values))


def _intersects(left: list[str], right: set[str]) -> bool:
    return any(item in right for item in left)


def compile_experience_atoms(
    atoms: list[dict[str, Any]],
    case_context: dict[str, Any],
    engine_mechanism_ids: list[str],
    engine_prediction_ids: list[str],
) -> dict[str, Any]:
    """Evaluate atoms against explicit case structure; never use keyword similarity."""
    if not isinstance(atoms, list) or not isinstance(case_context, dict):
        return {"status": "error", "actions": [], "audit": [], "errors": ["atoms and case_context must be list/object"]}
    facts = case_context.get("observed_fact_ids")
    unknowns = case_context.get("unknown_ids")
    fact_registry = case_context.get("engine_fact_registry")
    path_roles = case_context.get("path_roles")
    failure_classes = case_context.get("failure_classes")
    structure_relations = case_context.get("structure_relations")
    if case_context.get("owner") != "Engine" or not _nonempty(case_context.get("snapshot_id")):
        return {"status": "error", "actions": [], "audit": [], "errors": ["case_context must be bound to an Engine-owned snapshot"]}
    if not _strings(facts) or not _strings(unknowns) or not isinstance(fact_registry, list) or not _strings(path_roles) or not _strings(failure_classes) or not _strings(structure_relations):
        return {"status": "error", "actions": [], "audit": [], "errors": [
            "case_context requires Engine fact registry plus observed_fact_ids, unknown_ids, path_roles, failure_classes and structure_relations"
        ]}
    registry = {}
    for row in fact_registry:
        if (not isinstance(row, dict) or not _nonempty(row.get("fact_id"))
                or row.get("epistemic_status") not in ("observed", "unknown")
                or not _nonempty(row.get("source_ref"))):
            return {"status": "error", "actions": [], "audit": [], "errors": ["engine_fact_registry rows require fact_id, observed/unknown status and source_ref"]}
        if row["fact_id"] in registry:
            return {"status": "error", "actions": [], "audit": [], "errors": ["engine_fact_registry fact IDs must be unique"]}
        registry[row["fact_id"]] = row
    if not set(facts).issubset({fid for fid, row in registry.items() if row["epistemic_status"] == "observed"}):
        return {"status": "error", "actions": [], "audit": [], "errors": ["observed_fact_ids must be Engine-registered observed facts"]}
    if not set(unknowns).issubset({fid for fid, row in registry.items() if row["epistemic_status"] == "unknown"}):
        return {"status": "error", "actions": [], "audit": [], "errors": ["unknown_ids must be Engine-registered unknowns"]}
    if not _unique(facts) or not _unique(unknowns) or not _unique(path_roles) or not _unique(failure_classes) or not _unique(structure_relations):
        return {"status": "error", "actions": [], "audit": [], "errors": ["case_context identifiers must be unique"]}
    fact_set, unknown_set, role_set, class_set = set(facts), set(unknowns), set(path_roles), set(failure_classes)
    structure_set = set(structure_relations)
    mechanism_set, prediction_set = set(engine_mechanism_ids), set(engine_prediction_ids)
    actions: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_atom_ids: set[str] = set()

    for index, atom in enumerate(atoms):
        prefix = f"experience_atoms[{index}]"
        if not isinstance(atom, dict):
            errors.append(f"{prefix} must be an object")
            continue
        atom_id = atom.get("atom_id")
        if not _nonempty(atom_id) or atom_id in seen_atom_ids:
            errors.append(f"{prefix}.atom_id must be unique non-empty text")
            continue
        seen_atom_ids.add(atom_id)
        required = ("source_id", "source_grade", "lineage", "source_domain",
                    "source_observation", "source_intervention", "source_result", "source_resolution",
                    "causal_invariant", "trigger_signature", "required_structure",
                    "predicted_observables", "contrary_observables", "transferable_part",
                    "nontransferable_part", "misuse_boundary", "trigger", "target_mapping")
        missing = [key for key in required if key not in atom]
        if missing:
            errors.append(f"{prefix} missing fields: {missing}")
            continue
        if atom["source_grade"] not in ("A", "B", "C", "D", "U"):
            errors.append(f"{prefix}.source_grade is invalid")
            continue
        metadata_fields = ("source_id", "lineage", "source_domain", "source_observation",
                           "source_intervention", "source_result", "source_resolution",
                           "causal_invariant", "trigger_signature", "transferable_part",
                           "nontransferable_part", "misuse_boundary")
        if not all(_nonempty(atom.get(key)) for key in metadata_fields):
            errors.append(f"{prefix} source provenance and causal fields must be non-empty; use explicit 'not provided/unknown' labels")
            continue
        required_structure = atom.get("required_structure")
        if not _strings(required_structure) or not required_structure:
            errors.append(f"{prefix}.required_structure must list required target structural relations")
            continue
        if not _strings(atom.get("predicted_observables")) or not atom["predicted_observables"]:
            errors.append(f"{prefix}.predicted_observables must be non-empty")
            continue
        if not _strings(atom.get("contrary_observables")) or not atom["contrary_observables"]:
            errors.append(f"{prefix}.contrary_observables must be non-empty")
            continue
        trigger = atom["trigger"]
        mapping = atom["target_mapping"]
        if not isinstance(trigger, dict) or not isinstance(mapping, dict):
            errors.append(f"{prefix}.trigger and target_mapping must be objects")
            continue
        for key in ("required_fact_ids", "required_unknown_ids", "any_fact_ids",
                    "forbidden_fact_ids", "required_path_roles", "required_failure_classes"):
            if not _strings(trigger.get(key, [])):
                errors.append(f"{prefix}.trigger.{key} must be a list of non-empty strings")
        if errors:
            continue
        req_facts = set(trigger.get("required_fact_ids", []))
        req_unknowns = set(trigger.get("required_unknown_ids", []))
        any_facts = set(trigger.get("any_fact_ids", []))
        forbidden = set(trigger.get("forbidden_fact_ids", []))
        req_roles = set(trigger.get("required_path_roles", []))
        req_classes = set(trigger.get("required_failure_classes", []))
        reasons = []
        if not req_facts.issubset(fact_set):
            reasons.append("required observed facts absent")
        if not req_unknowns.issubset(unknown_set):
            reasons.append("required unknowns absent")
        if any_facts and not _intersects(list(any_facts), fact_set):
            reasons.append("no any-of trigger fact present")
        if _intersects(list(forbidden), fact_set):
            reasons.append("forbidden fact present")
        if not req_roles.issubset(role_set):
            reasons.append("required functional roles absent")
        if not req_classes.issubset(class_set):
            reasons.append("required failure classes absent")
        if not set(required_structure).issubset(structure_set):
            reasons.append("required functional structure relation absent")
        if reasons:
            audit.append({"atom_id": atom_id, "status": "rejected", "reason": reasons})
            continue

        required_mapping = ("mapping_id", "source_role", "target_role", "mapping_evidence_fact_ids",
                           "target_object", "target_measure", "state_window", "goal",
                           "instrument_or_source", "cost", "blind_spots", "recovery",
                           "mechanism_ids", "covered_prediction_ids", "outcomes")
        missing_mapping = [key for key in required_mapping if key not in mapping]
        if missing_mapping:
            errors.append(f"{prefix}.target_mapping missing fields: {missing_mapping}")
            continue
        evidence_ids = mapping["mapping_evidence_fact_ids"]
        mechanism_ids = mapping["mechanism_ids"]
        prediction_ids = mapping["covered_prediction_ids"]
        if not _strings(evidence_ids) or not evidence_ids or not set(evidence_ids).issubset(fact_set):
            errors.append(f"{prefix} role mapping evidence must reference observed case fact IDs")
            continue
        if not _strings(mechanism_ids) or not mechanism_ids or not set(mechanism_ids).issubset(mechanism_set):
            errors.append(f"{prefix} mapping must reference current Engine mechanism IDs")
            continue
        if not _strings(prediction_ids) or not prediction_ids or not set(prediction_ids).issubset(prediction_set):
            errors.append(f"{prefix} mapping must reference current Engine prediction IDs")
            continue
        if not all(_nonempty(mapping.get(key)) for key in (
            "mapping_id", "source_role", "target_role", "target_object", "target_measure",
            "state_window", "goal", "instrument_or_source", "cost", "blind_spots", "recovery"
        )):
            errors.append(f"{prefix} mapping text fields must be non-empty")
            continue
        if mapping.get("atomic") is not True:
            errors.append(f"{prefix} mapping must be atomic")
            continue
        if not _nonempty(atom.get("transferable_invariant")) or not _nonempty(atom.get("nontransferable_constraints")):
            errors.append(f"{prefix} must state transferable invariant and non-transferable constraints")
            continue
        outcomes = mapping["outcomes"]
        if not isinstance(outcomes, list) or len(outcomes) < 2:
            errors.append(f"{prefix} requires at least two outcome branches")
            continue
        valid = True
        next_paths = set()
        effect_signatures = []
        for branch_index, branch in enumerate(outcomes):
            if not isinstance(branch, dict) or not _nonempty(branch.get("outcome")) or not _nonempty(branch.get("next_path")):
                errors.append(f"{prefix}.outcomes[{branch_index}] requires outcome and next_path")
                valid = False
                break
            effects = branch.get("mechanism_effects")
            effect_ids = {x.get("mechanism_id") for x in effects if isinstance(x, dict)} if isinstance(effects, list) else set()
            if not set(mechanism_ids).issubset(effect_ids):
                errors.append(f"{prefix}.outcomes[{branch_index}] must interpret every mapped Engine mechanism")
                valid = False
                break
            next_paths.add(branch["next_path"])
            effect_by_id = {x.get("mechanism_id"): x.get("interpretation") for x in effects if isinstance(x, dict)}
            effect_signatures.append(tuple(effect_by_id.get(mid) for mid in mechanism_ids))
        if not valid:
            continue
        if len(next_paths) < 2 or len(set(effect_signatures)) < 2:
            errors.append(f"{prefix} outcome branches must produce different next paths and Engine-mechanism interpretations")
            continue
        action = {
            "action_id": f"EXPATOM-{atom_id}-{mapping['mapping_id']}",
            "origin": "experience",
            "experience_id": atom_id,
            "experience_atom_id": atom_id,
            "experience_lineage": atom["lineage"],
            "source_id": atom["source_id"],
            "source_grade": atom["source_grade"],
            "transferable_invariant": atom["transferable_invariant"],
            "nontransferable_constraints": atom["nontransferable_constraints"],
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
            "decision_basis": f"Atom {atom_id}: {mapping['source_role']} -> {mapping['target_role']}; mapping evidence {evidence_ids}",
            "atomic": True,
            "relevant_mechanism_ids": list(mechanism_ids),
            "covered_prediction_ids": list(prediction_ids),
            "prediction_matrix": copy.deepcopy(outcomes),
        }
        actions.append(action)
        audit.append({"atom_id": atom_id, "status": "compiled", "action_id": action["action_id"],
                      "trigger_fact_ids": sorted(req_facts | (any_facts & fact_set)),
                      "mapping_evidence_fact_ids": list(evidence_ids)})
    if errors:
        return {"status": "error", "actions": [], "audit": audit, "errors": errors}
    return {"status": "compiled", "actions": actions, "audit": audit,
            "notice": "Experience atoms only generate draft actions; Knife comparison and target-site safety gates remain mandatory."}
