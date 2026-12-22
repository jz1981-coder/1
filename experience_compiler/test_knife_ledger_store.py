import tempfile
import unittest
from pathlib import Path

from knife_ledger_store import KnifeLedgerStore


def fact(action_result_id="AR-1"):
    return {
        "record_type": "KnifeExecutionFactRecord",
        "case_id": "CASE-1", "run_id": "RUN-1",
        "action_result_id": action_result_id, "action_id": "ACT-1",
        "observations": [{"observation_id": "OBS-1", "value": 24.0}],
        "interpretation_authority": "Engine_only",
        "knife_evidence_adjudication": "PROHIBITED",
    }


class KnifeLedgerStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "knife-ledger.sqlite3"
        self.store = KnifeLedgerStore(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_persists_event_and_survives_store_reopen(self):
        record = fact()
        saved = self.store.append_execution_fact(record)
        reopened = KnifeLedgerStore(self.path)
        event = reopened.get_event(saved["ledger_event_id"])
        self.assertEqual(saved["status"], "persisted")
        self.assertEqual(event["payload"], record)
        self.assertEqual(event["event_hash"], saved["event_hash"])

    def test_duplicate_action_result_is_rejected(self):
        self.store.append_execution_fact(fact())
        with self.assertRaises(Exception):
            self.store.append_execution_fact(fact())

    def test_missing_event_is_not_verified(self):
        self.assertEqual(self.store.verify_event("KLE-MISSING", fact())["status"], "error")

    def test_payload_mismatch_is_not_verified(self):
        saved = self.store.append_execution_fact(fact())
        changed = fact()
        changed["observations"][0]["value"] = 99
        self.assertEqual(self.store.verify_event(saved["ledger_event_id"], changed)["status"], "error")

    def test_hash_chain_validates_multiple_events(self):
        self.store.append_execution_fact(fact("AR-1"))
        self.store.append_execution_fact(fact("AR-2"))
        result = self.store.verify_chain()
        self.assertEqual(result["status"], "valid")
        self.assertEqual(result["event_count"], 2)

    def test_database_rejects_update_and_delete(self):
        saved = self.store.append_execution_fact(fact())
        import sqlite3
        with sqlite3.connect(self.path) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE knife_ledger_events SET event_hash='CHANGED' WHERE event_id=?", (saved["ledger_event_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM knife_ledger_events WHERE event_id=?", (saved["ledger_event_id"],))

    def test_requires_explicit_database_path(self):
        with self.assertRaises(ValueError):
            KnifeLedgerStore("")


if __name__ == "__main__":
    unittest.main()
