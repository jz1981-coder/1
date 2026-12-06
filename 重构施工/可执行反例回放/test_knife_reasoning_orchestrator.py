import unittest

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
        "recovery_boundary": "passive capture only", "limitations": ["does not identify exact component"],
    }

class KnifeReasoningOrchestratorTests(unittest.TestCase):
    def test_request_uses_allowlisted_context_and_omits_hidden_answer(self):
        h = handoff()
        h["answer_key"] = "hidden root cause must not leak"
        h["supporting_fact_refs"] = ["FACT-1"]
        request = build_knife_reasoning_request(h)
        self.assertEqual(["FACT-1"], request["case_context"]["supporting_fact_refs"])
        self.assertEqual("machine stalls", request["case_context"]["symptom_facts"][0]["description"])
        self.assertNotIn("answer_key", request)
        self.assertNotIn("registered_predictions", str(request["candidate_members"]))
        self.assertNotIn("answer_key", str(request["candidate_members"]))
        self.assertEqual("Knife", request["authority"])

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
            coordinator=coordinator, engine_handoff=handoff(),
            reasoning_backend=backend, idempotency_key="ORCH-1",
        )
        self.assertIn("request", seen)
        self.assertEqual("plan_recorded", result["orchestration_status"])
        self.assertIsNotNone(coordinator.payload)
        self.assertFalse(result["formal_candidate_state_mutated"])
        self.assertEqual("not_performed", result["engine_adjudication"])

    def test_backend_can_fail_closed_without_creating_plan(self):
        coordinator = FakeCoordinator()
        result = run_knife_reasoning_cycle(
            coordinator=coordinator, engine_handoff=handoff(),
            reasoning_backend=lambda request: {
                "knife_predictions": [], "coverage_assessments": [], "joint_candidate_analyses": [], "plan": None,
                "blocked_reason": "no safe observable discriminating action",
            },
            idempotency_key="ORCH-BLOCKED",
        )
        self.assertEqual("blocked_no_plan", result["orchestration_status"])
        self.assertFalse(result["plan_recorded"])
        self.assertIsNone(coordinator.payload)

    def test_malformed_backend_output_is_rejected_before_recording(self):
        coordinator = FakeCoordinator()
        with self.assertRaises(KnifeReasoningOrchestrationError):
            run_knife_reasoning_cycle(
                coordinator=coordinator, engine_handoff=handoff(),
                reasoning_backend=lambda request: {"knife_predictions": [], "coverage_assessments": [], "joint_candidate_analyses": [], "plan": None},
                idempotency_key="ORCH-BAD",
            )
        self.assertIsNone(coordinator.payload)

    def test_case_context_fields_must_be_lists(self):
        h = handoff()
        h["unknowns"] = "not a list"
        with self.assertRaises(KnifeReasoningOrchestrationError):
            build_knife_reasoning_request(h)

if __name__ == "__main__":
    unittest.main()
