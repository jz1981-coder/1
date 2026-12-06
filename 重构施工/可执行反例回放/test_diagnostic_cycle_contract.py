from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone

from runtime_event_store import SQLiteRuntimeEventStore
from runtime_trace import validate_runtime_events
from candidate_view_contract import build_semantic_view_projection


IDENTITY = {
    "mechanism_id": "MECH-1",
    "registration_id": "REG-1",
    "revision_id": "REV-1",
}


def envelope(event_id, sequence, actor, kind, payload, identity_snapshot=None):
    event = {
        "event_id": event_id,
        "sequence": sequence,
        "occurred_at": (datetime(2026, 12, 6, tzinfo=timezone.utc)
                        + timedelta(seconds=sequence)).isoformat(),
        "actor_module": actor,
        "event_type": kind,
        "payload": payload,
    }
    if identity_snapshot is not None:
        event["identity_snapshot"] = dict(identity_snapshot)
    return event


def registration_event():
    return envelope(
        "EV-REG", 1, "engine", "registration_created",
        {
            "mechanism_id": IDENTITY["mechanism_id"],
            "registration_id": IDENTITY["registration_id"],
            "revision_id": IDENTITY["revision_id"],
            "state": "pending",
        },
        IDENTITY,
    )


def candidate_view_payload():
    return {
        "snapshot_id": "CV-0",
        "previous_snapshot_id": None,
        "re_evaluation_id": "RE-0",
        "rebuild_reason": "initial_build",
        "source_state_ref": "STATE-0",
        "candidate_count": 1,
        "sigma": 0.42,
        "rows": [{
            "view_row_id": "CV-0-ROW-1",
            "row_no": 1,
            "row_status": "active",
            "explanation_claim": "one mechanism explains the observed pressure behavior",
            "composition_type": "single_mechanism",
            "member_registrations": [{
                **IDENTITY,
                "registration_state": "pending",
            }],
            "confidence_value": 0.42,
            "score_owner": "candidate_hypothesis",
            "score_basis_refs": ["BASIS-1"],
            "score_inherited": False,
            "canonical_mechanism_id": "MECH-1",
            "alias_mechanism_ids": [],
            "display_payload": {"label": "test candidate"},
        }],
    }


def initial_view_events(first_sequence=2, prefix="EV"):
    payload = candidate_view_payload()
    reevaluation = envelope(
        f"{prefix}-REEVAL-0", first_sequence, "engine", "state_re_evaluated",
        {
            "re_evaluation_id": "RE-0",
            "cycle_id": "CYCLE-0",
            "diagnostic_state_ref": "STATE-0",
            "base_snapshot_id": None,
            "evaluation_reason": "initial_view_build",
            "semantic_view_projection": build_semantic_view_projection(payload),
            "evaluation_result": "changed",
        },
    )
    snapshot = envelope(
        f"{prefix}-SNAP-0", first_sequence + 1, "engine",
        "candidate_view_snapshot_created", payload,
    )
    return [reevaluation, snapshot]


def action_events(first_sequence=4, prefix="EV"):
    observation = [{"reading_ref": "RAW-1", "raw_value": "pressure gauge reported 0.45 MPa"}]
    plan = envelope(
        f"{prefix}-PLAN", first_sequence, "knife", "knife_plan",
        {
            "action_id": "ACTION-1",
            "action_plan_receipt_id": "PLAN-RECEIPT-1",
            "target_identity_snapshot": dict(IDENTITY),
            "unknown_to_distinguish": "whether the reading reflects the targeted mechanism",
        },
    )
    report = envelope(
        f"{prefix}-REPORT", first_sequence + 1, "knife", "knife_execution_report",
        {
            "action_id": "ACTION-1",
            "action_plan_receipt_id": "PLAN-RECEIPT-1",
            "target_identity_snapshot": dict(IDENTITY),
            "raw_observations": copy.deepcopy(observation),
            "execution_status": "executed",
        },
    )
    ledger = envelope(
        f"{prefix}-LEDGER", first_sequence + 2, "knife_ledger", "ledger_append",
        {
            "action_id": "ACTION-1",
            "action_plan_receipt_id": "PLAN-RECEIPT-1",
            "target_identity_snapshot": dict(IDENTITY),
            "raw_observations": copy.deepcopy(observation),
        },
    )
    return [plan, report, ledger]


def cycle_events(ledger_event_id, first_sequence=7, prefix="EV", candidate_changed=False):
    reading_id = "READING-1"
    reading_ref = "RAW-1"
    injected = envelope(
        f"{prefix}-READING", first_sequence, "engine", "reading_injected",
        {
            "cycle_id": "CYCLE-1",
            "reading_event_id": reading_id,
            "reading_ref": reading_ref,
            "source_type": "knife_ledger",
            "ledger_event_id": ledger_event_id,
            "action_id": "ACTION-1",
            "action_plan_receipt_id": "PLAN-RECEIPT-1",
            "target_identity_snapshot": dict(IDENTITY),
            "reported_by": "authorized_technician",
            "reported_at": "unknown",
            "observed_at": "unknown",
        },
    )
    reviewed = envelope(
        f"{prefix}-O", first_sequence + 1, "engine", "reading_effectiveness_reviewed",
        {
            "cycle_id": "CYCLE-1",
            "reading_event_id": reading_id,
            "reading_ref": reading_ref,
            "o_matrix_rows": [{
                "reading_ref": reading_ref,
                "mechanism_ref": "REG-1",
                "expected_under_mechanism": "pressure should remain within the defined comparison window",
                "observed_raw_ref": reading_ref,
                "effectiveness_grade": "limited",
                "instrument": "unknown",
                "measurement_point": "unknown",
                "timing": "same-window not confirmed",
                "device_state": "running",
                "trigger_window_match": "unknown",
                "comparability": "unknown",
                "topology_check_ref": "not_applicable",
                "arithmetic_consistency_ref": "not_applicable",
                "exclusion_eligibility": False,
                "limitations": ["instrument and measurement point are not recorded"],
            }],
        },
    )
    dual = envelope(
        f"{prefix}-DUAL", first_sequence + 2, "engine", "dual_layer_reordered",
        {
            "cycle_id": "CYCLE-1",
            "chain_ledger_ref": "CHAIN-LEDGER-1",
            "node_ledger_ref": "NODE-LEDGER-1",
            "review_order": ["chain", "node"],
        },
    )
    matrix = envelope(
        f"{prefix}-MATRIX", first_sequence + 3, "engine", "full_matrix_snapshotted",
        {
            "cycle_id": "CYCLE-1",
            "matrix_snapshot_ref": "MATRIX-1",
            "chain_ledger_ref": "CHAIN-LEDGER-1",
            "node_ledger_ref": "NODE-LEDGER-1",
            "death_row_refs": [],
            "death_cause_refs": [],
            "current_sequence_ref": "SEQUENCE-1",
            "candidate_count": 1,
            "sigma": 0.42,
        },
    )
    interaction_review = envelope(
        f"{prefix}-INTERACTION", first_sequence + 4, "engine", "candidate_interaction_reviewed",
        {
            "cycle_id": "CYCLE-1",
            "candidate_pool_ref": "POOL-1",
            "interaction_review_ref": "INTERACTION-REVIEW-1",
            "interaction_review_digest": "a" * 64,
            "reviewed_candidate_row_ids": ["CP-1"],
            "pair_review_count": 0,
            "joint_candidate_row_ids": [],
            "contract_status": "verified",
            "semantic_status": "not_assessed",
        },
    )
    next_view = candidate_view_payload()
    next_view["snapshot_id"] = "CV-1"
    next_view["previous_snapshot_id"] = "CV-0"
    next_view["re_evaluation_id"] = "RE-1"
    next_view["rebuild_reason"] = "candidate status changed after evidence adjudication"
    next_view["source_state_ref"] = "STATE-1"
    next_view["rows"][0]["explanation_claim"] = "updated candidate explanation after a newly adjudicated reading"
    next_view["rows"][0]["view_row_id"] = "CV-1-ROW-1"
    reevaluation_projection = build_semantic_view_projection(
        next_view if candidate_changed else candidate_view_payload()
    )
    reevaluation = envelope(
        f"{prefix}-REEVAL-1", first_sequence + 5, "engine", "state_re_evaluated",
        {
            "re_evaluation_id": "RE-1",
            "cycle_id": "CYCLE-1",
            "diagnostic_state_ref": "STATE-1",
            "base_snapshot_id": "CV-0",
            "evaluation_reason": "evidence was adjudicated against the current candidate set",
            "semantic_view_projection": reevaluation_projection,
            "evaluation_result": "changed" if candidate_changed else "unchanged",
            "candidate_pool_ref": "POOL-1",
            "candidate_interaction_review_ref": "INTERACTION-REVIEW-1",
            "candidate_interaction_review_digest": "a" * 64,
        },
    )
    snapshot = envelope(
        f"{prefix}-SNAP-1", first_sequence + 6, "engine", "candidate_view_rebuilt",
        next_view,
    ) if candidate_changed else None
    packet = envelope(
        f"{prefix}-PACKET", first_sequence + 7 if candidate_changed else first_sequence + 6,
        "engine", "state_packet_reissued",
        {
            "cycle_id": "CYCLE-1",
            "previous_state_packet_ref": "STATE-PACKET-0",
            "state_packet_ref": "STATE-PACKET-1",
            "matrix_snapshot_ref": "MATRIX-1",
            "candidate_view_snapshot_ref": "CV-1" if candidate_changed else "CV-0",
            "candidate_view_changed": candidate_changed,
            "candidate_pool_ref": "POOL-1",
            "candidate_interaction_review_ref": "INTERACTION-REVIEW-1",
            "candidate_interaction_review_digest": "a" * 64,
        },
    )
    seal = envelope(
        f"{prefix}-SEAL", first_sequence + 8 if candidate_changed else first_sequence + 7, "engine", "seal_and_backup_reviewed",
        {
            "cycle_id": "CYCLE-1",
            "seal_ref": "SEAL-1",
            "backup_ref": "BACKUP-1",
            "reconsideration_refs": [],
            "review_status": "reviewed",
        },
    )
    audit = envelope(
        f"{prefix}-AUDIT", first_sequence + (9 if candidate_changed else 8), "engine", "cycle_audit_completed",
        {
            "cycle_id": "CYCLE-1",
            "audit_ref": "AUDIT-1",
            "ledger_event_refs": [ledger_event_id],
            "state_event_refs": [
                "MATRIX-1", "STATE-PACKET-1", "CV-1" if candidate_changed else "CV-0"
            ],
            "cycle_status": "completed",
            "limitations": ["O-matrix evidence remains limited by unknown instrument and point"],
        },
    )
    result = [injected, reviewed, dual, matrix, interaction_review, reevaluation]
    if snapshot is not None:
        result.append(snapshot)
    result.extend([packet, seal, audit])
    return result


def valid_trace(candidate_changed=False):
    base = [registration_event()]
    base += initial_view_events(2)
    base += action_events(4)
    ledger_id = base[-1]["event_id"]
    base += cycle_events(ledger_id, 7, candidate_changed=candidate_changed)
    # Keep event sequence and timestamps strictly increasing after constructing
    # helper fragments with their own local sequence numbers.
    for index, event in enumerate(base, 1):
        event["sequence"] = index
        event["occurred_at"] = (datetime(2026, 12, 6, tzinfo=timezone.utc)
                                + timedelta(seconds=index)).isoformat()
    return base


class DiagnosticCycleContractTests(unittest.TestCase):
    def test_complete_seven_step_cycle_with_unchanged_candidate_view(self):
        self.assertEqual([], validate_runtime_events(valid_trace()))

    def test_changed_candidate_view_gets_new_snapshot_and_packet_reference(self):
        self.assertEqual([], validate_runtime_events(valid_trace(candidate_changed=True)))

    def test_state_re_evaluation_requires_preceding_interaction_review(self):
        trace = valid_trace()
        trace = [event for event in trace if event["event_type"] != "candidate_interaction_reviewed"]
        self.assertTrue(any(
            "preceding Engine candidate interaction review" in error
            for error in validate_runtime_events(trace)
        ))

    def test_state_packet_must_bind_the_same_interaction_review(self):
        trace = valid_trace()
        packet = next(event for event in trace if event["event_type"] == "state_packet_reissued")
        packet["payload"]["candidate_interaction_review_digest"] = "b" * 64
        self.assertTrue(any(
            "differs from state re-evaluation" in error
            for error in validate_runtime_events(trace)
        ))

    def test_partial_cycle_prefix_can_be_persisted_incrementally(self):
        trace = valid_trace()
        cut = next(i for i, event in enumerate(trace)
                   if event["event_type"] == "dual_layer_reordered")
        self.assertEqual([], validate_runtime_events(trace[:cut]))

    def test_dual_layer_must_follow_review_of_every_injected_reading(self):
        trace = valid_trace()
        index = next(i for i, event in enumerate(trace)
                     if event["event_type"] == "reading_effectiveness_reviewed")
        del trace[index]
        self.assertTrue(any("every injected reading" in error
                            for error in validate_runtime_events(trace)))

    def test_full_matrix_must_follow_dual_layer_reorder(self):
        trace = valid_trace()
        i = next(i for i, event in enumerate(trace)
                 if event["event_type"] == "dual_layer_reordered")
        j = next(i for i, event in enumerate(trace)
                 if event["event_type"] == "full_matrix_snapshotted")
        trace[i]["event_type"], trace[j]["event_type"] = trace[j]["event_type"], trace[i]["event_type"]
        trace[i]["payload"], trace[j]["payload"] = trace[j]["payload"], trace[i]["payload"]
        self.assertTrue(any("full matrix snapshot requires preceding dual-layer reorder" in error
                            for error in validate_runtime_events(trace)))

    def test_reading_must_reference_same_action_ledger_and_observation(self):
        trace = valid_trace()
        injected = next(e for e in trace if e["event_type"] == "reading_injected")
        injected["payload"]["ledger_event_id"] = "MISSING-LEDGER"
        errors = validate_runtime_events(trace)
        self.assertTrue(any("preceding ledger_append" in error for error in errors))

    def test_plan_execution_ledger_and_reading_share_plan_receipt_id(self):
        trace = valid_trace()
        ledger = next(e for e in trace if e["event_type"] == "ledger_append")
        ledger["payload"]["action_plan_receipt_id"] = "OTHER-PLAN"
        errors = validate_runtime_events(trace)
        self.assertTrue(any("action_plan_receipt_id differs" in error for error in errors))

    def test_knife_plan_cannot_submit_engine_owned_candidate_disposition(self):
        trace = valid_trace()
        plan = next(e for e in trace if e["event_type"] == "knife_plan")
        plan["payload"]["candidate_status"] = "dead"
        errors = validate_runtime_events(trace)
        self.assertTrue(any("Knife plan contains Engine-owned" in error for error in errors))

    def test_knife_ledger_cannot_submit_engine_owned_candidate_disposition(self):
        trace = valid_trace()
        ledger = next(e for e in trace if e["event_type"] == "ledger_append")
        ledger["payload"]["death_decision"] = "dead"
        errors = validate_runtime_events(trace)
        self.assertTrue(any("Knife ledger contains Engine-owned" in error for error in errors))

    def test_o_matrix_requires_measurement_provenance_fields(self):
        trace = valid_trace()
        review = next(e for e in trace if e["event_type"] == "reading_effectiveness_reviewed")
        del review["payload"]["o_matrix_rows"][0]["measurement_point"]
        errors = validate_runtime_events(trace)
        self.assertTrue(any("measurement_point" in error for error in errors))

    def test_state_packet_must_reference_this_cycles_matrix(self):
        trace = valid_trace()
        packet = next(e for e in trace if e["event_type"] == "state_packet_reissued")
        packet["payload"]["matrix_snapshot_ref"] = "OTHER-MATRIX"
        errors = validate_runtime_events(trace)
        self.assertTrue(any("matrix_snapshot_ref mismatch" in error for error in errors))

    def test_state_packet_candidate_snapshot_must_match_engine_reevaluation(self):
        trace = valid_trace()
        packet = next(e for e in trace if e["event_type"] == "state_packet_reissued")
        packet["payload"]["candidate_view_changed"] = True
        errors = validate_runtime_events(trace)
        self.assertTrue(any("candidate_view_changed disagrees" in error for error in errors))

    def test_cycle_audit_must_include_all_consumed_ledger_sources(self):
        trace = valid_trace()
        audit = next(e for e in trace if e["event_type"] == "cycle_audit_completed")
        audit["payload"]["ledger_event_refs"] = []
        errors = validate_runtime_events(trace)
        self.assertTrue(any("omits one or more ledger sources" in error for error in errors))

    def test_sqlite_store_accepts_complete_cycle_and_replays_it(self):
        with tempfile.TemporaryDirectory() as temp:
            store = SQLiteRuntimeEventStore(Path(temp) / "runtime.sqlite")
            store.append_batch([registration_event()], idempotency_key="registration")
            initial = initial_view_events()
            store.append_batch(initial, idempotency_key="initial-view")
            actions = action_events()
            store.append_batch(actions, idempotency_key="action")
            ledger_id = store.list_events()[-1]["event_id"]
            store.append_batch(
                cycle_events(ledger_id, prefix="STORED"),
                idempotency_key="diagnostic-cycle",
            )
            self.assertEqual([], store.verify_chain())
            types = [event["event_type"] for event in store.list_events()]
            for required_type in (
                "reading_injected", "reading_effectiveness_reviewed",
                "dual_layer_reordered", "full_matrix_snapshotted",
                "state_packet_reissued", "seal_and_backup_reviewed",
                "cycle_audit_completed",
            ):
                self.assertIn(required_type, types)


if __name__ == "__main__":
    unittest.main()
