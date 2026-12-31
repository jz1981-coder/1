import tempfile
import threading
import unittest
from pathlib import Path

from formal_registration_store import (
    IdempotencyConflict, RegistrationError, RegistryConflict,
    SQLiteRegistrationStore, canonical_projection,
)


def projection(subject="T-hook and T-slot interface"):
    return {
        "causal_subject": subject,
        "causal_process": "offset causes hook contact instead of entering slot",
        "operating_preconditions": ["table exchange", "hook extension"],
        "result_boundary": "exchange stops before next command",
        "falsifiable_axis": ["relative lateral displacement at mating interface"],
        "counterfactual_prediction": "alignment within tolerance permits entry without contact",
    }


class FormalRegistrationStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "registry.sqlite")
        self.artifacts = {}
        self.store = SQLiteRegistrationStore(self.db, self.artifacts.get)

    def tearDown(self):
        self.tmp.cleanup()

    def register(self, **kwargs):
        kwargs.setdefault("case_id", "CASE-01")
        return self.store.register(**kwargs)

    def artifact(self, ref, status="create_new", target=None, proj=None):
        claim = {
            "claim_id": "CL-01",
            "claim_revision_id": "CL-01-R1",
            "definition_projection": proj or projection(),
        }
        decision = {
            "claim_id": "CL-01",
            "claim_revision_id": "CL-01-R1",
            "status": status,
        }
        if target is not None:
            decision["target_mechanism_id"] = target
        self.artifacts[ref] = {
            "host_verified": True,
            "resolution_artifact_ref": ref,
            "decision": decision,
            "claim": claim,
        }

    def test_create_assigns_id_and_persists_receipt(self):
        self.artifact("host://resolution/1")
        receipt = self.register(
            resolution_artifact_ref="host://resolution/1",
            idempotency_key="request-001",
        )
        self.assertEqual(receipt.action, "created")
        self.assertTrue(receipt.mechanism_id.startswith("MECH-"))
        self.assertTrue(receipt.registration_id.startswith("REGI-"))
        self.assertEqual(len(self.store.list_registrations()), 1)
        self.assertEqual(receipt.claim_revision_id, "CL-01-R1")
        self.assertIsNotNone(self.store.get_identity(receipt.mechanism_id))
        self.assertEqual(len(self.store.list_receipts()), 1)

    def test_same_key_same_request_returns_same_receipt(self):
        self.artifact("host://resolution/1")
        a = self.register(resolution_artifact_ref="host://resolution/1",
                               idempotency_key="request-001")
        b = self.register(resolution_artifact_ref="host://resolution/1",
                               idempotency_key="request-001")
        self.assertEqual(a, b)
        self.assertEqual(len(self.store.list_receipts()), 1)

    def test_same_key_different_request_is_rejected(self):
        self.artifact("host://resolution/1")
        self.artifact("host://resolution/2", proj=projection("different subject"))
        self.register(resolution_artifact_ref="host://resolution/1",
                            idempotency_key="request-001")
        with self.assertRaises(IdempotencyConflict):
            self.register(resolution_artifact_ref="host://resolution/2",
                                idempotency_key="request-001")

    def test_duplicate_definition_is_race_safe_and_reuses_identity(self):
        self.artifact("host://resolution/1")
        self.artifact("host://resolution/2")
        results, errors = [], []
        def run(ref, key):
            try:
                results.append(self.register(
                    resolution_artifact_ref=ref, idempotency_key=key))
            except Exception as exc:
                errors.append(exc)
        threads = [
            threading.Thread(target=run, args=("host://resolution/1", "request-001")),
            threading.Thread(target=run, args=("host://resolution/2", "request-002")),
        ]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        self.assertEqual(len(results), 1)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], RegistryConflict)
        self.assertEqual(results[0].action, "created")
        self.assertEqual(len(self.store.list_receipts()), 1)

    def test_map_existing_requires_active_matching_target(self):
        self.artifact("host://resolution/1")
        created = self.register(resolution_artifact_ref="host://resolution/1",
                                      idempotency_key="request-001")
        self.artifact("host://resolution/2", status="map_existing",
                      target=created.mechanism_id)
        mapped = self.register(resolution_artifact_ref="host://resolution/2",
                                     idempotency_key="request-002")
        self.assertEqual(mapped.action, "reused_existing")
        self.assertEqual(mapped.mechanism_id, created.mechanism_id)
        self.assertEqual(mapped.registration_id, created.registration_id)
        self.assertFalse(mapped.registration_created)
        self.assertEqual(mapped.case_id, created.case_id)

    def test_map_existing_creates_separate_registration_for_another_case(self):
        self.artifact("host://create")
        created = self.register(resolution_artifact_ref="host://create",
                                idempotency_key="request-001")
        self.artifact("host://map", status="map_existing",
                      target=created.mechanism_id)
        mapped = self.store.register(resolution_artifact_ref="host://map",
                                     idempotency_key="request-002",
                                     case_id="CASE-02")
        self.assertEqual(mapped.mechanism_id, created.mechanism_id)
        self.assertNotEqual(mapped.registration_id, created.registration_id)
        self.assertTrue(mapped.registration_created)
        self.assertEqual(mapped.case_id, "CASE-02")
        self.assertEqual(len(self.store.list_registrations()), 2)

    def test_verified_terminal_lifecycle_projection_allows_new_registration_instance(self):
        self.artifact("host://create")
        old = self.register(resolution_artifact_ref="host://create",
                            idempotency_key="create-old")
        self.store.sync_lifecycle_case("CASE-01", {
            old.registration_id: {
                "mechanism_id": old.mechanism_id,
                "registration_id": old.registration_id,
                "revision_id": "REV-DEAD-1",
                "state": "dead",
                "created_event_id": "EVENT-DEAD-1",
                "created_sequence": 2,
            }
        })
        self.artifact("host://reenter", status="map_existing",
                      target=old.mechanism_id)
        new = self.register(resolution_artifact_ref="host://reenter",
                            idempotency_key="create-new-instance")
        self.assertTrue(new.registration_created)
        self.assertEqual(new.mechanism_id, old.mechanism_id)
        self.assertNotEqual(new.registration_id, old.registration_id)
        lifecycle = {x["registration_id"]: x for x in self.store.list_registrations()}
        self.assertEqual(lifecycle[old.registration_id]["lifecycle_state"], "dead")
        self.assertEqual(lifecycle[new.registration_id]["lifecycle_state"], "pending")

    def test_split_child_projection_is_registered_and_reusable(self):
        definition = projection("split child mechanism")
        _raw, digest = canonical_projection(definition)
        self.store.sync_lifecycle_case("CASE-01", {
            "REG-CHILD": {
                "mechanism_id": "MECH-CHILD",
                "registration_id": "REG-CHILD",
                "revision_id": "REV-CHILD",
                "state": "pending",
                "definition_projection": definition,
                "definition_digest": digest,
            }
        })
        self.assertEqual(self.store.get_identity("MECH-CHILD")["definition_digest"], digest)
        self.artifact("host://map-child", status="map_existing", target="MECH-CHILD",
                      proj=definition)
        mapped = self.register(resolution_artifact_ref="host://map-child",
                                idempotency_key="map-split-child")
        self.assertEqual(mapped.registration_id, "REG-CHILD")
        self.assertFalse(mapped.registration_created)

    def test_create_new_cannot_silently_reuse_identical_definition(self):
        self.artifact("host://first")
        self.register(resolution_artifact_ref="host://first", idempotency_key="first")
        self.artifact("host://second")
        with self.assertRaises(RegistryConflict):
            self.register(resolution_artifact_ref="host://second", idempotency_key="second")

    def test_map_existing_rejects_wrong_definition_or_unknown_target(self):
        self.artifact("host://resolution/1", status="map_existing", target="MECH-MISSING")
        with self.assertRaises(RegistryConflict):
            self.register(resolution_artifact_ref="host://resolution/1",
                                idempotency_key="request-001")


    def test_create_new_rejects_model_preassigned_mechanism_id(self):
        self.artifact("host://resolution/1")
        self.artifacts["host://resolution/1"]["decision"]["target_mechanism_id"] = "MECH-FORGED"
        with self.assertRaises(RegistrationError):
            self.register(resolution_artifact_ref="host://resolution/1",
                                idempotency_key="request-001")

    def test_map_existing_rejects_definition_digest_mismatch(self):
        self.artifact("host://create")
        created = self.register(resolution_artifact_ref="host://create",
                                      idempotency_key="request-001")
        self.artifact("host://map", status="map_existing",
                      target=created.mechanism_id,
                      proj=projection("different physical subject"))
        with self.assertRaises(RegistryConflict):
            self.register(resolution_artifact_ref="host://map",
                                idempotency_key="request-002")

    def test_unverified_or_blocked_resolution_fails_closed(self):
        self.artifacts["host://unverified"] = {
            "host_verified": False, "resolution_artifact_ref": "host://unverified",
        }
        with self.assertRaises(RegistrationError):
            self.register(resolution_artifact_ref="host://unverified",
                                idempotency_key="request-001")
        self.artifact("host://blocked", status="blocked_unknown")
        with self.assertRaises(RegistrationError):
            self.register(resolution_artifact_ref="host://blocked",
                                idempotency_key="request-002")

    def test_registration_resolver_must_return_the_requested_claim(self):
        self.artifact("host://resolution/1")
        with self.assertRaises(RegistrationError):
            self.register(resolution_artifact_ref="host://resolution/1",
                                idempotency_key="request-001", claim_id="CL-OTHER")

    def test_resolver_ref_and_claim_revision_must_match(self):
        self.artifact("host://resolution/1")
        self.artifacts["host://resolution/1"]["resolution_artifact_ref"] = "host://forged"
        with self.assertRaises(RegistrationError):
            self.register(resolution_artifact_ref="host://resolution/1",
                                idempotency_key="request-001")
        self.artifact("host://resolution/2")
        self.artifacts["host://resolution/2"]["decision"]["claim_revision_id"] = "CL-01-R0"
        with self.assertRaises(RegistrationError):
            self.register(resolution_artifact_ref="host://resolution/2",
                                idempotency_key="request-002")

    def test_receipt_update_and_delete_are_forbidden(self):
        self.artifact("host://resolution/1")
        self.register(resolution_artifact_ref="host://resolution/1",
                            idempotency_key="request-001")
        import sqlite3
        db = sqlite3.connect(self.db)
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE registration_receipt SET action='reused_existing'")
        db.rollback()
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM registration_receipt")
        db.rollback()
        db.close()


if __name__ == "__main__":
    unittest.main()
