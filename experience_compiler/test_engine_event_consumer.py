import tempfile
import unittest
from pathlib import Path

from knife_ledger_store import KnifeLedgerStore
from engine_event_consumer import consume_knife_ledger_event


def record():
    return {
        "record_type": "KnifeExecutionFactRecord",
        "case_id": "C1", "run_id": "R1", "action_result_id": "AR1",
        "action_id": "A1", "action_plan_receipt_id": "P1",
        "candidate_view_snapshot_id": "CV1", "execution_status": "executed",
        "observations": [{"observation_id": "O1", "value": 12}],
    }


def request(saved):
    return {
        "contract": "EngineKnifeExecutionIngestionRequest",
        "status": "ready_for_engine_consumer", "write_authority": "Engine_only",
        "evidence_adjudication_owner": "Engine", "raw_observation_source": "knife_ledger_only",
        "case_id": "C1", "run_id": "R1", "action_result_id": "AR1", "action_id": "A1",
        "action_plan_receipt_id": "P1", "candidate_view_snapshot_id": "CV1",
        "execution_status": "executed", "ledger_event_id": saved["ledger_event_id"],
        "ledger_event_hash": saved["event_hash"], "ledger_sequence": saved["sequence"],
        "expected_engine_state_version": 4, "expected_engine_state_sequence": 9,
    }


class FakeEngineAuthority:
    """Contract test double only; not a production Engine implementation."""
    def __init__(self, receipt_valid=True, packet=None):
        self.receipt_valid = receipt_valid
        self.packet = packet or {
            "owner": "Engine", "case_id": "C1", "run_id": "R1",
            "state_version": 5, "state_sequence": 10, "last_consumed_action_result_id": "AR1",
        }
        self.applied = 0

    def verify_action_plan_receipt(self, receipt_id, req):
        return self.receipt_valid and receipt_id == "P1"

    def apply_knife_execution_event(self, req, event):
        self.applied += 1
        return self.packet


class EngineEventConsumerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = KnifeLedgerStore(Path(self.temp.name) / "ledger.sqlite3")
        self.saved = self.store.append_execution_fact(record())
        self.req = request(self.saved)

    def tearDown(self):
        self.temp.cleanup()

    def test_delegates_verified_event_and_returns_new_engine_packet(self):
        authority = FakeEngineAuthority()
        out = consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority)
        self.assertEqual(out["status"], "engine_state_advanced")
        self.assertEqual(authority.applied, 1)
        self.assertEqual(out["new_engine_state_packet"]["state_sequence"], 10)

    def test_rejects_wrong_hash_before_engine_write(self):
        self.req["ledger_event_hash"] = "forged"
        authority = FakeEngineAuthority()
        self.assertEqual(consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority)["status"], "error")
        self.assertEqual(authority.applied, 0)

    def test_rejects_receipt_not_verified_by_engine(self):
        authority = FakeEngineAuthority(receipt_valid=False)
        self.assertEqual(consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority)["status"], "error")
        self.assertEqual(authority.applied, 0)

    def test_rejects_ledger_payload_identity_mismatch(self):
        self.req["action_id"] = "OTHER"
        authority = FakeEngineAuthority()
        self.assertEqual(consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority)["status"], "error")
        self.assertEqual(authority.applied, 0)

    def test_rejects_missing_engine_authority_port(self):
        self.assertEqual(consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=None)["status"], "error")

    def test_rejects_non_advanced_state_packet(self):
        authority = FakeEngineAuthority(packet={
            "owner": "Engine", "case_id": "C1", "run_id": "R1",
            "state_version": 4, "state_sequence": 9, "last_consumed_action_result_id": "AR1",
        })
        self.assertEqual(consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority)["status"], "error")

    def test_rejects_packet_not_linked_to_action_result(self):
        authority = FakeEngineAuthority(packet={
            "owner": "Engine", "case_id": "C1", "run_id": "R1",
            "state_version": 5, "state_sequence": 10, "last_consumed_action_result_id": "OTHER",
        })
        self.assertEqual(consume_knife_ledger_event(self.req, ledger_store=self.store, engine_authority=authority)["status"], "error")


if __name__ == "__main__":
    unittest.main()
