"""Candidate-level evidence projection.

This module maps immutable Engine mechanism judgements back onto the members
of an existing candidate-view snapshot. It is a projection only: it never
changes candidate rows, scores, registration states, or lifecycle status.
"""
from __future__ import annotations

from typing import Any


IDENTITY_KEYS = ("mechanism_id", "registration_id", "revision_id")
VALID_JUDGEMENTS = {"成立", "证伪", "待核"}


class CandidateEvidenceMatrixError(ValueError):
    pass


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _same_identity(left: Any, right: Any) -> bool:
    return (
        isinstance(left, dict) and isinstance(right, dict)
        and all(_text(left.get(key)) and left.get(key) == right.get(key)
                for key in IDENTITY_KEYS)
    )


def build_candidate_evidence_matrix(
    *,
    candidate_snapshot: dict[str, Any],
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Project observation judgements onto exact candidate member identities.

    A judgement is included only if its review event resolves and contains one
    O-matrix row for the exact member and reading. A single observation-level
    证伪 is never treated as formal registration death.
    """
    if not isinstance(candidate_snapshot, dict):
        raise CandidateEvidenceMatrixError("candidate snapshot must be an object")
    rows = candidate_snapshot.get("rows")
    if not isinstance(rows, list):
        raise CandidateEvidenceMatrixError("candidate snapshot rows must be an explicit list")
    if not isinstance(events, list):
        raise CandidateEvidenceMatrixError("events must be a list")

    event_by_id = {
        event.get("event_id"): event for event in events
        if isinstance(event, dict) and _text(event.get("event_id"))
    }
    judgements_by_identity: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for event in events:
        if not isinstance(event, dict) or event.get("event_type") != "mechanism_evidence_judged":
            continue
        payload = event.get("payload", {})
        identity = tuple(payload.get(key) for key in IDENTITY_KEYS)
        if not all(_text(value) for value in identity):
            continue
        if payload.get("judgement") not in VALID_JUDGEMENTS:
            continue
        review = event_by_id.get(payload.get("o_matrix_review_event_id"))
        if review is None or review.get("event_type") != "reading_effectiveness_reviewed":
            continue
        review_payload = review.get("payload", {})
        if review_payload.get("cycle_id") != payload.get("cycle_id"):
            continue
        matched_rows = [
            row for row in review_payload.get("o_matrix_rows", [])
            if isinstance(row, dict)
            and row.get("reading_ref") == payload.get("reading_ref")
            and row.get("mechanism_ref") in {payload.get("mechanism_id"), payload.get("registration_id")}
        ]
        if len(matched_rows) != 1:
            continue
        row = matched_rows[0]
        if not _text(row.get("evidence_layer")) or not _text(row.get("measurement_axis")):
            continue
        ledger = event_by_id.get(payload.get("ledger_event_id"))
        if ledger is None or ledger.get("event_type") != "ledger_append":
            continue
        ledger_payload = ledger.get("payload", {})
        raw_observations = ledger_payload.get("raw_observations")
        raw_matches = [
            item for item in raw_observations
            if isinstance(item, dict) and item.get("reading_ref") == payload.get("reading_ref")
        ] if isinstance(raw_observations, list) else []
        if len(raw_matches) != 1:
            continue
        if (ledger_payload.get("action_id") is None
                or ledger_payload.get("action_id") != row.get("action_id", ledger_payload.get("action_id"))):
            # O-matrix rows in older streams may not carry action_id. In that
            # case the judgement's ledger provenance remains the binding.
            continue
        key = identity
        judgements_by_identity.setdefault(key, []).append({
            "judgement": payload["judgement"],
            "reading_ref": payload["reading_ref"],
            "judgement_event_id": event.get("event_id"),
            "ledger_event_id": payload["ledger_event_id"],
            "o_matrix_review_event_id": payload["o_matrix_review_event_id"],
            "cycle_id": payload["cycle_id"],
            "evidence_layer": row["evidence_layer"],
            "measurement_axis": row["measurement_axis"],
            "axis_key": f'{row["evidence_layer"]}::{row["measurement_axis"]}',
            "effectiveness_grade": row.get("effectiveness_grade"),
        })

    aggregate_by_identity: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for event in events:
        if not isinstance(event, dict) or event.get("event_type") != "mechanism_evidence_aggregated":
            continue
        payload = event.get("payload", {})
        key = tuple(payload.get(field) for field in IDENTITY_KEYS)
        if all(_text(value) for value in key):
            aggregate_by_identity.setdefault(key, []).append({
                "event_id": event.get("event_id"),
                "threshold_met": payload.get("death_confirmation_threshold_met") is True,
                "judgement": payload.get("judgement"),
                "policy_ref": payload.get("policy_ref"),
                "required_axes": payload.get("required_axes", []),
            })

    candidate_results = []
    for row_index, candidate in enumerate(rows, 1):
        if not isinstance(candidate, dict):
            raise CandidateEvidenceMatrixError(f"candidate row {row_index} must be an object")
        members = candidate.get("member_registrations")
        if not isinstance(members, list) or not members:
            raise CandidateEvidenceMatrixError(f"candidate row {row_index} has no member_registrations")
        member_results = []
        terminal_member_gate = False
        for member in members:
            if not isinstance(member, dict) or not all(_text(member.get(k)) for k in IDENTITY_KEYS):
                raise CandidateEvidenceMatrixError(f"candidate row {row_index} has incomplete member identity")
            key = tuple(member[k] for k in IDENTITY_KEYS)
            observations = judgements_by_identity.get(key, [])
            aggregates = aggregate_by_identity.get(key, [])
            death_confirmed = any(item["threshold_met"] for item in aggregates)
            terminal_member_gate = terminal_member_gate or death_confirmed
            by_axis: dict[str, dict[str, int]] = {}
            for item in observations:
                axis = by_axis.setdefault(item["axis_key"], {"成立": 0, "证伪": 0, "待核": 0})
                axis[item["judgement"]] += 1
            member_results.append({
                "identity": {k: member[k] for k in IDENTITY_KEYS},
                "observation_count": len(observations),
                "axis_judgement_counts": by_axis,
                "observations": observations,
                "death_confirmation_threshold_met": death_confirmed,
                "aggregate_refs": [item["event_id"] for item in aggregates],
                "member_status": (
                    "达到正式证伪门槛，需重建候选关系" if death_confirmed
                    else "存在证伪线索但未达到正式门槛" if any(x["judgement"] == "证伪" for x in observations)
                    else "存在成立线索" if any(x["judgement"] == "成立" for x in observations)
                    else "证据待补"
                ),
            })
        composition = candidate.get("composition_type")
        if composition not in {"single_mechanism", "jointly_required"}:
            raise CandidateEvidenceMatrixError(f"candidate row {row_index} has unsupported composition_type")
        candidate_results.append({
            "view_row_id": candidate.get("view_row_id"),
            "row_no": candidate.get("row_no"),
            "explanation_claim": candidate.get("explanation_claim"),
            "composition_type": composition,
            "member_results": member_results,
            "candidate_status": (
                "候选关系需重建" if terminal_member_gate else "保留，继续区分"
            ),
            "formal_candidate_state_changed": False,
            "next_action_planning_inputs": {
                "member_identities": [
                    {k: member[k] for k in IDENTITY_KEYS} for member in members
                ],
                "observed_axis_keys": sorted({
                    item["axis_key"] for result in member_results
                    for item in result["observations"]
                }),
                "unresolved_member_identities": [
                    result["identity"] for result in member_results
                    if not result["death_confirmation_threshold_met"]
                ],
            },
        })

    return {
        "candidate_snapshot_ref": candidate_snapshot.get("snapshot_id"),
        "case_id": candidate_snapshot.get("case_id"),
        "candidate_count": len(candidate_results),
        "candidate_evidence": candidate_results,
        "formal_state_changed": False,
        "limitations": [
            "observation-level evidence is mapped by exact mechanism/registration/revision identity",
            "a single 证伪 observation is a clue, not formal candidate death",
            "jointly_required candidates are not killed by one member observation; a verified member death threshold only flags the joint claim for a separate rebuild",
            "no candidate score, lifecycle state, promotion or demotion is calculated here",
            "this matrix supplies evidence and coverage inputs; Knife must not make candidate lifecycle decisions",
        ],
    }
