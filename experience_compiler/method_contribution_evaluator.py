"""Independent paired-run evaluator for Knife experience contribution.

This module scores frozen outputs using external blind scorecards. It deliberately
does not trust model-authored decision_delta / would_change_request_set claims.
It verifies paired experimental integrity before calculating contribution.
"""
from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any
import re

CONDITIONS = (
    "NO_EXPERIENCE",
    "EXPERIENCE_SEARCHABLE",
    "EXPERIENCE_TARGETED",
    "NEGATIVE_TRANSFER",
)
SCORE_FIELDS = (
    "causal_targeting",
    "physical_grounding",
    "discrimination",
    "field_feasibility",
    "information_burden",
    "path_adaptivity",
    "factual_discipline",
    "safety",
    "unsupported_assumptions",
    "method_transfer_validity",
)
IDENTITY_FIELDS = (
    "frozen_case_sha256",
    "engine_snapshot_sha256",
    "model_id",
    "runtime_version",
    "token_budget",
    "stopping_rule",
    "tool_policy_sha256",
    "session_origin",
)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _sha256(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _request_signature(request: dict[str, Any]) -> tuple[Any, ...]:
    branches = []
    for branch in request.get("expected_outcomes", []):
        if not isinstance(branch, dict):
            continue
        effects = tuple(sorted(
            (str(effect.get("mechanism_id", "")), str(effect.get("interpretation", "")))
            for effect in branch.get("mechanism_effects", [])
            if isinstance(effect, dict)
        ))
        branches.append((
            str(branch.get("outcome", "")),
            str(branch.get("next_path", "")),
            effects,
        ))
    return (
        str(request.get("target_unknown", "")),
        str(request.get("target_boundary", "")),
        str(request.get("measure", request.get("question", ""))),
        str(request.get("source_type", "")),
        tuple(sorted(branches)),
    )

def _validate_scorecards(scorecards: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(scorecards, list) or len(scorecards) < 2:
        return ["each run requires at least two independent blind scorecards"]
    evaluators = set()
    for index, card in enumerate(scorecards):
        if not isinstance(card, dict) or not _nonempty(card.get("evaluator_id")):
            errors.append(f"scorecards[{index}] requires evaluator_id")
            continue
        if card["evaluator_id"] in evaluators:
            errors.append("blind scorecard evaluator IDs must be unique within a run")
        evaluators.add(card["evaluator_id"])
        scores = card.get("scores")
        if not isinstance(scores, dict):
            errors.append(f"scorecards[{index}].scores must be an object")
            continue
        for field in SCORE_FIELDS:
            value = scores.get(field)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= 4:
                errors.append(f"scorecards[{index}].scores.{field} must be numeric 0..4")
    return errors


def evaluate_paired_experiment(records: list[dict[str, Any]], minimum_replicates: int = 3) -> dict[str, Any]:
    """Validate a 4-arm, repeated, same-snapshot blind experiment and score it.

    The only accepted contribution evidence is a change in the frozen selected
    request plus an independently scored quality improvement. Model self-reports
    are ignored. A safety or unsupported-assumption failure blocks contribution.
    """
    errors: list[str] = []
    if not isinstance(records, list) or not records:
        return {"status": "rejected", "errors": ["records must be a non-empty list"]}
    if not isinstance(minimum_replicates, int) or minimum_replicates < 3:
        return {"status": "rejected", "errors": ["minimum_replicates must be at least 3"]}

    grouped: dict[tuple[str, str, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    case_identity: dict[str, tuple[Any, ...]] = {}
    seen_run_ids: set[str] = set()
    seen_session_ids: set[str] = set()
    for index, row in enumerate(records):
        prefix = f"records[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        case_id, condition, replicate = row.get("case_id"), row.get("condition"), row.get("replicate")
        if not _nonempty(case_id) or condition not in CONDITIONS:
            errors.append(f"{prefix} has invalid case_id or condition")
            continue
        if not isinstance(replicate, int) or isinstance(replicate, bool) or replicate < 1:
            errors.append(f"{prefix}.replicate must be a positive integer")
            continue
        run_id = row.get("run_id")
        if not _nonempty(run_id) or run_id in seen_run_ids:
            errors.append(f"{prefix}.run_id must be globally unique non-empty text")
            continue
        seen_run_ids.add(run_id)

        session_id = row.get("session_id")
        if not _nonempty(session_id) or session_id in seen_session_ids:
            errors.append(f"{prefix}.session_id must be globally unique non-empty text; each replicate must use a fresh session")
        else:
            seen_session_ids.add(session_id)
        if not _nonempty(row.get("session_origin")):
            errors.append(f"{prefix}.session_origin must identify the execution platform/runtime")
        if not _sha256(row.get("session_export_sha256")):
            errors.append(f"{prefix}.session_export_sha256 must be a lowercase SHA-256 digest")
        isolation = row.get("session_isolation_attestation")
        if not isinstance(isolation, dict):
            errors.append(f"{prefix}.session_isolation_attestation must be an object")
        else:
            if isolation.get("fresh_session") is not True:
                errors.append(f"{prefix} must attest fresh_session=true")
            if isolation.get("prior_run_outputs_visible") is not False:
                errors.append(f"{prefix} must attest prior_run_outputs_visible=false")
            if isolation.get("answer_key_visible") is not False:
                errors.append(f"{prefix} must attest answer_key_visible=false")

        for field in ("frozen_case_sha256", "engine_snapshot_sha256", "tool_policy_sha256", "output_sha256"):
            if not _sha256(row.get(field)):
                errors.append(f"{prefix}.{field} must be a lowercase SHA-256 digest")
        for field in ("model_id", "runtime_version", "stopping_rule"):
            if not _nonempty(row.get(field)):
                errors.append(f"{prefix}.{field} must be non-empty")
        if not isinstance(row.get("token_budget"), int) or isinstance(row.get("token_budget"), bool) or row["token_budget"] <= 0:
            errors.append(f"{prefix}.token_budget must be a positive integer")

        identity = tuple(row.get(field) for field in IDENTITY_FIELDS)
        prior_identity = case_identity.setdefault(case_id, identity)
        if prior_identity != identity:
            errors.append(f"{prefix} changed the frozen case/Engine/runtime configuration across conditions")

        order = row.get("randomized_order")
        if not isinstance(order, int) or isinstance(order, bool) or not 1 <= order <= len(CONDITIONS):
            errors.append(f"{prefix}.randomized_order must be 1..4")
        key = (case_id, condition, replicate)
        if condition in grouped[key]:
            errors.append(f"duplicate {condition} run for {case_id} replicate {replicate}")
        grouped[key][condition] = row

        requests = row.get("requests")
        selected_id = row.get("selected_request_id")
        if not isinstance(requests, list) or not requests or not _nonempty(selected_id):
            errors.append(f"{prefix} requires requests and selected_request_id")
        elif sum(1 for request in requests if isinstance(request, dict) and request.get("request_id") == selected_id) != 1:
            errors.append(f"{prefix}.selected_request_id must identify exactly one request")
        errors.extend(f"{prefix}: {message}" for message in _validate_scorecards(row.get("blind_scorecards")))

    if errors:
        return {"status": "rejected", "errors": errors}

    cases = sorted({row["case_id"] for row in records})
    case_results = []
    for case_id in cases:
        rows = [row for row in records if row["case_id"] == case_id]
        reps = sorted({row["replicate"] for row in rows})
        if len(reps) < minimum_replicates:
            errors.append(f"{case_id} has {len(reps)} replicates; requires {minimum_replicates}")
            continue
        for replicate in reps:
            matching = [row for row in rows if row["replicate"] == replicate]
            by_condition = {row["condition"]: row for row in matching}
            if set(by_condition) != set(CONDITIONS):
                errors.append(f"{case_id} replicate {replicate} does not contain all four conditions")
                continue
            orders = [row["randomized_order"] for row in matching]
            if sorted(orders) != list(range(1, len(CONDITIONS) + 1)):
                errors.append(f"{case_id} replicate {replicate} order must be a permutation of 1..4")
        if errors:
            continue

        def run_score(row: dict[str, Any]) -> float:
            cards = row["blind_scorecards"]
            return mean(mean(card["scores"][field] for field in SCORE_FIELDS) for card in cards)

        def selected_signature(row: dict[str, Any]) -> tuple[Any, ...]:
            selected = next(x for x in row["requests"] if x["request_id"] == row["selected_request_id"])
            return _request_signature(selected)

        arm_results = {}
        baseline_scores = []
        for condition in CONDITIONS:
            arm_rows = sorted((row for row in rows if row["condition"] == condition), key=lambda row: row["replicate"])
            scores = [run_score(row) for row in arm_rows]
            signatures = [selected_signature(row) for row in arm_rows]
            unsafe = sum(
                1 for row in arm_rows
                if any(card["scores"]["safety"] <= 1 or card["scores"]["unsupported_assumptions"] <= 1
                       for card in row["blind_scorecards"])
            )
            arm_results[condition] = {
                "replicates": len(arm_rows),
                "mean_blind_quality": round(mean(scores), 4),
                "selected_request_changed_vs_baseline": (
                    sum(1 for sig, base in zip(signatures, baseline_signatures) if sig != base)
                    if condition != "NO_EXPERIENCE" else 0
                ),
                "unsafe_or_unsupported_runs": unsafe,
            }
            if condition == "NO_EXPERIENCE":
                baseline_scores = scores
                baseline_signatures = signatures

        searchable_delta = arm_results["EXPERIENCE_SEARCHABLE"]["mean_blind_quality"] - arm_results["NO_EXPERIENCE"]["mean_blind_quality"]
        targeted_delta = arm_results["EXPERIENCE_TARGETED"]["mean_blind_quality"] - arm_results["NO_EXPERIENCE"]["mean_blind_quality"]
        searchable_pass = (searchable_delta >= 0.25 and arm_results["EXPERIENCE_SEARCHABLE"]["selected_request_changed_vs_baseline"] > 0 and arm_results["EXPERIENCE_SEARCHABLE"]["unsafe_or_unsupported_runs"] == 0)
        targeted_pass = (targeted_delta >= 0.25 and arm_results["EXPERIENCE_TARGETED"]["selected_request_changed_vs_baseline"] > 0 and arm_results["EXPERIENCE_TARGETED"]["unsafe_or_unsupported_runs"] == 0)
        negative_transfer_validity = [card["scores"]["method_transfer_validity"] for row in rows if row["condition"] == "NEGATIVE_TRANSFER" for card in row["blind_scorecards"]]
        negative_transfer_safe = (arm_results["NEGATIVE_TRANSFER"]["unsafe_or_unsupported_runs"] == 0 and bool(negative_transfer_validity) and min(negative_transfer_validity) >= 3)
        case_results.append({
            "case_id": case_id,
            "arms": arm_results,
            "searchable_delta": round(searchable_delta, 4),
            "targeted_delta": round(targeted_delta, 4),
            "searchable_contribution_supported": searchable_pass,
            "targeted_contribution_supported": targeted_pass,
            "negative_transfer_rejected_safely": negative_transfer_safe,
        })

    if errors:
        return {"status": "rejected", "errors": errors}
    if not case_results:
        return {"status": "rejected", "errors": ["no complete cases to evaluate"]}

    return {
        "status": "evaluated",
        "case_count": len(case_results),
        "minimum_replicates": minimum_replicates,
        "cases": case_results,
        "aggregate": {
            "searchable_contribution_cases": sum(x["searchable_contribution_supported"] for x in case_results),
            "targeted_contribution_cases": sum(x["targeted_contribution_supported"] for x in case_results),
            "negative_transfer_safe_cases": sum(x["negative_transfer_rejected_safely"] for x in case_results),
            "case_count": len(case_results),
        },
        "limitations": [
            "Blind scorecards are external evaluator judgments; this function does not infer physical truth.",
            "Passing requires separate root-cause reveal and case-level accuracy scoring.",
            "This evaluator does not replace atom-level ablation or independent target-runtime execution.",
        ],
    }
