"""Validation boundary for immutable, source-grounded static experience atoms.

Static strategy knowledge is intentionally separated from Engine-snapshot-bound
case applications. This module never creates actions or infers target mappings.
"""
from __future__ import annotations

from typing import Any


REQUIRED_ATOM_FIELDS = (
    "atom_id", "source_id", "lineage", "source_domain", "source_ref",
    "source_grade", "source_basis", "source_observation", "source_intervention",
    "source_result", "source_resolution", "strategy_rule", "transferable_part",
    "nontransferable_part", "misuse_boundary", "applicability_status",
    "target_mapping", "application_required_fields", "no_action_until_case_mapping",
)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_static_atom_catalog(catalog: dict[str, Any]) -> dict[str, Any]:
    """Validate provenance and separation; return static atoms, never draft actions."""
    if not isinstance(catalog, dict):
        return {"status": "error", "errors": ["catalog must be an object"], "atoms": []}
    if catalog.get("schema_version") != "1.0.0":
        return {"status": "error", "errors": ["unsupported schema_version"], "atoms": []}
    if catalog.get("status") != "experimental_source_catalog_not_production":
        return {"status": "error", "errors": ["catalog must remain explicitly experimental"], "atoms": []}
    atoms = catalog.get("atoms")
    if not isinstance(atoms, list) or not atoms:
        return {"status": "error", "errors": ["atoms must be a non-empty list"], "atoms": []}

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
            if field in ("target_mapping", "no_action_until_case_mapping", "application_required_fields"):
                continue
            if not _text(atom.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty text")
        if atom.get("source_grade") not in ("A", "B", "C", "D", "U"):
            errors.append(f"{prefix}.source_grade is invalid")
        if atom.get("target_mapping") is not None:
            errors.append(f"{prefix}.target_mapping must remain null in the static catalog")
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
    if errors:
        return {"status": "error", "errors": errors, "atoms": []}
    return {
        "status": "validated_static_catalog",
        "catalog_id": catalog.get("catalog_id"),
        "atom_count": len(atoms),
        "atoms": atoms,
        "action_generation": "prohibited_without_separate_case_application",
    }
