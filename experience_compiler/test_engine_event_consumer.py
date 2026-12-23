import tempfile
import unittest
from pathlib import Path

from knife_ledger_store import KnifeLedgerStore
from engine_event_consumer import consume_knife_ledger_event
from prediction_identity import prediction_identity_digest

PREDICTION_REFS = [{"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "R1", "revision_id": "V1"}]
PREDICTION_DIGEST = prediction_identity_digest(PREDICTION_REFS)


def record():
    return {
        "record_type": "KnifeExecutionFactRecord",
        "case_id": "C1", "run_id": "R1", "action_result_id": "AR1",
        "action_id": "A1", "action_plan_receipt_id": "P1",
        "candidate_view_snapshot_id": "CV1", "execution_status": "executed",
        "mechanism_identity_refs": [{"mechanism_id": "M1"}],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "observations": [{"observation_id": "O1", "value": 12}],
        "quality_flags": [],
    }


def request(saved):
    return {
        "contract": "EngineKnifeExecutionIngestionRequest", "contract_version": "0.2",
        "status": "ready_for_engine_consumer", "write_authority": "Engine_only",
        "evidence_adjudication_owner": "Engine", "raw_observation_source": "knife_ledger_only",
        "case_id": "C1", "run_id": "R1", "action_result_id": "AR1", "action_id": "A1",
        "action_plan_receipt_id": "P1", "candidate_view_snapshot_id": "CV1",
        "execution_status": "executed", "ledger_event_id": saved["ledger_event_id"],
        "ledger_event_hash": saved["event_hash"], "ledger_sequence": saved["sequence"],
        "expected_engine_state_version": 4, "expected_engine_state_sequence": 9,
        "mechanism_identity_refs": [{"mechanism_id": "M1"}],
        "prediction_identity_refs": PREDICTION_REFS,
        "prediction_identity_digest": PREDICTION_DIGEST,
        "raw_observation_ids": ["O1"], "quality_flags": [],
    }


class FakeEngineAuthority:
    """Contract test double only; not a production Engine implementation."""
    def __init__(self, result_overrides=None):
        self.calls = 0
        self.result_overrides = result_overrides or {}

    def consume_knife_execution_event_atomically(self, req, event):
        self.calls += 1
        result = {
            "transaction_status": "committed", "atomic_commit": True, "receipt_verified": True,
            "transaction_id": "TX-1", "ledger_event_id": req["ledger_event_id"],
            "ledger_event_hash": req["ledger_event_hash"], "action_result_id": req["action_result_id"],
            "expected_state_version": req["expected_engine_state_version"],
            "expected_state_sequence": req["expected_engine_state_sequence"],
            "new_engine_state_packet": {
                "owner": "Engine", "case_id": "C1", "run_id": "R1",
                "state_version": 5, "state_sequence": 10,
                "last_consumed_action_result_id": "AR1",
                "last_consumed_ledger_event_id": req["ledger_event_id"],
            },
        }
        result.update(self.result_overrides)
        return result


class EngineEventConsumerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = KnifeLedgerStore(Path(self.temp.name) / "ledger.sqlite3")
        self.saved = self.store.append_execution_fact(record())
        self.req = request(self.saved)

    def tearDown(self):
        self.temp.cleanup()

    def consume(self, authority=None):
        authority = authority or FakeEngineAuthority()
        return consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority), authority

    def test_requires_single_atomic_engine_transaction(self):
        class SplitPort:
            def verify_action_plan_receipt(self, *args): return True
            def apply_knife_execution_event(self, *args): raise AssertionError("must not be called")
        self.assertEqual(self.consume(SplitPort())[0]["status"], "error")

    def test_accepts_atomic_commit_bound_to_exact_event_and_state(self):
        out, authority = self.consume()
        self.assertEqual(out["status"], "engine_state_advanced")
        self.assertEqual(authority.calls, 1)
        self.assertEqual(out["new_engine_state_packet"]["state_sequence"], 10)

    def test_accepts_identical_idempotent_replay_without_relabeling_as_new_commit(self):
        result = FakeEngineAuthority({"transaction_status": "idempotent_replay"})
        out, _ = self.consume(result)
        self.assertEqual(out["status"], "idempotent_replay")

    def test_rejects_prediction_digest_mismatch_before_engine_transaction(self):
        store, saved = self._saved_event()
        req = request(saved)
        req["prediction_identity_digest"] = "0" * 64
        authority = FakeEngineAuthority()
        result = consume_knife_ledger_event(req, ledger_store=store, engine_authority=authority)
        self.assertEqual(result["status"], "error")
        self.assertEqual(authority.calls, 0)

    def test_rejects_wrong_hash_before_engine_transaction(self):
        self.req["ledger_event_hash"] = "f" * 64
        out, authority = self.consume()
        self.assertEqual(out["status"], "error")
        self.assertEqual(authority.calls, 0)

    def test_rejects_ledger_payload_identity_mismatch(self):
        self.req["action_id"] = "OTHER"
        out, authority = self.consume()
        self.assertEqual(out["status"], "error")
        self.assertEqual(authority.calls, 0)

    def test_rejects_observation_reference_mismatch(self):
        self.req["raw_observation_ids"] = ["OTHER"]
        out, authority = self.consume()
        self.assertEqual(out["status"], "error")
        self.assertEqual(authority.calls, 0)

    def test_rejects_mechanism_prediction_or_quality_mismatch(self):
        self.req["mechanism_identity_refs"] = [{"mechanism_id": "OTHER"}]
        out, authority = self.consume()
        self.assertEqual(out["status"], "error")
        self.assertEqual(authority.calls, 0)

    def test_rejects_missing_or_uncommitted_engine_transaction(self):
        for override in ({"transaction_status": "pending"}, {"atomic_commit": False}, {"receipt_verified": False}):
            out, _ = self.consume(FakeEngineAuthority(override))
            self.assertEqual(out["status"], "error")

    def test_rejects_wrong_transaction_identity(self):
        for override in ({"ledger_event_id": "OTHER"}, {"action_result_id": "OTHER"}, {"transaction_id": ""}):
            out, _ = self.consume(FakeEngineAuthority(override))
            self.assertEqual(out["status"], "error")

    def test_rejects_stale_or_unlinked_engine_packet(self):
        packet = {
            "owner": "Engine", "case_id": "C1", "run_id": "R1",
            "state_version": 4, "state_sequence": 9,
            "last_consumed_action_result_id": "AR1",
            "last_consumed_ledger_event_id": self.saved["ledger_event_id"],
        }
        out, _ = self.consume(FakeEngineAuthority({"new_engine_state_packet": packet}))
        self.assertEqual(out["status"], "error")

    def test_rejects_packet_without_event_linkage(self):
        packet = {
            "owner": "Engine", "case_id": "C1", "run_id": "R1",
            "state_version": 5, "state_sequence": 10,
            "last_consumed_action_result_id": "AR1",
        }
        out, _ = self.consume(FakeEngineAuthority({"new_engine_state_packet": packet}))
        self.assertEqual(out["status"], "error")

    def test_rejects_non_integer_expected_state(self):
        self.req["expected_engine_state_version"] = True
        out, authority = self.consume()
        self.assertEqual(out["status"], "error")
        self.assertEqual(authority.calls, 0)


if __name__ == "__main__":
    unittest.main()
