"""Integration tests for the persistent Engine authority transaction."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
COMPILER = ROOT / "experience_compiler"
if str(COMPILER) not in sys.path:
    sys.path.insert(0, str(COMPILER))

from engine_runtime.engine_authority_store import EngineAuthorityStore
from knife_ledger_store import KnifeLedgerStore
from engine_ingestion_contract import build_engine_ingestion_request
from engine_event_consumer import consume_knife_ledger_event
from prediction_identity import prediction_identity_digest


PREDICTIONS = [{
    "prediction_id": "P-1", "mechanism_id": "M-1",
    "registration_id": "REG-1", "revision_id": "REV-1",
    "causal_link": {"physical_step": "control supply reaches coil", "variable": "voltage", "expected_direction": "low", "necessity": "necessary_condition"},
    "observation_selector": {
        "kind": "voltage", "source": "control_terminal", "unit": "V", "window_id": "fault_active"
    },
    "outcomes": [
        {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10}, "interpretation": "supports"},
        {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10}, "interpretation": "contradicts"},
    ],
}]
PREDICTION_REFS = [{
    key: PREDICTIONS[0][key]
    for key in ("prediction_id", "mechanism_id", "registration_id", "revision_id")
}]
PREDICTION_DIGEST = prediction_identity_digest(PREDICTION_REFS)


def initial_packet():
    return {
        "owner": "Engine", "case_id": "CASE-1", "run_id": "RUN-1",
        "state_version": 3, "state_sequence": 8,
        "engine_mechanism_ids": ["M-1"],
        "candidate_views": {"snapshot_id": "CV-3", "candidate_count": 1, "sigma": 1.0,
                            "rows": [{"view_row_id": "C-1", "row_no": 1, "row_status": "active"}]},
        "mechanism_predictions": PREDICTIONS,
        "mechanism_identity_snapshots": [
            {"mechanism_id": "M-1", "registration_id": "REG-1", "revision_id": "REV-1"}
        ],
        "mechanism_physical_models": [{
            "mechanism_id": "M-1",
            "initiating_condition": "control supply interruption",
            "physical_process": "coil supply voltage falls",
            "failure_mode": "contactor coil does not energize",
            "affected_variable": "voltage",
            "predicted_direction": "low",
            "necessary_conditions": ["voltage at coil terminals falls during fault"],
        }],
    }


def execution_record(receipt_id=""):
    return {
        "record_type": "KnifeExecutionFactRecord",
        "case_id": "CASE-1", "run_id": "RUN-1", "action_result_id": "AR-1",
        "action_id": "ACT-1", "action_plan_receipt_id": receipt_id,
        "candidate_view_snapshot_id": "CV-3",
        "engine_state_version_at_selection": 3, "engine_state_sequence_at_selection": 8,
        "mechanism_identity_refs": [
            {"mechanism_id": "M-1", "registration_id": "REG-1", "revision_id": "REV-1"}
        ],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "execution_status": "executed", "fault_window_status": "preserved",
        "quality_flags": [],
        "observations": [{
            "observation_id": "OBS-1", "kind": "voltage", "source": "control_terminal",
            "unit": "V", "window_id": "fault_active", "value": 8,
            "measurement_status": "valid", "calibration_status": "valid",
            "instrument_id": "METER-1", "range": "0-600 V",
        }],
        "interpretation_authority": "Engine_only", "knife_evidence_adjudication": "PROHIBITED",
    }


class EngineAuthorityStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.engine = EngineAuthorityStore(root / "engine.sqlite3")
        self.ledger = KnifeLedgerStore(root / "knife.sqlite3")
        self.packet = initial_packet()
        self.engine.install_initial_state(self.packet)
        issued = self.engine.issue_action_plan_receipt(
            "CASE-1", "RUN-1", expected_state_version=3, expected_state_sequence=8,
            candidate_view_snapshot_id="CV-3",
        )
        self.receipt = issued["receipt"]
        self.packet_with_receipt = issued["engine_state_packet"]
        self.record = execution_record(self.receipt["action_plan_receipt_id"])
        self.saved = self.ledger.append_execution_fact(self.record)
        built = build_engine_ingestion_request(
            self.packet_with_receipt, self.record,
            ledger_event_id=self.saved["ledger_event_id"],
            action_plan_receipt_id=self.receipt["action_plan_receipt_id"],
            ledger_store=self.ledger,
        )
        self.assertEqual(built["status"], "request_built", built)
        self.request = built["request"]

    def tearDown(self):
        self.temp.cleanup()

    def consume(self, request=None):
        event = self.ledger.get_verified_event(
            self.saved["ledger_event_id"], expected_hash=self.saved["event_hash"],
            expected_sequence=self.saved["sequence"],
        )
        return consume_knife_ledger_event(
            request or self.request, ledger_store=self.ledger, engine_authority=self.engine
        )

    def test_engine_issues_persisted_receipt_from_its_own_state(self):
        self.assertEqual(self.receipt["owner"], "Engine")
        self.assertEqual(self.receipt["prediction_identity_digest"], PREDICTION_DIGEST)
        reopened = EngineAuthorityStore(Path(self.temp.name) / "engine.sqlite3")
        state = reopened.get_state_packet("CASE-1", "RUN-1")
        self.assertEqual(state["action_plan_receipts"], [self.receipt])

    def test_engine_atomically_evaluates_and_advances_state(self):
        out = self.consume()
        self.assertEqual(out["status"], "engine_state_advanced", out)
        packet = out["new_engine_state_packet"]
        self.assertEqual((packet["state_version"], packet["state_sequence"]), (4, 9))
        self.assertEqual(packet["last_consumed_ledger_event_id"], self.saved["ledger_event_id"])
        self.assertEqual(packet["last_evidence_evaluation"]["results"][0]["prediction_result"], "supports")
        self.assertEqual(packet["candidate_compatibility"], "not_assessed_no_falsification_policy")
        self.assertEqual(packet["root_cause_status"], "not_established")

    def test_identical_event_replay_returns_original_commit(self):
        first = self.consume()
        second = self.consume()
        self.assertEqual(first["status"], "engine_state_advanced")
        self.assertEqual(second["status"], "idempotent_replay")
        self.assertEqual(second["new_engine_state_packet"], first["new_engine_state_packet"])

    def test_distinct_execution_cannot_consume_the_same_prior_state_twice(self):
        self.consume()
        record = execution_record(self.receipt["action_plan_receipt_id"])
        record["action_result_id"] = "AR-SECOND"
        saved = self.ledger.append_execution_fact(record)
        built = build_engine_ingestion_request(
            self.packet_with_receipt, record, ledger_event_id=saved["ledger_event_id"],
            action_plan_receipt_id=self.receipt["action_plan_receipt_id"], ledger_store=self.ledger,
        )
        self.assertEqual(built["status"], "request_built", built)
        out = consume_knife_ledger_event(
            built["request"], ledger_store=self.ledger, engine_authority=self.engine
        )
        self.assertEqual(out["status"], "error")
        state = self.engine.get_state_packet("CASE-1", "RUN-1")
        self.assertEqual((state["state_version"], state["state_sequence"]), (4, 9))

    def test_tampered_persisted_receipt_is_rejected_on_state_read(self):
        import sqlite3
        with sqlite3.connect(Path(self.temp.name) / "engine.sqlite3") as db:
            db.execute("DROP TRIGGER engine_action_plan_receipts_no_update")
            db.execute("UPDATE engine_action_plan_receipts SET receipt_json='{}' WHERE receipt_id=?",
                       (self.receipt["action_plan_receipt_id"],))
        with self.assertRaisesRegex(RuntimeError, "receipt integrity"):
            self.engine.get_state_packet("CASE-1", "RUN-1")

    def test_stale_state_is_rejected_without_advancing_again(self):
        self.consume()
        out = self.consume()
        self.assertEqual(out["status"], "idempotent_replay")
        state = self.engine.get_state_packet("CASE-1", "RUN-1")
        self.assertEqual((state["state_version"], state["state_sequence"]), (4, 9))

    def test_unregistered_receipt_in_caller_packet_is_rejected_by_authority(self):
        record = execution_record("EPR-NOT-ISSUED")
        record["action_result_id"] = "AR-UNREGISTERED"
        saved = self.ledger.append_execution_fact(record)
        packet = dict(self.packet_with_receipt)
        packet["action_plan_receipts"] = [dict(self.receipt, action_plan_receipt_id="EPR-NOT-ISSUED")]
        built = build_engine_ingestion_request(
            packet, record, ledger_event_id=saved["ledger_event_id"],
            action_plan_receipt_id="EPR-NOT-ISSUED", ledger_store=self.ledger,
        )
        self.assertEqual(built["status"], "request_built", built)
        request = built["request"]
        event = self.ledger.get_verified_event(
            saved["ledger_event_id"], expected_hash=saved["event_hash"],
            expected_sequence=saved["sequence"],
        )
        with self.assertRaisesRegex(ValueError, "receipt does not exist"):
            self.engine.consume_knife_execution_event_atomically(request, event)

    def test_changed_prediction_digest_is_rejected(self):
        request = dict(self.request)
        request["prediction_identity_digest"] = "0" * 64
        out = self.consume(request)
        self.assertEqual(out["status"], "error")

    def test_changed_event_identity_cannot_reuse_idempotency_key(self):
        request = dict(self.request)
        request["action_id"] = "ACT-OTHER"
        out = self.consume(request)
        self.assertEqual(out["status"], "error")

    def test_invalid_measurement_is_persisted_as_unresolved_not_as_support(self):
        # The evaluator must not convert a poor-quality measurement into causal support.
        event = self.ledger.get_verified_event(
            self.saved["ledger_event_id"], expected_hash=self.saved["event_hash"],
            expected_sequence=self.saved["sequence"],
        )
        payload = event["payload"]
        payload["observations"][0]["measurement_status"] = "invalid"
        from engine_runtime.prediction_adjudicator import evaluate_engine_predictions
        evaluated = evaluate_engine_predictions(PREDICTIONS, event)
        self.assertEqual(evaluated["status"], "evaluated")
        self.assertEqual(evaluated["results"][0]["prediction_result"], "unresolved")

    def test_bootstrap_rejects_imported_receipts(self):
        packet = initial_packet()
        packet["action_plan_receipts"] = [self.receipt]
        with self.assertRaises(ValueError):
            self.engine.install_initial_state(packet)

    def test_stale_receipt_issue_request_is_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.issue_action_plan_receipt(
                "CASE-1", "RUN-1", expected_state_version=2, expected_state_sequence=8,
                candidate_view_snapshot_id="CV-3",
            )

    def test_database_reopen_preserves_committed_state_and_integrity(self):
        self.consume()
        reopened = EngineAuthorityStore(Path(self.temp.name) / "engine.sqlite3")
        state = reopened.get_state_packet("CASE-1", "RUN-1")
        self.assertEqual(state["state_sequence"], 9)
        self.assertEqual(reopened.verify_integrity()["status"], "valid")


    def test_atomic_transaction_persists_policy_based_mechanism_falsification(self):
        # A contradiction is actionable only because Engine explicitly declared
        # this prediction a necessary condition for M-1.
        packet = initial_packet()
        packet["mechanism_falsification_policies"] = [{
            "mechanism_id": "M-1",
            "required_prediction_ids": ["P-1"],
            "rule": "all_required_predictions_contradicted",
        }]
        packet["candidate_views"]["rows"][0]["mechanism_ids"] = ["M-1"]
        engine = EngineAuthorityStore(Path(self.temp.name) / "policy-engine.sqlite3")
        engine.install_initial_state(packet)
        issued = engine.issue_action_plan_receipt(
            "CASE-1", "RUN-1", expected_state_version=3, expected_state_sequence=8,
            candidate_view_snapshot_id="CV-3",
        )
        record = execution_record(issued["receipt"]["action_plan_receipt_id"])
        record["observations"][0]["value"] = 12
        ledger = KnifeLedgerStore(Path(self.temp.name) / "policy-knife.sqlite3")
        saved = ledger.append_execution_fact(record)
        built = build_engine_ingestion_request(
            issued["engine_state_packet"], record,
            ledger_event_id=saved["ledger_event_id"],
            action_plan_receipt_id=issued["receipt"]["action_plan_receipt_id"],
            ledger_store=ledger,
        )
        self.assertEqual(built["status"], "request_built", built)
        out = consume_knife_ledger_event(built["request"], ledger_store=ledger, engine_authority=engine)
        self.assertEqual(out["status"], "engine_state_advanced", out)
        persisted = EngineAuthorityStore(Path(self.temp.name) / "policy-engine.sqlite3").get_state_packet(
            "CASE-1", "RUN-1"
        )
        self.assertEqual(
            persisted["mechanism_assessments"]["M-1"]["status"],
            "falsified_under_engine_policy",
        )
        self.assertEqual(
            persisted["candidate_assessments"]["C-1"],
            "incompatible_under_engine_policy",
        )
        self.assertEqual(persisted["root_cause_status"], "not_established")


    def test_engine_publishes_observed_fact_and_exact_action_outcome_branch(self):
        out = self.consume()
        packet = out["new_engine_state_packet"]
        facts = packet["engine_fact_registry"]
        outcomes = packet["engine_action_outcome_registry"]
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0]["epistemic_status"], "observed")
        self.assertEqual(facts[0]["observation_id"], "OBS-1")
        self.assertEqual(facts[0]["action_id"], "ACT-1")
        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes[0]["case_id"], "CASE-1")
        self.assertEqual(outcomes[0]["run_id"], "RUN-1")
        self.assertEqual(outcomes[0]["action_id"], "ACT-1")
        self.assertEqual(outcomes[0]["outcome_id"], "low")
        self.assertEqual(outcomes[0]["assessment"], "supports")
        self.assertEqual(outcomes[0]["result_fact_id"], facts[0]["fact_id"])
        self.assertEqual(outcomes[0]["epistemic_status"], "observed")
        self.assertEqual(outcomes[0]["source_authority"], "Engine_prediction_adjudicator")

    def test_engine_registry_uses_the_actual_contradicting_prediction_branch(self):
        record = execution_record(self.receipt["action_plan_receipt_id"])
        record["action_result_id"] = "AR-CONTRA"
        record["observations"][0]["value"] = 12
        saved = self.ledger.append_execution_fact(record)
        built = build_engine_ingestion_request(
            self.packet_with_receipt, record, ledger_event_id=saved["ledger_event_id"],
            action_plan_receipt_id=self.receipt["action_plan_receipt_id"], ledger_store=self.ledger,
        )
        self.assertEqual(built["status"], "request_built", built)
        out = consume_knife_ledger_event(
            built["request"], ledger_store=self.ledger, engine_authority=self.engine
        )
        self.assertEqual(out["status"], "engine_state_advanced", out)
        registry = out["new_engine_state_packet"]["engine_action_outcome_registry"]
        self.assertEqual(len(registry), 1)
        self.assertEqual(registry[0]["outcome_id"], "normal")
        self.assertEqual(registry[0]["assessment"], "contradicts")

    def test_invalid_measurement_does_not_publish_observed_outcome_unlock(self):
        record = execution_record(self.receipt["action_plan_receipt_id"])
        record["action_result_id"] = "AR-INVALID"
        record["observations"][0]["measurement_status"] = "invalid"
        record["quality_flags"] = ["measurement_quality_not_valid"]
        saved = self.ledger.append_execution_fact(record)
        built = build_engine_ingestion_request(
            self.packet_with_receipt, record, ledger_event_id=saved["ledger_event_id"],
            action_plan_receipt_id=self.receipt["action_plan_receipt_id"], ledger_store=self.ledger,
        )
        self.assertEqual(built["status"], "request_built", built)
        out = consume_knife_ledger_event(
            built["request"], ledger_store=self.ledger, engine_authority=self.engine
        )
        self.assertEqual(out["status"], "engine_state_advanced", out)
        packet = out["new_engine_state_packet"]
        self.assertEqual(packet["engine_fact_registry"], [])
        self.assertEqual(packet["engine_action_outcome_registry"], [])
        self.assertEqual(packet["last_evidence_evaluation"]["results"][0]["prediction_result"], "unresolved")


if __name__ == "__main__":
    unittest.main()
