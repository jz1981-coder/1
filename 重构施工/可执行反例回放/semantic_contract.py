"""Pure semantic contract validator for four-module diagnostic traces.

Production-side replay logic lives here; unittest modules only exercise it.
"""
from __future__ import annotations

from typing import Any

TERMINAL_STATES = {"dead", "死亡", "终态死亡", "superseded", "已拆分", "被替代"}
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
            case_id = event.get("case_id")
            prior = [r for r in registrations.values()
                     if r["mechanism_id"] == mid and r.get("case_id") == case_id]
            if prior:
                if any(old["state"] not in TERMINAL_STATES for old in prior):
                    errors.append(f"{prefix}: re-registration while prior instance is not terminal")
                if event.get("state") not in PENDING_STATES:
                    errors.append(f"{prefix}: re-registration must start pending")
                if event.get("inherited_state") or event.get("inherited_score"):
                    errors.append(f"{prefix}: new registration inherited old state/score")
            registrations[rid] = {"mechanism_id": mid, "revision_id": rev,
                                  "state": event.get("state"), "case_id": case_id}

        elif kind == "mechanism_split":
            parent_mid = event.get("parent_mechanism_id")
            parent_rid = event.get("parent_registration_id")
            parent = registrations.get(parent_rid)
            children = event.get("children")
            parent_old_rev = event.get("parent_old_revision_id")
            parent_new_rev = event.get("parent_new_revision_id")
            if (parent is None or parent.get("mechanism_id") != parent_mid
                    or parent.get("case_id") != event.get("case_id")):
                errors.append(f"{prefix}: split references unknown/mismatched parent registration or case")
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
                child_case_id = child.get("case_id", event.get("case_id"))
                if child_case_id != event.get("case_id"):
                    errors.append(f"{prefix}: split child case_id differs from parent case")
                if rid not in registrations and mid != parent_mid and rev not in revisions:
                    registrations[rid] = {"mechanism_id": mid, "revision_id": rev,
                                           "state": child.get("state", "pending"),
                                           "case_id": child_case_id}
                    revisions.add(rev)
            if event.get("parent_marked_split_or_superseded") is not True:
                errors.append(f"{prefix}: parent was not marked split/superseded")
            if event.get("parent_history_preserved") is not True:
                errors.append(f"{prefix}: split did not preserve parent history")
            if parent is not None:
                if parent_old_rev != parent["revision_id"]:
                    errors.append(f"{prefix}: parent_old_revision_id is not current")
                if (not parent_new_rev or parent_new_rev == parent_old_rev
                        or parent_new_rev in revisions):
                    errors.append(f"{prefix}: parent_new_revision_id must be globally new")
                else:
                    revisions.add(parent_new_rev)
                    parent["revision_id"] = parent_new_rev
                # Superseded is terminal for active-view membership but is not death.
                parent["state"] = "superseded"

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
            if not isinstance(source_rids, list) or len(source_rids) < 1:
                errors.append(f"{prefix}: merge requires at least one source registration")
                source_rids = []
            else:
                for rid in source_rids:
                    if rid not in registrations:
                        errors.append(f"{prefix}: merge references unknown source registration {rid}")
                    else:
                        if registrations[rid].get("case_id") != event.get("case_id"):
                            errors.append(f"{prefix}: merge source registration belongs to another case")
                        source_mids.append(registrations[rid]["mechanism_id"])
                strategy = event.get("canonical_registration_strategy")
                source_mid_set = set(source_mids)
                alias_set = set(aliases or [])
                if source_mid_set - {canonical} != alias_set:
                    errors.append(f"{prefix}: source registrations do not match canonical/alias identities")
                if canonical not in source_mid_set and strategy != "new_pending_canonical":
                    errors.append(f"{prefix}: canonical identity is not represented by a source registration")
            canonical_rid = event.get("canonical_registration_id")
            strategy = event.get("canonical_registration_strategy")
            reason = event.get("canonical_registration_reason")
            if not canonical_rid or canonical_rid not in registrations:
                errors.append(f"{prefix}: canonical_registration_id must reference an existing registration")
            else:
                canonical_item = registrations[canonical_rid]
                if canonical_item["mechanism_id"] != canonical:
                    errors.append(f"{prefix}: canonical registration mechanism_id mismatch")
                if canonical_item.get("case_id") != event.get("case_id"):
                    errors.append(f"{prefix}: canonical registration belongs to another case")
            active_canonical = [
                (rid, item) for rid, item in registrations.items()
                if item["mechanism_id"] == canonical and item.get("case_id") == event.get("case_id")
                and item["state"] not in TERMINAL_STATES
            ]
            if len(active_canonical) > 1:
                errors.append(f"{prefix}: multiple active canonical registrations; merge must fail closed")
            if strategy == "reuse_unique_active_canonical":
                if len(active_canonical) != 1 or active_canonical[0][0] != canonical_rid:
                    errors.append(f"{prefix}: reuse requires the unique active canonical registration")
                if canonical_rid not in source_rids:
                    errors.append(f"{prefix}: reused canonical registration must be a source registration")
                if reason != "unique_active_canonical":
                    errors.append(f"{prefix}: invalid canonical reuse reason")
            elif strategy == "new_pending_canonical":
                if len(active_canonical) != 1 or active_canonical[0][0] != canonical_rid:
                    errors.append(f"{prefix}: new canonical registration must be the sole active canonical instance")
                elif canonical_item["state"] not in PENDING_STATES:
                    errors.append(f"{prefix}: new canonical registration must start pending")
                if canonical_rid in source_rids:
                    errors.append(f"{prefix}: new canonical registration must be separate from source history")
                if reason not in {"first_registration", "prior_canonical_instance_terminal"}:
                    errors.append(f"{prefix}: invalid new canonical registration reason")
            else:
                errors.append(f"{prefix}: canonical registration strategy missing or invalid")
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
            if new_state in {"dead", "死亡", "终态死亡"}:
                if event.get("own_axis_evidence") is not True:
                    errors.append(f"{prefix}: registration death lacks mechanism-specific evidence")
                if not isinstance(event.get("evidence_refs"), list) or not event["evidence_refs"]:
                    errors.append(f"{prefix}: registration death lacks explicit evidence_refs")
                if not isinstance(event.get("covered_axes"), list) or not event["covered_axes"]:
                    errors.append(f"{prefix}: registration death lacks explicit covered_axes")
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
