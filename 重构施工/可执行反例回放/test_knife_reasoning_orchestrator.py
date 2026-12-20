import unittest
import hashlib
import json

from knife_reasoning_orchestrator import (
    KnifeReasoningOrchestrationError, build_knife_reasoning_request,
    run_knife_reasoning_cycle,
)
from test_knife_prediction_pipeline import handoff, prediction, IDENTITY_A

class FakeCoordinator:
    def __init__(self):
        self.payload = None
    def record_knife_plan(self, payload, *, idempotency_key):
        self.payload = dict(payload)
        return {"event_id": "KNIFE-ORCH-1", "idempotency_key": idempotency_key}

def trusted_handoff():
    h = handoff()
    canonical = lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    h["engine_source_attestation"] = {
        "verification_status": "host_verified",
        "state_packet_ref": h["state_packet_ref"],
        "state_packet_artifact_ref": "TEST-HOST-STATE-ARTIFACT",
        "state_packet_event_hash": "a" * 64,
        "candidate_snapshot_ref": h["candidate_snapshot"]["snapshot_id"],
        "candidate_snapshot_event_ref": "TEST-HOST-CANDIDATE-SNAPSHOT-EVENT",
        "candidate_snapshot_event_hash": "b" * 64,
        "event_store_chain_verified": True,
        "case_id": h["case_id"],
        "symptom_fact_ids": [x["fact_id"] for x in h["symptom_facts"]],
        "symptom_facts_digest": hashlib.sha256(canonical(h["symptom_facts"]).encode()).hexdigest(),
        "candidate_snapshot_digest": hashlib.sha256(canonical(h["candidate_snapshot"]).encode()).hexdigest(),
        "mechanism_definitions_digest": hashlib.sha256(canonical(h["mechanism_definitions"]).encode()).hexdigest(),
    }
    return h


def host_authorization():
    return {
        "authorization_id": "AUTH-ORCH", "decision": "authorized",
        "action_id": "ACT-ORCH",
        "target_identity_snapshot": {k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")},
        "authorized_stage": "G4", "authorized_operation": "passive capture",
        "asset_state_ref": "ASSET-STATE-ORCH", "hazard_review_ref": "HAZARD-ORCH",
        "competent_person_ref": "PERSON-ORCH",
        "issued_at": "2026-01-01T00:00:00+00:00", "expires_at": "2099-01-01T00:00:00+00:00",
        "issuer_ref": "ISSUER-ORCH", "signature_ref": "SIG-ORCH",
        "scope_digest": "c" * 64,
    }

def verify_host_authorization(receipt):
    return {"verified": True, "authorization_id": receipt["authorization_id"],
            "scope_digest": receipt["scope_digest"], "verifier_ref": "ORCH-HOST-VERIFIER"}

def plan():
    return {
        "action_id": "ACT-ORCH", "action_plan_receipt_id": "PLAN-ORCH",
        "target_identity_snapshot": {k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")}, "knife_prediction_ids": ["P-A"],
        "unknown_to_distinguish": "whether control voltage interrupts during the fault",
        "discrimination_mode": "single_candidate_validation", "discrimination_axis_keys": [],
        "stage": "G4", "atomic_operation": "passive capture",
        "observation_target": "control supply", "physical_quantity": "voltage",
        "measurement_point_or_node": "documented test point", "trigger_window": "fault window",
        "machine_state": "running", "instrument_and_quality": "rated isolated recorder",
        "threshold_source": "manufacturer specification reference",
        "result_branches": [
            {"branch_type": "supports_prediction", "description": "drop coincides with fault"},
            {"branch_type": "contradicts_prediction", "description": "stable throughout valid window"},
            {"branch_type": "invalid_or_unresolved", "description": "window not captured"},
        ],
        "coverage_requirement": "entire fault window", "safety_gate": "passed",
        "recovery_boundary": "passive capture only",
        "localization_assessment": {"localization_status": "unlocalized", "target_node_ids": [], "target_component_ids": [], "basis_refs": [], "rationale": "host topology is not present in the handoff", "unresolved_boundary": "specific component and physical node remain unknown"},
        "limitations": ["does not identify exact component"],
    }

class KnifeReasoningOrchestratorTests(unittest.TestCase):
    def test_request_uses_allowlisted_context_and_omits_hidden_answer(self):
        h = trusted_handoff()
        h["answer_key"] = "hidden root cause must not leak"
        h["supporting_fact_refs"] = ["FACT-1"]
        request = build_knife_reasoning_request(h)
        self.assertEqual(["FACT-1"], request["case_context"]["supporting_fact_refs"])
        self.assertEqual("machine stalls", request["case_context"]["symptom_facts"][0]["description"])
        self.assertNotIn("answer_key", request)
        self.assertNotIn("registered_predictions", str(request["candidate_members"]))
        self.assertNotIn("answer_key", str(request["candidate_members"]))
        self.assertEqual("Knife", request["authority"])

    def test_nested_hidden_fields_in_symptom_fact_are_stripped_from_backend_request(self):
        h = trusted_handoff()
        h["symptom_facts"][0]["answer_key"] = "hidden answer must not reach Knife"
        h["symptom_facts"][0]["editorial_note"] = "private grading hint"
        canonical = lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        h["engine_source_attestation"]["symptom_facts_digest"] = hashlib.sha256(
            canonical(h["symptom_facts"]).encode()
        ).hexdigest()
        request = build_knife_reasoning_request(h)
        fact = request["case_context"]["symptom_facts"][0]
        self.assertEqual(
            {"fact_id", "description", "source_ref", "materiality"},
            set(fact),
        )
        self.assertNotIn("answer_key", str(request))
        self.assertNotIn("editorial_note", str(request))

    def test_nested_objects_are_rejected_in_free_text_case_context(self):
        h = trusted_handoff()
        h["unknowns"] = [{"answer_key": "hidden answer"}]
        with self.assertRaisesRegex(KnifeReasoningOrchestrationError, "unknowns must contain only non-empty text"):
            build_knife_reasoning_request(h)

    def test_unattested_engine_handoff_is_rejected_before_backend_invocation(self):
        invoked = []
        with self.assertRaises(KnifeReasoningOrchestrationError):
            run_knife_reasoning_cycle(
                coordinator=FakeCoordinator(), engine_handoff=handoff(),
                reasoning_backend=lambda request: invoked.append(request) or {},
                idempotency_key="ORCH-UNATTESTED",
            )
        self.assertEqual([], invoked)

    def test_tampered_symptom_digest_rejects_handoff_before_backend(self):
        h = trusted_handoff()
        h["symptom_facts"][0]["description"] = "tampered symptom"
        invoked = []
        with self.assertRaisesRegex(KnifeReasoningOrchestrationError, "attestation digest mismatch"):
            run_knife_reasoning_cycle(
                coordinator=FakeCoordinator(), engine_handoff=h,
                reasoning_backend=lambda request: invoked.append(request) or {},
                idempotency_key="ORCH-TAMPERED-FACT",
            )
        self.assertEqual([], invoked)

    def test_tampered_candidate_snapshot_rejects_handoff_before_backend(self):
        h = trusted_handoff()
        h["candidate_snapshot"]["rows"][0]["explanation_claim"] = "tampered candidate"
        invoked = []
        with self.assertRaisesRegex(KnifeReasoningOrchestrationError, "attestation digest mismatch"):
            run_knife_reasoning_cycle(
                coordinator=FakeCoordinator(), engine_handoff=h,
                reasoning_backend=lambda request: invoked.append(request) or {},
                idempotency_key="ORCH-TAMPERED-SNAPSHOT",
            )
        self.assertEqual([], invoked)

    def test_tampered_mechanism_definition_or_axis_source_rejects_before_backend(self):
        h = trusted_handoff()
        h["mechanism_definitions"]["R-A"]["definition_projection"]["causal_process"] = "tampered causal process"
        invoked = []
        with self.assertRaisesRegex(KnifeReasoningOrchestrationError, "attestation digest mismatch"):
            run_knife_reasoning_cycle(
                coordinator=FakeCoordinator(), engine_handoff=h,
                reasoning_backend=lambda request: invoked.append(request) or {},
                idempotency_key="ORCH-TAMPERED-DEFINITION",
            )
        self.assertEqual([], invoked)

    def test_backend_is_invoked_and_valid_plan_is_recorded(self):
        coordinator = FakeCoordinator()
        seen = {}
        def backend(request):
            seen["request"] = request
            return {
                "knife_predictions": [
                    prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
                    prediction("P-B", "ROW-B", {"mechanism_id": "M-B", "registration_id": "R-B", "revision_id": "V-B"}, "stable"),
                ],
                "coverage_assessments": [{"fact_id": "S-1", "coverage_status": "covered", "candidate_refs": ["ROW-A", "ROW-B"], "basis_refs": ["P-A", "P-B"], "reason": "explicit symptom coverage"}],
                "joint_candidate_analyses": [], "plan": plan(), "blocked_reason": None,
            }
        result = run_knife_reasoning_cycle(
            coordinator=coordinator, engine_handoff=trusted_handoff(),
            reasoning_backend=backend, idempotency_key="ORCH-1",
            safety_authorization=host_authorization(),
            safety_authorization_verifier=verify_host_authorization,
        )
        self.assertIn("request", seen)
        self.assertEqual("plan_recorded", result["orchestration_status"])
        self.assertIsNotNone(coordinator.payload)
        self.assertFalse(result["formal_candidate_state_mutated"])
        self.assertEqual("not_performed", result["engine_adjudication"])

    def test_backend_can_fail_closed_without_creating_plan(self):
        coordinator = FakeCoordinator()
        result = run_knife_reasoning_cycle(
            coordinator=coordinator, engine_handoff=trusted_handoff(),
            reasoning_backend=lambda request: {
                "knife_predictions": [{"knife_prediction_id": "P-PARTIAL", "prediction_status": "partial"}], "coverage_assessments": [{"fact_id": "S-1", "coverage_status": "partial", "engine_review_request": "Engine review"}], "joint_candidate_analyses": [], "plan": None,
                "blocked_reason": "no safe observable discriminating action",
            },
            idempotency_key="ORCH-BLOCKED",
        )
        self.assertEqual("blocked_no_plan", result["orchestration_status"])
        self.assertFalse(result["plan_recorded"])
        self.assertTrue(result["engine_review_required"])
        self.assertEqual("P-PARTIAL", result["knife_predictions"][0]["knife_prediction_id"])
        self.assertEqual("partial", result["coverage_assessments"][0]["coverage_status"])
        self.assertIsNotNone(result["backend_output_digest"])
        self.assertIsNone(coordinator.payload)

    def test_malformed_backend_output_is_rejected_before_recording(self):
        coordinator = FakeCoordinator()
        with self.assertRaises(KnifeReasoningOrchestrationError):
            run_knife_reasoning_cycle(
                coordinator=coordinator, engine_handoff=trusted_handoff(),
                reasoning_backend=lambda request: {"knife_predictions": [], "coverage_assessments": [], "joint_candidate_analyses": [], "plan": None},
                idempotency_key="ORCH-BAD",
            )
        self.assertIsNone(coordinator.payload)

    def test_case_context_fields_must_be_lists(self):
        h = trusted_handoff()
        h["unknowns"] = "not a list"
        with self.assertRaises(KnifeReasoningOrchestrationError):
            build_knife_reasoning_request(h)

if __name__ == "__main__":
    unittest.main()
