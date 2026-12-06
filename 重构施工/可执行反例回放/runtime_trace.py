"""Fail-closed validator for normalized runtime event traces.

This is a contract oracle/adapter boundary, not a production engine connector.
"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any, Iterable

IDENTITY_KEYS = ("mechanism_id", "registration_id", "revision_id")
ACTORS = {"engine", "knife", "knife_ledger", "l1", "runtime_adapter"}

ENGINE_EVENTS = {
    "registration_created", "registration_transition", "mechanism_transition",
    "direction_excluded", "temp_exclusion", "recall", "kb_query_started",
    "migration_assessed", "counterexample_checked", "migration_decision",
    "mechanism_split", "mechanism_merge", "candidate_view_snapshot_created",
    "candidate_view_rebuilt", "state_re_evaluated",
    "knowledge_receipt_recorded", "hook_receipt_recorded",
}
KNIFE_EVENTS = {"knife_plan", "knife_execution_report"}
LEDGER_EVENTS = {"ledger_append"}
L1_EVENTS = {"kb_recall_completed"}
ADAPTER_EVENTS = {"source_snapshot_captured"}

REQUIRED = {
    "registration_created": {"mechanism_id", "registration_id", "revision_id", "state"},
    "registration_transition": {"registration_id", "to_state", "cause", "revision_id"},
    "mechanism_transition": {"mechanism_id", "to_state", "cause", "own_axis_evidence"},
    "direction_excluded": {"direction_id", "evidence_scope"},
    "temp_exclusion": {"mechanism_id", "registration_id", "old_revision_id", "new_revision_id",
                       "validity", "axis_overlap", "arithmetic_delta", "ledger_target"},
    "recall": {"mechanism_id", "registration_id", "old_revision_id", "new_revision_id",
               "reason", "to_state", "arithmetic_delta"},
    "knife_plan": {"action_id", "target_identity_snapshot", "unknown_to_distinguish"},
    "knife_execution_report": {"action_id", "target_identity_snapshot", "raw_observations", "execution_status"},
    "ledger_append": {"action_id", "target_identity_snapshot", "raw_observations"},
    "kb_query_started": {"query_id", "query", "kb_version", "input_snapshot_id",
                         "raw_symptoms", "device_model", "device_structure"},
    "kb_recall_completed": {"query_id", "kb_version", "hits", "normalization_map"},
    "migration_assessed": {"migration_id", "query_id", "mechanism_id", "structural_correspondence",
                           "applicability_checks", "condition_differences", "causal_basis",
                           "migration_level", "registration_basis"},
    "counterexample_checked": {"migration_id", "counterexamples_considered", "result", "rationale"},
    "migration_decision": {"migration_id", "outcome", "formal_registration", "evidence_refs"},
    "mechanism_split": {"parent_mechanism_id", "parent_registration_id", "parent_old_revision_id",
                        "parent_new_revision_id", "parent_child_mapping_recorded",
                        "parent_marked_split_or_superseded", "parent_history_preserved",
                        "automatic_evidence_copy", "children"},
    "mechanism_merge": {"canonical_mechanism_id", "alias_mechanism_ids", "source_registration_ids",
                        "physical_causal_equivalence", "premise_equivalence", "axis_equivalence",
                        "evidence_applicability_rechecked", "history_preserved",
                        "canonical_registration_id", "canonical_registration_strategy",
                        "canonical_registration_reason"},
    "candidate_view_snapshot_created": {"snapshot_id", "previous_snapshot_id", "rebuild_reason",
                                         "source_state_ref", "re_evaluation_id", "candidate_count", "sigma", "rows"},
    "candidate_view_rebuilt": {"snapshot_id", "previous_snapshot_id", "rebuild_reason",
                               "source_state_ref", "re_evaluation_id", "candidate_count", "sigma", "rows"},
    "state_re_evaluated": {"re_evaluation_id", "cycle_id", "diagnostic_state_ref", "base_snapshot_id",
                           "evaluation_reason", "semantic_view_projection", "evaluation_result"},
    "source_snapshot_captured": {"source_id", "content_hash", "capture_method"},
    "knowledge_receipt_recorded": {
        "receipt_id", "source_type", "source_file", "declared_version", "asset_section",
        "asset_locator", "trigger_type", "triggering_fact_refs", "retrieval_status",
        "retrieval_reason", "read_scope", "asset_excerpt_digest", "source_provenance",
        "applicability", "applicability_reason", "knowledge_claims", "supporting_conditions",
        "contradicting_conditions", "blind_to", "safety_or_measurement_constraints",
        "verification_status", "verification_timepoint", "verification_note",
        "sidecar_adjudication_ref", "engine_disposition", "disposition_reason",
        "candidate_or_mechanism_change_ref", "hook_receipt_id",
    },
    "hook_receipt_recorded": {
        "hook_receipt_id", "hook_id", "hook_version", "source_file", "asset_locator",
        "trigger_type", "triggering_fact_refs", "observed_input_ref", "matched_pattern",
        "matched_location", "runtime_environment", "output_ref", "lifecycle",
        "verification_method", "verification_rationale", "source_provenance",
    },
}

OWNER = {
    **{event: "engine" for event in ENGINE_EVENTS},
    **{event: "knife" for event in KNIFE_EVENTS},
    **{event: "knife_ledger" for event in LEDGER_EVENTS},
    **{event: "l1" for event in L1_EVENTS},
    **{event: "runtime_adapter" for event in ADAPTER_EVENTS},
}
IDENTITY_EVENTS = {"registration_created", "registration_transition", "mechanism_transition",
                   "temp_exclusion", "recall"}
CANDIDATE_VIEW_EVENTS = {"candidate_view_snapshot_created", "candidate_view_rebuilt"}
TERMINAL = {"dead", "死亡", "终态死亡", "superseded", "已拆分", "被替代"}
PENDING = {"pending", "待验"}
MIGRATION_LEVELS = {"full", "degraded", "rejected"}
MIGRATION_OUTCOMES = {"accepted_full", "accepted_degraded", "rejected"}
RECALL_REASONS = {"symptom_residual", "counter_predicate", "contradictory_confirmatory_reading"}


def _timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None
    except ValueError:
        return None


def _has_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _identity(value: Any) -> bool:
    return isinstance(value, dict) and all(_has_text(value.get(k)) for k in IDENTITY_KEYS)


def _zero_arithmetic(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    required = {"death_rows", "sigma", "candidate_count", "s6_changed"}
    if not required.issubset(value):
        return False
    return (value["death_rows"] == 0 and value["sigma"] == 0
            and value["candidate_count"] == 0 and value["s6_changed"] is False)


def _validate_migrations(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    queries: dict[str, dict[str, Any]] = {}
    recalls: dict[str, dict[str, Any]] = {}
    assessments: dict[str, dict[str, Any]] = {}
    counterchecks: dict[str, dict[str, Any]] = {}

    for i, event in enumerate(events, 1):
        kind, p = event.get("event_type"), event.get("payload", {})
        where = f"runtime_event[{i}]"
        if kind == "kb_query_started":
            qid = p.get("query_id")
            if not _has_text(qid) or qid in queries:
                errors.append(f"{where}: query_id missing or duplicated")
            else:
                queries[qid] = p
        elif kind == "kb_recall_completed":
            qid = p.get("query_id")
            if qid not in queries:
                errors.append(f"{where}: recall has no preceding query")
            if qid in recalls:
                errors.append(f"{where}: duplicate recall for query_id")
            if qid in queries and p.get("kb_version") != queries[qid].get("kb_version"):
                errors.append(f"{where}: KB version differs from query snapshot")
            if not isinstance(p.get("hits"), list) or not isinstance(p.get("normalization_map"), (dict, list)):
                errors.append(f"{where}: recall hits and normalization_map must be explicit")
            for hit in p.get("hits", []):
                if (not isinstance(hit, dict) or not _has_text(hit.get("case_id"))
                        or not isinstance(hit.get("rank"), int)
                        or isinstance(hit.get("rank"), bool)
                        or not isinstance(hit.get("score"), (int, float))):
                    errors.append(f"{where}: each recall hit requires case_id, integer rank and numeric score")
            recalls[qid] = p
        elif kind == "migration_assessed":
            mid = p.get("migration_id")
            if not _has_text(mid) or mid in assessments:
                errors.append(f"{where}: migration_id missing or duplicated")
            if p.get("query_id") not in recalls:
                errors.append(f"{where}: migration has no completed KB recall")
            if p.get("migration_level") not in MIGRATION_LEVELS:
                errors.append(f"{where}: invalid migration_level")
            for field in ("structural_correspondence", "applicability_checks",
                          "condition_differences", "causal_basis", "registration_basis"):
                value = p.get(field)
                if not isinstance(value, (list, dict)) or not value:
                    errors.append(f"{where}: {field} missing or empty")
            assessments[mid] = p
        elif kind == "counterexample_checked":
            mid = p.get("migration_id")
            if mid not in assessments:
                errors.append(f"{where}: counterexample check has no preceding migration assessment")
            if mid in counterchecks:
                errors.append(f"{where}: duplicate counterexample check")
            if not isinstance(p.get("counterexamples_considered"), list):
                errors.append(f"{where}: counterexamples_considered must be an explicit list")
            if p.get("result") not in {"passed", "failed", "not_applicable"} or not _has_text(p.get("rationale")):
                errors.append(f"{where}: counterexample result/rationale missing")
            counterchecks[mid] = p
        elif kind == "migration_decision":
            mid = p.get("migration_id")
            assessment = assessments.get(mid)
            check = counterchecks.get(mid)
            if assessment is None or check is None:
                errors.append(f"{where}: decision requires assessment and counterexample check")
                continue
            level, outcome = assessment.get("migration_level"), p.get("outcome")
            expected = {"full": "accepted_full", "degraded": "accepted_degraded", "rejected": "rejected"}.get(level)
            if outcome != expected:
                errors.append(f"{where}: outcome conflicts with migration_level")
            if p.get("formal_registration") is not (level == "full" and outcome == "accepted_full"):
                errors.append(f"{where}: formal_registration allowed only for full accepted migration")
            if not isinstance(p.get("evidence_refs"), list) or not p["evidence_refs"]:
                errors.append(f"{where}: decision evidence_refs missing")
            if level == "full" and check.get("result") != "passed":
                errors.append(f"{where}: full migration requires passed counterexample check")
            if level == "degraded" and check.get("result") == "failed":
                errors.append(f"{where}: failed counterexample cannot be downgraded into a hint")

    for mid in assessments:
        if mid not in counterchecks:
            errors.append(f"migration {mid}: missing mandatory counterexample check")
    for mid in assessments:
        if not any(e.get("event_type") == "migration_decision"
                   and e.get("payload", {}).get("migration_id") == mid for e in events):
            errors.append(f"migration {mid}: missing explicit final decision")
    return errors


def validate_runtime_events(events: Iterable[dict[str, Any]]) -> list[str]:
    rows = list(events)
    errors: list[str] = []
    seen_ids: set[str] = set()
    previous_sequence = 0
    registrations: dict[str, dict[str, Any]] = {}
    seen_revisions: set[str] = set()
    previous_timestamp: datetime | None = None
    actions: dict[str, dict[str, Any]] = {}
    semantic: list[dict[str, Any]] = []
    candidate_view_snapshots: dict[str, dict[str, Any]] = {}
    latest_candidate_view_snapshot_id: dict[str | None, str] = {}
    merge_aliases: dict[str, str] = {}

    for index, event in enumerate(rows, 1):
        prefix = f"runtime_event[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix}: event must be an object")
            continue
        eid = event.get("event_id")
        if not _has_text(eid):
            errors.append(f"{prefix}: missing event_id")
        elif eid in seen_ids:
            errors.append(f"{prefix}: duplicate event_id {eid}")
        else:
            seen_ids.add(eid)
        seq = event.get("sequence")
        if not isinstance(seq, int) or isinstance(seq, bool) or seq <= previous_sequence:
            errors.append(f"{prefix}: sequence must be a strictly increasing positive integer")
        else:
            previous_sequence = seq
        occurred = _timestamp(event.get("occurred_at"))
        if occurred is None:
            errors.append(f"{prefix}: occurred_at must be ISO-8601 with timezone")
        elif previous_timestamp is not None and occurred < previous_timestamp:
            errors.append(f"{prefix}: occurred_at moved backwards")
        if occurred is not None:
            previous_timestamp = occurred
        actor, kind = event.get("actor_module"), event.get("event_type")
        if actor not in ACTORS:
            errors.append(f"{prefix}: unknown actor_module {actor!r}")
        if kind not in REQUIRED:
            errors.append(f"{prefix}: unknown event_type {kind!r}")
            continue
        if OWNER[kind] != actor:
            errors.append(f"{prefix}: {kind} must be emitted by {OWNER[kind]}")
        p = event.get("payload")
        if not isinstance(p, dict):
            errors.append(f"{prefix}: payload must be an object")
            continue
        missing = REQUIRED[kind] - p.keys()
        if missing:
            errors.append(f"{prefix}: missing payload fields {sorted(missing)}")
        if kind in IDENTITY_EVENTS:
            snap = event.get("identity_snapshot")
            if not _identity(snap):
                errors.append(f"{prefix}: identity_snapshot missing one or more identity keys")
            else:
                for key in IDENTITY_KEYS:
                    if key in p and p[key] != snap[key]:
                        errors.append(f"{prefix}: payload {key} disagrees with identity_snapshot")
        if kind == "registration_created":
            rid, rev = p.get("registration_id"), p.get("revision_id")
            if rid in registrations:
                errors.append(f"{prefix}: registration_id reused")
            elif rev in seen_revisions:
                errors.append(f"{prefix}: revision_id reused")
            elif _identity(event.get("identity_snapshot")):
                registrations[rid] = {"identity": dict(event["identity_snapshot"]),
                                      "created_at": occurred, "current_revision": rev,
                                      "current_state": p.get("state")}
                seen_revisions.add(rev)
        elif kind in IDENTITY_EVENTS and kind != "registration_created":
            snap = event.get("identity_snapshot", {})
            rid = snap.get("registration_id") if isinstance(snap, dict) else None
            known = registrations.get(rid)
            if known is None:
                errors.append(f"{prefix}: identity snapshot references unknown registration")
            elif known["identity"].get("mechanism_id") != snap.get("mechanism_id"):
                errors.append(f"{prefix}: identity snapshot mechanism_id mismatches registration")
            elif kind == "registration_transition":
                new_rev = p.get("revision_id")
                if new_rev in seen_revisions or new_rev == known["current_revision"]:
                    errors.append(f"{prefix}: transition revision_id is not new")
                if snap.get("revision_id") != new_rev:
                    errors.append(f"{prefix}: transition snapshot must identify its new revision")
                known["current_revision"] = new_rev
                known["current_state"] = p.get("to_state")
                seen_revisions.add(new_rev)
            elif kind in {"temp_exclusion", "recall"}:
                old_rev, new_rev = p.get("old_revision_id"), p.get("new_revision_id")
                if old_rev != known["current_revision"]:
                    errors.append(f"{prefix}: event old_revision_id is not current at event time")
                if not _has_text(new_rev) or new_rev in seen_revisions or new_rev == old_rev:
                    errors.append(f"{prefix}: event new_revision_id must be globally new")
                if snap.get("revision_id") != new_rev:
                    errors.append(f"{prefix}: event identity snapshot must identify new revision")
                known["current_revision"] = new_rev
                if _has_text(new_rev):
                    seen_revisions.add(new_rev)
            elif snap.get("revision_id") != known["current_revision"]:
                errors.append(f"{prefix}: identity snapshot revision is not current at event time")
        if kind == "mechanism_split":
            parent_rid = p.get("parent_registration_id")
            parent_mid = p.get("parent_mechanism_id")
            parent = registrations.get(parent_rid)
            old_rev, new_rev = p.get("parent_old_revision_id"), p.get("parent_new_revision_id")
            if parent is None:
                errors.append(f"{prefix}: split references unknown parent registration")
            else:
                if parent["identity"].get("mechanism_id") != parent_mid:
                    errors.append(f"{prefix}: split parent mechanism_id mismatch")
                if old_rev != parent["current_revision"]:
                    errors.append(f"{prefix}: split parent_old_revision_id is not current")
                if not _has_text(new_rev) or new_rev in seen_revisions or new_rev == old_rev:
                    errors.append(f"{prefix}: split parent_new_revision_id must be globally new")
                else:
                    seen_revisions.add(new_rev)
                    parent["current_revision"] = new_rev
                parent["current_state"] = "superseded"
            children = p.get("children")
            if isinstance(children, list):
                for child in children:
                    if not isinstance(child, dict):
                        continue
                    rid, mid, rev = child.get("registration_id"), child.get("mechanism_id"), child.get("revision_id")
                    if not _has_text(rid) or not _has_text(mid) or not _has_text(rev):
                        continue
                    if rid in registrations:
                        errors.append(f"{prefix}: split child registration_id reused")
                        continue
                    if rev in seen_revisions:
                        errors.append(f"{prefix}: split child revision_id reused")
                        continue
                    registrations[rid] = {
                        "identity": {"mechanism_id": mid, "registration_id": rid, "revision_id": rev},
                        "created_at": occurred,
                        "current_revision": rev,
                        "current_state": child.get("state"),
                    }
                    seen_revisions.add(rev)
        if kind == "mechanism_merge":
            canonical = p.get("canonical_mechanism_id")
            aliases = p.get("alias_mechanism_ids")
            if _has_text(canonical) and isinstance(aliases, list):
                for alias in aliases:
                    if _has_text(alias):
                        alias_key = (p.get("case_id"), alias)
                        prior = merge_aliases.get(alias_key)
                        if prior is not None and prior != canonical:
                            errors.append(f"{prefix}: alias mechanism_id maps to multiple canonical identities within case")
                        merge_aliases[alias_key] = canonical
        if kind in CANDIDATE_VIEW_EVENTS:
            sid = p.get("snapshot_id")
            previous = p.get("previous_snapshot_id")
            case_id = p.get("case_id")
            latest_for_case = latest_candidate_view_snapshot_id.get(case_id)
            if not _has_text(sid):
                errors.append(f"{prefix}: candidate view snapshot_id missing")
            elif sid in candidate_view_snapshots:
                errors.append(f"{prefix}: candidate view snapshot_id reused")
            if kind == "candidate_view_snapshot_created":
                if previous is not None:
                    errors.append(f"{prefix}: initial candidate view snapshot must have null previous_snapshot_id")
                if any(item.get("case_id") == case_id for item in candidate_view_snapshots.values()):
                    errors.append(f"{prefix}: initial candidate view snapshot may only occur once per case")
            if kind == "candidate_view_rebuilt":
                if not _has_text(previous) or previous not in candidate_view_snapshots:
                    errors.append(f"{prefix}: rebuilt view must reference a preceding snapshot")
                elif candidate_view_snapshots[previous].get("case_id") != case_id:
                    errors.append(f"{prefix}: rebuilt view cannot reference another case snapshot")
                elif previous != latest_for_case:
                    errors.append(f"{prefix}: rebuilt view must extend the latest snapshot for its case, not fork history")
            if not _has_text(p.get("rebuild_reason")) or not _has_text(p.get("source_state_ref")):
                errors.append(f"{prefix}: candidate view rebuild_reason/source_state_ref missing")
            view_rows = p.get("rows")
            if not isinstance(view_rows, list):
                errors.append(f"{prefix}: candidate view rows must be an explicit list")
                view_rows = []
            seen_row_ids: set[str] = set()
            seen_row_numbers: set[int] = set()
            seen_members: set[str] = set()
            for row_index, view_row in enumerate(view_rows, 1):
                row_prefix = f"{prefix}.rows[{row_index}]"
                if not isinstance(view_row, dict):
                    errors.append(f"{row_prefix}: row must be an object")
                    continue
                row_id, row_no = view_row.get("view_row_id"), view_row.get("row_no")
                if not _has_text(row_id) or row_id in seen_row_ids:
                    errors.append(f"{row_prefix}: view_row_id missing or duplicated within snapshot")
                else:
                    seen_row_ids.add(row_id)
                if not isinstance(row_no, int) or isinstance(row_no, bool) or row_no <= 0 or row_no in seen_row_numbers:
                    errors.append(f"{row_prefix}: row_no must be a unique positive integer within snapshot")
                else:
                    seen_row_numbers.add(row_no)
                if not _has_text(view_row.get("row_status")) or not isinstance(view_row.get("display_payload"), dict):
                    errors.append(f"{row_prefix}: row_status/display_payload missing or malformed")
                members = view_row.get("member_registrations")
                if not isinstance(members, list) or not members:
                    errors.append(f"{row_prefix}: member_registrations must be a non-empty list")
                    members = []
                member_mids: set[str] = set()
                for member_index, member in enumerate(members, 1):
                    member_prefix = f"{row_prefix}.member_registrations[{member_index}]"
                    if not _identity(member):
                        errors.append(f"{member_prefix}: member requires mechanism_id, registration_id and revision_id")
                        continue
                    rid = member["registration_id"]
                    if rid in seen_members:
                        errors.append(f"{member_prefix}: registration_id duplicated within snapshot")
                    seen_members.add(rid)
                    member_mids.add(member["mechanism_id"])
                    known = registrations.get(rid)
                    if known is None:
                        errors.append(f"{member_prefix}: references unknown registration_id")
                    else:
                        if known["identity"].get("mechanism_id") != member["mechanism_id"]:
                            errors.append(f"{member_prefix}: mechanism_id mismatches registration")
                        if known["current_revision"] != member["revision_id"]:
                            errors.append(f"{member_prefix}: revision_id is not current at snapshot time")
                        if known.get("current_state") != member.get("registration_state"):
                            errors.append(f"{member_prefix}: registration_state mismatches registration at snapshot time")
                        if (view_row.get("row_status") == "active"
                                and member.get("registration_state") in TERMINAL):
                            errors.append(f"{member_prefix}: terminal registration cannot be an active view member")
                    if member["mechanism_id"] in merge_aliases:
                        errors.append(f"{member_prefix}: alias mechanism_id cannot be an active view member")
                canonical = view_row.get("canonical_mechanism_id")
                aliases = view_row.get("alias_mechanism_ids", [])
                if aliases is not None and not isinstance(aliases, list):
                    errors.append(f"{row_prefix}: alias_mechanism_ids must be a list")
                    aliases = []
                if aliases:
                    if not _has_text(canonical):
                        errors.append(f"{row_prefix}: aliases require canonical_mechanism_id")
                    for alias in aliases:
                        if not _has_text(alias) or merge_aliases.get((case_id, alias)) != canonical:
                            errors.append(f"{row_prefix}: alias does not map to row canonical identity")
                        if alias in member_mids:
                            errors.append(f"{row_prefix}: alias mechanism_id cannot be an active view member; canonical and alias cannot both be active members")
                if _has_text(canonical) and canonical not in member_mids:
                    errors.append(f"{row_prefix}: canonical_mechanism_id is not represented by an active member")
            if _has_text(sid) and sid not in candidate_view_snapshots:
                candidate_view_snapshots[sid] = {
                    "previous_snapshot_id": previous, "sequence": seq, "case_id": case_id
                }
                if kind == "candidate_view_snapshot_created" and not previous:
                    latest_candidate_view_snapshot_id[case_id] = sid
                elif kind == "candidate_view_rebuilt" and previous == latest_for_case:
                    latest_candidate_view_snapshot_id[case_id] = sid
        if kind in KNIFE_EVENTS | LEDGER_EVENTS:
            snap = p.get("target_identity_snapshot")
            if not _identity(snap):
                errors.append(f"{prefix}: missing/incomplete target_identity_snapshot")
                continue
            aid = p.get("action_id")
            if not _has_text(aid):
                errors.append(f"{prefix}: missing action_id")
                continue
            slot = actions.setdefault(aid, {})
            key = {"knife_plan": "plan", "knife_execution_report": "report", "ledger_append": "ledger"}[kind]
            if key in slot:
                errors.append(f"{prefix}: duplicate {key} for action_id {aid}")
            slot[key] = {"snapshot": dict(snap), "sequence": seq, "occurred_at": occurred,
                         "raw_observations": p.get("raw_observations")}
            if kind == "knife_plan":
                if "report" in slot or "ledger" in slot:
                    errors.append(f"{prefix}: plan must precede execution and ledger")
                rid = snap.get("registration_id")
                known = registrations.get(rid)
                if known is None:
                    errors.append(f"{prefix}: action targets unknown registration")
                elif known["identity"].get("mechanism_id") != snap.get("mechanism_id"):
                    errors.append(f"{prefix}: action mechanism_id mismatches registration")
                elif known["current_revision"] != snap.get("revision_id"):
                    errors.append(f"{prefix}: action targets revision not current at planning time")
            elif kind == "knife_execution_report":
                if "plan" not in slot:
                    errors.append(f"{prefix}: execution report has no preceding plan")
                if p.get("execution_status") not in {"executed", "not_executed", "failed", "invalid"}:
                    errors.append(f"{prefix}: invalid execution_status")
                if not isinstance(p.get("raw_observations"), list):
                    errors.append(f"{prefix}: raw_observations must be an explicit list")
            elif kind == "ledger_append":
                if "report" not in slot:
                    errors.append(f"{prefix}: ledger append has no preceding execution report")
                if not isinstance(p.get("raw_observations"), list):
                    errors.append(f"{prefix}: ledger raw_observations must be an explicit list")
        if kind in {"registration_created", "registration_transition", "mechanism_transition",
                    "direction_excluded", "temp_exclusion", "recall", "mechanism_split", "mechanism_merge"}:
            semantic.append({"type": kind, **p})

    for aid, slot in actions.items():
        if "plan" not in slot:
            errors.append(f"action {aid}: missing plan")
        for later in ("report", "ledger"):
            if later in slot and "plan" in slot and slot[later]["snapshot"] != slot["plan"]["snapshot"]:
                errors.append(f"action {aid}: {later} identity snapshot differs from plan")
        if "ledger" in slot and "report" not in slot:
            errors.append(f"action {aid}: ledger append lacks execution report")
        if "ledger" in slot and "report" in slot:
            if slot["ledger"].get("raw_observations") != slot["report"].get("raw_observations"):
                errors.append(f"action {aid}: ledger raw observations differ from execution report")

    if not errors:
        from semantic_contract import validate_trace
        from candidate_view_contract import validate_candidate_view_events
        from knowledge_hook_receipts import validate_knowledge_hook_receipts
        errors.extend(validate_trace({"events": semantic}))
        errors.extend(_validate_migrations(rows))
        errors.extend(validate_candidate_view_events(rows))
        errors.extend(validate_knowledge_hook_receipts(rows))
    return errors


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    result = []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_no}: invalid JSON: {exc.msg}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"line {line_no}: each JSONL line must be an object")
            result.append(value)
    return result


def validate_jsonl(path: str | Path) -> list[str]:
    try:
        events = load_jsonl(path)
    except (OSError, ValueError) as exc:
        return [str(exc)]
    return ["trace is empty"] if not events else validate_runtime_events(events)
