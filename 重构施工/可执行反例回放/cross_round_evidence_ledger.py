"""Cross-round, provenance-bound evidence accumulation for Engine.

Counts only explicit, independently sourced, effective observations on a sealed
mechanism revision. Chain and node evidence are separate axes. This projection
does not infer physical causation or mutate lifecycle state.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any


class CrossRoundEvidenceError(ValueError):
    pass


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def aggregate_cross_round_evidence(
    *,
    events: list[dict[str, Any]],
    mechanism_identity: dict[str, str],
    death_confirmation_policy: dict[str, Any],
) -> dict[str, Any]:
    identity_keys = ("mechanism_id", "registration_id", "revision_id")
    if not isinstance(mechanism_identity, dict) or not all(
        _text(mechanism_identity.get(key)) for key in identity_keys
    ):
        raise CrossRoundEvidenceError("complete sealed mechanism identity is required")
    if not isinstance(events, list):
        raise CrossRoundEvidenceError("events must be a list")
    if not isinstance(death_confirmation_policy, dict):
        raise CrossRoundEvidenceError("sealed death confirmation policy is required")

    policy_ref = death_confirmation_policy.get("policy_ref")
    axes = death_confirmation_policy.get("required_axes")
    minimum = death_confirmation_policy.get("min_independent_observations_per_axis")
    if not _text(policy_ref):
        raise CrossRoundEvidenceError("sealed death confirmation policy_ref is required")
    if (not isinstance(axes, list) or not axes
            or any(not _text(axis) or "::" not in axis for axis in axes)
            or len(set(axes)) != len(axes)):
        raise CrossRoundEvidenceError(
            "required_axes must be unique layer-qualified keys: chain::axis or node::axis"
        )
    if any(axis.split("::", 1)[0] not in {"chain", "node"}
           or not _text(axis.split("::", 1)[1]) for axis in axes):
        raise CrossRoundEvidenceError("each required axis must name chain/node and a measurement axis")
    if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 1:
        raise CrossRoundEvidenceError("policy minimum must be a positive integer")

    by_id = {
        event.get("event_id"): event for event in events
        if isinstance(event, dict) and _text(event.get("event_id"))
    }
    injections: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        if not isinstance(event, dict) or event.get("event_type") != "reading_injected":
            continue
        payload = event.get("payload", {})
        snapshot = payload.get("target_identity_snapshot", {})
        if isinstance(snapshot, dict) and all(
            snapshot.get(key) == mechanism_identity[key] for key in identity_keys
        ):
            injections[(payload.get("cycle_id"), payload.get("reading_ref"))].append(event)

    seen_readings: set[str] = set()
    accepted: dict[str, list[dict[str, Any]]] = {axis: [] for axis in axes}
    pending_refs: list[str] = []
    for judgement_event in events:
        if not isinstance(judgement_event, dict) or judgement_event.get("event_type") != "mechanism_evidence_judged":
            continue
        payload = judgement_event.get("payload", {})
        if any(payload.get(key) != mechanism_identity[key] for key in identity_keys):
            continue
        reading_ref = payload.get("reading_ref")
        if not _text(reading_ref):
            continue
        if reading_ref in seen_readings:
            raise CrossRoundEvidenceError(
                f"reading_ref {reading_ref!r} has multiple judgement events; duplicate counting blocked"
            )
        seen_readings.add(reading_ref)

        matches = injections.get((payload.get("cycle_id"), reading_ref), [])
        if len(matches) != 1:
            pending_refs.append(reading_ref)
            continue
        injection_event = matches[0]
        injection = injection_event.get("payload", {})
        ledger = by_id.get(payload.get("ledger_event_id"))
        review = by_id.get(payload.get("o_matrix_review_event_id"))
        if (ledger is None or ledger.get("event_type") != "ledger_append"
                or payload.get("ledger_event_id") != injection.get("ledger_event_id")
                or review is None or review.get("event_type") != "reading_effectiveness_reviewed"
                or review.get("payload", {}).get("cycle_id") != payload.get("cycle_id")
                or review.get("payload", {}).get("reading_event_id") != injection.get("reading_event_id")):
            pending_refs.append(reading_ref)
            continue

        ledger_payload = ledger.get("payload", {})
        if (ledger_payload.get("action_id") != injection.get("action_id")
                or ledger_payload.get("action_plan_receipt_id") != injection.get("action_plan_receipt_id")
                or ledger_payload.get("target_identity_snapshot") != mechanism_identity):
            pending_refs.append(reading_ref)
            continue
        observations = ledger_payload.get("raw_observations")
        raw = [item for item in observations if isinstance(item, dict)
               and item.get("reading_ref") == reading_ref] if isinstance(observations, list) else []
        if len(raw) != 1:
            pending_refs.append(reading_ref)
            continue

        rows = review.get("payload", {}).get("o_matrix_rows", [])
        rows = [row for row in rows if isinstance(row, dict)
                and row.get("reading_ref") == reading_ref
                and row.get("mechanism_ref") in {
                    mechanism_identity["mechanism_id"], mechanism_identity["registration_id"]
                }]
        if len(rows) != 1:
            pending_refs.append(reading_ref)
            continue

        row, observation = rows[0], raw[0]
        layer, axis = row.get("evidence_layer"), row.get("measurement_axis")
        axis_key = f"{layer}::{axis}" if _text(layer) and _text(axis) else None
        independence_group = observation.get("independence_group")
        source_ref = observation.get("source_independence_ref")
        action_id = injection.get("action_id")
        if (axis_key not in accepted
                or payload.get("judgement") not in {"成立", "证伪", "待核"}
                or row.get("effectiveness_grade") != "effective"
                or not _text(independence_group) or not _text(source_ref)
                or not _text(action_id)):
            pending_refs.append(reading_ref)
            continue
        accepted[axis_key].append({
            "reading_ref": reading_ref,
            "ledger_event_id": payload["ledger_event_id"],
            "judgement_event_id": judgement_event.get("event_id"),
            "action_id": action_id,
            "independence_group": independence_group,
            "source_independence_ref": source_ref,
            "judgement": payload["judgement"],
        })

    axis_summaries: dict[str, dict[str, Any]] = {}
    all_axes_met = True
    all_reading_refs: list[str] = []
    all_ledger_refs: list[str] = []
    all_groups: list[str] = []
    for axis_key in axes:
        # A single action, source group, source identity or raw reading cannot
        # create multiple independent votes on the same layer/measurement axis.
        unique: dict[str, dict[str, Any]] = {}
        used_actions: set[str] = set()
        used_groups: set[str] = set()
        used_source_refs: set[str] = set()
        for item in accepted[axis_key]:
            if (item["reading_ref"] in unique
                    or item["action_id"] in used_actions
                    or item["independence_group"] in used_groups
                    or item["source_independence_ref"] in used_source_refs):
                continue
            unique[item["reading_ref"]] = item
            used_actions.add(item["action_id"])
            used_groups.add(item["independence_group"])
            used_source_refs.add(item["source_independence_ref"])

        death_items = [item for item in unique.values() if item["judgement"] == "证伪"]
        survival_items = [item for item in unique.values() if item["judgement"] == "成立"]
        unresolved_items = [item for item in unique.values() if item["judgement"] == "待核"]
        conflict = bool(death_items and survival_items)
        count = len(death_items)
        met = count >= minimum and not conflict and not survival_items and not unresolved_items
        all_axes_met = all_axes_met and met
        axis_summaries[axis_key] = {
            "independent_observation_count": count,
            "minimum_required": minimum,
            "threshold_met": met,
            "reading_refs": [item["reading_ref"] for item in death_items],
            "independence_groups": sorted({item["independence_group"] for item in death_items}),
            "survival_observation_count": len(survival_items),
            "unresolved_observation_count": len(unresolved_items),
            "conflict": conflict,
        }
        all_reading_refs.extend(item["reading_ref"] for item in unique.values())
        all_ledger_refs.extend(item["ledger_event_id"] for item in unique.values())
        all_groups.extend(item["independence_group"] for item in unique.values())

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
            "aggregation is limited to explicit registered layer-qualified axes and declared independent source groups",
            "chain and node evidence are never substituted for one another",
            "成立, 证伪 and 待核 observations remain distinct; conflicting or unresolved evidence blocks death confirmation",
            "aggregate evidence does not itself change registration lifecycle state",
        ],
    }
