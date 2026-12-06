import unittest

from knife_action_authorization import (
    KnifeAuthorizationError, validate_host_action_authorization,
)

PLAN = {
    "action_id": "ACT-1",
    "stage": "G4",
    "atomic_operation": "passive capture",
    "target_identity_snapshot": {
        "mechanism_id": "M-1", "registration_id": "R-1", "revision_id": "V-1",
    },
}

def authorization():
    return {
        "authorization_id": "AUTH-1", "decision": "authorized",
        "action_id": "ACT-1", "target_identity_snapshot": dict(PLAN["target_identity_snapshot"]),
        "authorized_stage": "G4", "authorized_operation": "passive capture",
        "asset_state_ref": "ASSET-STATE-1", "hazard_review_ref": "HAZARD-1",
        "competent_person_ref": "PERSON-1",
        "issued_at": "2026-01-01T00:00:00+00:00",
        "expires_at": "2099-01-01T00:00:00+00:00",
        "issuer_ref": "ISSUER-1", "signature_ref": "SIG-1",
        "scope_digest": "a" * 64,
    }

def verifier(receipt):
    return {
        "verified": True, "authorization_id": receipt["authorization_id"],
        "scope_digest": receipt["scope_digest"], "verifier_ref": "TRUSTED-HOST",
    }

class HostAuthorizationTests(unittest.TestCase):
    def test_valid_host_verified_authorization(self):
        result = validate_host_action_authorization(
            plan=PLAN, authorization=authorization(), verifier=verifier,
        )
        self.assertEqual("host_verified", result["authorization_status"])
        self.assertTrue(result["model_safety_claim_ignored"])

    def test_model_safety_gate_claim_without_host_receipt_is_rejected(self):
        plan = dict(PLAN, safety_gate="passed")
        with self.assertRaises(KnifeAuthorizationError):
            validate_host_action_authorization(plan=plan, authorization=None, verifier=verifier)

    def test_missing_trusted_verifier_is_rejected(self):
        with self.assertRaises(KnifeAuthorizationError):
            validate_host_action_authorization(plan=PLAN, authorization=authorization(), verifier=None)

    def test_action_stage_operation_and_identity_are_bound(self):
        mutations = [
            ("action_id", "ACT-OTHER"),
            ("authorized_stage", "G5"),
            ("authorized_operation", "different operation"),
            ("target_identity_snapshot", {"mechanism_id": "M-X", "registration_id": "R-X", "revision_id": "V-X"}),
        ]
        for field, value in mutations:
            with self.subTest(field=field):
                receipt = authorization()
                receipt[field] = value
                with self.assertRaises(KnifeAuthorizationError):
                    validate_host_action_authorization(plan=PLAN, authorization=receipt, verifier=verifier)

    def test_verifier_must_confirm_same_authorization_and_scope(self):
        def reject(_):
            return {"verified": False}
        with self.assertRaises(KnifeAuthorizationError):
            validate_host_action_authorization(plan=PLAN, authorization=authorization(), verifier=reject)
        def wrong_scope(receipt):
            return {"verified": True, "authorization_id": receipt["authorization_id"], "scope_digest": "b" * 64}
        with self.assertRaises(KnifeAuthorizationError):
            validate_host_action_authorization(plan=PLAN, authorization=authorization(), verifier=wrong_scope)

if __name__ == "__main__":
    unittest.main()
