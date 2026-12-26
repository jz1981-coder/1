"""Case-bound L0 structural coverage ledger validator.

Validates that the nine-position scan, triggered five-chain scans and the
parallel-branch STOP gate are explicitly accounted for before candidate release.
It validates receipts and cross-references; it does not prove free-text physics.
"""
from __future__ import annotations

from typing import Any

from engine_runtime.structure_asset_taxonomy import (
    POSITION_CLASSES, FIVE_CHAINS, FOUR_SEGMENTS,
)

LEDGER_VERSION = "l0_structure_coverage_v1"


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _refs(value: Any, field: str, errors: list[str]) -> None:
    if not isinstance(value, list) or not value or any(not _text(item) for item in value):
        errors.append(f"{field} requires one or more replayable source references")
    elif len(value) != len(set(value)):
        errors.append(f"{field} source references must be unique")


def _hold_by_id(ledger: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    rows = ledger.get("hold_rows")
    if not isinstance(rows, list):
        errors.append("structure coverage hold_rows must be a list")
        return {}
    result: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not _text(row.get("hold_id")):
            errors.append(f"hold_rows[{index}] requires a unique hold_id")
            continue
        hold_id = row["hold_id"]
        if hold_id in result:
            errors.append(f"duplicate structure coverage hold_id: {hold_id}")
            continue
        required = ("coordinate", "reason", "source_ref", "survival_predicate",
                    "death_predicate", "chain_effect", "abandon_predicate")
        if any(not _text(row.get(field)) for field in required):
            errors.append(f"hold row {hold_id} requires coordinate, reason, source_ref and all three falsifiable predicate groups")
        result[hold_id] = row
    return result


def validate_structure_coverage_ledger(
    *, case_id: str, run_id: str, candidate_rows: list[dict[str, Any]],
    ledger: dict[str, Any],
) -> dict[str, Any]:
    errors: list[str] = []
    if (not isinstance(ledger, dict) or ledger.get("owner") != "Engine"
            or ledger.get("schema") != LEDGER_VERSION
            or ledger.get("case_id") != case_id
            or (run_id is not None and ledger.get("run_id") != run_id)
            or not _text(ledger.get("run_id"))):
        return {"status": "blocked", "errors": [
            "Engine-owned, versioned, case/run-bound L0 structure_coverage_ledger is required"
        ]}

    claims = {
        row.get("explanation_claim"): row
        for row in candidate_rows if isinstance(row, dict) and _text(row.get("explanation_claim"))
    }
    holds = _hold_by_id(ledger, errors)

    # L0 requires all nine position classes to be explicitly dispositioned.
    positions = ledger.get("positions")
    if not isinstance(positions, dict) or set(positions) != set(POSITION_CLASSES):
        errors.append("L0 STOP gate requires exactly all nine closed position classes; missing or extra classes block")
    else:
        for position in POSITION_CLASSES:
            item = positions.get(position)
            if not isinstance(item, dict):
                errors.append(f"position {position} requires a case-bound disposition")
                continue
            status = item.get("status")
            if status == "candidate":
                refs = item.get("candidate_claims")
                if not isinstance(refs, list) or not refs or any(ref not in claims for ref in refs):
                    errors.append(f"position {position} candidate disposition must reference actual candidate rows")
                else:
                    for claim in refs:
                        credential = claims[claim].get("source_credential", {})
                        if (not isinstance(credential, dict) or credential.get("kind") != "structure"
                                or credential.get("position_class") != position):
                            errors.append(f"position {position} candidate must bind an alpha credential for that exact position")
                _refs(item.get("source_refs"), f"position {position}", errors)
            elif status == "pending":
                refs = item.get("hold_row_ids")
                if (not isinstance(refs, list) or not refs
                        or any(ref not in holds for ref in refs)):
                    errors.append(f"position {position} pending disposition requires linked falsifiable hold rows")
                else:
                    for hold_id in refs:
                        if holds[hold_id].get("coordinate") != position:
                            errors.append(f"position {position} hold row must identify the exact unresolved coordinate")
                if not _text(item.get("reason")):
                    errors.append(f"position {position} pending disposition requires a case-specific reason")
            elif status == "not_applicable":
                if not _text(item.get("reason")):
                    errors.append(f"position {position} not_applicable requires a physical exclusion reason")
                _refs(item.get("observed_exclusion_fact_ids"), f"position {position} not_applicable", errors)
            else:
                errors.append(f"position {position} status must be candidate, pending or not_applicable")

    # Any candidate already carrying an alpha coordinate must be represented by
    # that exact coordinate in the coverage ledger; credentials cannot bypass STOP.
    if isinstance(positions, dict):
        for claim, row in claims.items():
            credential = row.get("source_credential")
            if not isinstance(credential, dict) or credential.get("kind") != "structure":
                continue
            position = credential.get("position_class")
            if position in POSITION_CLASSES:
                entry = positions.get(position, {})
                if (not isinstance(entry, dict) or entry.get("status") != "candidate"
                        or claim not in entry.get("candidate_claims", [])):
                    errors.append(f"candidate {claim} has an alpha position coordinate absent from the position coverage ledger")
    # A chain is scanned through all four L0 segments only when triggered or unresolved.
    chains = ledger.get("chains")
    if not isinstance(chains, dict) or set(chains) != set(FIVE_CHAINS):
        errors.append("L0 five-chain coverage requires exactly all five chain types with explicit trigger dispositions")
    else:
        for chain in FIVE_CHAINS:
            item = chains.get(chain)
            if not isinstance(item, dict):
                errors.append(f"chain {chain} requires a trigger disposition")
                continue
            trigger = item.get("trigger_status")
            if trigger == "not_indicated":
                if not _text(item.get("reason")):
                    errors.append(f"chain {chain} not_indicated requires a case-specific reason")
                _refs(item.get("basis_fact_ids"), f"chain {chain} not_indicated", errors)
                if item.get("segments") not in (None, {}):
                    errors.append(f"chain {chain} not_indicated must not fabricate segment enumeration")
                continue
            if trigger not in ("triggered", "unknown"):
                errors.append(f"chain {chain} trigger_status must be triggered, unknown or not_indicated")
                continue
            segments = item.get("segments")
            if not isinstance(segments, dict) or set(segments) != set(FOUR_SEGMENTS):
                errors.append(f"chain {chain} requires all four L0 segments; missing or extra segments block")
                continue
            for segment in FOUR_SEGMENTS:
                entry = segments.get(segment)
                coordinate = f"{chain}:{segment}"
                if not isinstance(entry, dict):
                    errors.append(f"chain segment {coordinate} requires an explicit disposition")
                    continue
                status = entry.get("status")
                if status == "candidate":
                    refs = entry.get("candidate_claims")
                    if not isinstance(refs, list) or not refs or any(ref not in claims for ref in refs):
                        errors.append(f"chain segment {coordinate} must reference actual candidate rows")
                    else:
                        for claim in refs:
                            credential = claims[claim].get("source_credential", {})
                            if (not isinstance(credential, dict) or credential.get("kind") != "structure"
                                    or credential.get("five_chain_segment") != coordinate):
                                errors.append(f"chain segment {coordinate} candidate must bind its exact alpha structure coordinate")
                    _refs(entry.get("source_refs"), coordinate, errors)
                elif status == "pending":
                    refs = entry.get("hold_row_ids")
                    if (not isinstance(refs, list) or not refs
                            or any(ref not in holds for ref in refs)):
                        errors.append(f"chain segment {coordinate} pending disposition requires linked falsifiable hold rows")
                    else:
                        for hold_id in refs:
                            if holds[hold_id].get("coordinate") != coordinate:
                                errors.append(f"chain segment {coordinate} hold row must identify the exact unresolved segment")
                    if not _text(entry.get("reason")):
                        errors.append(f"chain segment {coordinate} pending disposition requires a reason")
                else:
                    errors.append(f"chain segment {coordinate} must be candidate or pending; unknown segments cannot be skipped as not_applicable")
            if trigger == "unknown" and not _text(item.get("reason")):
                errors.append(f"chain {chain} unknown trigger requires a reason and remains unresolved")

    if isinstance(chains, dict):
        for claim, row in claims.items():
            credential = row.get("source_credential")
            if not isinstance(credential, dict) or credential.get("kind") != "structure":
                continue
            coordinate = credential.get("five_chain_segment")
            if not _text(coordinate):
                continue
            chain, separator, segment = coordinate.partition(":")
            chain_item = chains.get(chain) if separator else None
            segment_item = chain_item.get("segments", {}).get(segment) if isinstance(chain_item, dict) else None
            if (not isinstance(chain_item, dict) or chain_item.get("trigger_status") not in ("triggered", "unknown")
                    or not isinstance(segment_item, dict) or segment_item.get("status") != "candidate"
                    or claim not in segment_item.get("candidate_claims", [])):
                errors.append(f"candidate {claim} has an alpha chain coordinate absent from the triggered four-segment coverage ledger")

    # L0 §0.9.9 branch STOP gate: if triggered, enumerate every downstream load
    # and reconcile every branch to candidate or evidence-backed exclusion.
    branch_gate = ledger.get("parallel_branch_gate")
    if not isinstance(branch_gate, dict):
        errors.append("L0 parallel-branch STOP gate requires an explicit trigger disposition")
    elif branch_gate.get("trigger_status") == "not_triggered":
        if not _text(branch_gate.get("reason")):
            errors.append("parallel-branch not_triggered requires a case-specific reason")
        _refs(branch_gate.get("basis_fact_ids"), "parallel-branch not_triggered", errors)
        if branch_gate.get("branches") not in (None, []):
            errors.append("parallel-branch list must be empty when the gate is not triggered")
    elif branch_gate.get("trigger_status") == "triggered":
        branches = branch_gate.get("branches")
        if (not _text(branch_gate.get("protected_device"))
                or not _text(branch_gate.get("triggering_action"))
                or not isinstance(branches, list) or not branches):
            errors.append("triggered parallel-branch gate requires the actual protected device, triggering action and complete branch list")
        else:
            branch_ids = []
            reconciled = 0
            for index, branch in enumerate(branches):
                if not isinstance(branch, dict) or not _text(branch.get("branch_id")) or not _text(branch.get("branch_name")):
                    errors.append(f"parallel branch {index} requires branch_id and branch_name")
                    continue
                branch_ids.append(branch["branch_id"])
                _refs(branch.get("basis_fact_ids"), f"parallel branch {branch['branch_id']}", errors)
                engagement = branch.get("action_engagement")
                explains = branch.get("explains_all_symptoms")
                if engagement not in ("yes", "no", "not_applicable") or explains not in ("yes", "no"):
                    errors.append(f"parallel branch {branch['branch_id']} requires a determinate engagement and whole-symptom explanation result")
                    continue
                if engagement == "not_applicable" and not _text(branch.get("not_applicable_reason")):
                    errors.append(f"parallel branch {branch['branch_id']} not_applicable requires a reason")
                if engagement == "yes" and explains == "yes":
                    claim = branch.get("candidate_claim")
                    if claim not in claims:
                        errors.append(f"parallel branch {branch['branch_id']} is action-engaged and explains all symptoms; it must become a main-area candidate row")
                    reconciled += 1
                else:
                    if not _text(branch.get("exclusion_reason")):
                        errors.append(f"parallel branch {branch['branch_id']} excluded from candidates requires a specific reason")
                if branch.get("reconciled") is not True:
                    errors.append(f"parallel branch {branch['branch_id']} must be explicitly reconciled against candidate and reserve rows")
            if len(branch_ids) != len(set(branch_ids)):
                errors.append("parallel branch IDs must be unique")
            if branch_gate.get("enumerated_count") != len(branches) or branch_gate.get("reconciled_count") != len(branches):
                errors.append("parallel branch enumeration n/n must equal the actual branch count and reconciled count")
            if branch_gate.get("qualifying_candidate_count") != reconciled:
                errors.append("parallel branch qualifying candidate count must equal all action-engaged whole-symptom branches")
    else:
        errors.append("parallel-branch trigger_status must be triggered or not_triggered; unresolved trigger must use the information-insufficient exit")

    if errors:
        return {"status": "blocked", "errors": errors, "semantic_verification": "not_proven_by_structural_receipt"}
    return {
        "status": "structurally_complete",
        "positions_covered": len(POSITION_CLASSES),
        "chain_types_accounted": len(FIVE_CHAINS),
        "parallel_branch_gate": branch_gate.get("trigger_status"),
        "hold_row_count": len(holds),
        "semantic_verification": "not_proven_by_structural_receipt",
        "notice": "Coverage receipts prove declared enumeration and traceability only; they do not prove the physical truth of candidate claims or free-text predicates.",
    }
