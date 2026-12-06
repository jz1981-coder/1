"""Cross-round, provenance-bound evidence accumulation for Engine.

This projection deliberately does not infer physical causation. It counts only
explicit, independently sourced, effective observations on a named measurement
axis and a single immutable mechanism revision. Formal lifecycle changes remain
a separate, explicitly authorized operation.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any


class CrossRoundEvidenceError(ValueError):
    pass


def aggregate_cross_round_evidence(
    *,
    events: list[dict[str, Any]],
    mechanism_identity: dict[str, str],
    death_confirmation_policy: dict[str, Any],
) -> dict[str, Any]:
    required_identity = ("mechanism_id", "registration_id", "revision_id")
    if not isinstance(mechanism_identity, dict) or not all(
        isinstance(mechanism_identity.get(k), str) and mechanism_identity[k].strip()
        for k in required_identity
    ):
        raise CrossRoundEvidenceError("complete sealed mechanism identity is required")
    policy_ref = death_confirmation_policy.get("policy_ref")
    axes = death_confirmation_policy.get("required_axes")
    minimum = death_confirmation_policy.get("min_independent_observations_per_axis")
    if not isinstance(policy_ref, str) or not policy_ref.strip():
        raise CrossRoundEvidenceError("sealed death confirmation policy_ref is required")
    if not isinstance(axes, list) or not axes or any(
        not isinstance(axis, str) or not axis.strip() for axis in axes
    ) or len(set(axes)) != len(axes):
        raise CrossRoundEvidenceError("policy required_axes must be a unique non-empty list")
    if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 1:
        raise CrossRoundEvidenceError("policy minimum must be a positive integer")

    by_id = {
        e.get("event_id"): e for e in events
        if isinstance(e, dict) and isinstance(e.get("event_id"), str)
    }
    injections: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        if not isinstance(event, dict) or event.get("event_type") != "reading_injected":
            continue
        p = event.get("payload", {})
        snap = p.get("target_identity_snapshot", {})
        if all(snap.get(k) == mechanism_identity[k] for k in required_identity):
            injections[(p.get("cycle_id"), p.get("reading_ref"))].append(event)

    seen_judgements: set[str] = set()
    accepted: dict[str, list[dict[str, Any]]] = {axis: [] for axis in axes}
    pending_refs: list[str] = []
    for judgement_event in events:
        if not isinstance(judgement_event, dict) or judgement_event.get("event_type") != "mechanism_evidence_judged":
            continue
        p = judgement_event.get("payload", {})
        if any(p.get(k) != mechanism_identity[k] for k in required_identity):
            continue
        reading_ref = p.get("reading_ref")
        if not isinstance(reading_ref, str) or not reading_ref.strip():
            continue
        if reading_ref in seen_judgements:
            raise CrossRoundEvidenceError(
                f"reading_ref {reading_ref!r} has multiple judgement events; duplicate counting blocked"
            )
        seen_judgements.add(reading_ref)
        matches = injections.get((p.get("cycle_id"), reading_ref), [])
        if len(matches) != 1:
            pending_refs.append(reading_ref)
            continue
        injection = matches[0].get("payload", {})
        ledger = by_id.get(p.get("ledger_event_id"))
        review = by_id.get(p.get("o_matrix_review_event_id"))
        if (ledger is None or ledger.get("event_type") != "ledger_append"
                or p.get("ledger_event_id") != injection.get("ledger_event_id")
                or review is None or review.get("event_type") != "reading_effectiveness_reviewed"
                or review.get("payload", {}).get("cycle_id") != p.get("cycle_id")):
            pending_refs.append(reading_ref)
            continue
        lp = ledger.get("payload", {})
        if (lp.get("action_id") != injection.get("action_id")
                or lp.get("action_plan_receipt_id") != injection.get("action_plan_receipt_id")
                or lp.get("target_identity_snapshot") != mechanism_identity):
            pending_refs.append(reading_ref)
            continue
        observations = lp.get("raw_observations")
        raw = [o for o in observations if isinstance(o, dict) and o.get("reading_ref") == reading_ref] if isinstance(observations, list) else []
        if len(raw) != 1:
            pending_refs.append(reading_ref)
            continue
        review_rows = review.get("payload", {}).get("o_matrix_rows", [])
        rows = [r for r in review_rows if isinstance(r, dict)
                and r.get("reading_ref") == reading_ref
                and r.get("mechanism_ref") in {mechanism_identity["mechanism_id"], mechanism_identity["registration_id"]}]
        if len(rows) != 1:
            pending_refs.append(reading_ref)
            continue
        axis = rows[0].get("measurement_axis")
        observation = raw[0]
        independence_group = observation.get("independence_group")
        source_ref = observation.get("source_independence_ref")
        action_id = injection.get("action_id")
        if (axis not in accepted or p.get("judgement") != "证伪"
                or rows[0].get("effectiveness_grade") != "effective"
                or not isinstance(independence_group, str) or not independence_group.strip()
                or not isinstance(source_ref, str) or not source_ref.strip()
                or not isinstance(action_id, str) or not action_id.strip()):
            pending_refs.append(reading_ref)
            continue
        accepted[axis].append({
            "reading_ref": reading_ref,
            "ledger_event_id": p["ledger_event_id"],
            "judgement_event_id": judgement_event.get("event_id"),
            "action_id": action_id,
            "independence_group": independence_group,
            "source_independence_ref": source_ref,
        })

    axis_summaries = {}
    all_axes_met = True
    all_reading_refs: list[str] = []
    all_ledger_refs: list[str] = []
    all_groups: list[str] = []
    for axis in axes:
        items = accepted[axis]
        # Each accepted observation must be distinct by reading, action and
        # declared independence group. Multiple readings from one action or
        # one source group cannot inflate the count.
        unique: dict[str, dict[str, Any]] = {}
        used_actions: set[str] = set()
        used_groups: set[str] = set()
        for item in items:
            if (item["reading_ref"] in unique
                    or item["action_id"] in used_actions
                    or item["independence_group"] in used_groups\n                    or item["source_independence_ref"] in used_source_refs):
                continue
            unique[item["reading_ref"]] = item
            used_actions.add(item["action_id"])
            used_groups.add(item["independence_group"])\n            used_source_refs.add(item["source_independence_ref"])
        count = len(unique)
        met = count >= minimum
        all_axes_met = all_axes_met and met
        axis_summaries[axis] = {
            "independent_observation_count": count,
            "minimum_required": minimum,
            "threshold_met": met,
            "reading_refs": [x["reading_ref"] for x in unique.values()],
            "independence_groups": sorted(used_groups),
        }
        all_reading_refs.extend(x["reading_ref"] for x in unique.values())
        all_ledger_refs.extend(x["ledger_event_id"] for x in unique.values())
        all_groups.extend(used_groups)

    return {
        "mechanism_identity": dict(mechanism_identity),
        "policy_ref": policy_ref,
        "required_axes": list(axes),
        "min_independent_observations_per_axis": minimum,
        "axis_summaries": axis_summaries,
        "death_confirmation_threshold_met": all_axes_met,
        "judgement": "证伪" if all_axes_met else "待核",
        "reading_refs": sorted(set(all_reading_refs)),
        "ledger_event_ids": sorted(set(all_ledger_refs)),
        "independence_groups": sorted(set(all_groups)),
        "pending_reading_refs": sorted(set(pending_refs)),
        "formal_state_changed": False,
        "limitations": [
            "aggregation is limited to explicit registered axes and declared independent source groups",
            "aggregate evidence does not itself change registration lifecycle state",
        ],
    }
