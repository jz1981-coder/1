"""Structural gate for L0 G1-G8 candidate-generation execution receipts.

The validator checks presence, case binding and cross-references. It cannot prove
that free-text physical reasoning is true; semantic review remains an Engine duty.
"""
from __future__ import annotations

from typing import Any


G1_LAYERS = (
    "unit_self_driven",
    "external_sustained_source",
    "display_measurement_distortion",
)


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_candidate_generation_audit(
    *,
    case_id: str,
    candidate_rows: list[dict[str, Any]],
    audit: dict[str, Any],
) -> dict[str, Any]:
    errors: list[str] = []
    claims = {
        row.get("explanation_claim")
        for row in candidate_rows
        if isinstance(row, dict) and _text(row.get("explanation_claim"))
    }
    if not isinstance(audit, dict) or audit.get("owner") != "Engine" or audit.get("case_id") != case_id:
        return {"status": "blocked", "errors": ["Engine-owned case-bound candidate_generation_audit is required"]}

    # G1: all three competing phenomenon-to-mechanism layers must have main-area seats.
    g1 = audit.get("g1_three_layer_coverage")
    if not isinstance(g1, dict):
        errors.append("G1 three-layer coverage receipt is missing")
    else:
        for layer in G1_LAYERS:
            refs = g1.get(layer)
            if not isinstance(refs, list) or not refs or any(ref not in claims for ref in refs):
                errors.append(f"G1 {layer} must reference at least one actual main-area candidate row")

    # G2: self-decay and sustained external source are separate dynamics, never collapsed.
    g2 = audit.get("g2_dynamics_separation")
    if not isinstance(g2, dict):
        errors.append("G2 dynamics-separation receipt is missing")
    else:
        if g2.get("self_decay_layer_separate") is not True:
            errors.append("G2 self-decay layer must be explicitly separate")
        if g2.get("sustained_external_source_layer_separate") is not True:
            errors.append("G2 sustained external-source layer must be explicitly separate")
        if g2.get("display_measurement_distortion_not_displacing_g1") is not True:
            errors.append("G2 display/measurement distortion must not displace any G1 main-area layer")

    # G3: b/f structural slots need either a credential-backed filled row or explicit zero-hit.
    g3 = audit.get("g3_structural_slots")
    if not isinstance(g3, dict):
        errors.append("G3 structural-slot receipt is missing")
    else:
        for slot in ("b", "f"):
            item = g3.get(slot)
            if not isinstance(item, dict):
                errors.append(f"G3 slot ({slot}) receipt is missing")
                continue
            status = item.get("status")
            if status == "filled":
                if item.get("candidate_claim") not in claims or not _text(item.get("structure_source_ref")):
                    errors.append(f"G3 slot ({slot}) filled receipt must bind an actual candidate and replayable structure source")
            elif status == "zero_hit":
                if not _text(item.get("zero_hit_reason")):
                    errors.append(f"G3 slot ({slot}) zero-hit receipt requires a specific reason")
            else:
                errors.append(f"G3 slot ({slot}) status must be filled or zero_hit")

    # G4: no terminal 'not counted' state; every legal row remains in normal accounting.
    g4 = audit.get("g4_seat_accounting")
    if not isinstance(g4, dict) or g4.get("all_legal_rows_entered_main_area_accounting") is not True:
        errors.append("G4 must affirm normal main-area accounting for every legal candidate row")
    if isinstance(g4, dict) and g4.get("terminal_not_counted_rows"):
        errors.append("G4 forbids a terminal 'not counted' state for legal candidates")

    # G5: every downgrade needs full enumeration, per-mechanism incompatibility, destination and re-entry.
    g5 = audit.get("g5_downgrade_proofs")
    if not isinstance(g5, dict):
        errors.append("G5 downgrade-proof receipt is missing")
    elif g5.get("status") == "no_downgrades":
        if not _text(g5.get("reason")):
            errors.append("G5 no_downgrades requires a case-specific reason")
    elif g5.get("status") == "downgrades_present":
        rows = g5.get("rows")
        if not isinstance(rows, list) or not rows:
            errors.append("G5 downgrade rows are required when downgrades_present")
        else:
            for index, row in enumerate(rows):
                if (not isinstance(row, dict)
                        or not isinstance(row.get("full_exclusion_enumeration"), list)
                        or not row["full_exclusion_enumeration"]
                        or not _text(row.get("mechanism_incompatibility"))
                        or not _text(row.get("destination"))
                        or not _text(row.get("reentry_condition"))):
                    errors.append(f"G5 downgrade row {index} lacks full enumeration, incompatibility, destination or re-entry condition")
    else:
        errors.append("G5 status must be no_downgrades or downgrades_present")

    # G6: the declaration is made before generation and covers the actual legal row count.
    g6 = audit.get("g6_capacity_declaration")
    if (not isinstance(g6, dict) or g6.get("owner") != "Engine"
            or g6.get("case_id") != case_id
            or not isinstance(g6.get("declared_capacity"), int)
            or isinstance(g6.get("declared_capacity"), bool)
            or g6.get("declared_capacity") < 1
            or not _text(g6.get("decision_id"))
            or not _text(g6.get("declared_before_generation_ref"))):
        errors.append("G6 requires an Engine-owned pre-generation case-bound capacity declaration")
    elif len(candidate_rows) > g6["declared_capacity"]:
        errors.append("G6 actual legal candidate count exceeds declared capacity; no candidate may be truncated or demoted to hide overflow")

    # G8: every row has exactly one replayable alpha/beta/gamma source credential.
    g8 = audit.get("g8_row_credentials")
    if not isinstance(g8, dict):
        errors.append("G8 row-credential receipt is missing")
    else:
        row_credentials = g8.get("rows")
        if not isinstance(row_credentials, list):
            errors.append("G8 row credential list is missing")
        else:
            by_claim = {row.get("candidate_claim"): row for row in row_credentials if isinstance(row, dict)}
            for claim in claims:
                item = by_claim.get(claim)
                if not isinstance(item, dict) or item.get("credential_kind") not in ("alpha_structure", "beta_retrieval", "gamma_field_fact"):
                    errors.append(f"G8 candidate row lacks a valid alpha/beta/gamma credential: {claim}")
                elif not _text(item.get("credential_ref")):
                    errors.append(f"G8 candidate row credential is not replayable: {claim}")

    # G7 is the integrated audit receipt. Missing any upstream proof is recorded as not auditable.
    g7 = audit.get("g7_self_check")
    if not isinstance(g7, dict) or g7.get("performed_before_candidate_release") is not True:
        errors.append("G7 pre-release self-check receipt is missing")
    else:
        required = ("g1", "g2", "g3_b_f_and_zero_hit", "g4", "g5", "g6", "g8")
        for item in required:
            if g7.get(item) is not True:
                errors.append(f"G7 self-check did not pass {item}")

    if errors:
        return {"status": "blocked", "errors": errors, "semantic_verification": "not_proven_by_structural_receipt"}
    return {
        "status": "structurally_complete",
        "gates": ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"],
        "candidate_count": len(candidate_rows),
        "semantic_verification": "not_proven_by_structural_receipt",
        "notice": "Receipts prove declared execution and traceability only; Engine semantic review must still verify physical completeness and correctness.",
    }
