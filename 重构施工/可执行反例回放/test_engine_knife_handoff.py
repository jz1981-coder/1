import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace

from engine_knife_handoff import (build_engine_knife_handoff, build_engine_knife_handoff_from_trusted_state, resolve_candidate_snapshot_from_event_store, EngineKnifeHandoffError)
from test_knife_prediction_pipeline import handoff
from test_diagnostic_cycle_contract import candidate_view_payload, registration_event, initial_view_events
from runtime_event_store import SQLiteRuntimeEventStore

class FakeRegistrationStore:
    def __init__(self):
        h = handoff()
        self.defs = {
            "M-A": h["mechanism_definitions"]["R-A"]["definition_projection"],
            "M-B": h["mechanism_definitions"]["R-B"]["definition_projection"],
        }
    def list_registrations(self):
        return [
            {"registration_id": "R-A", "mechanism_id": "M-A", "lifecycle_revision_id": "V-A", "lifecycle_state": "active", "case_id": "CASE-1"},
            {"registration_id": "R-B", "mechanism_id": "M-B", "lifecycle_revision_id": "V-B", "lifecycle_state": "active", "case_id": "CASE-1"},
        ]
    def list_receipts(self):
        return [
            SimpleNamespace(registration_id="R-A", mechanism_id="M-A", registration_revision_id="V-A", case_id="CASE-1", resolution_artifact_ref="HOST-DEF-A"),
            SimpleNamespace(registration_id="R-B", mechanism_id="M-B", registration_revision_id="V-B", case_id="CASE-1", resolution_artifact_ref="HOST-DEF-B"),
        ]
    def get_identity(self, mechanism_id):
        return {"definition_projection": self.defs[mechanism_id]}

class EngineKnifeHandoffTests(unittest.TestCase):
    def test_handoff_resolves_current_identity_and_axis_sources(self):
        h = handoff()
        result = build_engine_knife_handoff(
            case_id="CASE-1", state_packet_ref="STATE-1",
            candidate_snapshot=h["candidate_snapshot"],
            symptom_facts=[{"fact_id": "S1", "description": "machine stalls", "source_ref": "SYM-1", "materiality": "critical"}],
            registration_store=FakeRegistrationStore(),
            resolve_axis_source=lambda identity, axis: "AXIS-SOURCE-" + identity["registration_id"],
            resolve_knowledge_refs=lambda identity: ["KB-" + identity["registration_id"]],
        )
        self.assertEqual("HOST-DEF-A", result["mechanism_definitions"]["R-A"]["definition_source_ref"])
        self.assertEqual("AXIS-SOURCE-R-B", result["mechanism_definitions"]["R-B"]["axis_sources"]["control_voltage"])
        self.assertEqual(["KB-R-A"], result["mechanism_definitions"]["R-A"]["knowledge_refs"])

    def test_pending_nonterminal_registration_is_valid_for_candidate_handoff(self):
        h = handoff()
        store = FakeRegistrationStore()
        rows = store.list_registrations()
        for row in rows:
            row["lifecycle_state"] = "pending"
        store.list_registrations = lambda: rows
        for candidate in h["candidate_snapshot"]["rows"]:
            candidate["member_registrations"][0]["registration_state"] = "pending"
        result = build_engine_knife_handoff(
            case_id="CASE-1", state_packet_ref="STATE-PENDING",
            candidate_snapshot=h["candidate_snapshot"],
            symptom_facts=h["symptom_facts"],
            registration_store=store,
            resolve_axis_source=lambda identity, axis: "AXIS-" + identity["registration_id"],
            resolve_knowledge_refs=lambda identity: ["KB-" + identity["registration_id"]],
        )
        self.assertEqual(2, len(result["mechanism_definitions"]))

    def test_terminal_registration_is_rejected_for_candidate_handoff(self):
        h = handoff()
        store = FakeRegistrationStore()
        rows = store.list_registrations()
        rows[0]["lifecycle_state"] = "dead"
        store.list_registrations = lambda: rows
        with self.assertRaisesRegex(EngineKnifeHandoffError, "non-terminal registration"):
            build_engine_knife_handoff(
                case_id="CASE-1", state_packet_ref="STATE-DEAD",
                candidate_snapshot=h["candidate_snapshot"],
                symptom_facts=h["symptom_facts"],
                registration_store=store,
                resolve_axis_source=lambda identity, axis: "AXIS-" + identity["registration_id"],
                resolve_knowledge_refs=lambda identity: ["KB-" + identity["registration_id"]],
            )

    def test_stale_revision_is_blocked(self):
        h = handoff()
        h["candidate_snapshot"]["rows"][0]["member_registrations"][0]["revision_id"] = "OLD"
        with self.assertRaises(EngineKnifeHandoffError):
            build_engine_knife_handoff(
                case_id="CASE-1", state_packet_ref="STATE-1",
                candidate_snapshot=h["candidate_snapshot"],
                symptom_facts=h["symptom_facts"],
                registration_store=FakeRegistrationStore(),
                resolve_axis_source=lambda identity, axis: "AXIS-SOURCE",
                resolve_knowledge_refs=lambda identity: ["KB-" + identity["registration_id"]],
            )

    def test_missing_trusted_knowledge_refs_are_blocked(self):
        h = handoff()
        with self.assertRaises(EngineKnifeHandoffError):
            build_engine_knife_handoff(
                case_id="CASE-1", state_packet_ref="STATE-1",
                candidate_snapshot=h["candidate_snapshot"],
                symptom_facts=h["symptom_facts"],
                registration_store=FakeRegistrationStore(),
                resolve_axis_source=lambda identity, axis: "AXIS-SOURCE",
                resolve_knowledge_refs=lambda identity: [],
            )

    def test_trusted_state_builder_binds_packet_snapshot_and_lifecycle_provenance(self):
        snapshot = candidate_view_payload()
        snapshot["case_id"] = "CASE-1"
        snapshot["rows"][0]["member_registrations"][0]["registration_state"] = "active"
        definition = {
            "causal_subject": "chain conveyor drive interface",
            "causal_process": "drive transfer is interrupted under torque",
            "operating_preconditions": ["machine_running"],
            "result_boundary": "explains drive transfer interruption only",
            "falsifiable_axis": ["chain drive transmission integrity"],
            "counterfactual_prediction": "an intact transfer path throughout a valid fault window contradicts this mechanism",
        }
        class Store:
            def list_registrations(self):
                return [{
                    "registration_id": "REG-1", "mechanism_id": "MECH-1",
                    "lifecycle_revision_id": "REV-1", "lifecycle_state": "active", "case_id": "CASE-1",
                    "case_id": "CASE-1",
                }]
            def list_receipts(self):
                return [SimpleNamespace(
                    registration_id="REG-1", mechanism_id="MECH-1",
                    registration_revision_id="REV-1", case_id="CASE-1",
                    resolution_artifact_ref="HOST-REGISTRATION-RECEIPT",
                )]
            def get_identity(self, mechanism_id):
                return {"definition_projection": definition}
        packet = {
            "host_verified": True, "state_packet_ref": "STATE-1",
            "state_packet_artifact_ref": "HOST-STATE-PACKET",
            "state_packet_event_hash": "a" * 64,
            "event_store_chain_verified": True, "case_id": "CASE-1",
            "candidate_snapshot_ref": "CV-0",
            "asset_topology_snapshot": {
                "snapshot_id": "HOST-TOPOLOGY-1",
                "nodes": [{
                    "node_id": "NODE-BEARING-1",
                    "component_id": "COMP-BEARING-1",
                    "source_ref": "ASSET-DRAWING-1",
                }],
            },
            "symptom_facts": [{
                "fact_id": "S-1", "description": "chain stalls at station 3",
                "source_ref": "SYMPTOM-1", "materiality": "critical",
            }],
        }
        snapshot_source = {
            "host_verified": True, "candidate_snapshot_ref": "CV-0",
            "candidate_snapshot_event_ref": "HOST-CANDIDATE-SNAPSHOT-EVENT",
            "candidate_snapshot_event_hash": "b" * 64,
            "event_store_chain_verified": True, "snapshot": snapshot,
        }
        result = build_engine_knife_handoff_from_trusted_state(
            state_packet_ref="STATE-1",
            resolve_state_packet=lambda ref: packet if ref == "STATE-1" else None,
            resolve_candidate_snapshot=lambda ref: snapshot_source if ref == "CV-0" else None,
            registration_store=Store(),
            resolve_axis_source=lambda identity, axis: "AXIS-REG-1",
            resolve_knowledge_refs=lambda identity: ["KB-REG-1"],
        )
        attestation = result["engine_source_attestation"]
        self.assertEqual("host_verified", attestation["verification_status"])
        self.assertEqual("CV-0", attestation["candidate_snapshot_ref"])
        self.assertEqual("STATE-1", attestation["state_packet_ref"])
        self.assertTrue(attestation["event_store_chain_verified"])
        self.assertEqual(packet["asset_topology_snapshot"], result["asset_topology_snapshot"])
        self.assertEqual(64, len(attestation["asset_topology_snapshot_digest"]))
        self.assertEqual("active", result["candidate_snapshot"]["rows"][0]["member_registrations"][0]["registration_state"])

    def test_candidate_snapshot_resolves_from_hash_verified_engine_event_stream(self):
        with tempfile.TemporaryDirectory() as temp:
            store = SQLiteRuntimeEventStore(Path(temp) / "runtime.sqlite")
            registration = registration_event()
            registration["payload"]["case_id"] = "CASE-1"
            store.append_batch([registration], idempotency_key="REGISTRATION")
            view_events = initial_view_events()
            for event in view_events:
                event["payload"]["case_id"] = "CASE-1"
                if event["event_type"] == "candidate_view_snapshot_created":
                    event["payload"]["case_id"] = "CASE-1"
            store.append_batch(view_events, idempotency_key="INITIAL-VIEW")
            verified_records = store.list_verified_event_records()
            snapshot_records = [
                item for item in verified_records
                if item["event"].get("event_type") == "candidate_view_snapshot_created"
            ]
            self.assertEqual(1, len(snapshot_records))
            self.assertIsInstance(snapshot_records[0]["event"].get("event_id"), str)
            self.assertEqual(64, len(snapshot_records[0]["event_hash"]))
            resolved = resolve_candidate_snapshot_from_event_store(
                event_store=store, candidate_snapshot_ref="CV-0", case_id="CASE-1"
            )
            self.assertTrue(resolved["host_verified"])
            self.assertTrue(resolved["event_store_chain_verified"])
            self.assertEqual("CV-0", resolved["snapshot"]["snapshot_id"])
            self.assertEqual("CV-0", resolved["candidate_snapshot_ref"])
            with self.assertRaisesRegex(EngineKnifeHandoffError, "exactly one Engine event"):
                resolve_candidate_snapshot_from_event_store(
                    event_store=store, candidate_snapshot_ref="MISSING", case_id="CASE-1"
                )

    def test_trusted_state_builder_rejects_unverified_or_mismatched_source(self):
        with self.assertRaisesRegex(EngineKnifeHandoffError, "not host-verified"):
            build_engine_knife_handoff_from_trusted_state(
                state_packet_ref="STATE-1",
                resolve_state_packet=lambda ref: {"host_verified": False},
                resolve_candidate_snapshot=lambda ref: {},
                registration_store=FakeRegistrationStore(),
                resolve_axis_source=lambda identity, axis: "AXIS",
                resolve_knowledge_refs=lambda identity: ["KB"],
            )

    def test_ambiguous_registration_source_is_blocked(self):
        h = handoff()
        store = FakeRegistrationStore()
        store.list_receipts = lambda: [
            SimpleNamespace(registration_id="R-A", mechanism_id="M-A", registration_revision_id="V-A", case_id="CASE-1", resolution_artifact_ref="A"),
            SimpleNamespace(registration_id="R-A", mechanism_id="M-A", registration_revision_id="V-A", case_id="CASE-1", resolution_artifact_ref="B"),
            SimpleNamespace(registration_id="R-B", mechanism_id="M-B", registration_revision_id="V-B", case_id="CASE-1", resolution_artifact_ref="B"),
        ]
        with self.assertRaises(EngineKnifeHandoffError):
            build_engine_knife_handoff(
                case_id="CASE-1", state_packet_ref="STATE-1",
                candidate_snapshot=h["candidate_snapshot"],
                symptom_facts=h["symptom_facts"],
                registration_store=store,
                resolve_axis_source=lambda identity, axis: "AXIS-SOURCE",
                resolve_knowledge_refs=lambda identity: ["KB-" + identity["registration_id"]],
            )

if __name__ == "__main__":
    unittest.main()
