from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from runtime_event_store import (
    RuntimeEventIdempotencyConflict, RuntimeEventRejected,
    RuntimeEventStoreError, SQLiteRuntimeEventStore,
)


def registration_event():
    return {
        "actor_module": "engine",
        "event_type": "registration_created",
        "identity_snapshot": {
            "mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
        },
        "payload": {
            "mechanism_id": "M-9", "registration_id": "G-9",
            "revision_id": "R-9", "state": "pending",
        },
    }


def candidate_view_batch():
    payload = {
        "snapshot_id": "CV-1",
        "previous_snapshot_id": None,
        "re_evaluation_id": "RE-1",
        "rebuild_reason": "initial_build",
        "source_state_ref": "STATE-1",
        "candidate_count": 1,
        "sigma": 0.42,
        "rows": [{
            "view_row_id": "CV-1-ROW-1",
            "row_no": 1,
            "row_status": "active",
            "explanation_claim": "single mechanism explains pressure decay",
            "composition_type": "single_mechanism",
            "member_registrations": [{
                "mechanism_id": "M-9", "registration_id": "G-9",
                "revision_id": "R-9", "registration_state": "pending",
            }],
            "confidence_value": 0.42,
            "score_owner": "candidate_hypothesis",
            "score_basis_refs": ["BASIS-9"],
            "score_inherited": False,
            "canonical_mechanism_id": "M-9",
            "alias_mechanism_ids": [],
            "display_payload": {"label": "pressure decay"},
        }],
    }
    from candidate_view_contract import build_semantic_view_projection
    reevaluation = {
        "actor_module": "engine",
        "event_type": "state_re_evaluated",
        "payload": {
            "re_evaluation_id": "RE-1",
            "cycle_id": "CYCLE-1",
            "diagnostic_state_ref": "STATE-1",
            "base_snapshot_id": None,
            "evaluation_reason": "initial_view_build",
            "semantic_view_projection": build_semantic_view_projection(payload),
            "evaluation_result": "changed",
        },
    }
    snapshot = {"actor_module": "engine",
                "event_type": "candidate_view_snapshot_created",
                "payload": payload}
    return [reevaluation, snapshot]


class RuntimeEventStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "runtime.sqlite"
        self.store = SQLiteRuntimeEventStore(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_atomic_candidate_view_batch_replays_with_registration(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        saved = self.store.append_batch(candidate_view_batch(), idempotency_key="view-1")
        self.assertEqual([2, 3], [event["sequence"] for event in saved])
        self.assertEqual([], self.store.verify_chain())
        self.assertEqual(3, len(self.store.list_events()))

    def test_candidate_snapshot_without_required_pair_is_rejected_atomically(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        invalid = candidate_view_batch()[1:]
        with self.assertRaises(RuntimeEventRejected):
            self.store.append_batch(invalid, idempotency_key="orphan-snapshot")
        self.assertEqual(1, len(self.store.list_events()))

    def test_invalid_registration_identity_is_rejected(self):
        event = registration_event()
        event["identity_snapshot"]["revision_id"] = "WRONG"
        with self.assertRaises(RuntimeEventRejected):
            self.store.append_batch([event], idempotency_key="bad-register")
        self.assertEqual([], self.store.list_events())

    def test_idempotent_batch_retry_returns_original_events(self):
        batch = [registration_event()]
        first = self.store.append_batch(batch, idempotency_key="same")
        second = self.store.append_batch(batch, idempotency_key="same")
        self.assertEqual(first, second)
        self.assertEqual(1, len(self.store.list_events()))

    def test_idempotency_key_cannot_be_reused_for_different_batch(self):
        self.store.append_batch([registration_event()], idempotency_key="same")
        different = {
            "actor_module": "runtime_adapter",
            "event_type": "source_snapshot_captured",
            "payload": {"source_id": "SRC-1", "content_hash": "abc", "capture_method": "test"},
        }
        with self.assertRaises(RuntimeEventIdempotencyConflict):
            self.store.append_batch([different], idempotency_key="same")

    def test_verified_event_records_pair_immutable_event_with_storage_hash(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        self.store.append_batch(candidate_view_batch(), idempotency_key="view-1")
        records = self.store.list_verified_event_records()
        self.assertEqual(3, len(records))
        self.assertEqual(
            self.store.list_events(),
            [item["event"] for item in records],
        )
        self.assertTrue(all(len(item["event_hash"]) == 64 for item in records))
        self.assertTrue(all(len(item["previous_hash"]) == 64 for item in records))
        self.assertEqual(records[0]["previous_hash"], self.store.GENESIS)

    def test_verified_event_records_fail_closed_on_corrupt_hash_chain(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TRIGGER runtime_event_no_update")
            db.execute("UPDATE runtime_event SET event_hash=? WHERE sequence=1", ("f" * 64,))
        with self.assertRaises(RuntimeEventStoreError):
            self.store.list_verified_event_records()

    def test_restart_recovers_full_validated_stream(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        self.store.append_batch(candidate_view_batch(), idempotency_key="view-1")
        restarted = SQLiteRuntimeEventStore(self.db)
        self.assertEqual(self.store.list_events(), restarted.list_events())
        self.assertEqual([], restarted.verify_chain())

    def test_update_and_delete_are_blocked(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE runtime_event SET event_json='{}' WHERE sequence=1")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM runtime_event WHERE sequence=1")

    def test_corrupt_stream_blocks_future_append(self):
        self.store.append_batch([registration_event()], idempotency_key="register")
        with sqlite3.connect(self.db) as db:
            db.execute("DROP TRIGGER runtime_event_no_update")
            db.execute("UPDATE runtime_event SET event_json='{}' WHERE sequence=1")
        self.assertTrue(self.store.verify_chain())
        with self.assertRaises(RuntimeEventStoreError):
            self.store.append_batch([registration_event()], idempotency_key="second")
