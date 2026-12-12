from __future__ import annotations

import unittest

from cross_round_evidence_ledger import (
    CrossRoundEvidenceError, aggregate_cross_round_evidence,
)
from runtime_trace import validate_runtime_events
from engine_knife_cycle_coordinator import EngineKnifeCycleCoordinator


IDENTITY = {
    "mechanism_id": "MECH-X",
    "registration_id": "REG-X",
    "revision_id": "REV-X",
}
POLICY = {
    "policy_ref": "SEALED-POLICY-1",
    "required_axes": ["chain::pressure_drop", "node::return_flow"],
    "min_independent_observations_per_axis": 2,
}


def evidence_triplet(index: int, axis: str, judgement: str = "证伪", layer: str = "node"):
    cycle = f"CYCLE-{index}"
    reading = f"READ-{index}"
    action = f"ACTION-{index}"
    ledger_id = f"LEDGER-{index}"
    review_id = f"REVIEW-{index}"
    obs = {
        "reading_ref": reading,
        "values": {"value": index},
        "units": {"value": "unit"},
        "independence_group": f"SOURCE-GROUP-{index}",
        "source_independence_ref": f"SOURCE-{index}",
    }
    return [
        {
            "event_id": ledger_id, "event_type": "ledger_append",
            "payload": {
                "action_id": action, "action_plan_receipt_id": f"PLAN-{index}",
                "target_identity_snapshot": IDENTITY,
                "raw_observations": [obs],
            },
        },
        {
            "event_id": f"INJECT-{index}", "event_type": "reading_injected",
            "payload": {
                "cycle_id": cycle, "reading_event_id": f"READING-EVENT-{index}",
                "reading_ref": reading, "source_type": "knife_ledger",
                "ledger_event_id": ledger_id, "action_id": action,
                "action_plan_receipt_id": f"PLAN-{index}",
                "target_identity_snapshot": IDENTITY,
            },
        },
        {
            "event_id": review_id, "event_type": "reading_effectiveness_reviewed",
            "payload": {
                "cycle_id": cycle, "reading_event_id": f"READING-EVENT-{index}",
                "reading_ref": reading,
                "o_matrix_rows": [{
                    "reading_ref": reading, "mechanism_ref": "REG-X",
                    "measurement_axis": axis, "evidence_layer": layer,
                    "effectiveness_grade": "effective",
                }],
            },
        },
        {
            "event_id": f"JUDGEMENT-{index}", "event_type": "mechanism_evidence_judged",
            "payload": {
                "cycle_id": cycle, "mechanism_id": "MECH-X",
                "registration_id": "REG-X", "revision_id": "REV-X",
                "reading_ref": reading, "ledger_event_id": ledger_id,
                "o_matrix_review_event_id": review_id,
                "judgement": judgement, "reason_code": "registered_prediction_matched",
            },
        },
    ]


class CrossRoundEvidenceLedgerTests(unittest.TestCase):
    def test_two_independent_observations_per_required_layer_axis_meet_policy(self):
        events = (
            evidence_triplet(1, "pressure_drop", layer="chain")
            + evidence_triplet(2, "pressure_drop", layer="chain")
            + evidence_triplet(3, "return_flow", layer="node")
            + evidence_triplet(4, "return_flow", layer="node")
        )
        result = aggregate_cross_round_evidence(
            events=events, mechanism_identity=IDENTITY,
            death_confirmation_policy=POLICY,
        )
        self.assertTrue(result["death_confirmation_threshold_met"])
        self.assertEqual("证伪", result["judgement"])
        self.assertEqual(2, result["axis_summaries"]["chain::pressure_drop"]["independent_observation_count"])
        self.assertEqual(2, result["axis_summaries"]["node::return_flow"]["independent_observation_count"])
        self.assertFalse(result["formal_state_changed"])

    def test_one_layer_axis_short_keeps_entire_aggregate_pending(self):
        events = (
            evidence_triplet(1, "pressure_drop", layer="chain")
            + evidence_triplet(2, "pressure_drop", layer="chain")
            + evidence_triplet(3, "return_flow", layer="node")
        )
        result = aggregate_cross_round_evidence(
            events=events, mechanism_identity=IDENTITY,
            death_confirmation_policy=POLICY,
        )
        self.assertFalse(result["death_confirmation_threshold_met"])
        self.assertEqual("待核", result["judgement"])
        self.assertFalse(result["axis_summaries"]["node::return_flow"]["threshold_met"])

    def test_node_evidence_cannot_substitute_for_chain_axis(self):
        events = (
            evidence_triplet(1, "pressure_drop", layer="node")
            + evidence_triplet(2, "pressure_drop", layer="node")
            + evidence_triplet(3, "return_flow", layer="node")
            + evidence_triplet(4, "return_flow", layer="node")
        )
        result = aggregate_cross_round_evidence(
            events=events, mechanism_identity=IDENTITY,
            death_confirmation_policy=POLICY,
        )
        self.assertFalse(result["death_confirmation_threshold_met"])
        self.assertEqual(0, result["axis_summaries"]["chain::pressure_drop"]["independent_observation_count"])

    def test_same_action_or_source_cannot_be_counted_twice(self):
        events = evidence_triplet(1, "pressure_drop") + evidence_triplet(2, "pressure_drop")
        events[5]["payload"]["action_id"] = "ACTION-1"
        events[4]["payload"]["action_id"] = "ACTION-1"
        events[4]["payload"]["raw_observations"][0]["independence_group"] = "SOURCE-GROUP-1"
        events[4]["payload"]["raw_observations"][0]["source_independence_ref"] = "SOURCE-1"
        result = aggregate_cross_round_evidence(
            events=events, mechanism_identity=IDENTITY,
            death_confirmation_policy={
                "policy_ref": "P", "required_axes": ["node::pressure_drop"],
                "min_independent_observations_per_axis": 2,
            },
        )
        self.assertEqual(1, result["axis_summaries"]["node::pressure_drop"]["independent_observation_count"])
        self.assertFalse(result["death_confirmation_threshold_met"])

    def test_duplicate_judgement_for_same_reading_is_rejected(self):
        events = evidence_triplet(1, "pressure_drop")
        events.append(dict(events[-1], event_id="JUDGEMENT-DUPLICATE"))
        with self.assertRaisesRegex(CrossRoundEvidenceError, "multiple judgement"):
            aggregate_cross_round_evidence(
                events=events, mechanism_identity=IDENTITY,
                death_confirmation_policy={
                    "policy_ref": "P", "required_axes": ["node::pressure_drop"],
                    "min_independent_observations_per_axis": 1,
                },
            )

    def test_same_reading_reposted_in_another_cycle_is_rejected_as_duplicate(self):
        first = evidence_triplet(1, "pressure_drop")
        second = evidence_triplet(2, "pressure_drop")
        second[1]["payload"]["reading_ref"] = "READ-1"
        second[2]["payload"]["reading_ref"] = "READ-1"
        second[3]["payload"]["reading_ref"] = "READ-1"
        second[3]["payload"]["ledger_event_id"] = "LEDGER-2"
        with self.assertRaisesRegex(CrossRoundEvidenceError, "multiple judgement"):
            aggregate_cross_round_evidence(
                events=first + second, mechanism_identity=IDENTITY,
                death_confirmation_policy={
                    "policy_ref": "P", "required_axes": ["node::pressure_drop"],
                    "min_independent_observations_per_axis": 1,
                },
            )

    def test_survival_evidence_blocks_death_confirmation(self):
        events = (
            evidence_triplet(1, "pressure_drop", "证伪")
            + evidence_triplet(2, "pressure_drop", "成立")
        )
        result = aggregate_cross_round_evidence(
            events=events, mechanism_identity=IDENTITY,
            death_confirmation_policy={
                "policy_ref": "P", "required_axes": ["node::pressure_drop"],
                "min_independent_observations_per_axis": 1,
            },
        )
        summary = result["axis_summaries"]["node::pressure_drop"]
        self.assertFalse(result["death_confirmation_threshold_met"])
        self.assertEqual(1, summary["survival_observation_count"])
        self.assertTrue(summary["conflict"])
        self.assertEqual("待核", result["judgement"])

    def test_unresolved_evidence_blocks_death_confirmation(self):
        events = (
            evidence_triplet(1, "pressure_drop", "证伪")
            + evidence_triplet(2, "pressure_drop", "待核")
        )
        result = aggregate_cross_round_evidence(
            events=events, mechanism_identity=IDENTITY,
            death_confirmation_policy={
                "policy_ref": "P", "required_axes": ["node::pressure_drop"],
                "min_independent_observations_per_axis": 1,
            },
        )
        self.assertFalse(result["death_confirmation_threshold_met"])
        self.assertEqual(1, result["axis_summaries"]["node::pressure_drop"]["unresolved_observation_count"])

    def test_aggregate_event_shape_rejects_inconsistent_threshold(self):
        event = {
            "event_id": "AGG-1", "sequence": 1,
            "occurred_at": "2026-12-06T00:00:00+00:00",
            "actor_module": "engine", "event_type": "mechanism_evidence_aggregated",
            "payload": {
                "aggregation_id": "AGG-1", **IDENTITY, "policy_ref": "P",
                "required_axes": ["node::pressure_drop"],
                "axis_summaries": {
                    "node::pressure_drop": {
                        "independent_observation_count": 1,
                        "minimum_required": 2, "threshold_met": False,
                        "reading_refs": ["READ-1"], "independence_groups": ["GROUP-1"],
                    },
                },
                "death_confirmation_threshold_met": True,
                "judgement": "证伪", "reading_refs": ["READ-1"],
                "ledger_event_ids": ["LEDGER-1"], "independence_groups": ["GROUP-1"],
                "pending_reading_refs": [], "formal_state_changed": False,
                "limitations": [],
            },
        }
        errors = validate_runtime_events([event])
        self.assertTrue(any("aggregate threshold" in error or "threshold flag" in error for error in errors))

    def test_coordinator_recomputes_aggregate_before_formal_death_transition(self):
        class MemoryStore:
            def __init__(self, events):
                self.events = [dict(event) for event in events]
            def list_events(self):
                return [dict(event) for event in self.events]
            def append_batch(self, incoming, *, idempotency_key):
                saved = []
                for index, raw in enumerate(incoming, 1):
                    event = dict(raw)
                    event["event_id"] = f"STORE-{len(self.events) + index}"
                    event["sequence"] = len(self.events) + index
                    event["occurred_at"] = f"2026-12-06T00:00:{len(self.events) + index:02d}+00:00"
                    self.events.append(event)
                    saved.append(event)
                return saved

        class LifecycleSpy:
            def __init__(self):
                self.call = None
            def transition(self, **kwargs):
                self.call = kwargs
                return [{"event_type": "registration_transition", "payload": kwargs}]

        evidence = (
            evidence_triplet(1, "pressure_drop", layer="chain")
            + evidence_triplet(2, "pressure_drop", layer="chain")
            + evidence_triplet(3, "return_flow", layer="node")
            + evidence_triplet(4, "return_flow", layer="node")
        )
        store = MemoryStore(evidence)
        coordinator = EngineKnifeCycleCoordinator(event_store=store)
        aggregate = coordinator.aggregate_cross_round_evidence(
            mechanism_identity=IDENTITY, death_confirmation_policy=POLICY,
            idempotency_key="aggregate-1",
        )
        lifecycle = LifecycleSpy()
        result = coordinator.confirm_registration_death_from_aggregate(
            lifecycle_commands=lifecycle, case_id="CASE-X", registration_id="REG-X",
            aggregation_event_id=aggregate["event_id"], mechanism_identity=IDENTITY,
            death_confirmation_policy=POLICY, idempotency_key="death-1",
        )
        self.assertEqual(1, len(result))
        self.assertEqual("dead", lifecycle.call["to_state"])
        self.assertTrue(lifecycle.call["own_axis_evidence"])
        self.assertEqual(POLICY["required_axes"], lifecycle.call["covered_axes"])
        self.assertIn(aggregate["event_id"], lifecycle.call["evidence_refs"])

    def test_coordinator_refuses_transition_if_sources_change_after_aggregation(self):
        class MemoryStore:
            def __init__(self, events):
                self.events = [dict(event) for event in events]
            def list_events(self):
                return [dict(event) for event in self.events]
            def append_batch(self, incoming, *, idempotency_key):
                event = dict(incoming[0])
                event["event_id"] = "AGG-STORE"
                event["sequence"] = len(self.events) + 1
                event["occurred_at"] = "2026-12-06T00:01:00+00:00"
                self.events.append(event)
                return [event]

        class LifecycleSpy:
            def transition(self, **kwargs):
                raise AssertionError("formal transition must not be called")

        evidence = (
            evidence_triplet(1, "pressure_drop", layer="chain")
            + evidence_triplet(2, "pressure_drop", layer="chain")
            + evidence_triplet(3, "return_flow", layer="node")
            + evidence_triplet(4, "return_flow", layer="node")
        )
        store = MemoryStore(evidence)
        coordinator = EngineKnifeCycleCoordinator(event_store=store)
        aggregate = coordinator.aggregate_cross_round_evidence(
            mechanism_identity=IDENTITY, death_confirmation_policy=POLICY,
            idempotency_key="aggregate-2",
        )
        store.events[0]["payload"]["raw_observations"][0]["independence_group"] = "ALTERED"
        with self.assertRaisesRegex(Exception, "fresh cross-round evidence"):
            coordinator.confirm_registration_death_from_aggregate(
                lifecycle_commands=LifecycleSpy(), case_id="CASE-X",
                registration_id="REG-X", aggregation_event_id=aggregate["event_id"],
                mechanism_identity=IDENTITY, death_confirmation_policy=POLICY,
                idempotency_key="death-2",
            )


if __name__ == "__main__":
    unittest.main()
