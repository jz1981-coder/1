from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from engine_knife_cycle_coordinator import (
    CycleCoordinationError,
    EngineKnifeCycleCoordinator,
)
from runtime_event_store import SQLiteRuntimeEventStore
from test_diagnostic_cycle_contract import (
    action_events,
    cycle_events,
    initial_view_events,
    registration_event,
)


def make_coordinator(temp_dir, executor=None):
    store = SQLiteRuntimeEventStore(Path(temp_dir) / "coordinator.sqlite")
    store.append_batch([registration_event()], idempotency_key="registration")
    store.append_batch(initial_view_events(), idempotency_key="initial-view")
    coordinator = EngineKnifeCycleCoordinator(
        event_store=store, engine_cycle_executor=executor
    )
    plan, report, ledger = action_events()
    coordinator.record_knife_plan(
        plan["payload"], idempotency_key="knife-plan"
    )
    coordinator.record_execution_report(
        report["payload"], idempotency_key="knife-report"
    )
    saved_ledger = coordinator.record_ledger_facts(
        ledger["payload"], idempotency_key="knife-ledger"
    )
    return coordinator, saved_ledger


class EngineKnifeCycleCoordinatorTests(unittest.TestCase):
    def test_candidate_evidence_matrix_is_exposed_as_read_only_engine_projection(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, _ledger = make_coordinator(temp)
            result = coordinator.project_candidate_evidence_matrix(
                candidate_view_snapshot_ref="CV-0"
            )
            self.assertEqual("CV-0", result["candidate_snapshot_ref"])
            self.assertEqual(1, result["candidate_count"])
            self.assertFalse(result["formal_state_changed"])
            self.assertEqual("保留，继续区分",
                             result["candidate_evidence"][0]["candidate_status"])
            self.assertFalse(any(
                event["event_type"] in {"registration_transition", "candidate_view_rebuilt"}
                for event in coordinator.list_events()
            ))

    def test_candidate_discrimination_projection_fails_closed_without_registered_predictions(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, _ledger = make_coordinator(temp)
            result = coordinator.project_candidate_discrimination_matrix(
                candidate_view_snapshot_ref="CV-0"
            )
            self.assertEqual("CV-0", result["candidate_snapshot_ref"])
            self.assertEqual([], result["pairwise_comparisons"])
            self.assertFalse(result["formal_state_changed"])
            self.assertTrue(all(
                item["coverage_status"] == "缺少预注册预测，不能据此规划区分检查"
                for item in result["candidate_axis_coverage"]
            ))
            self.assertFalse(any(
                event["event_type"] in {"registration_transition", "candidate_view_rebuilt"}
                for event in coordinator.list_events()
            ))

    def test_missing_engine_adjudicator_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, ledger = make_coordinator(temp)
            with self.assertRaisesRegex(CycleCoordinationError, "not configured"):
                coordinator.run_engine_cycle(
                    cycle_id="CYCLE-1",
                    previous_state_packet_ref="STATE-PACKET-0",
                    reading_injections=[{
                        "reading_event_id": "READING-1",
                        "reading_ref": "RAW-1",
                        "ledger_event_id": ledger["event_id"],
                        "action_id": "ACTION-1",
                        "action_plan_receipt_id": "PLAN-RECEIPT-1",
                        "target_identity_snapshot": {
                            "mechanism_id": "MECH-1",
                            "registration_id": "REG-1",
                            "revision_id": "REV-1",
                        },
                        "reported_by": "authorized_technician",
                        "reported_at": "unknown",
                        "observed_at": "unknown",
                    }],
                    reading_batch_idempotency_key="readings",
                    engine_batch_idempotency_key="engine-cycle",
                )
            self.assertFalse(any(
                event["event_type"] == "reading_injected"
                for event in coordinator.list_events()
            ))

    def test_trusted_engine_callback_closes_one_cycle(self):
        with tempfile.TemporaryDirectory() as temp:
            captured = {}

            def engine_executor(event_snapshot, cycle_id, previous_packet_ref):
                captured["event_count"] = len(event_snapshot)
                captured["cycle_id"] = cycle_id
                captured["previous_packet_ref"] = previous_packet_ref
                ledger_event = next(
                    event for event in reversed(event_snapshot)
                    if event["event_type"] == "ledger_append"
                    and event["payload"]["action_id"] == "ACTION-1"
                )
                # The synthetic callback stands in for an injected Engine-owned
                # adjudicator. It tests host orchestration only, not semantics.
                proposed = cycle_events(
                    ledger_event["event_id"], prefix="COORD"
                )[1:]
                # Let the append-only event store assign wall-clock timestamps
                # after the already-committed reading-injection prefix.
                for event in proposed:
                    event.pop("event_id", None)
                    event.pop("sequence", None)
                    event.pop("occurred_at", None)
                return proposed

            coordinator, ledger = make_coordinator(temp, engine_executor)
            result = coordinator.run_engine_cycle(
                cycle_id="CYCLE-1",
                previous_state_packet_ref="STATE-PACKET-0",
                reading_injections=[{
                    "reading_event_id": "READING-1",
                    "reading_ref": "RAW-1",
                    "ledger_event_id": ledger["event_id"],
                    "action_id": "ACTION-1",
                    "action_plan_receipt_id": "PLAN-RECEIPT-1",
                    "target_identity_snapshot": {
                        "mechanism_id": "MECH-1",
                        "registration_id": "REG-1",
                        "revision_id": "REV-1",
                    },
                    "reported_by": "authorized_technician",
                    "reported_at": "unknown",
                    "observed_at": "unknown",
                }],
                reading_batch_idempotency_key="readings",
                engine_batch_idempotency_key="engine-cycle",
            )
            self.assertEqual("CYCLE-1", result["cycle_id"])
            self.assertEqual("STATE-PACKET-1", result["state_packet_ref"])
            self.assertEqual("CV-0", result["candidate_view_snapshot_ref"])
            self.assertEqual("structurally_committed", result["cycle_status"])
            self.assertEqual("not_verified_by_coordinator", result["semantic_status"])
            self.assertEqual("CYCLE-1", captured["cycle_id"])
            events = coordinator.list_events()
            self.assertEqual([], coordinator._store.verify_chain())
            self.assertEqual(
                1, sum(event["event_type"] == "cycle_audit_completed" for event in events)
            )


    def test_cycle_fails_closed_when_engine_omits_candidate_interaction_review(self):
        with tempfile.TemporaryDirectory() as temp:
            def engine_executor(event_snapshot, cycle_id, previous_packet_ref):
                ledger_event = next(
                    event for event in reversed(event_snapshot)
                    if event["event_type"] == "ledger_append"
                    and event["payload"]["action_id"] == "ACTION-1"
                )
                proposed = [
                    event for event in cycle_events(ledger_event["event_id"], prefix="NO-INTERACTION")[1:]
                    if event["event_type"] != "candidate_interaction_reviewed"
                ]
                for event in proposed:
                    event.pop("event_id", None)
                    event.pop("sequence", None)
                    event.pop("occurred_at", None)
                return proposed

            coordinator, ledger = make_coordinator(temp, engine_executor)
            with self.assertRaisesRegex(CycleCoordinationError, "candidate interaction review"):
                coordinator.run_engine_cycle(
                    cycle_id="CYCLE-1",
                    previous_state_packet_ref="STATE-PACKET-0",
                    reading_injections=[{
                        "reading_event_id": "READING-1",
                        "reading_ref": "RAW-1",
                        "ledger_event_id": ledger["event_id"],
                        "action_id": "ACTION-1",
                        "action_plan_receipt_id": "PLAN-RECEIPT-1",
                        "target_identity_snapshot": {
                            "mechanism_id": "MECH-1",
                            "registration_id": "REG-1",
                            "revision_id": "REV-1",
                        },
                        "reported_by": "authorized_technician",
                        "reported_at": "unknown",
                        "observed_at": "unknown",
                    }],
                    reading_batch_idempotency_key="no-interaction-readings",
                    engine_batch_idempotency_key="no-interaction-cycle",
                )
            self.assertFalse(any(
                event["event_type"] == "state_re_evaluated"
                and event.get("payload", {}).get("cycle_id") == "CYCLE-1"
                for event in coordinator.list_events()
            ))

    def test_coordinator_persists_provenance_bound_evidence_judgement(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, ledger = make_coordinator(temp)
            prefix = cycle_events(ledger["event_id"], prefix="JUDGE")[:2]
            for event in prefix:
                event.pop("event_id", None)
                event.pop("sequence", None)
                event.pop("occurred_at", None)
            saved_prefix = coordinator._store.append_batch(
                prefix, idempotency_key="reading-and-review"
            )
            judgement_event = {
                "actor_module": "engine",
                "event_type": "mechanism_evidence_judged",
                "payload": {
                    "judgement_id": "J-1",
                    "cycle_id": "CYCLE-1",
                    "mechanism_id": "MECH-1",
                    "registration_id": "REG-1",
                    "revision_id": "REV-1",
                    "reading_ref": "RAW-1",
                    "ledger_event_id": ledger["event_id"],
                    "o_matrix_review_event_id": saved_prefix[1]["event_id"],
                    "judgement": "待核",
                    "reason_code": "limited_effectiveness",
                    "matched_prediction": None,
                    "formal_state_changed": False,
                    "limitations": ["fixture reading has no verified instrument metadata"],
                },
            }
            saved = coordinator.record_evidence_judgements(
                [judgement_event], idempotency_key="evidence-judgement"
            )
            self.assertEqual("mechanism_evidence_judged", saved[0]["event_type"])
            self.assertEqual([], coordinator._store.verify_chain())

    def test_cycle_can_reissue_packet_without_silently_dropping_candidates(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, ledger = make_coordinator(temp)
            prefix = cycle_events(ledger["event_id"], prefix="PACKET")[:4]
            for event in prefix:
                event.pop("event_id", None)
                event.pop("sequence", None)
                event.pop("occurred_at", None)
            saved = coordinator._store.append_batch(
                prefix, idempotency_key="packet-cycle-prefix"
            )
            interaction = cycle_events(ledger["event_id"], prefix="PACKET")[4]
            interaction.pop("event_id", None)
            interaction.pop("sequence", None)
            interaction.pop("occurred_at", None)
            coordinator._store.append_batch(
                [interaction], idempotency_key="packet-interaction-review"
            )
            injected, reviewed, _dual, matrix = saved
            judgement = {
                "actor_module": "engine",
                "event_type": "mechanism_evidence_judged",
                "payload": {
                    "judgement_id": "PACKET-J-1",
                    "cycle_id": "CYCLE-1",
                    "mechanism_id": "MECH-1",
                    "registration_id": "REG-1",
                    "revision_id": "REV-1",
                    "reading_ref": "RAW-1",
                    "ledger_event_id": ledger["event_id"],
                    "o_matrix_review_event_id": reviewed["event_id"],
                    "judgement": "待核",
                    "reason_code": "limited_effectiveness",
                    "matched_prediction": None,
                    "formal_state_changed": False,
                    "limitations": ["fixture lacks verified instrument and point"],
                },
            }
            coordinator.record_evidence_judgements(
                [judgement], idempotency_key="packet-judgement"
            )
            result = coordinator.reissue_unchanged_candidate_state_packet(
                cycle_id="CYCLE-1",
                previous_state_packet_ref="STATE-PACKET-0",
                matrix_snapshot_ref=matrix["payload"]["matrix_snapshot_ref"],
                candidate_view_snapshot_ref="CV-0",
                idempotency_key="packet-reissue",
            )
            self.assertFalse(result["candidate_view_changed"])
            self.assertEqual(1, result["candidate_count"])
            self.assertTrue(result["state_packet_ref"].startswith("STATE-PACKET-"))
            events = coordinator.list_events()
            self.assertEqual([], coordinator._store.verify_chain())
            self.assertEqual([], __import__("runtime_trace").validate_runtime_events(events))
            packet = next(
                item for item in events
                if item["event_type"] == "state_packet_reissued"
                and item["payload"]["cycle_id"] == "CYCLE-1"
            )
            self.assertEqual("CV-0", packet["payload"]["candidate_view_snapshot_ref"])
            self.assertFalse(packet["payload"]["candidate_view_changed"])

    def test_packet_reissue_fails_when_any_injected_reading_lacks_engine_judgement(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, ledger = make_coordinator(temp)
            prefix = cycle_events(ledger["event_id"], prefix="NOJUDGE")[:4]
            for event in prefix:
                event.pop("event_id", None)
                event.pop("sequence", None)
                event.pop("occurred_at", None)
            saved = coordinator._store.append_batch(
                prefix, idempotency_key="nojudge-cycle-prefix"
            )
            interaction = cycle_events(ledger["event_id"], prefix="NOJUDGE")[4]
            interaction.pop("event_id", None)
            interaction.pop("sequence", None)
            interaction.pop("occurred_at", None)
            coordinator._store.append_batch(
                [interaction], idempotency_key="nojudge-interaction-review"
            )
            with self.assertRaisesRegex(CycleCoordinationError, "Engine judgement"):
                coordinator.reissue_unchanged_candidate_state_packet(
                    cycle_id="CYCLE-1",
                    previous_state_packet_ref="STATE-PACKET-0",
                    matrix_snapshot_ref=saved[3]["payload"]["matrix_snapshot_ref"],
                    candidate_view_snapshot_ref="CV-0",
                    idempotency_key="nojudge-reissue",
                )
            self.assertFalse(any(
                item["event_type"] == "state_packet_reissued"
                for item in coordinator.list_events()
            ))

    def test_engine_callback_cannot_return_knife_owned_events(self):
        with tempfile.TemporaryDirectory() as temp:
            def invalid_executor(_events, cycle_id, _previous_packet):
                return [{
                    "actor_module": "knife",
                    "event_type": "knife_plan",
                    "payload": {
                        "cycle_id": cycle_id,
                        "action_id": "BAD",
                        "action_plan_receipt_id": "BAD-RECEIPT",
                        "target_identity_snapshot": {
                            "mechanism_id": "MECH-1",
                            "registration_id": "REG-1",
                            "revision_id": "REV-1",
                        },
                        "unknown_to_distinguish": "bad",
                    },
                }]

            coordinator, ledger = make_coordinator(temp, invalid_executor)
            with self.assertRaisesRegex(CycleCoordinationError, "outside the Engine cycle contract"):
                coordinator.run_engine_cycle(
                    cycle_id="CYCLE-1",
                    previous_state_packet_ref="STATE-PACKET-0",
                    reading_injections=[{
                        "reading_event_id": "READING-1",
                        "reading_ref": "RAW-1",
                        "ledger_event_id": ledger["event_id"],
                        "action_id": "ACTION-1",
                        "action_plan_receipt_id": "PLAN-RECEIPT-1",
                        "target_identity_snapshot": {
                            "mechanism_id": "MECH-1",
                            "registration_id": "REG-1",
                            "revision_id": "REV-1",
                        },
                        "reported_by": "authorized_technician",
                        "reported_at": "unknown",
                        "observed_at": "unknown",
                    }],
                    reading_batch_idempotency_key="readings",
                    engine_batch_idempotency_key="engine-cycle",
                )
            stored_types = [event["event_type"] for event in coordinator.list_events()]
            self.assertNotIn("state_packet_reissued", stored_types)


    def test_coordinator_runs_and_persists_engine_owned_evidence_judgement(self):
        with tempfile.TemporaryDirectory() as temp:
            coordinator, ledger = make_coordinator(temp)
            proposed = cycle_events(ledger["event_id"], prefix="ADJ")
            for event in proposed:
                event.pop("event_id", None)
                event.pop("sequence", None)
                event.pop("occurred_at", None)
            coordinator._store.append_batch(proposed, idempotency_key="complete-cycle-prefix")
            sealed_mechanisms = {
                "REG-1": {
                    "identity_snapshot": {
                        "mechanism_id": "MECH-1",
                        "registration_id": "REG-1",
                        "revision_id": "REV-1",
                    },
                    "survival_predicate": {
                        "field": "pressure", "operator": "between",
                        "value": [0.4, 0.5], "unit": "MPa",
                    },
                    "death_predicate": {
                        "field": "pressure", "operator": "lt",
                        "value": 0.2, "unit": "MPa",
                    },
                }
            }
            saved = coordinator.adjudicate_and_record_cycle_evidence(
                cycle_id="CYCLE-1",
                sealed_mechanisms=sealed_mechanisms,
                idempotency_key="engine-adjudication",
            )
            self.assertEqual(1, len(saved))
            self.assertEqual("mechanism_evidence_judged", saved[0]["event_type"])
            self.assertEqual("待核", saved[0]["payload"]["judgement"])
            self.assertIs(saved[0]["payload"]["formal_state_changed"], False)
            self.assertEqual([], coordinator._store.verify_chain())


if __name__ == "__main__":
    unittest.main()
