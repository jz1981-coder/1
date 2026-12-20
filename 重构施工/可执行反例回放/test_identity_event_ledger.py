from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from identity_event_ledger import (
    EventIdempotencyConflict, EventLedgerError, SQLiteIdentityEventLedger,
)


class IdentityEventLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "events.sqlite"
        self.ledger = SQLiteIdentityEventLedger(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_append_and_verify_hash_chain(self):
        first = self.ledger.append(
            event_type="formal_registration", target_ref="MECH-1",
            idempotency_key="reg-1",
            payload={"registration_id": "REG-1", "claim_id": "C-1"},
        )
        second = self.ledger.append(
            event_type="mechanism_split", target_ref="MECH-1",
            idempotency_key="split-1",
            payload={"parent_registration_id": "REG-1", "children": []},
        )
        self.assertEqual(first.sequence, 1)
        self.assertEqual(second.sequence, 2)
        self.assertEqual(second.previous_hash, first.event_hash)
        self.assertEqual(self.ledger.verify_chain(), [])

    def test_idempotent_retry_returns_original_event(self):
        args = dict(event_type="formal_registration", target_ref="MECH-1",
                    idempotency_key="same", payload={"registration_id": "REG-1"})
        one = self.ledger.append(**args)
        two = self.ledger.append(**args)
        self.assertEqual(one, two)
        self.assertEqual(len(self.ledger.list_events()), 1)

    def test_idempotency_conflict_fails_closed(self):
        self.ledger.append(event_type="formal_registration", target_ref="MECH-1",
                           idempotency_key="same", payload={"registration_id": "REG-1"})
        with self.assertRaises(EventIdempotencyConflict):
            self.ledger.append(event_type="mechanism_split", target_ref="MECH-1",
                               idempotency_key="same", payload={"registration_id": "REG-2"})

    def test_non_json_and_empty_inputs_rejected(self):
        with self.assertRaises(EventLedgerError):
            self.ledger.append(event_type="", target_ref="MECH-1",
                               idempotency_key="x", payload={})
        with self.assertRaises(EventLedgerError):
            self.ledger.append(event_type="formal_registration", target_ref="MECH-1",
                               idempotency_key="x", payload={"bad": float("nan")})

    def test_update_and_delete_are_blocked(self):
        event = self.ledger.append(event_type="formal_registration", target_ref="MECH-1",
                                   idempotency_key="reg", payload={"registration_id": "REG-1"})
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE identity_event SET event_type='forged' WHERE event_id=?",
                           (event.event_id,))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM identity_event WHERE event_id=?", (event.event_id,))


    def test_corrupt_existing_chain_blocks_future_append(self):
        self.ledger.append(event_type="formal_registration", target_ref="MECH-1",
                           idempotency_key="reg", payload={"registration_id": "REG-1"})
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TRIGGER identity_event_no_update")
            db.execute("UPDATE identity_event SET payload_json='{}' WHERE sequence=1")
        self.assertTrue(self.ledger.verify_chain())
        with self.assertRaises(EventLedgerError):
            self.ledger.append(event_type="mechanism_split", target_ref="MECH-1",
                               idempotency_key="split", payload={"parent_registration_id": "REG-1"})

    def test_restart_recovery(self):
        event = self.ledger.append(event_type="formal_registration", target_ref="MECH-1",
                                   idempotency_key="reg", payload={"registration_id": "REG-1"})
        restarted = SQLiteIdentityEventLedger(self.db)
        self.assertEqual(restarted.list_events(), [event])
        self.assertEqual(restarted.get_by_idempotency_key("reg"), event)
        self.assertEqual(restarted.verify_chain(), [])


if __name__ == "__main__":
    unittest.main()
