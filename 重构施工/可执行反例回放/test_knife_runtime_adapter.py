import unittest

from knife_runtime_adapter import submit_knife_plan, KnifeSubmissionError
from engine_knife_cycle_coordinator import EngineKnifeCycleCoordinator
from test_knife_prediction_pipeline import (
    handoff, prediction, IDENTITY_A, IDENTITY_B,
)


def authorization(action_id="ACT-1", target=None, stage="G4", operation="passive capture"):
    return {
        "authorization_id": "AUTH-1", "decision": "authorized",
        "action_id": action_id,
        "target_identity_snapshot": target or {k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")},
        "authorized_stage": stage, "authorized_operation": operation,
        "asset_state_ref": "ASSET-STATE-1", "hazard_review_ref": "HAZARD-1",
        "competent_person_ref": "PERSON-1",
        "issued_at": "2026-01-01T00:00:00+00:00",
        "expires_at": "2099-01-01T00:00:00+00:00",
        "issuer_ref": "ISSUER-1", "signature_ref": "SIGNATURE-1",
        "scope_digest": "a" * 64,
    }

def verify_authorization(receipt):
    return {"verified": True, "authorization_id": receipt["authorization_id"],
            "scope_digest": receipt["scope_digest"], "verifier_ref": "TEST-HOST-VERIFIER"}

class FakeCoordinator:
    def __init__(self):
        self.payload = None
    def record_knife_plan(self, payload, *, idempotency_key):
        self.payload = dict(payload)
        return {"event_id": "KNIFE-EVENT-1", "idempotency_key": idempotency_key}

class KnifeRuntimeAdapterTests(unittest.TestCase):
    def coverage_assessments(self):
        return [{
            "fact_id": "S-1", "coverage_status": "covered",
            "candidate_refs": ["ROW-A", "ROW-B"],
            "basis_refs": ["P-A", "P-B"],
            "reason": "both candidate members have explicit, testable predictions",
        }]

    def valid_plan(self):
        return {
            "action_id": "ACT-1", "action_plan_receipt_id": "PLAN-1",
            "target_identity_snapshot": {k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")}, "knife_prediction_ids": ["P-A", "P-B"],
            "discrimination_mode": "distinguish_candidates", "discrimination_axis_keys": ["control_voltage"],
            "unknown_to_distinguish": "control voltage behavior during fault",
            "stage": "G4", "atomic_operation": "passive capture",
            "observation_target": "control supply", "physical_quantity": "voltage",
            "measurement_point_or_node": "documented test point",
            "trigger_window": "fault window", "machine_state": "running",
            "instrument_and_quality": "rated isolated recorder",
            "threshold_source": "manufacturer specification reference",
            "result_branches": [
                {"branch_type": "supports_prediction", "description": "voltage interruption coincides"},
                {"branch_type": "contradicts_prediction", "description": "voltage stable throughout valid window"},
                {"branch_type": "invalid_or_unresolved", "description": "trigger window not captured"},
            ],
            "coverage_requirement": "entire trigger window",
            "safety_gate": "passed", "recovery_boundary": "passive capture only",
            "localization_assessment": {"localization_status": "unlocalized", "target_node_ids": [], "target_component_ids": [], "basis_refs": [], "rationale": "host topology is not present in the handoff", "unresolved_boundary": "specific component and physical node remain unknown"},
            "limitations": ["does not locate exact component"],
        }

    def test_valid_knife_pipeline_is_recorded_with_audit_receipts(self):
        coordinator = FakeCoordinator()
        result = submit_knife_plan(
            coordinator=coordinator, engine_handoff=handoff(),
            knife_predictions=[
                prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
                prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
            ],
            coverage_assessments=self.coverage_assessments(),
            plan=self.valid_plan(), idempotency_key="PLAN-IDEMPOTENCY-1",
            safety_authorization=authorization(), safety_authorization_verifier=verify_authorization,
        )
        self.assertIsNotNone(coordinator.payload)
        self.assertIn("knife_prediction_set", coordinator.payload)
        self.assertIn("knife_discrimination_analysis", coordinator.payload)
        self.assertIn("knife_candidate_coverage_review", coordinator.payload)
        self.assertEqual("discriminating",
                         result["discrimination"]["pairwise_comparisons"][0]["status"])
        self.assertFalse(result["formal_candidate_state_mutated"])
        self.assertEqual("not_performed", result["engine_adjudication"])

    def test_coordinator_exposes_validated_knife_submission(self):
        coordinator = object.__new__(EngineKnifeCycleCoordinator)
        saved = {}
        coordinator.record_knife_plan = lambda payload, idempotency_key: saved.update(payload) or {"event_id": "E-1"}
        result = coordinator.submit_knife_prediction_plan(
            engine_handoff=handoff(),
            knife_predictions=[
                prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
                prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
            ],
            coverage_assessments=self.coverage_assessments(),
            plan=self.valid_plan(),
            idempotency_key="COORDINATOR-PLAN-1",
            safety_authorization=authorization(), safety_authorization_verifier=verify_authorization,
        )
        self.assertIn("knife_prediction_set", saved)
        self.assertEqual("E-1", result["stored_event"]["event_id"])

    def test_candidate_coverage_gap_blocks_plan_before_persistence(self):
        coordinator = FakeCoordinator()
        gap = [{
            "fact_id": "S-1", "coverage_status": "partial",
            "candidate_refs": ["ROW-A", "ROW-B"],
            "basis_refs": ["P-A", "P-B"],
            "reason": "a material symptom dimension is not covered",
            "engine_review_request": "Engine must review missing drive/actuator mechanism scope",
        }]
        with self.assertRaises(KnifeSubmissionError):
            submit_knife_plan(
                coordinator=coordinator, engine_handoff=handoff(),
                knife_predictions=[
                    prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
                    prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
                ],
                coverage_assessments=gap,
                plan=self.valid_plan(), idempotency_key="GAP-BLOCK-1",
                safety_authorization=authorization(), safety_authorization_verifier=verify_authorization,
            )
        self.assertIsNone(coordinator.payload)

    def test_joint_candidate_plan_requires_and_records_joint_analysis(self):
        from test_knife_joint_candidate_analysis import joint_handoff, joint_analysis, IDENTITY_C
        h = joint_handoff()
        coordinator = FakeCoordinator()
        coverage = [{
            "fact_id": "S-1", "coverage_status": "covered",
            "candidate_refs": ["ROW-A", "ROW-B"],
            "basis_refs": ["P-A", "P-C", "P-B"],
            "reason": "candidate members and symptom coverage reviewed",
        }]
        predictions = [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
            prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
        ]
        plan = self.valid_plan()
        plan["knife_prediction_ids"] = ["P-A", "P-C"]
        plan["discrimination_mode"] = "single_candidate_validation"
        plan["discrimination_axis_keys"] = []
        plan["localization_assessment"]["member_localizations"] = [
            {"registration_id": "R-A", "causal_role": "drive excitation source",
             "causal_role_type": "excitation_source", **{
                 "localization_status": "unlocalized", "target_node_ids": [],
                 "target_component_ids": [], "basis_refs": [],
                 "rationale": "no host topology supplied",
                 "unresolved_boundary": "component remains unknown",
             }},
            {"registration_id": "R-C", "causal_role": "bearing-seat structural response amplifier",
             "causal_role_type": "response_amplifier", **{
                 "localization_status": "unlocalized", "target_node_ids": [],
                 "target_component_ids": [], "basis_refs": [],
                 "rationale": "no host topology supplied",
                 "unresolved_boundary": "component remains unknown",
             }},
        ]
        with self.assertRaises(Exception):
            submit_knife_plan(
                coordinator=coordinator, engine_handoff=h,
                knife_predictions=predictions, coverage_assessments=coverage,
                joint_candidate_analyses=[], plan=plan, idempotency_key="JOINT-MISSING",
                safety_authorization=authorization(target={k: IDENTITY_A[k] for k in ("mechanism_id", "registration_id", "revision_id")}),
                safety_authorization_verifier=verify_authorization,
            )
        self.assertIsNone(coordinator.payload)
        result = submit_knife_plan(
            coordinator=coordinator, engine_handoff=h,
            knife_predictions=predictions, coverage_assessments=coverage,
            joint_candidate_analyses=[joint_analysis()], plan=plan,
            idempotency_key="JOINT-VALID",
            safety_authorization=authorization(), safety_authorization_verifier=verify_authorization,
        )
        self.assertIsNotNone(coordinator.payload)
        self.assertEqual("structurally_valid",
                         coordinator.payload["knife_joint_candidate_analysis"]["contract_status"])
        self.assertEqual("not_performed", result["engine_adjudication"])


    def test_joint_action_plan_must_select_every_member_prediction(self):
        from test_knife_joint_candidate_analysis import joint_handoff, joint_analysis, IDENTITY_C
        h = joint_handoff()
        coordinator = FakeCoordinator()
        predictions = [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
            prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
        ]
        plan = self.valid_plan()
        plan["knife_prediction_ids"] = ["P-A"]
        plan["discrimination_mode"] = "single_candidate_validation"
        plan["discrimination_axis_keys"] = []
        plan["localization_assessment"]["member_localizations"] = [
            {"registration_id": "R-A", "causal_role": "drive excitation source",
             "causal_role_type": "excitation_source", "localization_status": "unlocalized",
             "target_node_ids": [], "target_component_ids": [], "basis_refs": [],
             "rationale": "no topology", "unresolved_boundary": "unknown"},
            {"registration_id": "R-C", "causal_role": "bearing-seat structural response amplifier",
             "causal_role_type": "response_amplifier", "localization_status": "unlocalized",
             "target_node_ids": [], "target_component_ids": [], "basis_refs": [],
             "rationale": "no topology", "unresolved_boundary": "unknown"},
        ]
        with self.assertRaises(KnifeSubmissionError):
            submit_knife_plan(
                coordinator=coordinator, engine_handoff=h,
                knife_predictions=predictions,
                coverage_assessments=self.coverage_assessments(),
                joint_candidate_analyses=[joint_analysis()],
                plan=plan, idempotency_key="JOINT-INCOMPLETE-MEMBER-PLAN",
                safety_authorization=authorization(), safety_authorization_verifier=verify_authorization,
            )
        self.assertIsNone(coordinator.payload)

    def test_joint_action_plan_requires_per_member_localization_even_without_topology(self):
        from test_knife_joint_candidate_analysis import joint_handoff, joint_analysis, IDENTITY_C
        h = joint_handoff()
        coordinator = FakeCoordinator()
        predictions = [
            prediction("P-A", "ROW-A", IDENTITY_A, "drop"),
            prediction("P-C", "ROW-A", IDENTITY_C, "stable"),
            prediction("P-B", "ROW-B", IDENTITY_B, "stable"),
        ]
        plan = self.valid_plan()
        plan["knife_prediction_ids"] = ["P-A", "P-C"]
        plan["discrimination_mode"] = "single_candidate_validation"
        plan["discrimination_axis_keys"] = []
        plan["localization_assessment"]["member_localizations"] = [
            {"registration_id": "R-A", "causal_role": "drive excitation source",
             "causal_role_type": "excitation_source", "localization_status": "unlocalized",
             "target_node_ids": [], "target_component_ids": [], "basis_refs": [],
             "rationale": "no topology", "unresolved_boundary": "unknown"},
            {"registration_id": "R-C", "causal_role": "bearing-seat structural response amplifier",
             "causal_role_type": "response_amplifier", "localization_status": "unlocalized",
             "target_node_ids": [], "target_component_ids": [], "basis_refs": [],
             "rationale": "no topology", "unresolved_boundary": "unknown"},
        ]
        result = submit_knife_plan(
            coordinator=coordinator, engine_handoff=h,
            knife_predictions=predictions,
            coverage_assessments=[{
                "fact_id": "S-1", "coverage_status": "covered",
                "candidate_refs": ["ROW-A", "ROW-B"], "basis_refs": ["P-A", "P-C", "P-B"],
                "reason": "all candidate member predictions reviewed",
            }],
            joint_candidate_analyses=[joint_analysis()], plan=plan,
            idempotency_key="JOINT-MEMBER-LOCALIZATION",
            safety_authorization=authorization(), safety_authorization_verifier=verify_authorization,
        )
        self.assertEqual(2, len(result["component_localization_receipt"]["member_localizations"]))

    def test_invalid_plan_is_not_persisted(self):
        coordinator = FakeCoordinator()
        plan = self.valid_plan()
        plan["safety_gate"] = "passed"  # a model-authored pass claim must not authorize persistence
        with self.assertRaises(Exception):
            submit_knife_plan(
                coordinator=coordinator, engine_handoff=handoff(),
                knife_predictions=[prediction("P-A", "ROW-A", IDENTITY_A, "drop")],
                coverage_assessments=[{"fact_id": "S-1", "coverage_status": "covered", "candidate_refs": ["ROW-A"], "basis_refs": ["P-A"], "reason": "covered"}],
                plan=plan, idempotency_key="PLAN-IDEMPOTENCY-2",
            )
        self.assertIsNone(coordinator.payload)

if __name__ == "__main__":
    unittest.main()
