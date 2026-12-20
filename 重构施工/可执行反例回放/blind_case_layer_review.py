"""Post-reveal, assessor-authored three-layer blind-case review validator.

This is an evaluation artifact validator, not a runtime diagnostic rule,
model prompt, or automatic truth scorer. It derives whether a case is a
full-root-cause hit only when all three independently evidenced layers hit.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
from typing import Any

LAYER_IDS = ("direction", "fault_chain", "origin_factor")
LAYER_STATUSES = {"hit", "partial", "miss", "unassessed"}
REVIEW_METHODS = {
    "post_reveal_assistant_review",
    "post_reveal_manual_review",
    "independent_adjudicator_review",
}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _refs(value: Any) -> bool:
    return (
        isinstance(value, list) and
        all(_text(item) for item in value) and
        len(value) == len(set(value))
    )


def _aware_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def validate_layer_review(review: Any) -> tuple[list[str], dict[str, Any] | None]:
    """Validate a post-reveal assessment and derive its three-layer result.

    The reviewer supplies statuses and source anchors. This function validates
    their shape and derives an aggregate label; it cannot verify that a source
    actually supports the assessor's interpretation.
    """
    errors: list[str] = []
    if not isinstance(review, dict):
        return ["review must be a JSON object"], None

    if review.get("review_version") != "blind_case_layer_review_v0.1":
        errors.append("review_version must be blind_case_layer_review_v0.1")
    for field in ("case_id", "sealed_artifact_ref", "answer_artifact_ref", "assessor_id"):
        if not _text(review.get(field)):
            errors.append(f"{field} must be non-empty text")
    if review.get("answer_disclosed_after_seal") is not True:
        errors.append("answer_disclosed_after_seal must be true")
    if review.get("review_method") not in REVIEW_METHODS:
        errors.append("review_method must identify the post-reveal assessor type")
    if not _aware_timestamp(review.get("reviewed_at")):
        errors.append("reviewed_at must include an explicit UTC offset")

    layers = review.get("layers")
    if not isinstance(layers, dict):
        errors.append("layers must be an object")
        return errors, None
    if set(layers) != set(LAYER_IDS):
        errors.append(
            "layers must contain exactly direction, fault_chain, and origin_factor"
        )

    statuses: dict[str, str] = {}
    for layer_id in LAYER_IDS:
        layer = layers.get(layer_id)
        if not isinstance(layer, dict):
            errors.append(f"layers.{layer_id} must be an object")
            continue
        status = layer.get("status")
        if status not in LAYER_STATUSES:
            errors.append(f"layers.{layer_id}.status must be hit/partial/miss/unassessed")
            continue
        statuses[layer_id] = status
        seal_refs = layer.get("seal_support_refs", [])
        answer_refs = layer.get("answer_target_refs", [])
        if not _refs(seal_refs):
            errors.append(f"layers.{layer_id}.seal_support_refs must be a unique list of text refs")
            seal_refs = []
        if not _refs(answer_refs):
            errors.append(f"layers.{layer_id}.answer_target_refs must be a unique list of text refs")
            answer_refs = []
        reason = layer.get("reason")
        if not _text(reason):
            errors.append(f"layers.{layer_id}.reason must explain the assessment")

        if status == "hit":
            if not seal_refs:
                errors.append(f"layers.{layer_id}: hit requires explicit sealed-text support refs")
            if not answer_refs:
                errors.append(f"layers.{layer_id}: hit requires explicit answer-target refs")
        elif status == "partial":
            if not seal_refs or not answer_refs:
                errors.append(f"layers.{layer_id}: partial requires both seal and answer refs")
            if not _text(layer.get("gap")):
                errors.append(f"layers.{layer_id}: partial requires a concrete gap description")
        elif status == "miss":
            if not answer_refs:
                errors.append(f"layers.{layer_id}: miss requires answer-target refs")
            if seal_refs:
                errors.append(
                    f"layers.{layer_id}: miss cannot claim sealed-text support refs; use partial if partly covered"
                )
        elif status == "unassessed":
            if not _text(layer.get("unassessed_reason")):
                errors.append(f"layers.{layer_id}: unassessed requires unassessed_reason")

    # Invalid layer evidence must never produce an aggregate hit/miss label.
    # The caller may fix the review record, but cannot consume a partial summary
    # from a record that failed structural validation.
    if errors:
        return errors, None

    # The aggregate is derived from the three statuses, never accepted from
    # model/reviewer-supplied summary fields.
    if len(statuses) != len(LAYER_IDS):
        return errors, None
    if "unassessed" in statuses.values():
        aggregate = "review_incomplete"
    elif all(statuses[layer] == "hit" for layer in LAYER_IDS):
        aggregate = "root_cause_full_hit"
    elif any(statuses[layer] in ("hit", "partial") for layer in LAYER_IDS):
        aggregate = "partial_hit"
    else:
        aggregate = "miss"

    result = {
        "case_id": review.get("case_id"),
        "layer_statuses": statuses,
        "overall_result": aggregate,
        "root_cause_full_hit": aggregate == "root_cause_full_hit",
        "semantic_truth": "assessor_reviewed_not_machine_verified",
    }
    return errors, result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", help="post-reveal three-layer review JSON file")
    args = parser.parse_args()
    try:
        review = json.loads(Path(args.review).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("BLIND_CASE_LAYER_REVIEW_INVALID")
        print(f"- cannot read review JSON: {exc}")
        return 1

    errors, result = validate_layer_review(review)
    if errors:
        print("BLIND_CASE_LAYER_REVIEW_INVALID")
        for error in errors:
            print(f"- {error}")
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
