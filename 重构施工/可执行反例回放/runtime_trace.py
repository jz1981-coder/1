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

DIAGNOSTIC_CYCLE_EVENTS = {
    "reading_injected", "reading_effectiveness_reviewed", "dual_layer_reordered",
    "full_matrix_snapshotted", "candidate_interaction_reviewed", "state_packet_reissued",
    "seal_and_backup_reviewed", "cycle_audit_completed",
}
CYCLE_EVENT_ORDER = (
    "reading_injected", "reading_effectiveness_reviewed", "dual_layer_reordered",
    "full_matrix_snapshotted", "candidate_interaction_reviewed", "state_packet_reissued",
    "seal_and_backup_reviewed", "cycle_audit_completed",
)

ENGINE_EVENTS = {
    "registration_created", "registration_transition", "mechanism_transition",
    "direction_excluded", "temp_exclusion", "recall", "kb_query_started",
    "migration_assessed", "counterexample_checked", "migration_decision",
    "mechanism_split", "mechanism_merge", "candidate_view_snapshot_created",
    "candidate_view_rebuilt", "candidate_interaction_reviewed", "state_re_evaluated",
    "knowledge_receipt_recorded", "hook_receipt_recorded", "mechanism_evidence_judged", "mechanism_evidence_aggregated",
    *DIAGNOSTIC_CYCLE_EVENTS,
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
    "candidate_interaction_reviewed": {"cycle_id", "candidate_pool_ref", "interaction_review_ref",
                                      "interaction_review_digest", "reviewed_candidate_row_ids",
                                      "pair_review_count", "joint_candidate_row_ids",
                                      "contract_status", "semantic_status"},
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
    "mechanism_evidence_judged": {
        "judgement_id", "cycle_id", "mechanism_id", "registration_id", "revision_id",
        "reading_ref", "ledger_event_id", "o_matrix_review_event_id", "judgement",
        "reason_code", "matched_prediction", "formal_state_changed", "limitations",
    },
    "mechanism_evidence_aggregated": {
        "aggregation_id", "mechanism_id", "registration_id", "revision_id",
        "policy_ref", "required_axes", "axis_summaries",
        "death_confirmation_threshold_met", "judgement", "reading_refs",
        "ledger_event_ids", "independence_groups", "pending_reading_refs",
        "formal_state_changed", "limitations",
    },
    "reading_injected": {
        "cycle_id", "reading_event_id", "reading_ref", "source_type",
        "ledger_event_id", "action_id", "action_plan_receipt_id", "target_identity_snapshot",
        "reported_by", "reported_at", "observed_at",
    },
    "reading_effectiveness_reviewed": {
        "cycle_id", "reading_event_id", "reading_ref", "o_matrix_rows",
    },
    "dual_layer_reordered": {
        "cycle_id", "chain_ledger_ref", "node_ledger_ref", "review_order",
    },
    "full_matrix_snapshotted": {
        "cycle_id", "matrix_snapshot_ref", "chain_ledger_ref", "node_ledger_ref",
        "death_row_refs", "death_cause_refs", "current_sequence_ref",
        "candidate_count", "sigma",
    },
    "state_packet_reissued": {
        "cycle_id", "previous_state_packet_ref", "state_packet_ref",
        "matrix_snapshot_ref", "candidate_view_snapshot_ref", "candidate_view_changed",
    },
    "seal_and_backup_reviewed": {
        "cycle_id", "seal_ref", "backup_ref", "reconsideration_refs", "review_status",
    },
    "cycle_audit_completed": {
        "cycle_id", "audit_ref", "ledger_event_refs", "state_event_refs",
        "cycle_status", "limitations",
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



def _is_text_list(value: Any, *, allow_empty: bool = True) -> bool:
    return (isinstance(value, list)
            and (allow_empty or bool(value))
            and all(_has_text(item) for item in value))


def _validate_diagnostic_cycles(events: list[dict[str, Any]]) -> list[str]:
    """Validate the seven-step Engine diagnostic cycle and its evidence links.

    This is a structural/event-order contract. It does not adjudicate physical
    causation, measurement truth, or the semantic correctness of Engine output.
    """
    errors: list[str] = []
    ledger_events: dict[str, dict[str, Any]] = {}
    plan_events: dict[str, dict[str, Any]] = {}
    report_events: dict[str, dict[str, Any]] = {}
    registration_refs: set[str] = set()
    reevaluations: dict[str, tuple[int, dict[str, Any], str | None]] = {}
    interaction_reviews: dict[str, tuple[int, dict[str, Any]]] = {}
    diagnostic_cycle_ids: set[str] = set()

    for index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        kind = event.get("event_type")
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        if kind == "reading_injected" and _has_text(payload.get("cycle_id")):
            diagnostic_cycle_ids.add(payload["cycle_id"])
        if kind == "ledger_append" and _has_text(event.get("event_id")):
            ledger_events[event["event_id"]] = event
        elif kind == "knife_plan":
            action_id = payload.get("action_id")
            if _has_text(action_id):
                plan_events[action_id] = event
        elif kind == "knife_execution_report":
            action_id = payload.get("action_id")
            if _has_text(action_id):
                report_events[action_id] = event
        elif kind == "registration_created":
            if _has_text(payload.get("registration_id")):
                registration_refs.add(payload["registration_id"])
            if _has_text(payload.get("mechanism_id")):
                registration_refs.add(payload["mechanism_id"])
        elif kind == "mechanism_split":
            children = payload.get("children")
            if isinstance(children, list):
                for child in children:
                    if isinstance(child, dict):
                        for field in ("registration_id", "mechanism_id"):
                            if _has_text(child.get(field)):
                                registration_refs.add(child[field])
        elif kind == "candidate_interaction_reviewed":
            cycle_id = payload.get("cycle_id")
            where = f"runtime_event[{index + 1}]"
            if not _has_text(cycle_id):
                errors.append(f"{where}: candidate interaction review requires cycle_id")
            if payload.get("contract_status") != "verified":
                errors.append(f"{where}: candidate interaction review must be host-contract-verified")
            if payload.get("semantic_status") != "not_assessed":
                errors.append(f"{where}: contract verification must not be presented as semantic verification")
            for field in ("candidate_pool_ref", "interaction_review_ref"):
                if not _has_text(payload.get(field)):
                    errors.append(f"{where}: {field} is required")
            digest = payload.get("interaction_review_digest")
            if (not isinstance(digest, str) or len(digest) != 64
                    or any(ch not in "0123456789abcdef" for ch in digest)):
                errors.append(f"{where}: interaction_review_digest must be SHA-256 hex")
            reviewed_rows = payload.get("reviewed_candidate_row_ids")
            if not _is_text_list(reviewed_rows) or reviewed_rows != sorted(set(reviewed_rows)):
                errors.append(f"{where}: reviewed_candidate_row_ids must be sorted unique text")
            pair_count = payload.get("pair_review_count")
            if (not isinstance(pair_count, int) or isinstance(pair_count, bool)
                    or pair_count < 0
                    or (isinstance(reviewed_rows, list)
                        and pair_count != len(reviewed_rows) * (len(reviewed_rows) - 1) // 2)):
                errors.append(f"{where}: pair_review_count must cover every pair in the reviewed scope")
            joint_rows = payload.get("joint_candidate_row_ids")
            if not _is_text_list(joint_rows) or joint_rows != sorted(set(joint_rows)):
                errors.append(f"{where}: joint_candidate_row_ids must be sorted unique text")
            if _has_text(cycle_id):
                if cycle_id in interaction_reviews:
                    errors.append(f"{where}: duplicate candidate_interaction_reviewed for cycle")
                interaction_reviews[cycle_id] = (index, payload)
        elif kind == "state_re_evaluated":
            cycle_id = payload.get("cycle_id")
            if _has_text(cycle_id):
                if cycle_id in diagnostic_cycle_ids:
                    review = interaction_reviews.get(cycle_id)
                    if review is None or review[0] >= index:
                        errors.append(
                            f"runtime_event[{index + 1}]: state re-evaluation requires a preceding Engine candidate interaction review"
                        )
                    else:
                        review_payload = review[1]
                        for event_field, review_field in (
                            ("candidate_pool_ref", "candidate_pool_ref"),
                            ("candidate_interaction_review_ref", "interaction_review_ref"),
                            ("candidate_interaction_review_digest", "interaction_review_digest"),
                        ):
                            if payload.get(event_field) != review_payload.get(review_field):
                                errors.append(
                                    f"runtime_event[{index + 1}]: {event_field} differs from preceding interaction review"
                                )
                next_event = events[index + 1] if index + 1 < len(events) else None
                snapshot_ref = None
                if isinstance(next_event, dict) and next_event.get("event_type") in CANDIDATE_VIEW_EVENTS:
                    next_payload = next_event.get("payload")
                    if isinstance(next_payload, dict):
                        snapshot_ref = next_payload.get("snapshot_id")
                reevaluations[cycle_id] = (index, payload, snapshot_ref)

    cycle_states: dict[str, dict[str, Any]] = {}
    seen_reading_event_ids: set[str] = set()

    for index, event in enumerate(events):
        if not isinstance(event, dict) or event.get("event_type") not in DIAGNOSTIC_CYCLE_EVENTS:
            continue
        kind = event.get("event_type")
        payload = event.get("payload", {})
        where = f"runtime_event[{index + 1}]"
        cycle_id = payload.get("cycle_id")
        if not _has_text(cycle_id):
            errors.append(f"{where}: diagnostic cycle event requires non-empty cycle_id")
            continue
        state = cycle_states.setdefault(cycle_id, {
            "stage": 0, "injected": {}, "reviewed": set(),
            "dual": None, "matrix": None, "interaction_reviewed": False, "packet": None,
            "seal": None, "completed": False,
        })
        if state["completed"]:
            errors.append(f"{where}: cycle {cycle_id} has events after cycle_audit_completed")
            continue
        stage = state["stage"]

        if kind == "reading_injected":
            if stage != 0:
                errors.append(f"{where}: all reading_injected events must precede effectiveness reviews")
            reading_event_id = payload.get("reading_event_id")
            reading_ref = payload.get("reading_ref")
            if not _has_text(reading_event_id) or reading_event_id in seen_reading_event_ids:
                errors.append(f"{where}: reading_event_id missing or duplicated")
            else:
                seen_reading_event_ids.add(reading_event_id)
            if not _has_text(reading_ref):
                errors.append(f"{where}: reading_ref missing")
            if payload.get("source_type") != "knife_ledger":
                errors.append(f"{where}: v0.1 cycle contract only accepts execution readings sourced from knife_ledger")
            ledger_event_id = payload.get("ledger_event_id")
            ledger = ledger_events.get(ledger_event_id)
            action_id = payload.get("action_id")
            receipt_id = payload.get("action_plan_receipt_id")
            if not _has_text(receipt_id):
                errors.append(f"{where}: action_plan_receipt_id is required")
            plan = plan_events.get(action_id)
            report = report_events.get(action_id)
            if ledger is None:
                errors.append(f"{where}: ledger_event_id must resolve to a preceding ledger_append event")
            if plan is None or report is None:
                errors.append(f"{where}: reading requires a preceding Knife plan and execution report")
            linked_events = [item for item in (plan, report, ledger) if item is not None]
            for linked in linked_events:
                if linked.get("sequence", 0) >= event.get("sequence", 0):
                    errors.append(f"{where}: reading must follow its plan, execution report and ledger")
                linked_payload = linked.get("payload", {})
                if linked_payload.get("action_id") != action_id:
                    errors.append(f"{where}: action_id differs from its linked Knife event")
                if linked_payload.get("action_plan_receipt_id") != receipt_id:
                    errors.append(f"{where}: action_plan_receipt_id differs across plan/report/ledger/reading")
                if linked_payload.get("target_identity_snapshot") != payload.get("target_identity_snapshot"):
                    errors.append(f"{where}: target identity differs across plan/report/ledger/reading")
            if plan is not None:
                forbidden_knife_state_fields = {
                    "candidate_state", "candidate_status", "candidate_update",
                    "mechanism_state", "mechanism_disposition", "death_decision",
                    "kill_decision", "formal_state_change", "registration_transition",
                }
                present = forbidden_knife_state_fields.intersection(plan.get("payload", {}))
                if present:
                    errors.append(f"{where}: Knife plan contains Engine-owned candidate state fields {sorted(present)}")
            if ledger is not None:
                ledger_payload = ledger.get("payload", {})
                forbidden_ledger_state_fields = {
                    "candidate_state", "candidate_status", "candidate_update",
                    "mechanism_state", "mechanism_disposition", "death_decision",
                    "kill_decision", "formal_state_change", "registration_transition",
                }
                present = forbidden_ledger_state_fields.intersection(ledger_payload)
                if present:
                    errors.append(f"{where}: Knife ledger contains Engine-owned candidate state fields {sorted(present)}")
                observations = ledger_payload.get("raw_observations", [])
                found_ref = any(
                    (isinstance(item, dict) and item.get("reading_ref") == reading_ref)
                    or item == reading_ref
                    for item in observations
                ) if isinstance(observations, list) else False
                if not found_ref:
                    errors.append(f"{where}: reading_ref is absent from the referenced ledger observations")
            if not _identity(payload.get("target_identity_snapshot")):
                errors.append(f"{where}: target_identity_snapshot requires mechanism/registration/revision IDs")
            if (_has_text(reading_event_id) and reading_event_id not in state["injected"]
                    and _has_text(reading_ref)):
                state["injected"][reading_event_id] = {
                    "reading_ref": reading_ref, "ledger_event_id": ledger_event_id,
                    "action_id": payload.get("action_id"),
                }

        elif kind == "reading_effectiveness_reviewed":
            if stage not in (0, 1):
                errors.append(f"{where}: reading effectiveness review is out of order")
            state["stage"] = 1
            reading_event_id = payload.get("reading_event_id")
            injected = state["injected"].get(reading_event_id)
            if injected is None:
                errors.append(f"{where}: effectiveness review has no preceding reading_injected event")
            elif reading_event_id in state["reviewed"]:
                errors.append(f"{where}: reading_event_id reviewed more than once")
            else:
                state["reviewed"].add(reading_event_id)
                if payload.get("reading_ref") != injected["reading_ref"]:
                    errors.append(f"{where}: reviewed reading_ref differs from injected reading")
            matrix_rows = payload.get("o_matrix_rows")
            if not isinstance(matrix_rows, list) or not matrix_rows:
                errors.append(f"{where}: o_matrix_rows must be a non-empty explicit list")
                continue
            required_row_fields = {
                "reading_ref", "mechanism_ref", "expected_under_mechanism",
                "observed_raw_ref", "effectiveness_grade", "instrument",
                "measurement_point", "timing", "device_state", "trigger_window_match",
                "comparability", "topology_check_ref", "arithmetic_consistency_ref",
                "exclusion_eligibility", "limitations",
            }
            for row_no, row in enumerate(matrix_rows, 1):
                row_where = f"{where}.o_matrix_rows[{row_no}]"
                if not isinstance(row, dict):
                    errors.append(f"{row_where}: row must be an object")
                    continue
                missing = required_row_fields - row.keys()
                if missing:
                    errors.append(f"{row_where}: missing fields {sorted(missing)}")
                for field in required_row_fields - {"exclusion_eligibility", "limitations"}:
                    if not _has_text(row.get(field)):
                        errors.append(f"{row_where}: {field} must be explicit text (use unknown/not_applicable when unresolved)")
                if row.get("reading_ref") != payload.get("reading_ref"):
                    errors.append(f"{row_where}: row reading_ref differs from reviewed reading")
                if _has_text(row.get("mechanism_ref")) and row["mechanism_ref"] not in registration_refs:
                    errors.append(f"{row_where}: mechanism_ref does not resolve to a registered mechanism/registration")
                if not isinstance(row.get("exclusion_eligibility"), bool):
                    errors.append(f"{row_where}: exclusion_eligibility must be an explicit boolean")
                if not _is_text_list(row.get("limitations")):
                    errors.append(f"{row_where}: limitations must be an explicit list of text")
            if stage == 0:
                state["stage"] = 1

        elif kind == "dual_layer_reordered":
            if stage != 1 or not state["injected"] or state["reviewed"] != set(state["injected"]):
                errors.append(f"{where}: dual_layer_reordered requires every injected reading to have one effectiveness review")
            if not _is_text_list(payload.get("review_order"), allow_empty=False) or payload.get("review_order") != ["chain", "node"]:
                errors.append(f"{where}: review_order must explicitly be ['chain','node']")
            if not _has_text(payload.get("chain_ledger_ref")) or not _has_text(payload.get("node_ledger_ref")):
                errors.append(f"{where}: both chain_ledger_ref and node_ledger_ref are required")
            state["stage"] = max(stage, 2)
            state["dual"] = {
                "chain_ledger_ref": payload.get("chain_ledger_ref"),
                "node_ledger_ref": payload.get("node_ledger_ref"),
            }

        elif kind == "full_matrix_snapshotted":
            if stage != 2 or state["dual"] is None:
                errors.append(f"{where}: full matrix snapshot requires preceding dual-layer reorder")
            if state["matrix"] is not None:
                errors.append(f"{where}: duplicate full_matrix_snapshotted for cycle")
            if state["dual"] is not None:
                for field in ("chain_ledger_ref", "node_ledger_ref"):
                    if payload.get(field) != state["dual"].get(field):
                        errors.append(f"{where}: {field} differs from dual-layer ledger reference")
            if not _has_text(payload.get("matrix_snapshot_ref")) or not _has_text(payload.get("current_sequence_ref")):
                errors.append(f"{where}: matrix_snapshot_ref/current_sequence_ref missing")
            for field in ("death_row_refs", "death_cause_refs"):
                if not _is_text_list(payload.get(field)):
                    errors.append(f"{where}: {field} must be an explicit text list")
            count = payload.get("candidate_count")
            sigma = payload.get("sigma")
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                errors.append(f"{where}: candidate_count must be a non-negative integer")
            if not isinstance(sigma, (int, float)) or isinstance(sigma, bool):
                errors.append(f"{where}: sigma must be numeric")
            state["stage"] = max(stage, 3)
            state["matrix"] = {
                "matrix_snapshot_ref": payload.get("matrix_snapshot_ref"),
                "chain_ledger_ref": payload.get("chain_ledger_ref"),
                "node_ledger_ref": payload.get("node_ledger_ref"),
            }

        elif kind == "candidate_interaction_reviewed":
            if stage != 3 or state["matrix"] is None:
                errors.append(f"{where}: candidate interaction review requires the full matrix snapshot")
            if state["interaction_reviewed"]:
                errors.append(f"{where}: duplicate candidate interaction review in one cycle")
            state["interaction_reviewed"] = True

        elif kind == "state_packet_reissued":
            if stage != 3 or state["matrix"] is None:
                errors.append(f"{where}: state_packet_reissued requires a full matrix snapshot")
            if not state["interaction_reviewed"]:
                errors.append(f"{where}: state packet requires a preceding candidate interaction review")
            matrix_ref = payload.get("matrix_snapshot_ref")
            if state["matrix"] is not None and matrix_ref != state["matrix"]["matrix_snapshot_ref"]:
                errors.append(f"{where}: state packet matrix_snapshot_ref mismatch")
            previous_ref, new_ref = payload.get("previous_state_packet_ref"), payload.get("state_packet_ref")
            if not _has_text(previous_ref) or not _has_text(new_ref) or previous_ref == new_ref:
                errors.append(f"{where}: state packet must have distinct previous and new packet refs")
            candidate_changed = payload.get("candidate_view_changed")
            candidate_ref = payload.get("candidate_view_snapshot_ref")
            if not isinstance(candidate_changed, bool) or not _has_text(candidate_ref):
                errors.append(f"{where}: candidate_view_changed and candidate_view_snapshot_ref must be explicit")
            reevaluation = reevaluations.get(cycle_id)
            if reevaluation is None or reevaluation[0] >= index:
                errors.append(f"{where}: state packet requires a preceding state_re_evaluated event for the same cycle")
            else:
                _, reevaluation_payload, new_candidate_snapshot_ref = reevaluation
                for event_field in (
                    "candidate_pool_ref", "candidate_interaction_review_ref",
                    "candidate_interaction_review_digest",
                ):
                    if payload.get(event_field) != reevaluation_payload.get(event_field):
                        errors.append(f"{where}: {event_field} differs from state re-evaluation")
                expected_changed = reevaluation_payload.get("evaluation_result") == "changed"
                if candidate_changed is not expected_changed:
                    errors.append(f"{where}: candidate_view_changed disagrees with state_re_evaluated result")
                if candidate_changed is True:
                    if not _has_text(new_candidate_snapshot_ref) or candidate_ref != new_candidate_snapshot_ref:
                        errors.append(f"{where}: changed candidate view must reference the snapshot created by this re-evaluation")
                elif candidate_ref != reevaluation_payload.get("base_snapshot_id"):
                    errors.append(f"{where}: unchanged candidate view must retain the re-evaluation base snapshot")
            state["stage"] = max(stage, 4)
            state["packet"] = {
                "state_packet_ref": new_ref,
                "matrix_snapshot_ref": matrix_ref,
                "candidate_view_snapshot_ref": candidate_ref,
            }

        elif kind == "seal_and_backup_reviewed":
            if stage != 4 or state["packet"] is None:
                errors.append(f"{where}: seal/backup review requires a reissued state packet")
            if not _has_text(payload.get("seal_ref")) or not _has_text(payload.get("backup_ref")):
                errors.append(f"{where}: seal_ref and backup_ref are required")
            if not _is_text_list(payload.get("reconsideration_refs")):
                errors.append(f"{where}: reconsideration_refs must be an explicit text list")
            if not _has_text(payload.get("review_status")):
                errors.append(f"{where}: review_status missing")
            state["stage"] = max(stage, 5)
            state["seal"] = True

        elif kind == "cycle_audit_completed":
            if stage != 5 or not state["seal"]:
                errors.append(f"{where}: cycle audit requires completed seal/backup review")
            ledger_refs = payload.get("ledger_event_refs")
            state_refs = payload.get("state_event_refs")
            if not _is_text_list(ledger_refs) or not _is_text_list(state_refs):
                errors.append(f"{where}: ledger_event_refs/state_event_refs must be explicit text lists")
            expected_ledger_refs = {
                reading["ledger_event_id"] for reading in state["injected"].values()
                if _has_text(reading.get("ledger_event_id"))
            }
            if isinstance(ledger_refs, list) and not expected_ledger_refs.issubset(set(ledger_refs)):
                errors.append(f"{where}: audit omits one or more ledger sources used by this cycle")
            required_state_refs = set()
            if state["matrix"] is not None and _has_text(state["matrix"].get("matrix_snapshot_ref")):
                required_state_refs.add(state["matrix"]["matrix_snapshot_ref"])
            if state["packet"] is not None:
                for field in ("state_packet_ref", "candidate_view_snapshot_ref"):
                    if _has_text(state["packet"].get(field)):
                        required_state_refs.add(state["packet"][field])
            if isinstance(state_refs, list) and not required_state_refs.issubset(set(state_refs)):
                errors.append(f"{where}: audit omits matrix/state packet/candidate snapshot reference")
            if not _has_text(payload.get("audit_ref")) or not _has_text(payload.get("cycle_status")):
                errors.append(f"{where}: audit_ref/cycle_status missing")
            if not _is_text_list(payload.get("limitations")):
                errors.append(f"{where}: limitations must be an explicit text list")
            state["stage"] = 6
            state["completed"] = True

    return errors


def _validate_evidence_judgements(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    event_by_id = {
        event.get("event_id"): event for event in events
        if isinstance(event, dict) and _has_text(event.get("event_id"))
    }
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict) or event.get("event_type") != "mechanism_evidence_judged":
            continue
        payload = event.get("payload", {})
        where = f"runtime_event[{index}]"
        if payload.get("judgement") not in {"成立", "证伪", "待核"}:
            errors.append(f"{where}: judgement must be 成立/证伪/待核")
        if payload.get("formal_state_changed") is not False:
            errors.append(f"{where}: evidence judgement cannot directly mutate formal registration state")
        if not all(_has_text(payload.get(key)) for key in (
            "cycle_id", "mechanism_id", "registration_id", "revision_id",
            "reading_ref", "ledger_event_id", "o_matrix_review_event_id", "reason_code",
        )):
            errors.append(f"{where}: evidence judgement identity and provenance references must be explicit")
        ledger = event_by_id.get(payload.get("ledger_event_id"))
        if ledger is None or ledger.get("event_type") != "ledger_append":
            errors.append(f"{where}: ledger_event_id must resolve to a ledger_append event")
        else:
            observations = ledger.get("payload", {}).get("raw_observations", [])
            found = isinstance(observations, list) and any(
                isinstance(item, dict) and item.get("reading_ref") == payload.get("reading_ref")
                for item in observations
            )
            if not found:
                errors.append(f"{where}: reading_ref is absent from referenced ledger observations")
        review = event_by_id.get(payload.get("o_matrix_review_event_id"))
        if review is None or review.get("event_type") != "reading_effectiveness_reviewed":
            errors.append(f"{where}: o_matrix_review_event_id must resolve to an O-matrix review")
        else:
            review_payload = review.get("payload", {})
            if review_payload.get("reading_ref") != payload.get("reading_ref"):
                errors.append(f"{where}: O-matrix review reading_ref mismatch")
            if review_payload.get("cycle_id") != payload.get("cycle_id"):
                errors.append(f"{where}: O-matrix review cycle_id mismatch")
            rows = review_payload.get("o_matrix_rows", [])
            if not any(
                isinstance(row, dict)
                and row.get("reading_ref") == payload.get("reading_ref")
                and row.get("mechanism_ref") in {
                    payload.get("registration_id"), payload.get("mechanism_id")
                }
                for row in rows
            ):
                errors.append(f"{where}: O-matrix review does not cover this mechanism and reading")
    return errors



def _validate_evidence_aggregates(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict) or event.get("event_type") != "mechanism_evidence_aggregated":
            continue
        p = event.get("payload", {})
        where = f"runtime_event[{index}]"
        if event.get("actor_module") != "engine":
            errors.append(f"{where}: evidence aggregation must be Engine-owned")
        if p.get("formal_state_changed") is not False:
            errors.append(f"{where}: aggregation cannot directly mutate formal state")
        if p.get("judgement") not in {"证伪", "待核"}:
            errors.append(f"{where}: aggregate judgement must be 证伪 or 待核")
        if p.get("death_confirmation_threshold_met") is not (p.get("judgement") == "证伪"):
            errors.append(f"{where}: threshold flag and aggregate judgement disagree")
        axes, summaries = p.get("required_axes"), p.get("axis_summaries")
        if not isinstance(axes, list) or not axes or not isinstance(summaries, dict):
            errors.append(f"{where}: required_axes and axis_summaries must be explicit")
        else:
            if set(axes) != set(summaries):
                errors.append(f"{where}: axis summaries must cover exactly the required axes")
            for axis, summary in summaries.items():
                if not isinstance(summary, dict):
                    errors.append(f"{where}: each axis summary must be an object")
                    continue
                count = summary.get("independent_observation_count")
                minimum = summary.get("minimum_required")
                refs = summary.get("reading_refs")
                groups = summary.get("independence_groups")
                if (not isinstance(count, int) or isinstance(count, bool) or count < 0
                        or not isinstance(minimum, int) or isinstance(minimum, bool) or minimum < 1
                        or not isinstance(refs, list) or len(refs) != count
                        or not isinstance(groups, list) or len(groups) != count
                        or summary.get("threshold_met") is not (count >= minimum)):
                    errors.append(f"{where}: malformed or inconsistent axis summary for {axis!r}")
            expected = all(
                isinstance(summaries.get(axis), dict)
                and summaries[axis].get("threshold_met") is True for axis in axes
            )
            if p.get("death_confirmation_threshold_met") is not expected:
                errors.append(f"{where}: aggregate threshold does not match all required axes")
        for field in ("reading_refs", "ledger_event_ids", "independence_groups",
                      "pending_reading_refs", "limitations"):
            if not isinstance(p.get(field), list):
                errors.append(f"{where}: {field} must be an explicit list")
        if not all(_has_text(p.get(k)) for k in (
            "aggregation_id", "mechanism_id", "registration_id", "revision_id", "policy_ref"
        )):
            errors.append(f"{where}: aggregation identity and policy references must be explicit")
    event_by_id = {
        e.get("event_id"): e for e in events
        if isinstance(e, dict) and _has_text(e.get("event_id"))
    }
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict) or event.get("event_type") != "registration_transition":
            continue
        p = event.get("payload", {})
        if p.get("cause") != "cross_round_own_axis_confirmation":
            continue
        where = f"runtime_event[{index}]"
        aggregate = event_by_id.get(p.get("aggregation_event_id"))
        if aggregate is None or aggregate.get("event_type") != "mechanism_evidence_aggregated":
            errors.append(f"{where}: cross-round death transition requires a stored evidence aggregation")
            continue
        ap = aggregate.get("payload", {})
        snap = event.get("identity_snapshot", {})
        if (ap.get("registration_id") != p.get("registration_id")
                or ap.get("mechanism_id") != snap.get("mechanism_id")
                or ap.get("revision_id") != p.get("from_revision_id")):
            errors.append(f"{where}: aggregate identity must match the prior registration revision")
        if ap.get("death_confirmation_threshold_met") is not True:
            errors.append(f"{where}: aggregate death threshold is not met")
        if (not set(ap.get("reading_refs", []) + ap.get("ledger_event_ids", []) + [p.get("aggregation_event_id")])
                .issubset(set(p.get("evidence_refs", [])))):
            errors.append(f"{where}: transition evidence_refs omit aggregate source evidence")
        if set(ap.get("required_axes", [])) != set(p.get("covered_axes", [])):
            errors.append(f"{where}: transition covered_axes differ from aggregate policy axes")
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
        errors.extend(_validate_diagnostic_cycles(rows))
    if not errors:
        from semantic_contract import validate_trace
        from candidate_view_contract import validate_candidate_view_events
        from knowledge_hook_receipts import validate_knowledge_hook_receipts
        errors.extend(validate_trace({"events": semantic}))
        errors.extend(_validate_migrations(rows))
        errors.extend(validate_candidate_view_events(rows))
        errors.extend(validate_knowledge_hook_receipts(rows))
        errors.extend(_validate_evidence_judgements(rows))
        errors.extend(_validate_evidence_aggregates(rows))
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
