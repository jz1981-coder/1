"""Knife-owned physical prediction comparison.

Comparisons require the same structured measurement context. Natural-language
text differences are never treated as physical discrimination.
"""
from __future__ import annotations
from itertools import combinations
from typing import Any
import json

class KnifeDiscriminationError(ValueError):
    pass

def _canon(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def analyze_knife_discrimination(prediction_set: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(prediction_set, dict) or prediction_set.get("contract_status") != "structurally_valid":
        raise KnifeDiscriminationError("structurally validated Knife prediction set required")
    rows = prediction_set.get("knife_predictions")
    if not isinstance(rows, list):
        raise KnifeDiscriminationError("knife_predictions must be explicit")
    grouped: dict[str, list[dict[str, Any]]] = {}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("identity_snapshot"), dict):
            raise KnifeDiscriminationError("malformed prediction row")
        pid = row.get("knife_prediction_id")
        if not isinstance(pid, str) or not pid or pid in seen:
            raise KnifeDiscriminationError("prediction IDs must be unique")
        seen.add(pid)
        grouped.setdefault(row["candidate_ref"], []).append(row)
    candidate_refs = prediction_set.get("candidate_refs")
    if not isinstance(candidate_refs, list) or len(candidate_refs) != len(set(candidate_refs)):
        raise KnifeDiscriminationError("candidate_refs must be an explicit unique list")
    comparisons = []
    for left_ref, right_ref in combinations(sorted(candidate_refs), 2):
        diffs, comparable = [], []
        if not grouped.get(left_ref) or not grouped.get(right_ref):
            comparisons.append({
                "left_candidate_ref": left_ref, "right_candidate_ref": right_ref,
                "comparable_axis_refs": [], "discriminating_axes": [],
                "status": "blocked_missing_prediction",
                "formal_candidate_state_changed": False,
            })
            continue
        for left in grouped[left_ref]:
            for right in grouped[right_ref]:
                # Same measurement context is mandatory. Knowledge source and prose
                # are deliberately excluded from the comparability key.
                context_keys = ("axis_semantics_key", "observation_target",
                                "physical_quantity", "measurement_point_or_node",
                                "trigger_window", "machine_state", "coverage_requirement",
                                "measurement_method_constraints")
                if any(left.get(k) != right.get(k) for k in context_keys):
                    continue
                comparable.append(left["axis_semantics_key"])
                ls, rs = left["expected_outcome_signature"], right["expected_outcome_signature"]
                if _canon(ls) != _canon(rs):
                    diffs.append({
                        "axis_semantics_key": left["axis_semantics_key"],
                        "left_prediction_id": left["knife_prediction_id"],
                        "right_prediction_id": right["knife_prediction_id"],
                        "left_expected_signature": ls,
                        "right_expected_signature": rs,
                        "physically_distinct_signature": True,
                    })
        status = "discriminating" if diffs else ("non_discriminating" if comparable else "not_comparable")
        comparisons.append({
            "left_candidate_ref": left_ref, "right_candidate_ref": right_ref,
            "comparable_axis_refs": sorted(set(comparable)),
            "discriminating_axes": diffs, "status": status,
            "formal_candidate_state_changed": False,
        })
    return {
        "case_id": prediction_set["case_id"],
        "state_packet_ref": prediction_set["state_packet_ref"],
        "candidate_snapshot_ref": prediction_set["candidate_snapshot_ref"],
        "pairwise_comparisons": comparisons,
        "uncovered_candidate_members": prediction_set.get("uncovered_candidate_members", []),
        "knife_prediction_set_digest": prediction_set.get("prediction_set_digest"),
        "authority": "Knife",
        "formal_candidate_state_mutated": False,
        "physical_validity_status": "not_assessed_by_structural_comparison",
    }
