import unittest
from types import SimpleNamespace

from engine_knife_handoff import build_engine_knife_handoff, EngineKnifeHandoffError
from test_knife_prediction_pipeline import handoff

class FakeRegistrationStore:
    def __init__(self):
        h = handoff()
        self.defs = {
            "M-A": h["mechanism_definitions"]["R-A"]["definition_projection"],
            "M-B": h["mechanism_definitions"]["R-B"]["definition_projection"],
        }
    def list_registrations(self):
        return [
            {"registration_id": "R-A", "mechanism_id": "M-A", "lifecycle_revision_id": "V-A", "lifecycle_state": "active"},
            {"registration_id": "R-B", "mechanism_id": "M-B", "lifecycle_revision_id": "V-B", "lifecycle_state": "active"},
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
