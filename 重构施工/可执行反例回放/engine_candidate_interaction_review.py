"""Engine-owned candidate interaction review contract.

The review makes relationships between main single-mechanism candidates explicit.
It does not infer that two co-occurring candidates are jointly required: the
Engine must provide a traceable rationale and, for an AND row, a corresponding
joint candidate row with the exact member set.
"""
from __future__ import annotations

from itertools import combinations
import hashlib
import json
from typing import Any

RELATIONS = {"independent", "alternative", "jointly_required", "unknown"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_candidate_interaction_review(
    candidate_rows: Any,
    interaction_review: Any,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(candidate_rows, list):
        return ["candidate_rows must be a list for interaction review"]
    if not isinstance(interaction_review, dict):
        return ["interaction_review must be an explicit object"]

    main_single: dict[str, dict[str, Any]] = {}
    joint_rows: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(candidate_rows):
        if not isinstance(row, dict):
            continue
        row_id = row.get("candidate_row_id")
        if row.get("seat") != "main":
            continue
        composition = row.get("composition_type")
        if composition == "single_mechanism":
            if not _text(row_id):
                errors.append(f"candidate_rows[{index}]: single mechanism row needs candidate_row_id")
                continue
            members = row.get("member_registrations")
            if not isinstance(members, list) or len(members) != 1 or not isinstance(members[0], dict):
                errors.append(f"{row_id}: single_mechanism must contain exactly one member registration")
                continue
            registration_id = members[0].get("registration_id")
            mechanism_id = members[0].get("mechanism_id")
            if not _text(registration_id) or not _text(mechanism_id):
                errors.append(f"{row_id}: single member mechanism/registration identity is incomplete")
                continue
            if row_id in main_single:
                errors.append(f"duplicate main single-mechanism candidate_row_id: {row_id}")
            main_single[row_id] = row
        elif composition == "jointly_required":
            if not _text(row_id):
                errors.append(f"candidate_rows[{index}]: jointly_required row needs candidate_row_id")
                continue
            if row_id in joint_rows:
                errors.append(f"duplicate jointly_required candidate_row_id: {row_id}")
            joint_rows[row_id] = row
        else:
            errors.append(f"{row_id or index}: composition_type must be single_mechanism or jointly_required")

    review_id = interaction_review.get("review_id")
    if not _text(review_id):
        errors.append("interaction_review.review_id is required")
    scope = interaction_review.get("scope_candidate_row_ids")
    expected_scope = sorted(main_single)
    if not isinstance(scope, list) or scope != expected_scope:
        errors.append(
            "interaction_review.scope_candidate_row_ids must exactly enumerate sorted main single-mechanism rows"
        )

    pair_reviews = interaction_review.get("pair_reviews")
    if not isinstance(pair_reviews, list):
        errors.append("interaction_review.pair_reviews must be an explicit list")
        pair_reviews = []
    expected_pairs = {
        tuple(sorted(pair))
        for pair in combinations(expected_scope, 2)
    }
    observed_pairs: dict[tuple[str, str], dict[str, Any]] = {}
    joint_references: dict[str, set[tuple[str, str]]] = {}
    for index, item in enumerate(pair_reviews):
        prefix = f"interaction_review.pair_reviews[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        pair = item.get("candidate_row_ids")
        if (not isinstance(pair, list) or len(pair) != 2
                or any(not _text(x) for x in pair)
                or pair != sorted(set(pair))):
            errors.append(f"{prefix}.candidate_row_ids must be two sorted unique row IDs")
            continue
        pair_key = tuple(pair)
        if pair_key not in expected_pairs:
            errors.append(f"{prefix} references a pair outside the main single-mechanism scope")
        if pair_key in observed_pairs:
            errors.append(f"{prefix} duplicates candidate pair {pair_key}")
            continue
        observed_pairs[pair_key] = item
        relation = item.get("relation")
        if relation not in RELATIONS:
            errors.append(f"{prefix}.relation must be one of {sorted(RELATIONS)}")
        if not _text(item.get("rationale")):
            errors.append(f"{prefix}.rationale is required")
        basis_refs = item.get("basis_refs")
        if (not isinstance(basis_refs, list) or not basis_refs
                or any(not _text(x) for x in basis_refs)
                or len(basis_refs) != len(set(basis_refs))):
            errors.append(f"{prefix}.basis_refs must be non-empty unique references")
        if relation == "jointly_required":
            joint_id = item.get("joint_candidate_row_id")
            if not _text(joint_id) or joint_id not in joint_rows:
                errors.append(f"{prefix}: jointly_required pair must reference an existing joint candidate row")
            else:
                joint_references.setdefault(joint_id, set()).add(pair_key)
                joint = joint_rows[joint_id]
                joint_members = joint.get("member_registrations")
                source_members = [
                    main_single[row_id]["member_registrations"][0]
                    for row_id in pair_key if row_id in main_single
                ]
                joint_registration_ids = {
                    member.get("registration_id") for member in joint_members
                    if isinstance(member, dict)
                } if isinstance(joint_members, list) else set()
                source_registration_ids = {
                    member.get("registration_id") for member in source_members
                }
                if not source_registration_ids.issubset(joint_registration_ids):
                    errors.append(
                        f"{prefix}: joint candidate does not contain both reviewed pair members"
                    )
        elif item.get("joint_candidate_row_id") not in (None, ""):
            errors.append(f"{prefix}: non-joint relation cannot reference a joint candidate row")

    missing_pairs = sorted(expected_pairs - set(observed_pairs))
    extra_pairs = sorted(set(observed_pairs) - expected_pairs)
    if missing_pairs:
        errors.append(f"interaction review omits main candidate pairs: {missing_pairs}")
    if extra_pairs:
        errors.append(f"interaction review contains out-of-scope pairs: {extra_pairs}")

    if len(expected_scope) < 2 and not _text(interaction_review.get("empty_reason")):
        errors.append("interaction review with fewer than two single candidates requires empty_reason")

    for joint_id, joint in joint_rows.items():
        members = joint.get("member_registrations")
        if not isinstance(members, list) or len(members) < 2:
            errors.append(f"{joint_id}: jointly_required row needs at least two member registrations")
            continue
        member_ids = {
            member.get("registration_id") for member in members if isinstance(member, dict)
        }
        source_rows = sorted(
            row_id for row_id, row in main_single.items()
            if row["member_registrations"][0].get("registration_id") in member_ids
        )
        source_member_ids = {
            main_single[row_id]["member_registrations"][0].get("registration_id")
            for row_id in source_rows
        }
        if source_member_ids != member_ids or len(source_rows) < 2:
            errors.append(
                f"{joint_id}: joint members must map exactly to at least two main single-mechanism rows"
            )
            continue
        expected_group_pairs = {
            tuple(sorted(pair)) for pair in combinations(source_rows, 2)
        }
        actual_group_pairs = joint_references.get(joint_id, set())
        if actual_group_pairs != expected_group_pairs:
            errors.append(
                f"{joint_id}: every pair in the joint member group must be reviewed as jointly_required "
                f"(missing={sorted(expected_group_pairs-actual_group_pairs)}, "
                f"extra={sorted(actual_group_pairs-expected_group_pairs)})"
            )
        explanation = joint.get("joint_explanation")
        if not isinstance(explanation, dict) or explanation.get("joint_relation") != "AND":
            errors.append(f"{joint_id}: jointly_required row needs an explicit AND joint_explanation")

    referenced_joint_ids = set(joint_references)
    for joint_id in joint_rows:
        if joint_id not in referenced_joint_ids:
            errors.append(f"{joint_id}: joint candidate row has no supporting pair-review references")

    return errors


def build_candidate_interaction_review_event(
    *,
    cycle_id: str,
    candidate_pool_ref: str,
    interaction_review_ref: str,
    candidate_rows: list[dict[str, Any]],
    interaction_review: dict[str, Any],
) -> dict[str, Any]:
    """Build a digest-bound Engine event only after the pair-review contract passes."""
    for field, value in (
        ("cycle_id", cycle_id),
        ("candidate_pool_ref", candidate_pool_ref),
        ("interaction_review_ref", interaction_review_ref),
    ):
        if not _text(value):
            raise ValueError(f"{field} is required")
    errors = validate_candidate_interaction_review(candidate_rows, interaction_review)
    if errors:
        raise ValueError("candidate interaction review rejected: " + "; ".join(errors))
    canonical = json.dumps(
        {"candidate_rows": candidate_rows, "interaction_review": interaction_review},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    joint_ids = sorted({
        item["joint_candidate_row_id"]
        for item in interaction_review["pair_reviews"]
        if item.get("relation") == "jointly_required"
    })
    return {
        "actor_module": "engine",
        "event_type": "candidate_interaction_reviewed",
        "payload": {
            "cycle_id": cycle_id,
            "candidate_pool_ref": candidate_pool_ref,
            "interaction_review_ref": interaction_review_ref,
            "interaction_review_digest": digest,
            "reviewed_candidate_row_ids": list(interaction_review["scope_candidate_row_ids"]),
            "pair_review_count": len(interaction_review["pair_reviews"]),
            "joint_candidate_row_ids": joint_ids,
            "contract_status": "verified",
            "semantic_status": "not_assessed",
        },
    }
