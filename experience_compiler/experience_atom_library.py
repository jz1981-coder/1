"""Validation and compilation boundary for immutable static experience atoms.

Static strategy knowledge is separate from Engine-snapshot-bound case applications.
The wrapper joins them only in memory for the existing strict action compiler.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from knife_executor_contract import build_executor_contract


REQUIRED_ATOM_FIELDS = (
    "atom_id", "source_id", "lineage", "source_domain", "source_ref",
    "source_grade", "source_basis", "source_observation", "source_intervention",
    "source_result", "source_resolution", "strategy_rule", "transferable_part",
    "nontransferable_part", "misuse_boundary", "applicability_status",
    "target_mapping", "application_required_fields", "no_action_until_case_mapping", "trigger_profile",
)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_static_atom_catalog(catalog: dict[str, Any]) -> dict[str, Any]:
    """Validate provenance and separation; return static atoms, never draft actions."""
    if not isinstance(catalog, dict):
        return {"status": "error", "errors": ["catalog must be an object"], "atoms": []}
    if catalog.get("schema_version") != "1.1.0":
        return {"status": "error", "errors": ["unsupported schema_version"], "atoms": []}
    if catalog.get("status") != "experimental_source_catalog_not_production":
        return {"status": "error", "errors": ["catalog must remain explicitly experimental"], "atoms": []}
    atoms = catalog.get("atoms")
    if not isinstance(atoms, list) or not atoms:
        return {"status": "error", "errors": ["atoms must be a non-empty list"], "atoms": []}

    vocabulary = catalog.get("signal_vocabulary")
    vocabulary_tags: set[str] = set()
    if not isinstance(vocabulary, dict) or vocabulary.get("version") != "1.1.0":
        return {"status": "error", "errors": ["signal_vocabulary v1.1.0 is required"], "atoms": []}
    tag_definitions = vocabulary.get("tags")
    if not isinstance(tag_definitions, dict) or not tag_definitions:
        return {"status": "error", "errors": ["signal_vocabulary.tags must be a non-empty object"], "atoms": []}
    for tag, definition in tag_definitions.items():
        if not _text(tag) or not isinstance(definition, dict):
            return {"status": "error", "errors": ["signal_vocabulary contains malformed tag definition"], "atoms": []}
        if not _text(definition.get("meaning")) or not _text(definition.get("evidence_requirement")):
            return {"status": "error", "errors": [f"signal_vocabulary tag {tag} lacks meaning/evidence_requirement"], "atoms": []}
        vocabulary_tags.add(tag)

    errors: list[str] = []
    seen: set[str] = set()
    for index, atom in enumerate(atoms):
        prefix = f"atoms[{index}]"
        if not isinstance(atom, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = [field for field in REQUIRED_ATOM_FIELDS if field not in atom]
        if missing:
            errors.append(f"{prefix} missing fields: {missing}")
            continue
        atom_id = atom.get("atom_id")
        if not _text(atom_id) or atom_id in seen:
            errors.append(f"{prefix}.atom_id must be unique non-empty text")
            continue
        seen.add(atom_id)
        for field in REQUIRED_ATOM_FIELDS:
            if field in ("target_mapping", "no_action_until_case_mapping", "application_required_fields", "trigger_profile"):
                continue
            if not _text(atom.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty text")
        if atom.get("source_grade") not in ("A", "B", "C", "D", "U"):
            errors.append(f"{prefix}.source_grade is invalid")
        if atom.get("target_mapping") is not None:
            errors.append(f"{prefix}.target_mapping must remain null in the static catalog")
        profile = atom.get("trigger_profile")
        if not isinstance(profile, dict):
            errors.append(f"{prefix}.trigger_profile must be an object")
        else:
            for tag_field in ("all_signal_tags", "any_signal_tags", "forbidden_signal_tags"):
                tags = profile.get(tag_field)
                if not isinstance(tags, list) or any(not _text(tag) for tag in tags):
                    errors.append(f"{prefix}.trigger_profile.{tag_field} must be a text list")
                elif any(tag not in vocabulary_tags for tag in tags):
                    errors.append(f"{prefix}.trigger_profile.{tag_field} contains tags outside the closed signal vocabulary")
            min_any = profile.get("min_any_matches")
            any_tags = profile.get("any_signal_tags")
            if not isinstance(min_any, int) or min_any < 0:
                errors.append(f"{prefix}.trigger_profile.min_any_matches must be a non-negative integer")
            elif isinstance(any_tags, list) and min_any > len(any_tags):
                errors.append(f"{prefix}.trigger_profile.min_any_matches exceeds any_signal_tags length")
        if atom.get("applicability_status") != "static_strategy_only":
            errors.append(f"{prefix}.applicability_status must be static_strategy_only")
        if atom.get("no_action_until_case_mapping") is not True:
            errors.append(f"{prefix} must prohibit action generation before case mapping")
        fields = atom.get("application_required_fields")
        if not isinstance(fields, list) or not fields or any(not _text(item) for item in fields):
            errors.append(f"{prefix}.application_required_fields must be a non-empty text list")
        if atom.get("source_grade") == "C" and not all(
            marker in atom.get(field, "").lower()
            for field, marker in (("source_intervention", "not provided"),
                                  ("source_result", "not provided"),
                                  ("source_resolution", "not provided"))
        ):
            errors.append(f"{prefix} C-grade method atom must preserve missing closure as not provided")
    operator_rows = catalog.get("strategy_operators")
    if not isinstance(operator_rows, list) or not operator_rows:
        errors.append("strategy_operators must be a non-empty list")
        operator_rows = []
    known_atom_ids = {atom["atom_id"] for atom in atoms if isinstance(atom, dict) and _text(atom.get("atom_id"))}
    seen_operator_ids: set[str] = set()
    for index, operator in enumerate(operator_rows):
        prefix = f"strategy_operators[{index}]"
        if not isinstance(operator, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for field in ("operator_id", "name", "trigger_description", "action_pattern",
                      "source_method_ref", "safety_gate"):
            if not _text(operator.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty text")
        operator_id = operator.get("operator_id")
        if not _text(operator_id) or operator_id in seen_operator_ids:
            errors.append(f"{prefix}.operator_id must be unique non-empty text")
        else:
            seen_operator_ids.add(operator_id)
        source_atom_ids = operator.get("source_atom_ids")
        if (not isinstance(source_atom_ids, list) or not source_atom_ids
                or any(not _text(item) or item not in known_atom_ids for item in source_atom_ids)):
            errors.append(f"{prefix}.source_atom_ids must reference known static atoms")
        profile = operator.get("trigger_profile")
        if not isinstance(profile, dict):
            errors.append(f"{prefix}.trigger_profile must be an object")
        else:
            for tag_field in ("all_signal_tags", "any_signal_tags", "forbidden_signal_tags"):
                tags = profile.get(tag_field)
                if not isinstance(tags, list) or any(not _text(tag) for tag in tags):
                    errors.append(f"{prefix}.trigger_profile.{tag_field} must be a text list")
                elif any(tag not in vocabulary_tags for tag in tags):
                    errors.append(f"{prefix}.trigger_profile.{tag_field} contains tags outside the closed signal vocabulary")
            min_any = profile.get("min_any_matches")
            any_tags = profile.get("any_signal_tags")
            if not isinstance(min_any, int) or min_any < 0:
                errors.append(f"{prefix}.trigger_profile.min_any_matches must be a non-negative integer")
            elif isinstance(any_tags, list) and min_any > len(any_tags):
                errors.append(f"{prefix}.trigger_profile.min_any_matches exceeds any_signal_tags length")
        branches = operator.get("result_branches")
        if not isinstance(branches, list) or len(branches) < 2:
            errors.append(f"{prefix}.result_branches must contain at least two branches")
        else:
            branch_ids = [row.get("branch_id") for row in branches if isinstance(row, dict)]
            interpretations = [row.get("interpretation") for row in branches if isinstance(row, dict)]
            if len(branch_ids) != len(branches) or any(not _text(value) for value in branch_ids):
                errors.append(f"{prefix}.result_branches require branch IDs")
            if len(set(branch_ids)) != len(branch_ids):
                errors.append(f"{prefix}.result_branches branch IDs must be unique")
            if any(not _text(value) for value in interpretations) or len(set(interpretations)) < 2:
                errors.append(f"{prefix}.result_branches require distinct non-empty interpretations")
        disable = operator.get("disable_conditions")
        if not isinstance(disable, list) or not disable or any(not _text(item) for item in disable):
            errors.append(f"{prefix}.disable_conditions must be a non-empty text list")
        if operator.get("case_application_required") is not True:
            errors.append(f"{prefix} must require a case-specific application")
        if operator.get("no_action_without_engine_mapping") is not True:
            errors.append(f"{prefix} must prohibit action without Engine mapping")

    if errors:
        return {"status": "error", "errors": errors, "atoms": []}
    return {
        "status": "validated_static_catalog",
        "catalog_id": catalog.get("catalog_id"),
        "atom_count": len(atoms),
        "operator_count": len(operator_rows),
        "atoms": atoms,
        "strategy_operators": operator_rows,
        "action_generation": "prohibited_without_separate_case_application",
    }


def prepare_experience_atom_candidates(
    catalog: dict[str, Any], case_context: dict[str, Any]
) -> dict[str, Any]:
    """Stage 1: retrieve source atoms and diagnostic operators; generate no actions."""
    validated = validate_static_atom_catalog(catalog)
    if validated.get("status") != "validated_static_catalog":
        return {"status": "error", "errors": validated.get("errors", [])}
    from experience_atom_retrieval import retrieve_static_atoms, retrieve_strategy_operators
    atom_retrieval = retrieve_static_atoms(catalog, case_context)
    operator_retrieval = retrieve_strategy_operators(catalog, case_context)
    if atom_retrieval.get("status") != "retrieved" or operator_retrieval.get("status") != "retrieved":
        errors = atom_retrieval.get("errors", []) + operator_retrieval.get("errors", [])
        return {"status": "error", "errors": errors or ["experience retrieval failed"]}
    if atom_retrieval.get("snapshot_id") != operator_retrieval.get("snapshot_id"):
        return {"status": "error", "errors": ["atom and operator retrieval snapshots differ"]}
    evidence_map_path = Path(__file__).with_name("experience_atom_evidence_map_v1.json")
    case_ledger_path = Path(__file__).with_name("experience_case_evidence_v1.json")
    try:
        evidence_map = json.loads(evidence_map_path.read_text(encoding="utf-8"))
        case_ledger = json.loads(case_ledger_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "error", "errors": [f"source experience evidence files are unavailable or invalid: {exc}"]}
    evidence_validation = validate_experience_atom_evidence_map(evidence_map, catalog)
    ledger_validation = validate_source_case_evidence_ledger(case_ledger, catalog)
    if evidence_validation.get("status") != "validated_evidence_map":
        return {"status": "error", "errors": evidence_validation.get("errors", ["source evidence map validation failed"])}
    if ledger_validation.get("status") != "validated_case_evidence_ledger":
        return {"status": "error", "errors": ledger_validation.get("errors", ["source case ledger validation failed"])}
    executor_contract = build_executor_contract(
        case_context, atom_retrieval["candidates"], operator_retrieval["candidates"],
        evidence_map, case_ledger
    )
    return {
        "status": "experience_atom_candidates_ready" if operator_retrieval["candidate_count"] else "no_experience_atom_candidates",
        "snapshot_id": atom_retrieval["snapshot_id"],
        "catalog_id": validated["catalog_id"],
        "signal_vocabulary_version": catalog["signal_vocabulary"]["version"],
        "candidate_atoms": atom_retrieval["candidates"],
        "candidate_operators": operator_retrieval["candidates"],
        "atom_retrieval_audit": atom_retrieval["audit"],
        "operator_retrieval_audit": operator_retrieval["audit"],
        "executor_contract": executor_contract,
        "source_evidence_validation": {
            "evidence_map": evidence_validation,
            "case_ledger": ledger_validation
        },
        "action_generation": "prohibited_stage_1_retrieval_only",
        "next_required_step": "Use executor_contract to complete the model-side physical reconstruction and method execution; then submit a separate Engine-snapshot-bound case application. Do not copy source-case values or actions.",
    }


def compile_static_atom_applications(
    catalog: dict[str, Any],
    applications: list[dict[str, Any]],
    case_context: dict[str, Any],
    engine_mechanism_ids: list[str],
    engine_prediction_ids: list[str],
) -> dict[str, Any]:
    """Bind case applications to static atoms without mutating the source catalog."""
    validated = validate_static_atom_catalog(catalog)
    if validated.get("status") != "validated_static_catalog":
        return {"status": "error", "actions": [], "audit": [], "errors": validated.get("errors", [])}
    if not isinstance(applications, list):
        return {"status": "error", "actions": [], "audit": [], "errors": ["applications must be a list"]}
    if not isinstance(case_context, dict) or case_context.get("owner") != "Engine":
        return {"status": "error", "actions": [], "audit": [], "errors": ["case_context must be Engine-owned"]}
    snapshot_id = case_context.get("snapshot_id")
    if not _text(snapshot_id):
        return {"status": "error", "actions": [], "audit": [], "errors": ["case_context snapshot_id is required"]}

    from experience_atom_retrieval import retrieve_static_atoms, retrieve_strategy_operators
    retrieval = retrieve_static_atoms(catalog, case_context)
    operator_retrieval = retrieve_strategy_operators(catalog, case_context)
    if retrieval.get("status") != "retrieved" or operator_retrieval.get("status") != "retrieved":
        errors = retrieval.get("errors", []) + operator_retrieval.get("errors", [])
        return {"status": "error", "actions": [], "audit": [], "errors": errors or ["structural retrieval failed"]}
    eligible_atom_ids = {row["atom_id"] for row in retrieval.get("candidates", [])}
    eligible_operator_ids = {row["operator_id"] for row in operator_retrieval.get("candidates", [])}
    static_by_id = {atom["atom_id"]: atom for atom in validated["atoms"]}
    operator_by_id = {operator["operator_id"]: operator for operator in validated["strategy_operators"]}
    application_fields = (
        "atom_id", "strategy_operator_id", "snapshot_id", "trigger_signature", "required_structure",
        "predicted_observables", "contrary_observables", "trigger", "target_mapping", "operator_application",
    )
    seen: set[str] = set()
    bound_atoms: list[dict[str, Any]] = []
    errors: list[str] = []
    for index, application in enumerate(applications):
        prefix = f"applications[{index}]"
        if not isinstance(application, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = [field for field in application_fields if field not in application]
        if missing:
            errors.append(f"{prefix} missing fields: {missing}")
            continue
        atom_id = application.get("atom_id")
        if not _text(atom_id) or atom_id not in static_by_id:
            errors.append(f"{prefix}.atom_id does not reference a catalog atom")
            continue
        if atom_id not in eligible_atom_ids:
            errors.append(f"{prefix}.atom_id is not structurally triggered by observed Engine signals")
            continue
        operator_id = application.get("strategy_operator_id")
        if not _text(operator_id) or operator_id not in operator_by_id:
            errors.append(f"{prefix}.strategy_operator_id does not reference a catalog operator")
            continue
        if operator_id not in eligible_operator_ids:
            errors.append(f"{prefix}.strategy_operator_id is not triggered by observed Engine signals")
            continue
        operator = operator_by_id[operator_id]
        if atom_id not in operator["source_atom_ids"]:
            errors.append(f"{prefix}.atom_id is not a source atom linked to the selected strategy operator")
            continue
        operator_app = application.get("operator_application")
        if not isinstance(operator_app, dict) or operator_app.get("operator_id") != operator_id:
            errors.append(f"{prefix}.operator_application must bind to the selected strategy_operator_id")
            continue
        if not _text(operator_app.get("action_realization")):
            errors.append(f"{prefix}.operator_application.action_realization must explain the case-specific realization")
            continue
        fact_status = {
            row.get("fact_id"): row.get("epistemic_status")
            for row in case_context.get("engine_fact_registry", [])
            if isinstance(row, dict)
        }
        matched_facts = operator_app.get("matched_trigger_fact_ids")
        if (not isinstance(matched_facts, list) or not matched_facts
                or any(not _text(fact_id) or fact_status.get(fact_id) != "observed" for fact_id in matched_facts)):
            errors.append(f"{prefix}.operator_application.matched_trigger_fact_ids must reference observed Engine facts")
            continue
        disable_checks = operator_app.get("disable_condition_checks")
        if not isinstance(disable_checks, list) or len(disable_checks) != len(operator["disable_conditions"]):
            errors.append(f"{prefix}.operator_application must assess every operator disable condition")
            continue
        check_indices = []
        disable_error = False
        for check in disable_checks:
            if not isinstance(check, dict):
                disable_error = True
                break
            condition_index = check.get("condition_index")
            status = check.get("status")
            basis_ids = check.get("basis_fact_ids", [])
            constraint = check.get("application_constraint")
            if not isinstance(condition_index, int) or condition_index in check_indices:
                disable_error = True
                break
            check_indices.append(condition_index)
            if status not in ("not_triggered", "mitigated"):
                disable_error = True
                break
            if (not isinstance(basis_ids, list) or not basis_ids or any(not _text(fid) or fact_status.get(fid) != "observed" for fid in basis_ids)):
                disable_error = True
                break
            # A prose-only constraint cannot replace Engine-observed evidence.
        if disable_error or sorted(check_indices) != list(range(len(operator["disable_conditions"]))):
            errors.append(f"{prefix}.operator_application disable-condition checks are incomplete or unsupported")
            continue
        target_mapping = application.get("target_mapping")
        outcomes = target_mapping.get("outcomes") if isinstance(target_mapping, dict) else None
        outcome_ids = {
            row.get("outcome_id") for row in outcomes
            if isinstance(row, dict) and _text(row.get("outcome_id"))
        } if isinstance(outcomes, list) else set()
        branch_mapping = operator_app.get("branch_mapping")
        expected_branch_ids = {row["branch_id"] for row in operator["result_branches"]}
        if not isinstance(branch_mapping, list) or len(branch_mapping) != len(expected_branch_ids):
            errors.append(f"{prefix}.operator_application must map every operator result branch")
            continue
        mapped_operator_ids = [row.get("operator_branch_id") for row in branch_mapping if isinstance(row, dict)]
        mapped_outcome_ids = [row.get("case_outcome_id") for row in branch_mapping if isinstance(row, dict)]
        if (len(mapped_operator_ids) != len(branch_mapping)
                or any(not _text(value) for value in mapped_operator_ids)
                or any(not _text(value) for value in mapped_outcome_ids)
                or set(mapped_operator_ids) != expected_branch_ids
                or len(set(mapped_outcome_ids)) != len(mapped_outcome_ids)
                or any(outcome_id not in outcome_ids for outcome_id in mapped_outcome_ids)):
            errors.append(f"{prefix}.operator_application branch mapping does not bind all operator branches to distinct case outcomes")
            continue
        if atom_id in seen:
            errors.append(f"{prefix}.atom_id duplicates another application")
            continue
        seen.add(atom_id)
        if application.get("snapshot_id") != snapshot_id:
            errors.append(f"{prefix}.snapshot_id does not match current Engine snapshot")
            continue
        if not _text(application.get("trigger_signature")):
            errors.append(f"{prefix}.trigger_signature must be non-empty")
            continue
        if not isinstance(application.get("required_structure"), list) or not application["required_structure"]:
            errors.append(f"{prefix}.required_structure must be a non-empty list")
            continue
        if not isinstance(application.get("predicted_observables"), list) or not application["predicted_observables"]:
            errors.append(f"{prefix}.predicted_observables must be a non-empty list")
            continue
        if not isinstance(application.get("contrary_observables"), list) or not application["contrary_observables"]:
            errors.append(f"{prefix}.contrary_observables must be a non-empty list")
            continue
        if not isinstance(application.get("trigger"), dict) or not isinstance(application.get("target_mapping"), dict):
            errors.append(f"{prefix}.trigger and target_mapping must be objects")
            continue
        # Static provenance stays authoritative; only case-bound fields come from this application.
        bound = dict(static_by_id[atom_id])
        # The legacy compiler field is retained for compatibility, but the value is
        # explicitly marked as a method-level strategy rule, not a proven causal law.
        bound["causal_invariant"] = (
            "Operational strategy rule (not a proven causal law): "
            + static_by_id[atom_id]["strategy_rule"]
        )
        bound["strategy_operator"] = dict(operator_by_id[operator_id])
        bound.update({key: application[key] for key in application_fields if key not in ("atom_id", "snapshot_id")})
        bound_atoms.append(bound)
    if errors:
        return {"status": "error", "actions": [], "audit": [], "errors": errors}
    if not bound_atoms:
        return {"status": "compiled", "actions": [], "audit": [],
                "retrieval": retrieval, "operator_retrieval": operator_retrieval,
                "catalog_id": validated.get("catalog_id"),
                "action_generation": "none_no_case_application",
                "notice": "No static atoms were applied to this Engine snapshot."}

    from experience_atom_runtime import compile_experience_atoms
    result = compile_experience_atoms(bound_atoms, case_context, engine_mechanism_ids, engine_prediction_ids)
    result["application_binding"] = "static atom catalog + separate Engine-snapshot-bound case application"
    result["catalog_id"] = validated.get("catalog_id")
    result["retrieval"] = retrieval
    result["operator_retrieval"] = operator_retrieval
    operator_by_atom = {
        application["atom_id"]: operator_by_id[application["strategy_operator_id"]]
        for application in applications
    }
    for action in result.get("actions", []):
        atom_id = action.get("experience_atom_id")
        operator = operator_by_atom.get(atom_id)
        if operator:
            action["strategy_operator_id"] = operator["operator_id"]
            action["strategy_operator_name"] = operator["name"]
            action["strategy_operator_action_pattern"] = operator["action_pattern"]
            action["strategy_operator_result_branches"] = operator["result_branches"]
            action["strategy_operator_disable_conditions"] = operator["disable_conditions"]
            action["strategy_operator_safety_gate"] = operator["safety_gate"]
            action["operator_application"] = next(app["operator_application"] for app in applications if app["atom_id"] == atom_id)
            action["action_policy_contract"] = copy.deepcopy(
                action["operator_application"].get("action_policy_contract")
            )
    return result

def validate_experience_atom_evidence_map(
    evidence_map: dict[str, Any], static_catalog: dict[str, Any]
) -> dict[str, Any]:
    """Validate case-source provenance separately from static strategy atoms."""
    catalog_result = validate_static_atom_catalog(static_catalog)
    if catalog_result.get("status") != "validated_static_catalog":
        return {"status": "error", "errors": ["static catalog is invalid"], "grade_counts": {}}
    if not isinstance(evidence_map, dict):
        return {"status": "error", "errors": ["evidence_map must be an object"], "grade_counts": {}}
    if evidence_map.get("schema_version") != "1.0.0":
        return {"status": "error", "errors": ["unsupported evidence-map schema_version"], "grade_counts": {}}
    if evidence_map.get("status") != "experimental_evidence_map_not_production":
        return {"status": "error", "errors": ["evidence map must remain experimental"], "grade_counts": {}}
    rows = evidence_map.get("atoms")
    if not isinstance(rows, list) or not rows:
        return {"status": "error", "errors": ["evidence-map atoms must be a non-empty list"], "grade_counts": {}}

    required = (
        "atom_id", "source_file", "source_case_ids", "evidence_grade",
        "source_observation", "source_intervention", "source_result",
        "source_resolution", "transfer_boundary", "asr_notes",
    )
    errors: list[str] = []
    seen: set[str] = set()
    grade_counts: dict[str, int] = {}
    for index, row in enumerate(rows):
        prefix = f"atoms[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = [field for field in required if field not in row]
        if missing:
            errors.append(f"{prefix} missing fields: {missing}")
            continue
        atom_id = row.get("atom_id")
        if not _text(atom_id) or atom_id in seen:
            errors.append(f"{prefix}.atom_id must be unique non-empty text")
            continue
        seen.add(atom_id)
        if not _text(row.get("source_file")):
            errors.append(f"{prefix}.source_file must be non-empty")
        case_ids = row.get("source_case_ids")
        if not isinstance(case_ids, list) or not case_ids or any(not _text(item) for item in case_ids):
            errors.append(f"{prefix}.source_case_ids must be a non-empty text list")
        grade = row.get("evidence_grade")
        if grade not in ("A", "B", "C", "D", "U"):
            errors.append(f"{prefix}.evidence_grade is invalid")
        else:
            grade_counts[grade] = grade_counts.get(grade, 0) + 1
        for field in ("source_observation", "source_intervention", "source_result",
                      "source_resolution", "transfer_boundary", "asr_notes"):
            if not _text(row.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty")
        if "target_mapping" in row:
            errors.append(f"{prefix} must not contain case target_mapping; this map is provenance only")

    expected_ids = {atom["atom_id"] for atom in catalog_result["atoms"]}
    if seen != expected_ids:
        errors.append(
            f"evidence-map atom coverage mismatch: missing={sorted(expected_ids - seen)}, "
            f"unknown={sorted(seen - expected_ids)}"
        )
    if errors:
        return {"status": "error", "errors": errors, "grade_counts": grade_counts}
    return {
        "status": "validated_evidence_map",
        "map_id": evidence_map.get("map_id"),
        "atom_count": len(rows),
        "grade_counts": grade_counts,
        "runtime_effect": "provenance_only_not_used_to_generate_actions",
    }



def validate_source_case_evidence_ledger(
    ledger: dict[str, Any], static_catalog: dict[str, Any]
) -> dict[str, Any]:
    """Validate individual source-case records without promoting method atoms."""
    catalog_result = validate_static_atom_catalog(static_catalog)
    if catalog_result.get("status") != "validated_static_catalog":
        return {"status": "error", "errors": ["static catalog is invalid"], "grade_counts": {}}
    if not isinstance(ledger, dict):
        return {"status": "error", "errors": ["case evidence ledger must be an object"], "grade_counts": {}}
    if ledger.get("schema_version") != "1.0.0":
        return {"status": "error", "errors": ["unsupported case evidence ledger schema_version"], "grade_counts": {}}
    if ledger.get("status") != "experimental_case_level_provenance_not_production":
        return {"status": "error", "errors": ["case evidence ledger must remain experimental"], "grade_counts": {}}
    rows = ledger.get("cases")
    if not isinstance(rows, list) or not rows:
        return {"status": "error", "errors": ["cases must be a non-empty list"], "grade_counts": {}}
    known_atoms = {row["atom_id"] for row in catalog_result["atoms"]}
    required = (
        "source_case_id", "source_file", "source_heading", "source_line",
        "source_video_id", "source_video_url", "linked_atom_ids", "evidence_grade",
        "fault_or_topic", "source_observations", "source_intervention", "source_result",
        "resolution_status", "asr_uncertainty", "transfer_boundary",
    )
    errors: list[str] = []
    seen: set[str] = set()
    grade_counts: dict[str, int] = {}
    for index, row in enumerate(rows):
        prefix = f"cases[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = [field for field in required if field not in row]
        if missing:
            errors.append(f"{prefix} missing fields: {missing}")
            continue
        case_id = row.get("source_case_id")
        if not _text(case_id) or case_id in seen:
            errors.append(f"{prefix}.source_case_id must be unique non-empty text")
        else:
            seen.add(case_id)
        for field in ("source_file", "source_heading", "source_video_id", "source_video_url",
                      "fault_or_topic", "source_observations", "source_intervention",
                      "source_result", "resolution_status", "asr_uncertainty", "transfer_boundary"):
            if not _text(row.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty text")
        if not isinstance(row.get("source_line"), int) or row["source_line"] < 1:
            errors.append(f"{prefix}.source_line must be a positive 1-based line number")
        linked = row.get("linked_atom_ids")
        if not isinstance(linked, list) or not linked or any(atom_id not in known_atoms for atom_id in linked):
            errors.append(f"{prefix}.linked_atom_ids must reference known static atoms")
        grade = row.get("evidence_grade")
        if grade not in ("A", "B", "C", "D", "U"):
            errors.append(f"{prefix}.evidence_grade is invalid")
        else:
            grade_counts[grade] = grade_counts.get(grade, 0) + 1
        if "target_mapping" in row or "mechanism_ids" in row or "prediction_ids" in row:
            errors.append(f"{prefix} must not contain target-case mapping or Engine diagnosis state")
        if grade == "C" and row.get("resolution_status") != "method_only_no_field_closure":
            errors.append(f"{prefix} C-grade source case must explicitly have no field closure")
        if grade == "A" and row.get("resolution_status") != "closed_repair_validation_reported":
            errors.append(f"{prefix} A-grade source case must report individual repair/validation closure")
        if grade == "B" and row.get("resolution_status") == "closed_repair_validation_reported":
            errors.append(f"{prefix} B-grade source case cannot claim complete closure")
    if errors:
        return {"status": "error", "errors": errors, "grade_counts": grade_counts}
    return {
        "status": "validated_case_evidence_ledger",
        "case_count": len(rows),
        "grade_counts": grade_counts,
        "atom_ids_covered": sorted({atom_id for row in rows for atom_id in row["linked_atom_ids"]}),
        "runtime_effect": "provenance_only_not_used_to_generate_actions",
    }
