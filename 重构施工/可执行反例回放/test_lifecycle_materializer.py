from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from lifecycle_materializer import (
    IdentityLifecycleCommands, IdentityLifecycleMaterializer,
    LifecycleMaterializationError,
)
from runtime_event_store import SQLiteRuntimeEventStore
from formal_registration_store import SQLiteRegistrationStore


def registration(case_id="CASE-A", mid="M-A", rid="REG-A", rev="REV-A", state="pending"):
    return {
        "actor_module": "engine", "event_type": "registration_created",
        "identity_snapshot": {"mechanism_id": mid, "registration_id": rid, "revision_id": rev},
        "payload": {
            "case_id": case_id, "mechanism_id": mid, "registration_id": rid,
            "revision_id": rev, "state": state,
        },
    }


def child_definition(subject):
    return {
        "causal_subject": subject,
        "causal_process": "a distinct physical process",
        "operating_preconditions": ["startup under load"],
        "result_boundary": "pressure does not recover",
        "falsifiable_axis": ["pressure response at startup"],
        "counterfactual_prediction": "normal pressure response falsifies the child claim",
    }


def candidate_row(mid="M-A", rid="REG-A", rev="REV-A", row_id="ROW-1", score=0.4):
    return {
        "view_row_id": row_id, "row_no": 1, "row_status": "active",
        "explanation_claim": "the pressure loss is caused by a leaking check valve",
        "composition_type": "single_mechanism",
        "member_registrations": [{
            "mechanism_id": mid, "registration_id": rid, "revision_id": rev,
            "registration_state": "pending",
        }],
        "confidence_value": score, "score_owner": "candidate_hypothesis",
        "score_basis_refs": ["CASE-EVIDENCE-1"], "score_inherited": False,
        "canonical_mechanism_id": mid, "alias_mechanism_ids": [],
        "display_payload": {"label": "check valve leakage"},
    }


class LifecycleMaterializerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "runtime.sqlite"
        self.store = SQLiteRuntimeEventStore(self.db)
        self.materializer = IdentityLifecycleMaterializer(self.db)
        self.registry = SQLiteRegistrationStore(self.db, lambda _ref, _claim: {})
        self.commands = IdentityLifecycleCommands(
            self.store, self.materializer, registration_store=self.registry
        )

    def tearDown(self):
        self.tmp.cleanup()

    def seed(self, *events):
        offset = len(self.store.list_events())
        for index, event in enumerate(events):
            self.store.append_batch([event], idempotency_key=f"seed-{offset + index}")

    def test_case_scoped_registration_projection_and_restart_recovery(self):
        self.seed(registration(), registration("CASE-B", "M-A", "REG-B", "REV-B"))
        projected = self.materializer.rebuild_from_store(self.store)
        self.assertEqual(set(projected), {"CASE-A", "CASE-B"})
        self.assertIn("REG-A", projected["CASE-A"]["registrations"])
        self.assertIn("REG-B", projected["CASE-B"]["registrations"])
        recovered = IdentityLifecycleMaterializer(self.db).rebuild_from_store(self.store)
        self.assertEqual(recovered["CASE-B"]["registrations"]["REG-B"]["state"], "pending")
        self.assertEqual(self.materializer.get_case("CASE-A")["case_id"], "CASE-A")

    def test_materializer_fails_closed_when_case_id_missing(self):
        event = registration()
        del event["payload"]["case_id"]
        with self.assertRaises(LifecycleMaterializationError):
            self.materializer.rebuild([{
                **event, "event_id": "E-1", "sequence": 1,
                "occurred_at": "2026-12-06T00:00:00+00:00",
            }])

    def test_split_creates_new_child_identities_and_preserves_parent(self):
        self.seed(registration())
        split_events = self.commands.split(
            case_id="CASE-A", parent_registration_id="REG-A",
            mapping_record_ref="MAP-SPLIT-1", evidence_mapping=[],
            idempotency_key="split-1",
            children=[
                {"definition_projection": child_definition("upstream valve fails to open"),
                 "child_claim": "upstream valve fails to open",
                 "falsification_axis_ref": "AXIS-A1"},
                {"definition_projection": child_definition("downstream pressure sensor drifts"),
                 "child_claim": "downstream pressure sensor drifts",
                 "falsification_axis_ref": "AXIS-A2"},
            ],
        )
        case = self.materializer.get_case("CASE-A")
        child_a, child_b = split_events[0]["payload"]["children"]
        self.assertTrue(child_a["mechanism_id"].startswith("MECH-SPLIT-"))
        self.assertTrue(child_a["registration_id"].startswith("REGI-SPLIT-"))
        self.assertEqual(case["registrations"]["REG-A"]["state"], "superseded")
        self.assertEqual(case["registrations"][child_a["registration_id"]]["parent_registration_id"], "REG-A")
        self.assertEqual(case["registrations"][child_b["registration_id"]]["state"], "pending")
        self.assertIsNotNone(self.registry.get_identity(child_a["mechanism_id"]))
        persisted = {x["registration_id"]: x for x in self.registry.list_registrations()}
        self.assertEqual(persisted[child_a["registration_id"]]["lifecycle_state"], "pending")
        self.assertEqual(len(case["splits"]), 1)

    def test_terminal_registration_can_reenter_only_as_new_pending_instance(self):
        self.seed(registration())
        self.commands.transition(
            case_id="CASE-A", registration_id="REG-A",
            to_state="dead", cause="own falsification axis confirmed",
            own_axis_evidence=True, evidence_refs=["OBS-1"], covered_axes=["pressure decay at startup"],
            idempotency_key="kill-reg-a",
        )
        new_event = registration("CASE-A", "M-A", "REG-A-NEW", "REV-A-NEW", "pending")
        self.store.append_batch([new_event], idempotency_key="reregister-after-death")
        case = self.materializer.rebuild_from_store(self.store)["CASE-A"]
        self.assertEqual(case["registrations"]["REG-A"]["state"], "dead")
        self.assertEqual(case["registrations"]["REG-A-NEW"]["state"], "pending")
        self.assertNotEqual(case["registrations"]["REG-A"]["registration_id"],
                            case["registrations"]["REG-A-NEW"]["registration_id"])

    def test_death_requires_own_axis_evidence_and_terminal_instance_cannot_revive(self):
        self.seed(registration())
        with self.assertRaises(LifecycleMaterializationError):
            self.commands.transition(
                case_id="CASE-A", registration_id="REG-A",
                to_state="dead", cause="own_axis_evidence",
                idempotency_key="death-without-evidence",
            )
        self.commands.transition(
            case_id="CASE-A", registration_id="REG-A",
            to_state="dead", cause="own_axis_evidence",
            own_axis_evidence=True, evidence_refs=["OBS-DEATH"],
            covered_axes=["pressure decay under startup load"],
            idempotency_key="valid-death",
        )
        with self.assertRaises(LifecycleMaterializationError):
            self.commands.transition(
                case_id="CASE-A", registration_id="REG-A",
                to_state="pending", cause="new observation",
                idempotency_key="revive-dead-registration",
            )

    def test_split_rejects_cross_case_parent(self):
        self.seed(registration("CASE-A", "M-A", "REG-A", "REV-A"),
                  registration("CASE-B", "M-B", "REG-B", "REV-B"))
        with self.assertRaises(LifecycleMaterializationError):
            self.commands.split(
                case_id="CASE-A", parent_registration_id="REG-B",
                mapping_record_ref="MAP", evidence_mapping=[], idempotency_key="bad-split",
                children=[],
            )

    def test_merge_rejects_cross_case_source_before_append(self):
        self.seed(registration("CASE-A", "M-A", "REG-A", "REV-A"),
                  registration("CASE-B", "M-B", "REG-B", "REV-B"))
        before = len(self.store.list_events())
        with self.assertRaises(LifecycleMaterializationError):
            self.commands.merge(
                case_id="CASE-A", canonical_mechanism_id="M-A",
                alias_mechanism_ids=["M-B"], source_registration_ids=["REG-A", "REG-B"],
                physical_causal_equivalence=True, premise_equivalence=True,
                axis_equivalence=True, evidence_applicability_rechecked=True,
                evidence_mapping_refs=["MAP-EVIDENCE"], idempotency_key="bad-merge",
            )
        self.assertEqual(len(self.store.list_events()), before)

    def test_merge_creates_pending_canonical_when_no_active_instance(self):
        self.seed(registration("CASE-A", "M-OLD", "REG-OLD", "REV-OLD"))
        transition = {
            "actor_module": "engine", "event_type": "registration_transition",
            "identity_snapshot": {"mechanism_id": "M-CAN", "registration_id": "REG-CAN-OLD",
                                  "revision_id": "REV-CAN-DEAD"},
            "payload": {"case_id": "CASE-A", "registration_id": "REG-CAN-OLD",
                        "to_state": "dead", "cause": "own_axis_evidence", "revision_id": "REV-CAN-DEAD",
                        "own_axis_evidence": True, "evidence_refs": ["OBS-CAN-DEAD"],
                        "covered_axes": ["canonical mechanism falsification axis"]},
        }
        # Seed a canonical history with a valid registration before its terminal transition.
        self.seed(registration("CASE-A", "M-CAN", "REG-CAN-OLD", "REV-CAN-OLD"))
        self.store.append_batch([transition], idempotency_key="kill-canonical")
        result = self.commands.merge(
            case_id="CASE-A", canonical_mechanism_id="M-CAN",
            alias_mechanism_ids=["M-OLD"], source_registration_ids=["REG-OLD"],
            physical_causal_equivalence=True, premise_equivalence=True,
            axis_equivalence=True, evidence_applicability_rechecked=True,
            evidence_mapping_refs=["MAP-1"], idempotency_key="merge-new-canonical",
        )
        self.assertEqual([x["event_type"] for x in result],
                         ["registration_created", "mechanism_merge"])
        case = self.materializer.get_case("CASE-A")
        merged = case["merges"][0]
        canonical = case["registrations"][merged["canonical_registration_id"]]
        self.assertEqual(canonical["state"], "pending")
        self.assertNotEqual(canonical["registration_id"], "REG-CAN-OLD")
        self.assertEqual(case["aliases"]["M-OLD"], "M-CAN")

    def test_merge_defensively_blocks_ambiguous_materialized_canonical_state(self):
        class SyntheticProjection:
            def rebuild_from_store(self, _store):
                return {"CASE-A": {
                    "registrations": {
                        "REG-C1": {"mechanism_id": "M-CAN", "registration_id": "REG-C1",
                                   "revision_id": "REV-C1", "state": "pending"},
                        "REG-C2": {"mechanism_id": "M-CAN", "registration_id": "REG-C2",
                                   "revision_id": "REV-C2", "state": "pending"},
                        "REG-ALIAS": {"mechanism_id": "M-ALIAS", "registration_id": "REG-ALIAS",
                                      "revision_id": "REV-A", "state": "pending"},
                    }, "aliases": {}, "merges": [], "splits": [], "snapshots": [],
                }}
        self.commands.materializer = SyntheticProjection()
        with self.assertRaises(LifecycleMaterializationError):
            self.commands.merge(
                case_id="CASE-A", canonical_mechanism_id="M-CAN",
                alias_mechanism_ids=["M-ALIAS"],
                source_registration_ids=["REG-C1", "REG-C2", "REG-ALIAS"],
                physical_causal_equivalence=True, premise_equivalence=True,
                axis_equivalence=True, evidence_applicability_rechecked=True,
                evidence_mapping_refs=["MAP-1"], idempotency_key="merge-ambiguous",
            )

    def test_d7_changed_builds_snapshot_and_unchanged_does_not(self):
        self.seed(registration())
        first = self.commands.reevaluate_candidate_view(
            case_id="CASE-A", diagnostic_state_ref="STATE-1",
            evaluation_reason="initial", rows=[candidate_row()], idempotency_key="reeval-1",
        )
        self.assertEqual([x["event_type"] for x in first],
                         ["state_re_evaluated", "candidate_view_snapshot_created"])
        second = self.commands.reevaluate_candidate_view(
            case_id="CASE-A", diagnostic_state_ref="STATE-2",
            evaluation_reason="new source facts; semantic candidate unchanged",
            rows=[candidate_row(row_id="ROW-2")], idempotency_key="reeval-2",
        )
        self.assertEqual([x["event_type"] for x in second], ["state_re_evaluated"])
        case = self.materializer.get_case("CASE-A")
        self.assertEqual(len(case["snapshots"]), 1)
        self.assertEqual(case["reevaluations"][-1]["evaluation_result"], "unchanged")

    def test_d7_changed_projection_rebuilds_full_snapshot_with_new_row_id(self):
        self.seed(registration())
        self.commands.reevaluate_candidate_view(
            case_id="CASE-A", diagnostic_state_ref="STATE-1",
            evaluation_reason="initial", rows=[candidate_row()], idempotency_key="reeval-a",
        )
        self.commands.reevaluate_candidate_view(
            case_id="CASE-A", diagnostic_state_ref="STATE-2",
            evaluation_reason="score changed",
            rows=[candidate_row(row_id="ROW-2", score=0.5)], idempotency_key="reeval-b",
        )
        case = self.materializer.get_case("CASE-A")
        self.assertEqual(len(case["snapshots"]), 2)
        self.assertEqual(case["snapshots"][1]["previous_snapshot_id"],
                         case["snapshots"][0]["snapshot_id"])
        self.assertNotEqual(case["snapshots"][1]["rows"][0]["view_row_id"],
                            case["snapshots"][0]["rows"][0]["view_row_id"])

    def test_two_cases_can_each_have_an_independent_d7_root_snapshot(self):
        self.seed(registration("CASE-A", "M-A", "REG-A", "REV-A"),
                  registration("CASE-B", "M-B", "REG-B", "REV-B"))
        self.commands.reevaluate_candidate_view(
            case_id="CASE-A", diagnostic_state_ref="STATE-A",
            evaluation_reason="case A initial", rows=[candidate_row()],
            idempotency_key="case-a-root",
        )
        row_b = candidate_row("M-B", "REG-B", "REV-B", "ROW-B")
        row_b["explanation_claim"] = "the pressure loss is caused by a worn pump seal"
        row_b["canonical_mechanism_id"] = "M-B"
        self.commands.reevaluate_candidate_view(
            case_id="CASE-B", diagnostic_state_ref="STATE-B",
            evaluation_reason="case B initial", rows=[row_b],
            idempotency_key="case-b-root",
        )
        recovered = self.materializer.rebuild_from_store(self.store)
        self.assertEqual(len(recovered["CASE-A"]["snapshots"]), 1)
        self.assertEqual(len(recovered["CASE-B"]["snapshots"]), 1)
        self.assertIsNone(recovered["CASE-A"]["snapshots"][0]["previous_snapshot_id"])
        self.assertIsNone(recovered["CASE-B"]["snapshots"][0]["previous_snapshot_id"])

    def test_projection_tampering_is_detected(self):
        self.seed(registration())
        self.materializer.rebuild_from_store(self.store)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE lifecycle_case_projection SET projection_json='{}' WHERE case_id='CASE-A'")
        with self.assertRaises(LifecycleMaterializationError):
            self.materializer.get_case("CASE-A")


if __name__ == "__main__":
    unittest.main()
