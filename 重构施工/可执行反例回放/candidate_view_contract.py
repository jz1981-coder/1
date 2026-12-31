"""D1-D7 candidate-view contract checks.

This validates the recorded event contract only. It does not infer physical
causality, establish that a joint hypothesis is true, or run the production
diagnostic engine.
"""
from __future__ import annotations

import math
from typing import Any, Iterable

from engine_candidate_interaction_review import validate_joint_candidate_semantics

IDENTITY_KEYS = ("mechanism_id", "registration_id", "revision_id")
TERMINAL_STATES = {"dead", "死亡", "终态死亡", "superseded", "已拆分", "被替代"}
PENDING_STATES = {"pending", "待验"}
SNAPSHOT_EVENTS = {"candidate_view_snapshot_created", "candidate_view_rebuilt"}
VOLATILE_KEYS = {
    "snapshot_id", "previous_snapshot_id", "view_row_id",
    "event_id", "sequence", "occurred_at", "created_at", "updated_at",
    "generated_at", "source_state_ref", "diagnostic_state_ref",
    "re_evaluation_id", "evaluation_reason", "evaluation_result",
    "base_snapshot_id",
}


def _has_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _identity(value: Any) -> bool:
    return isinstance(value, dict) and all(_has_text(value.get(k)) for k in IDENTITY_KEYS)


def _number(value: Any) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)))


def _strip_volatile(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _strip_volatile(item)
            for key, item in value.items()
            if key not in VOLATILE_KEYS
        }
    if isinstance(value, list):
        return [_strip_volatile(item) for item in value]
    return value


def build_semantic_view_projection(payload: dict[str, Any]) -> dict[str, Any]:
    """Return the normalized D7 projection from a snapshot-like payload."""
    rows = payload.get("rows")
    count = payload.get("candidate_count")
    sigma = payload.get("sigma")
    return {
        "rows": _strip_volatile(rows),
        "candidate_count": count,
        "sigma": sigma,
    }


def _projection_is_well_formed(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    rows = value.get("rows")
    count = value.get("candidate_count")
    sigma = value.get("sigma")
    return (
        isinstance(rows, list)
        and isinstance(count, int) and not isinstance(count, bool)
        and _number(sigma)
    )


def _projection_equal(left: dict[str, Any], right: dict[str, Any]) -> bool:
    # JSON numbers may be serialized as either integer or float. Compare all
    # non-numeric structure exactly and sigma with a tight numeric tolerance.
    if left.get("candidate_count") != right.get("candidate_count"):
        return False
    if not math.isclose(float(left.get("sigma", math.nan)),
                        float(right.get("sigma", math.nan)),
                        rel_tol=1e-10, abs_tol=1e-10):
        return False
    return left.get("rows") == right.get("rows")


def validate_candidate_payload(payload: dict[str, Any], *, where: str = "candidate_view") -> list[str]:
    errors: list[str] = []
    rows = payload.get("rows")
    count = payload.get("candidate_count")
    sigma = payload.get("sigma")

    if not isinstance(rows, list):
        return [f"{where}: rows must be an explicit list"]
    if not isinstance(count, int) or isinstance(count, bool) or count != len(rows):
        errors.append(f"{where}: candidate_count must equal the number of rows")
    if len(rows) > 5:
        errors.append(f"{where}: main candidate rows exceed L0 |C|<=5")
    if not _number(sigma):
        errors.append(f"{where}: sigma must be a finite numeric value")
    elif not math.isclose(float(sigma), 0.0, abs_tol=1e-10) and not rows:
        errors.append(f"{where}: empty candidate set must have sigma=0")

    seen_row_ids: set[str] = set()
    seen_row_numbers: set[int] = set()
    seen_claims: set[str] = set()
    score_values: list[float] = []

    for index, row in enumerate(rows, 1):
        prefix = f"{where}.rows[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: row must be an object")
            continue

        row_id = row.get("view_row_id")
        if not _has_text(row_id):
            errors.append(f"{prefix}: view_row_id missing")
        elif row_id in seen_row_ids:
            errors.append(f"{prefix}: view_row_id duplicated within snapshot")
        else:
            seen_row_ids.add(row_id)

        row_no = row.get("row_no")
        if (not isinstance(row_no, int) or isinstance(row_no, bool)
                or row_no <= 0 or row_no in seen_row_numbers):
            errors.append(f"{prefix}: row_no must be a unique positive integer")
        else:
            seen_row_numbers.add(row_no)

        if not _has_text(row.get("row_status")):
            errors.append(f"{prefix}: row_status missing")
        if not _has_text(row.get("explanation_claim")):
            errors.append(f"{prefix}: explanation_claim missing")
        else:
            claim_key = " ".join(row["explanation_claim"].split()).casefold()
            if claim_key in seen_claims:
                errors.append(f"{prefix}: duplicate explanation_claim in one snapshot")
            seen_claims.add(claim_key)

        if row.get("score_owner") != "candidate_hypothesis":
            errors.append(f"{prefix}: score_owner must be candidate_hypothesis")
        if row.get("score_inherited") is not False:
            errors.append(f"{prefix}: candidate score must not be inherited")
        score = row.get("confidence_value")
        if not _number(score) or not 0.0 <= float(score) <= 1.0:
            errors.append(f"{prefix}: confidence_value must be numeric and within 0..1")
        else:
            score_values.append(float(score))
            if row.get("unverified") is True and float(score) > 0.5 + 1e-10:
                errors.append(f"{prefix}: unverified candidate score exceeds L0 0.5 cap")
        refs = row.get("score_basis_refs")
        if not isinstance(refs, list) or not refs or any(not _has_text(x) for x in refs):
            errors.append(f"{prefix}: score_basis_refs must be a non-empty list of references")

        members = row.get("member_registrations")
        if not isinstance(members, list) or not members:
            errors.append(f"{prefix}: member_registrations must be a non-empty list")
            members = []
        member_mids: set[str] = set()
        member_rids: set[str] = set()
        for member_index, member in enumerate(members, 1):
            member_prefix = f"{prefix}.member_registrations[{member_index}]"
            if not _identity(member):
                errors.append(f"{member_prefix}: complete mechanism/registration/revision identity required")
                continue
            mid, rid = member["mechanism_id"], member["registration_id"]
            if mid in member_mids:
                errors.append(f"{member_prefix}: one mechanism_id cannot be repeated within a row")
            if rid in member_rids:
                errors.append(f"{member_prefix}: registration_id duplicated within a row")
            member_mids.add(mid)
            member_rids.add(rid)
            if not _has_text(member.get("registration_state")):
                errors.append(f"{member_prefix}: registration_state missing")

        composition = row.get("composition_type")
        if composition == "single_mechanism":
            if len(members) != 1:
                errors.append(f"{prefix}: single_mechanism requires exactly one member")
        elif composition == "jointly_required":
            if len(members) < 2:
                errors.append(f"{prefix}: jointly_required requires at least two members")
            errors.extend(validate_joint_candidate_semantics(row, where=prefix))
            joint = row.get("joint_explanation")
            if not isinstance(joint, dict):
                errors.append(f"{prefix}: jointly_required needs joint_explanation")
                joint = {}
            required_true = (
                "full_symptom_coverage",
                "every_member_necessary",
                "independently_falsifiable",
                "alternatives_separated",
                "not_multisite_same_mechanism",
            )
            if joint.get("joint_relation") != "AND":
                errors.append(f"{prefix}: jointly_required relation must be AND, not OR/alternative")
            for field in required_true:
                if joint.get(field) is not True:
                    errors.append(f"{prefix}: jointly_required {field} must be true")
            links = joint.get("causal_links")
            if not isinstance(links, list) or not links:
                errors.append(f"{prefix}: jointly_required causal_links must be non-empty")
            else:
                for link_index, link in enumerate(links, 1):
                    link_prefix = f"{prefix}.joint_explanation.causal_links[{link_index}]"
                    if not isinstance(link, dict):
                        errors.append(f"{link_prefix}: causal link must be an object")
                        continue
                    source, target = link.get("from_mechanism_id"), link.get("to_mechanism_id")
                    if (not _has_text(source) or not _has_text(target) or source == target
                            or source not in member_mids or target not in member_mids):
                        errors.append(f"{link_prefix}: causal link endpoints must be two distinct row members")
                    if not _has_text(link.get("causal_basis_ref")):
                        errors.append(f"{link_prefix}: causal_basis_ref missing")
            for member_index, member in enumerate(members, 1):
                member_prefix = f"{prefix}.member_registrations[{member_index}]"
                if not isinstance(member, dict):
                    continue
                for field in ("causal_role", "necessity_basis_ref", "falsification_axis_ref"):
                    if not _has_text(member.get(field)):
                        errors.append(f"{member_prefix}: jointly_required member needs {field}")
        else:
            errors.append(f"{prefix}: composition_type must be single_mechanism or jointly_required")

    if _number(sigma) and len(score_values) == len(rows):
        expected_sigma = sum(score_values)
        if not math.isclose(float(sigma), expected_sigma, rel_tol=1e-10, abs_tol=1e-10):
            errors.append(f"{where}: sigma does not equal the sum of candidate-row confidence_value addends")
    return errors


def _validate_joint_death_rebuild(previous_rows: Any, current_rows: Any,
                                  registrations: dict[str, dict[str, Any]],
                                  where: str) -> list[str]:
    """A dead necessary member invalidates the old AND claim as a current row."""
    errors: list[str] = []
    if not isinstance(previous_rows, list) or not isinstance(current_rows, list):
        return errors
    for previous in previous_rows:
        if not isinstance(previous, dict) or previous.get("composition_type") != "jointly_required":
            continue
        old_members = previous.get("member_registrations")
        if not isinstance(old_members, list):
            continue
        terminal_members = []
        surviving_registration_ids = set()
        for member in old_members:
            if not isinstance(member, dict):
                continue
            rid = member.get("registration_id")
            current = registrations.get(rid)
            if current and current.get("state") in TERMINAL_STATES:
                terminal_members.append(rid)
            elif _has_text(rid):
                surviving_registration_ids.add(rid)
        if not terminal_members:
            continue
        old_claim = " ".join(str(previous.get("explanation_claim", "")).split()).casefold()
        for row in current_rows:
            if not isinstance(row, dict):
                continue
            new_claim = " ".join(str(row.get("explanation_claim", "")).split()).casefold()
            new_members = row.get("member_registrations")
            new_ids = {
                member.get("registration_id") for member in new_members
                if isinstance(member, dict) and _has_text(member.get("registration_id"))
            } if isinstance(new_members, list) else set()
            if old_claim and new_claim == old_claim and new_ids and new_ids.issubset(surviving_registration_ids):
                errors.append(
                    f"{where}: jointly_required explanation_claim cannot survive unchanged after a necessary member becomes terminal"
                )
    return errors


def validate_candidate_view_events(events: Iterable[dict[str, Any]]) -> list[str]:
    """Validate D1/D4/D5/D6/D7 over the ordered runtime event stream."""
    rows = list(events)
    # D1-D7 histories are case-local. When one durable stream contains more
    # than one case, replay each case independently so one case's root snapshot,
    # lifecycle or alias map cannot contaminate another case.
    scoped_ids = {
        event.get("payload", {}).get("case_id")
        for event in rows
        if isinstance(event, dict) and isinstance(event.get("payload"), dict)
        and event.get("event_type") in {
            "registration_created", "registration_transition", "mechanism_split",
            "mechanism_merge", "state_re_evaluated",
            "candidate_view_snapshot_created", "candidate_view_rebuilt",
        }
    }
    if len(scoped_ids) > 1:
        scoped_errors: list[str] = []
        for case_id in scoped_ids:
            subset = [
                event for event in rows
                if isinstance(event, dict)
                and event.get("event_type") in {
                    "registration_created", "registration_transition", "mechanism_split",
                    "mechanism_merge", "state_re_evaluated",
                    "candidate_view_snapshot_created", "candidate_view_rebuilt",
                }
                and isinstance(event.get("payload"), dict)
                and event["payload"].get("case_id") == case_id
            ]
            scoped_errors.extend(validate_candidate_view_events(subset))
        return scoped_errors

    errors: list[str] = []
    registrations: dict[str, dict[str, Any]] = {}
    aliases: dict[str, str] = {}
    latest_snapshot_id: str | None = None
    latest_projection: dict[str, Any] | None = None
    seen_re_evaluation_ids: set[str] = set()
    seen_cycle_ids: set[str] = set()
    seen_snapshot_ids: set[str] = set()
    seen_view_row_ids: set[str] = set()
    consumed_snapshot_indices: set[int] = set()

    for index, event in enumerate(rows):
        if not isinstance(event, dict):
            continue
        kind = event.get("event_type")
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        where = f"candidate_contract.event[{index + 1}]"

        if kind == "registration_created":
            rid, mid = payload.get("registration_id"), payload.get("mechanism_id")
            if _has_text(rid) and _has_text(mid):
                registrations[rid] = {
                    "mechanism_id": mid,
                    "revision_id": payload.get("revision_id"),
                    "state": payload.get("state"),
                    "created_order": index,
                }
        elif kind == "registration_transition":
            rid = payload.get("registration_id")
            if rid in registrations:
                registrations[rid]["state"] = payload.get("to_state")
                if _has_text(payload.get("revision_id")):
                    registrations[rid]["revision_id"] = payload.get("revision_id")
        elif kind == "mechanism_split":
            rid = payload.get("parent_registration_id")
            if rid in registrations:
                registrations[rid]["state"] = "superseded"
                new_revision = payload.get("parent_new_revision_id")
                if _has_text(new_revision):
                    registrations[rid]["revision_id"] = new_revision
            children = payload.get("children")
            if isinstance(children, list):
                for child in children:
                    if not isinstance(child, dict):
                        continue
                    child_rid, child_mid, child_rev = (
                        child.get("registration_id"), child.get("mechanism_id"), child.get("revision_id")
                    )
                    if _has_text(child_rid) and _has_text(child_mid) and _has_text(child_rev):
                        registrations[child_rid] = {
                            "mechanism_id": child_mid,
                            "revision_id": child_rev,
                            "state": child.get("state"),
                            "created_order": index,
                        }

        elif kind == "mechanism_merge":
            canonical = payload.get("canonical_mechanism_id")
            alias_ids = payload.get("alias_mechanism_ids")
            source_ids = payload.get("source_registration_ids")
            canonical_rid = payload.get("canonical_registration_id")
            strategy = payload.get("canonical_registration_strategy")
            reason = payload.get("canonical_registration_reason")
            if (not _has_text(canonical) or not isinstance(alias_ids, list) or not alias_ids
                    or any(not _has_text(x) for x in alias_ids)):
                errors.append(f"{where}: canonical identity and non-empty text alias_mechanism_ids required")
                continue
            if canonical in alias_ids or len(set(alias_ids)) != len(alias_ids):
                errors.append(f"{where}: canonical/alias identities must be distinct and unique")
            if not isinstance(source_ids, list) or not source_ids:
                errors.append(f"{where}: source_registration_ids must be non-empty")
                source_ids = []
            elif any(not _has_text(rid) for rid in source_ids):
                errors.append(f"{where}: source_registration_ids entries must be text IDs")
            elif len(set(source_ids)) != len(source_ids):
                errors.append(f"{where}: source_registration_ids must not contain duplicates")
            source_mids = set()
            for rid in source_ids:
                if not _has_text(rid):
                    errors.append(f"{where}: source_registration_ids entries must be text IDs")
                    continue
                source = registrations.get(rid)
                if source is None:
                    errors.append(f"{where}: merge references unknown source registration {rid!r}")
                else:
                    source_mids.add(source["mechanism_id"])
            if not set(alias_ids).issubset(source_mids):
                errors.append(f"{where}: each alias identity must be represented by source registrations")
            if strategy not in {"reuse_unique_active_canonical", "new_pending_canonical"}:
                errors.append(f"{where}: invalid canonical_registration_strategy")
            canonical_registration = None
            if not _has_text(canonical_rid) or canonical_rid not in registrations:
                errors.append(f"{where}: canonical_registration_id must reference an existing registration")
            else:
                canonical_registration = registrations[canonical_rid]
                if canonical_registration["mechanism_id"] != canonical:
                    errors.append(f"{where}: canonical_registration_id mechanism_id mismatch")
            active = [
                (rid, item) for rid, item in registrations.items()
                if item["mechanism_id"] == canonical and item["state"] not in TERMINAL_STATES
            ]
            if len(active) > 1:
                errors.append(f"{where}: multiple active canonical registrations; merge must fail closed")
            if strategy == "reuse_unique_active_canonical":
                if len(active) != 1 or active[0][0] != canonical_rid:
                    errors.append(f"{where}: reuse strategy requires the unique active canonical registration")
                if canonical_rid not in source_ids:
                    errors.append(f"{where}: reused canonical registration must be a source registration")
                if reason != "unique_active_canonical":
                    errors.append(f"{where}: reuse strategy reason must be unique_active_canonical")
            elif strategy == "new_pending_canonical":
                if len(active) != 1 or active[0][0] != canonical_rid:
                    errors.append(f"{where}: new canonical registration must be the sole active canonical instance")
                elif canonical_registration is None or canonical_registration["state"] not in PENDING_STATES:
                    errors.append(f"{where}: new canonical registration must start pending")
                if canonical_rid in source_ids:
                    errors.append(f"{where}: new canonical registration must be distinct from historical source registrations")
                if canonical_registration is not None:
                    source_orders = [
                        registrations[rid]["created_order"] for rid in source_ids
                        if rid in registrations
                    ]
                    if source_orders and canonical_registration["created_order"] <= max(source_orders):
                        errors.append(f"{where}: new canonical registration must be created after source registrations")
                    prior_canonical_history = [
                        rid for rid, item in registrations.items()
                        if item["mechanism_id"] == canonical and rid != canonical_rid
                    ]
                    expected_reason = (
                        "prior_canonical_instance_terminal" if prior_canonical_history else "first_registration"
                    )
                    if reason != expected_reason:
                        errors.append(f"{where}: canonical registration reason does not match registration history")
            if canonical in aliases:
                errors.append(f"{where}: canonical identity is already an alias; mapping must be flattened")
            inherited_aliases = {alias for alias, target in aliases.items() if target == canonical}
            if not inherited_aliases.issubset(set(alias_ids)):
                errors.append(f"{where}: merge must flatten all prior aliases directly to the final canonical")
            for alias in alias_ids:
                prior = aliases.get(alias)
                if prior is not None and prior != canonical:
                    errors.append(f"{where}: alias identity maps to multiple canonical identities")
                if alias in aliases and aliases[alias] == canonical:
                    # A repeated declaration is harmless only if it is already flattened.
                    pass
                aliases[alias] = canonical
            for inherited_alias in inherited_aliases:
                aliases[inherited_alias] = canonical
            for alias in alias_ids:
                if aliases.get(canonical) == alias:
                    errors.append(f"{where}: canonical/alias mapping cycle detected")

        elif kind == "state_re_evaluated":
            reeval_id = payload.get("re_evaluation_id")
            cycle_id = payload.get("cycle_id")
            base_id = payload.get("base_snapshot_id")
            projection = payload.get("semantic_view_projection")
            if not _has_text(reeval_id) or reeval_id in seen_re_evaluation_ids:
                errors.append(f"{where}: re_evaluation_id missing or duplicated")
            else:
                seen_re_evaluation_ids.add(reeval_id)
            if not _has_text(cycle_id) or cycle_id in seen_cycle_ids:
                errors.append(f"{where}: cycle_id missing or duplicated")
            else:
                seen_cycle_ids.add(cycle_id)
            if not _has_text(payload.get("diagnostic_state_ref")):
                errors.append(f"{where}: diagnostic_state_ref missing")
            if not _has_text(payload.get("evaluation_reason")):
                errors.append(f"{where}: evaluation_reason missing")
            if base_id != latest_snapshot_id:
                errors.append(f"{where}: base_snapshot_id must reference the latest candidate snapshot")
            if not _projection_is_well_formed(projection):
                errors.append(f"{where}: semantic_view_projection must contain rows, candidate_count and sigma")
                continue
            normalized = {
                "rows": _strip_volatile(projection["rows"]),
                "candidate_count": projection["candidate_count"],
                "sigma": projection["sigma"],
            }
            result = payload.get("evaluation_result")
            expected = "changed" if latest_projection is None or not _projection_equal(normalized, latest_projection) else "unchanged"
            if result != expected:
                errors.append(f"{where}: evaluation_result disagrees with semantic projection comparison")
            next_index = index + 1
            next_event = rows[next_index] if next_index < len(rows) else None
            if expected == "changed":
                if not isinstance(next_event, dict) or next_event.get("event_type") not in SNAPSHOT_EVENTS:
                    errors.append(f"{where}: changed reevaluation must be followed immediately by one candidate snapshot event")
                    continue
                next_payload = next_event.get("payload")
                if not isinstance(next_payload, dict):
                    errors.append(f"{where}: following candidate snapshot payload is malformed")
                    continue
                consumed_snapshot_indices.add(next_index)
                if next_payload.get("re_evaluation_id") != reeval_id:
                    errors.append(f"{where}: snapshot event re_evaluation_id mismatch")
                expected_type = "candidate_view_snapshot_created" if latest_snapshot_id is None else "candidate_view_rebuilt"
                if next_event.get("event_type") != expected_type:
                    errors.append(f"{where}: snapshot event type does not match root/rebuild position")
                if next_payload.get("previous_snapshot_id") != base_id:
                    errors.append(f"{where}: snapshot previous_snapshot_id does not match reevaluation base")
                if not _has_text(next_payload.get("snapshot_id")):
                    errors.append(f"{where}: snapshot_id missing")
                elif next_payload["snapshot_id"] in seen_snapshot_ids:
                    errors.append(f"{where}: snapshot_id reused")
                else:
                    seen_snapshot_ids.add(next_payload["snapshot_id"])
                if not _has_text(next_payload.get("rebuild_reason")) or not _has_text(next_payload.get("source_state_ref")):
                    errors.append(f"{where}: snapshot rebuild_reason/source_state_ref missing")
                errors.extend(validate_candidate_payload(next_payload, where=f"{where}.snapshot"))
                snapshot_projection = build_semantic_view_projection(next_payload)
                if not _projection_equal(snapshot_projection, normalized):
                    errors.append(f"{where}: candidate snapshot content differs from reevaluated semantic projection")
                if latest_projection is not None:
                    errors.extend(_validate_joint_death_rebuild(
                        latest_projection.get("rows"), next_payload.get("rows"), registrations, where
                    ))
                for row_index, row in enumerate(next_payload.get("rows", []) if isinstance(next_payload.get("rows"), list) else [], 1):
                    if not isinstance(row, dict):
                        continue
                    row_prefix = f"{where}.snapshot.rows[{row_index}]"
                    members = row.get("member_registrations", [])
                    if isinstance(members, list):
                        for member_index, member in enumerate(members, 1):
                            if not _identity(member):
                                continue
                            known = registrations.get(member["registration_id"])
                            member_prefix = f"{row_prefix}.member_registrations[{member_index}]"
                            if known is None:
                                errors.append(f"{member_prefix}: unknown registration in lifecycle ledger")
                                continue
                            if known["mechanism_id"] != member["mechanism_id"]:
                                errors.append(f"{member_prefix}: mechanism identity differs from lifecycle ledger")
                            if known["revision_id"] != member["revision_id"]:
                                errors.append(f"{member_prefix}: revision differs from lifecycle ledger")
                            if known["state"] != member.get("registration_state"):
                                errors.append(f"{member_prefix}: state differs from lifecycle ledger")
                            if row.get("row_status") == "active" and known["state"] in TERMINAL_STATES:
                                errors.append(f"{member_prefix}: terminal or superseded registration cannot remain active")
                    view_id = row.get("view_row_id")
                    if _has_text(view_id):
                        if view_id in seen_view_row_ids:
                            errors.append(f"{where}: view_row_id must be new in every snapshot")
                        seen_view_row_ids.add(view_id)
                latest_snapshot_id = next_payload.get("snapshot_id")
                latest_projection = snapshot_projection
            else:
                if isinstance(next_event, dict) and next_event.get("event_type") in SNAPSHOT_EVENTS:
                    errors.append(f"{where}: unchanged reevaluation must not create a new candidate snapshot")
                if any(
                    isinstance(item, dict)
                    and item.get("event_type") in SNAPSHOT_EVENTS
                    and isinstance(item.get("payload"), dict)
                    and item["payload"].get("re_evaluation_id") == reeval_id
                    for item in rows[index + 1:]
                ):
                    errors.append(f"{where}: unchanged reevaluation cannot reference a later candidate snapshot")

        elif kind in SNAPSHOT_EVENTS and index not in consumed_snapshot_indices:
            errors.append(f"{where}: candidate snapshot has no immediately preceding changed state_re_evaluated event")

    # Empty candidate snapshots are not accepted on arithmetic shape alone.
    # They must carry the run manifest that proves all required build routes were
    # accounted for. This remains an offline replay check, not a runtime executor.
    for index, event in enumerate(rows):
        if not isinstance(event, dict) or event.get("event_type") not in SNAPSHOT_EVENTS:
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get("rows") != []:
            continue
        from execution_completeness import validate_candidate_finalization
        empty_payload = {
            "rows": payload.get("rows"),
            "candidate_count": payload.get("candidate_count"),
            "sigma": payload.get("sigma"),
            "empty_result_reason": payload.get("empty_result_reason"),
            "finalization_evidence_ref": payload.get("finalization_evidence_ref"),
        }
        gate_errors = validate_candidate_finalization(payload.get("execution_manifest"), empty_payload)
        errors.extend(f"candidate_contract.event[{index + 1}]: execution completeness: {e}"
                      for e in gate_errors)

    return errors
