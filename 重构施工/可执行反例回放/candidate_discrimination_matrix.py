"""LEGACY Engine-side comparison of historical registered candidate predictions.

Do not use this projection for new Knife planning; new planning must use
knife_prediction_derivation.py and knife_discrimination_analysis.py.

This module compares explicit, pre-registered predictions only. It does not
invent predictions from explanation text, choose field actions, or mutate
candidate lifecycle state.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any


IDENTITY_KEYS = ("mechanism_id", "registration_id", "revision_id")


class CandidateDiscriminationError(ValueError):
    pass


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _member_identity(member: dict[str, Any]) -> dict[str, str]:
    return {key: member[key] for key in IDENTITY_KEYS}


def _prediction_rows(candidate: dict[str, Any]) -> list[dict[str, Any]]:
    members = candidate.get("member_registrations")
    if not isinstance(members, list) or not members:
        return []
    rows: list[dict[str, Any]] = []
    for member in members:
        if not isinstance(member, dict):
            continue
        identity = _member_identity(member) if all(_text(member.get(k)) for k in IDENTITY_KEYS) else None
        predictions = member.get("registered_predictions")
        if not isinstance(predictions, list):
            continue
        for prediction in predictions:
            if not isinstance(prediction, dict):
                continue
            required = ("prediction_id", "evidence_layer", "measurement_axis",
                        "expected_outcome", "falsification_condition", "source_ref")
            if not all(_text(prediction.get(key)) for key in required) or identity is None:
                continue
            rows.append({
                "identity": identity,
                "prediction_id": prediction["prediction_id"],
                "evidence_layer": prediction["evidence_layer"],
                "measurement_axis": prediction["measurement_axis"],
                "axis_key": f'{prediction["evidence_layer"]}::{prediction["measurement_axis"]}',
                "expected_outcome": prediction["expected_outcome"],
                "falsification_condition": prediction["falsification_condition"],
                "source_ref": prediction["source_ref"],
            })
    return rows


def build_candidate_discrimination_matrix(
    *,
    candidate_snapshot: dict[str, Any],
    candidate_evidence_matrix: dict[str, Any],
) -> dict[str, Any]:
    """Compare candidate predictions on shared axes and expose evidence gaps."""
    if not isinstance(candidate_snapshot, dict) or not isinstance(candidate_snapshot.get("rows"), list):
        raise CandidateDiscriminationError("candidate snapshot must contain explicit rows")
    if not isinstance(candidate_evidence_matrix, dict):
        raise CandidateDiscriminationError("candidate evidence matrix must be an object")
    snapshot_ref = candidate_snapshot.get("snapshot_id")
    if candidate_evidence_matrix.get("candidate_snapshot_ref") != snapshot_ref:
        raise CandidateDiscriminationError("evidence matrix snapshot reference mismatch")

    evidence_rows = candidate_evidence_matrix.get("candidate_evidence")
    if not isinstance(evidence_rows, list):
        raise CandidateDiscriminationError("candidate evidence rows must be explicit")
    evidence_by_row = {}
    for evidence_row in evidence_rows:
        if not isinstance(evidence_row, dict) or not _text(evidence_row.get("view_row_id")):
            raise CandidateDiscriminationError("candidate evidence row has no stable view_row_id")
        row_id = evidence_row["view_row_id"]
        if row_id in evidence_by_row:
            raise CandidateDiscriminationError("candidate evidence contains duplicate view_row_id")
        evidence_by_row[row_id] = evidence_row
    candidates = []
    seen_candidate_ids = set()
    for index, candidate in enumerate(candidate_snapshot["rows"], 1):
        if not isinstance(candidate, dict) or not _text(candidate.get("view_row_id")):
            raise CandidateDiscriminationError(f"candidate row {index} has no stable view_row_id")
        if candidate["view_row_id"] in seen_candidate_ids:
            raise CandidateDiscriminationError("candidate snapshot contains duplicate view_row_id")
        seen_candidate_ids.add(candidate["view_row_id"])
        predictions = _prediction_rows(candidate)
        members = candidate.get("member_registrations")
        contract_complete = isinstance(members, list) and bool(members)
        if contract_complete:
            for member in members:
                declared = member.get("registered_predictions") if isinstance(member, dict) else None
                if not isinstance(declared, list) or not declared:
                    contract_complete = False
                    break
                required = ("prediction_id", "evidence_layer", "measurement_axis",
                            "expected_outcome", "falsification_condition", "source_ref")
                if any(
                    not isinstance(prediction, dict)
                    or not all(_text(prediction.get(key)) for key in required)
                    for prediction in declared
                ):
                    contract_complete = False
                    break
        if candidate["view_row_id"] not in evidence_by_row:
            raise CandidateDiscriminationError("candidate evidence matrix is missing a candidate row")
        candidates.append({
            "view_row_id": candidate["view_row_id"],
            "row_no": candidate.get("row_no"),
            "explanation_claim": candidate.get("explanation_claim"),
            "composition_type": candidate.get("composition_type"),
            "predictions": predictions,
            "prediction_contract_complete": contract_complete and bool(predictions),
            "evidence_projection": evidence_by_row.get(candidate["view_row_id"]),
        })

    pairwise = []
    for left, right in combinations(candidates, 2):
        left_by_axis: dict[str, list[dict[str, Any]]] = {}
        right_by_axis: dict[str, list[dict[str, Any]]] = {}
        for prediction in left["predictions"]:
            left_by_axis.setdefault(prediction["axis_key"], []).append(prediction)
        for prediction in right["predictions"]:
            right_by_axis.setdefault(prediction["axis_key"], []).append(prediction)
        shared_axes = sorted(set(left_by_axis) & set(right_by_axis))
        differences = []
        for axis in shared_axes:
            left_outcomes = sorted({p["expected_outcome"] for p in left_by_axis[axis]})
            right_outcomes = sorted({p["expected_outcome"] for p in right_by_axis[axis]})
            if left_outcomes != right_outcomes:
                differences.append({
                    "axis_key": axis,
                    "left_candidate_outcomes": left_outcomes,
                    "right_candidate_outcomes": right_outcomes,
                    "left_prediction_refs": [p["source_ref"] for p in left_by_axis[axis]],
                    "right_prediction_refs": [p["source_ref"] for p in right_by_axis[axis]],
                    "discriminates": True,
                })
        missing = []
        if not left["prediction_contract_complete"]:
            missing.append(left["view_row_id"])
        if not right["prediction_contract_complete"]:
            missing.append(right["view_row_id"])
        pairwise.append({
            "left_candidate_ref": left["view_row_id"],
            "right_candidate_ref": right["view_row_id"],
            "shared_prediction_axes": shared_axes,
            "discriminating_axes": differences,
            "pair_status": (
                "不可比较：至少一个候选缺少完整预注册预测"
                if missing else
                "存在可区分预测轴" if differences else
                "当前预注册预测未显示区分轴"
            ),
            "missing_prediction_contracts": missing,
            "formal_candidate_state_changed": False,
        })

    coverage = []
    for candidate in candidates:
        evidence = candidate["evidence_projection"]
        observed = set()
        if isinstance(evidence, dict):
            for member in evidence.get("member_results", []):
                if not isinstance(member, dict):
                    continue
                observed.update(member.get("axis_judgement_counts", {}).keys())
        expected = {p["axis_key"] for p in candidate["predictions"]}
        coverage.append({
            "candidate_ref": candidate["view_row_id"],
            "registered_prediction_axes": sorted(expected),
            "observed_prediction_axes": sorted(expected & observed),
            "uncovered_prediction_axes": sorted(expected - observed),
            "unregistered_observed_axes": sorted(observed - expected),
            "coverage_status": (
                "缺少预注册预测，不能据此规划区分检查" if not candidate["prediction_contract_complete"]
                else "存在未覆盖预测轴" if expected - observed
                else "已覆盖全部预注册预测轴"
            ),
        })

    return {
        "candidate_snapshot_ref": snapshot_ref,
        "case_id": candidate_snapshot.get("case_id"),
        "candidate_count": len(candidates),
        "pairwise_comparisons": pairwise,
        "candidate_axis_coverage": coverage,
        "knife_handoff": {
            "authority": "Engine",
            "purpose": "只提供由预注册预测得出的候选区分目标和证据覆盖缺口",
            "permitted_inputs": [
                "discriminating_axes",
                "uncovered_prediction_axes",
                "prediction_refs",
            ],
            "prohibited": [
                "Knife不得创建或修改registered_predictions",
                "Knife不得判定候选成立/证伪/死亡",
                "Knife不得把本矩阵当作现场测量结果",
                "本矩阵不直接指定带电、拆线或其他现场动作",
            ],
        },
        "formal_state_changed": False,
        "legacy_interface": True,
        "planning_authority": "deprecated_for_new_knife_plans",
        "limitations": [
            "only explicit registered_predictions are compared; explanation_claim text is never parsed into predictions",
            "different expected_outcome labels are a declared semantic distinction, not proof that a safe physical test exists",
            "no action selection, risk assessment, candidate scoring, promotion or demotion occurs here",
            "jointly_required predictions remain member-scoped; this matrix does not prove the AND causal relation",
        ],
    }
