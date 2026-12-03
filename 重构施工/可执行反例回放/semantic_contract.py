"""Pure semantic contract validator for four-module diagnostic traces.

Production-side replay logic lives here; unittest modules only exercise it.
"""
from __future__ import annotations

from typing import Any

TERMINAL_STATES = {"dead", "死亡", "终态死亡"}
PENDING_STATES = {"pending", "待验"}
RECALL_REASONS = {"symptom_residual", "counter_predicate", "contradictory_confirmatory_reading"}



def arithmetic_is_explicit_zero(value: Any) -> bool:
    required = {"death_rows", "sigma", "candidate_count", "s6_changed"}
    return (isinstance(value, dict) and required.issubset(value)
            and value["death_rows"] == 0 and value["sigma"] == 0
            and value["candidate_count"] == 0 and value["s6_changed"] is False)


def validate_trace(trace: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    registrations: dict[str, dict[str, Any]] = {}
    revisions: set[str] = set()

    for index, event in enumerate(trace.get("events", []), start=1):
        kind = event.get("type")
        prefix = f"event[{index}]"

        if kind == "direction_excluded":
            # Direction-level state is intentionally independent of mechanism state.
            continue

        elif kind == "registration_created":
            rid, mid, rev = event.get("registration_id"), event.get("mechanism_id"), event.get("revision_id")
            if not rid or not mid or not rev:
                errors.append(f"{prefix}: missing identity key")
                continue
            if rid in registrations:
                errors.append(f"{prefix}: registration_id reused: {rid}")
                continue
            if rev in revisions:
                errors.append(f"{prefix}: revision_id reused: {rev}")
            revisions.add(rev)
            prior = [r for r in registrations.values() if r["mechanism_id"] == mid]
            if prior:
                if any(old["state"] not in TERMINAL_STATES for old in prior):
                    errors.append(f"{prefix}: re-registration while prior instance is not terminal")
                if event.get("state") not in PENDING_STATES:
                    errors.append(f"{prefix}: re-registration must start pending")
                if event.get("inherited_state") or event.get("inherited_score"):
                    errors.append(f"{prefix}: new registration inherited old state/score")
            registrations[rid] = {"mechanism_id": mid, "revision_id": rev, "state": event.get("state")}

        elif kind == "mechanism_split":
            parent_mid = event.get("parent_mechanism_id")
            parent_rid = event.get("parent_registration_id")
            parent = registrations.get(parent_rid)
            children = event.get("children")
            if parent is None or parent.get("mechanism_id") != parent_mid:
                errors.append(f"{prefix}: split references unknown/mismatched parent registration")
            if not isinstance(children, list) or len(children) < 2:
                errors.append(f"{prefix}: split requires at least two independently registered children")
                children = []
            if event.get("parent_child_mapping_recorded") is not True:
                errors.append(f"{prefix}: split lacks explicit parent/child identity mapping")
            if event.get("automatic_evidence_copy") is not False:
                errors.append(f"{prefix}: parent evidence was automatically copied to children")
            for child in children:
                if not isinstance(child, dict):
                    errors.append(f"{prefix}: child entry must be an object")
                    continue
                mid, rid, rev = child.get("mechanism_id"), child.get("registration_id"), child.get("revision_id")
                if not mid or not rid or not rev:
                    errors.append(f"{prefix}: child is missing mechanism/registration/revision identity")
                    continue
                if mid == parent_mid:
                    errors.append(f"{prefix}: child reused parent mechanism_id")
                if rid in registrations:
                    errors.append(f"{prefix}: child registration_id reused")
                if rev in revisions:
                    errors.append(f"{prefix}: child revision_id reused")
                if child.get("inherited_score") is not False:
                    errors.append(f"{prefix}: child inherited parent score")
                if child.get("automatic_evidence_copy") is not False:
                    errors.append(f"{prefix}: child automatically inherited parent evidence")
                if rid not in registrations and mid != parent_mid and rev not in revisions:
                    registrations[rid] = {"mechanism_id": mid, "revision_id": rev,
                                           "state": child.get("state", "pending")}
                    revisions.add(rev)
            if event.get("parent_marked_split_or_superseded") is not True:
                errors.append(f"{prefix}: parent was not marked split/superseded")
            if event.get("parent_history_preserved") is not True:
                errors.append(f"{prefix}: split did not preserve parent history")

        elif kind == "mechanism_merge":
            canonical = event.get("canonical_mechanism_id")
            aliases = event.get("alias_mechanism_ids")
            source_rids = event.get("source_registration_ids")
            if not canonical or not isinstance(aliases, list) or not aliases:
                errors.append(f"{prefix}: merge requires canonical identity and retained aliases")
            else:
                if canonical in aliases or len(set(aliases)) != len(aliases):
                    errors.append(f"{prefix}: canonical/alias identities are duplicated or ambiguous")
            source_mids = []
            if not isinstance(source_rids, list) or len(source_rids) < 2:
                errors.append(f"{prefix}: merge requires at least two source registrations")
            else:
                for rid in source_rids:
                    if rid not in registrations:
                        errors.append(f"{prefix}: merge references unknown source registration {rid}")
                    else:
                        source_mids.append(registrations[rid]["mechanism_id"])
                if canonical not in source_mids:
                    errors.append(f"{prefix}: canonical identity is not one of the merge sources")
                if set(source_mids) != ({canonical} | set(aliases or [])):
                    errors.append(f"{prefix}: canonical/alias set does not match source mechanism identities")
            if event.get("physical_causal_equivalence") is not True:
                errors.append(f"{prefix}: merge lacks physical causal equivalence")
            if event.get("premise_equivalence") is not True:
                errors.append(f"{prefix}: merge lacks premise equivalence")
            if event.get("axis_equivalence") is not True:
                errors.append(f"{prefix}: merge lacks判读轴 equivalence")
            if event.get("evidence_applicability_rechecked") is not True:
                errors.append(f"{prefix}: merge did not recheck evidence applicability")
            if event.get("history_preserved") is not True:
                errors.append(f"{prefix}: merge rewrote or discarded source history")

        elif kind == "registration_transition":
            rid = event.get("registration_id")
            if rid not in registrations:
                errors.append(f"{prefix}: transition references unknown registration")
                continue
            current = registrations[rid]
            new_state, new_rev = event.get("to_state"), event.get("revision_id")
            if current["state"] in TERMINAL_STATES and new_state not in TERMINAL_STATES:
                errors.append(f"{prefix}: terminal registration was revived in place")
            if event.get("cause") == "direction_exclusion" and new_state in TERMINAL_STATES:
                errors.append(f"{prefix}: direction exclusion directly killed a mechanism")
            if new_rev:
                if new_rev == current["revision_id"] or new_rev in revisions:
                    errors.append(f"{prefix}: state/content change reused revision_id")
                revisions.add(new_rev)
                current["revision_id"] = new_rev
            current["state"] = new_state

        elif kind == "mechanism_transition":
            if event.get("cause") == "direction_exclusion" and event.get("to_state") in TERMINAL_STATES:
                errors.append(f"{prefix}: direction exclusion directly killed a mechanism")
            if event.get("to_state") in TERMINAL_STATES:
                if event.get("own_axis_evidence") is not True:
                    errors.append(f"{prefix}: death lacks mechanism-specific evidence")
                if not isinstance(event.get("evidence_refs"), list) or not event["evidence_refs"]:
                    errors.append(f"{prefix}: death lacks explicit evidence_refs")
                if not isinstance(event.get("covered_axes"), list) or not event["covered_axes"]:
                    errors.append(f"{prefix}: death lacks explicit covered_axes")

        elif kind == "temp_exclusion":
            validity = event.get("validity", {})
            for key in ("instrument", "point", "timing"):
                if validity.get(key) is not True:
                    errors.append(f"{prefix}: temporary exclusion without valid {key}")
            if event.get("axis_overlap") is not True:
                errors.append(f"{prefix}: temporary exclusion without axis/window overlap")
            old_rev, new_rev = event.get("old_revision_id"), event.get("new_revision_id")
            rid, mid = event.get("registration_id"), event.get("mechanism_id")
            current = registrations.get(rid)
            if current is None or current["mechanism_id"] != mid:
                errors.append(f"{prefix}: temporary exclusion references unknown registration/mechanism")
            elif old_rev != current["revision_id"]:
                errors.append(f"{prefix}: temporary exclusion old revision is not current")
            if not old_rev or not new_rev or new_rev == old_rev or new_rev in revisions:
                errors.append(f"{prefix}: temporary exclusion must create a globally new revision")
            else:
                revisions.add(new_rev)
                if current is not None:
                    current["revision_id"] = new_rev
            arithmetic = event.get("arithmetic_delta")
            if not arithmetic_is_explicit_zero(arithmetic):
                errors.append(f"{prefix}: temporary exclusion arithmetic missing or non-zero; contaminated death/candidate arithmetic")
            if event.get("ledger_target") != "engine_diagnostic_ledger":
                errors.append(f"{prefix}: temporary-exclusion error recorded outside engine diagnostic ledger")

        elif kind == "recall":
            if event.get("reason") not in RECALL_REASONS:
                errors.append(f"{prefix}: recall lacks an authorized trigger")
            old_rev, new_rev = event.get("old_revision_id"), event.get("new_revision_id")
            rid, mid = event.get("registration_id"), event.get("mechanism_id")
            current = registrations.get(rid)
            if current is None or current["mechanism_id"] != mid:
                errors.append(f"{prefix}: recall references unknown registration/mechanism")
            elif old_rev != current["revision_id"]:
                errors.append(f"{prefix}: recall old revision is not current")
            if not old_rev or not new_rev or new_rev == old_rev or new_rev in revisions:
                errors.append(f"{prefix}: recall must create a new revision (globally unique)")
            else:
                revisions.add(new_rev)
                if current is not None:
                    current["revision_id"] = new_rev
            if event.get("to_state") not in PENDING_STATES:
                errors.append(f"{prefix}: recalled mechanism must return to pending")
            arithmetic = event.get("arithmetic_delta")
            if not arithmetic_is_explicit_zero(arithmetic):
                errors.append(f"{prefix}: recall arithmetic missing or non-zero")

        elif kind in {"knife_verdict", "ledger_diagnostic_write"}:
            errors.append(f"{prefix}: knife/knife-ledger attempted diagnostic-state ownership")
        else:
            errors.append(f"{prefix}: unknown event type {kind!r}")

    return errors
