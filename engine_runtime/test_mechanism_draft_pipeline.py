"""Tests for blind-safe Engine mechanism draft review and identity issuance."""
import tempfile
import unittest
from pathlib import Path

from engine_runtime.mechanism_draft_pipeline import (
    bind_registered_mechanisms_for_physical_generation,
    build_mechanism_draft_request,
    invoke_mechanism_draft_model,
    register_reviewed_mechanism_drafts,
    validate_mechanism_draft_response,
)
from engine_runtime.mechanism_registry import EngineMechanismRegistry


def packet():
    return {
        "owner": "Engine", "case_id": "CASE-DRAFT", "run_id": "RUN-DRAFT",
        "equipment_context": {
            "asset_type": "industrial control cabinet",
            "function": "energize a motor contactor",
            "operating_mode": "start request",
        },
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": "observed",
             "fact_type": "symptom", "statement": "Motor does not start intermittently."},
            {"fact_id": "F2", "epistemic_status": "inferred",
             "fact_type": "electrical", "statement": "Control voltage may be disturbed during start."},
            {"fact_id": "F3", "epistemic_status": "unknown",
             "fact_type": "boundary", "statement": "Voltage at the coil terminals is unknown."},
        ],
    }


def drafts():
    return {
        "drafts": [
            {
                "draft_id": "DRAFT-A",
                "semantic_claim": "Control feed interruption before the contactor coil.",
                "failure_mode": "control feed interruption",
                "physical_process": "A discontinuity in the control feed prevents coil energization.",
                "necessary_conditions": ["The control path is commanded during the failed-start event."],
                "falsification_axes": ["Measure voltage across the defined feed boundary during the failed-start event."],
                "source_fact_ids": ["F1", "F2"],
            },
            {
                "draft_id": "DRAFT-B",
                "semantic_claim": "High resistance in the return path under load.",
                "failure_mode": "high resistance return connection",
                "physical_process": "A resistive return connection produces a load-dependent voltage drop.",
                "necessary_conditions": ["The return path carries coil current during the failed-start event."],
                "falsification_axes": ["Measure voltage drop across the defined return boundary under the same load."],
                "source_fact_ids": ["F1", "F2"],
            },
        ]
    }


def decision(identifier):
    return {
        "owner": "Engine", "review_status": "approved",
        "review_scope": "mechanism_identity_and_physical_claim",
        "decision_id": identifier, "review_ref": "review://" + identifier,
    }


def review_decisions():
    return {
        "DRAFT-A": {"registration": decision("REG-A"), "activation": decision("ACT-A")},
        "DRAFT-B": {"registration": decision("REG-B"), "activation": decision("ACT-B")},
    }


class MechanismDraftPipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registry = EngineMechanismRegistry(Path(self.tmp.name) / "engine.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def test_request_is_answer_blind_and_does_not_require_preissued_identities(self):
        request = build_mechanism_draft_request(packet())
        self.assertEqual(request["status"], "ready_for_model")
        self.assertEqual(request["input_payload"]["allowed_mechanism_identities"] if "allowed_mechanism_identities" in request["input_payload"] else [], [])
        self.assertNotIn("mechanism_identity_snapshots", request["input_payload"])
        self.assertIn("Do not emit mechanism_id", request["system_prompt"])

    def test_valid_model_output_creates_review_queue_not_registered_identities(self):
        result = validate_mechanism_draft_response(packet(), drafts())
        self.assertEqual(result["status"], "review_required", result)
        self.assertEqual(result["draft_count"], 2)
        self.assertTrue(all(row["review_status"] == "pending_engine_review" for row in result["review_queue"]))
        self.assertTrue(all("mechanism_id" not in row for row in result["review_queue"]))
        self.assertEqual(self.registry.active_mechanism_ids(case_id="CASE-DRAFT", run_id="RUN-DRAFT"), [])

    def test_only_explicit_engine_review_can_issue_and_activate_identities(self):
        queue = validate_mechanism_draft_response(packet(), drafts())
        result = register_reviewed_mechanism_drafts(
            case_id="CASE-DRAFT", run_id="RUN-DRAFT", review_queue=queue,
            review_decisions=review_decisions(), fact_registry=packet()["engine_fact_registry"],
            mechanism_registry=self.registry,
        )
        self.assertEqual(result["status"], "registered_active", result)
        self.assertEqual(result["registered_count"], 2)
        active = self.registry.active_mechanism_ids(case_id="CASE-DRAFT", run_id="RUN-DRAFT")
        self.assertEqual(set(active), {row["mechanism_id"] for row in result["mechanism_identity_snapshots"]})
        identities = self.registry.identity_snapshot(
            case_id="CASE-DRAFT", run_id="RUN-DRAFT", mechanism_ids=active
        )
        self.assertEqual(len(identities), 2)
        self.assertTrue(all(row["registration_id"] and row["revision_id"] for row in identities))

    def test_missing_review_blocks_all_registration_before_writes(self):
        queue = validate_mechanism_draft_response(packet(), drafts())
        decisions = review_decisions()
        decisions.pop("DRAFT-B")
        result = register_reviewed_mechanism_drafts(
            case_id="CASE-DRAFT", run_id="RUN-DRAFT", review_queue=queue,
            review_decisions=decisions, fact_registry=packet()["engine_fact_registry"],
            mechanism_registry=self.registry,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(self.registry.active_mechanism_ids(case_id="CASE-DRAFT", run_id="RUN-DRAFT"), [])

    def test_unapproved_engine_review_blocks_all_registration(self):
        queue = validate_mechanism_draft_response(packet(), drafts())
        decisions = review_decisions()
        decisions["DRAFT-A"]["registration"]["review_status"] = "pending"
        result = register_reviewed_mechanism_drafts(
            case_id="CASE-DRAFT", run_id="RUN-DRAFT", review_queue=queue,
            review_decisions=decisions, fact_registry=packet()["engine_fact_registry"],
            mechanism_registry=self.registry,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(self.registry.active_mechanism_ids(case_id="CASE-DRAFT", run_id="RUN-DRAFT"), [])

    def test_unknown_fact_cannot_support_a_mechanism(self):
        response = drafts()
        response["drafts"][0]["source_fact_ids"] = ["F3"]
        result = validate_mechanism_draft_response(packet(), response)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("unknown" in error for error in result["errors"]))

    def test_model_cannot_issue_identity_score_or_review_fields(self):
        response = drafts()
        response["drafts"][0]["mechanism_id"] = "MECH-FORGED"
        result = validate_mechanism_draft_response(packet(), response)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("identity" in error for error in result["errors"]))

    def test_answer_key_is_blocked_before_model_request(self):
        unsafe = packet()
        unsafe["answer_key"] = "known root"
        with self.assertRaisesRegex(ValueError, "answer-bearing"):
            build_mechanism_draft_request(unsafe)

    def test_insufficient_evidence_is_preserved_without_registration(self):
        result = validate_mechanism_draft_response(
            packet(), {"status": "insufficient_evidence", "reason": "No observed causal boundary is available."}
        )
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(self.registry.active_mechanism_ids(case_id="CASE-DRAFT", run_id="RUN-DRAFT"), [])

    def test_registered_identity_snapshot_binds_into_physical_generation_packet(self):
        queue = validate_mechanism_draft_response(packet(), drafts())
        registered = register_reviewed_mechanism_drafts(
            case_id="CASE-DRAFT", run_id="RUN-DRAFT", review_queue=queue,
            review_decisions=review_decisions(), fact_registry=packet()["engine_fact_registry"],
            mechanism_registry=self.registry,
        )
        result = bind_registered_mechanisms_for_physical_generation(
            packet=packet(), registration_result=registered,
            mechanism_registry=self.registry,
        )
        self.assertEqual(result["status"], "ready_for_physical_hypothesis_generation", result)
        prepared = result["packet"]
        self.assertEqual(set(prepared["engine_mechanism_ids"]),
                         {row["mechanism_id"] for row in prepared["mechanism_identity_snapshots"]})
        self.assertEqual(len(prepared["mechanism_identity_snapshots"]), 2)

    def test_registered_identity_binding_rejects_cross_case_or_forged_identity(self):
        queue = validate_mechanism_draft_response(packet(), drafts())
        registered = register_reviewed_mechanism_drafts(
            case_id="CASE-DRAFT", run_id="RUN-DRAFT", review_queue=queue,
            review_decisions=review_decisions(), fact_registry=packet()["engine_fact_registry"],
            mechanism_registry=self.registry,
        )
        wrong_case = dict(packet(), case_id="OTHER-CASE")
        self.assertEqual(bind_registered_mechanisms_for_physical_generation(
            packet=wrong_case, registration_result=registered,
            mechanism_registry=self.registry,
        )["status"], "blocked")
        forged = dict(registered)
        forged["mechanism_identity_snapshots"] = [dict(row, revision_id="FORGED")
            for row in registered["mechanism_identity_snapshots"]]
        self.assertEqual(bind_registered_mechanisms_for_physical_generation(
            packet=packet(), registration_result=forged,
            mechanism_registry=self.registry,
        )["status"], "blocked")

    def test_invoke_records_adapter_boundary_and_request_id(self):
        result = invoke_mechanism_draft_model(packet(), lambda _request: drafts())
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["provider_invocation"], "adapter_called")
        self.assertTrue(result["request_id"])


if __name__ == "__main__":
    unittest.main()
