import multiprocessing
import tempfile
import unittest
from pathlib import Path

from knife_ledger_store import KnifeLedgerStore


def _append_ledger_facts(path, worker, count):
    store = KnifeLedgerStore(path)
    for index in range(count):
        store.append_execution_fact(fact("AR-%s-%s" % (worker, index)))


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

    def test_verified_event_reads_authoritative_payload_with_hash_and_sequence_constraints(self):
        record = fact()
        saved = self.store.append_execution_fact(record)
        event = self.store.get_verified_event(
            saved["ledger_event_id"], expected_hash=saved["event_hash"], expected_sequence=saved["sequence"]
        )
        self.assertEqual(event["payload"], record)
        self.assertEqual(event["event_hash"], saved["event_hash"])

    def test_verified_event_rejects_wrong_hash_or_sequence(self):
        saved = self.store.append_execution_fact(fact())
        with self.assertRaises(RuntimeError):
            self.store.get_verified_event(saved["ledger_event_id"], expected_hash="0" * 64)
        with self.assertRaises(RuntimeError):
            self.store.get_verified_event(saved["ledger_event_id"], expected_sequence=saved["sequence"] + 1)

    def test_verified_event_returns_none_for_missing_event(self):
        self.assertIsNone(self.store.get_verified_event("KLE-MISSING"))

    def test_verified_event_rejects_malformed_expected_identity(self):
        with self.assertRaises(ValueError):
            self.store.get_verified_event("KLE-X", expected_sequence=True)

    def test_multiple_processes_append_one_valid_hash_chain(self):
        workers = 5
        per_worker = 8
        context = multiprocessing.get_context("spawn")
        processes = [
            context.Process(
                target=_append_ledger_facts,
                args=(str(self.path), worker, per_worker),
            )
            for worker in range(workers)
        ]
        for process in processes:
            process.start()
        for process in processes:
            process.join(30)
        self.assertTrue(all(not process.is_alive() for process in processes))
        self.assertEqual([process.exitcode for process in processes], [0] * workers)
        result = KnifeLedgerStore(self.path).verify_chain()
        self.assertEqual(result["status"], "valid", result)
        self.assertEqual(result["event_count"], workers * per_worker)

    def test_requires_explicit_database_path(self):
        with self.assertRaises(ValueError):
            KnifeLedgerStore("")


if __name__ == "__main__":
    unittest.main()
