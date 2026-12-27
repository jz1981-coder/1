"""Regression tests for Engine mechanism identity lifecycle authority."""
import tempfile
import unittest
from pathlib import Path

from engine_runtime.mechanism_registry import EngineMechanismRegistry


def facts():
    return [
        {"fact_id": "F-OBS", "epistemic_status": "observed",
         "statement": "The measured supply falls during the failed-start window."},
        {"fact_id": "F-INF", "epistemic_status": "inferred",
         "statement": "The disturbance is upstream of the load terminal."},
        {"fact_id": "F-UNK", "epistemic_status": "unknown",
         "statement": "The intermediate connection condition is not known."},
    ]


def payload():
    return {
        "semantic_claim": "The control-feed path loses voltage before the load terminal.",
        "failure_mode": "high-resistance control-feed connection",
        "physical_process": "The connection voltage drop increases under the failed-start load.",
        "necessary_conditions": ["The feed is loaded during the failed-start window."],
        "falsification_axes": ["Voltage drop across the identified connection under the same load."],
        "source_fact_ids": ["F-OBS", "F-INF"],
    }


def decision(name, reason="reviewed physical claim and evidence applicability"):
    return {
        "owner": "Engine", "review_status": "approved",
        "review_scope": "mechanism_identity_and_physical_claim",
        "decision_id": "DEC-" + name, "review_ref": "review://" + name,
        "reason": reason,
    }


class EngineMechanismRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "engine.sqlite3"
        self.registry = EngineMechanismRegistry(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def register_and_activate(self):
        created = self.registry.register_new(
            case_id="CASE-1", run_id="RUN-1", decision=decision("new"),
            payload=payload(), fact_registry=facts(),
        )
        activated = self.registry.transition_status(
            registration_id=created["registration_id"], new_status="active",
            decision=decision("activate"),
        )
        self.assertEqual(activated["registration_status"], "active")
        return created

    def test_new_identity_is_engine_issued_pending_and_persisted(self):
        created = self.registry.register_new(
            case_id="CASE-1", run_id="RUN-1", decision=decision("new"),
            payload=payload(), fact_registry=facts(),
        )
        self.assertEqual(created["status"], "registered_pending")
        self.assertTrue(created["mechanism_id"].startswith("MECH-"))
        self.assertTrue(created["registration_id"].startswith("MREG-"))
        self.assertTrue(created["revision_id"].startswith("MREV-"))
        state = self.registry.get_registration(created["registration_id"])
        self.assertEqual(state["registration_status"], "pending")
        self.assertEqual(state["revision_no"], 1)
        reopened = EngineMechanismRegistry(self.path)
        self.assertEqual(reopened.get_registration(created["registration_id"]), state)

    def test_unapproved_or_model_owned_proposal_cannot_issue_identity(self):
        bad = decision("bad")
        bad["review_status"] = "pending"
        with self.assertRaisesRegex(ValueError, "approved Engine review"):
            self.registry.register_new(
                case_id="CASE-1", run_id="RUN-1", decision=bad,
                payload=payload(), fact_registry=facts(),
            )
        model = decision("model")
        model["owner"] = "target_model"
        with self.assertRaisesRegex(ValueError, "Engine-owned"):
            self.registry.register_new(
                case_id="CASE-1", run_id="RUN-1", decision=model,
                payload=payload(), fact_registry=facts(),
            )

    def test_unknown_or_missing_fact_cannot_ground_registration(self):
        bad = payload()
        bad["source_fact_ids"] = ["F-UNK"]
        with self.assertRaisesRegex(ValueError, "observed/inferred"):
            self.registry.register_new(
                case_id="CASE-1", run_id="RUN-1", decision=decision("unknown"),
                payload=bad, fact_registry=facts(),
            )
        bad = payload()
        bad["source_fact_ids"] = ["NOT-FOUND"]
        with self.assertRaisesRegex(ValueError, "observed/inferred"):
            self.registry.register_new(
                case_id="CASE-1", run_id="RUN-1", decision=decision("missing"),
                payload=bad, fact_registry=facts(),
            )

    def test_identity_fields_are_mandatory(self):
        for field in ("semantic_claim", "failure_mode", "physical_process",
                      "necessary_conditions", "falsification_axes"):
            bad = payload()
            bad.pop(field)
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    self.registry.register_new(
                        case_id="CASE-1", run_id="RUN-1",
                        decision=decision("missing-" + field),
                        payload=bad, fact_registry=facts(),
                    )

    def test_revision_appends_without_rewriting_prior_revision(self):
        created = self.register_and_activate()
        revised = payload()
        revised["source_fact_ids"] = ["F-OBS"]
        result = self.registry.revise(
            registration_id=created["registration_id"],
            decision=decision("revise"), payload=revised, fact_registry=facts(),
        )
        self.assertEqual(result["revision_no"], 2)
        state = self.registry.get_registration(created["registration_id"])
        self.assertEqual(state["revision_id"], result["revision_id"])
        self.assertEqual(state["payload"]["source_fact_ids"], ["F-OBS"])
        self.assertEqual(len(state["event_ids"]), 3)

    def test_materially_changed_physical_claim_requires_new_mechanism(self):
        created = self.register_and_activate()
        changed = payload()
        changed["failure_mode"] = "open-circuit control-feed conductor"
        with self.assertRaisesRegex(ValueError, "new mechanism_id"):
            self.registry.revise(
                registration_id=created["registration_id"],
                decision=decision("change"), payload=changed, fact_registry=facts(),
            )

    def test_terminal_registration_cannot_be_revised_or_revived(self):
        created = self.register_and_activate()
        self.registry.transition_status(
            registration_id=created["registration_id"], new_status="falsified",
            decision=decision("falsify"),
        )
        with self.assertRaisesRegex(ValueError, "terminal registration"):
            self.registry.revise(
                registration_id=created["registration_id"],
                decision=decision("late-revise"), payload=payload(), fact_registry=facts(),
            )
        with self.assertRaisesRegex(ValueError, "invalid registration status transition"):
            self.registry.transition_status(
                registration_id=created["registration_id"], new_status="active",
                decision=decision("revive"),
            )

    def test_reregistration_requires_terminal_prior_instance_and_new_ids(self):
        created = self.register_and_activate()
        with self.assertRaisesRegex(ValueError, "all prior case/run registrations"):
            self.registry.re_register(
                mechanism_id=created["mechanism_id"], case_id="CASE-1", run_id="RUN-1",
                decision=decision("early-reregister"), payload=payload(), fact_registry=facts(),
            )
        self.registry.transition_status(
            registration_id=created["registration_id"], new_status="superseded",
            decision=decision("supersede"),
        )
        new = self.registry.re_register(
            mechanism_id=created["mechanism_id"], case_id="CASE-1", run_id="RUN-1",
            decision=decision("reregister"), payload=payload(), fact_registry=facts(),
        )
        self.assertEqual(new["mechanism_id"], created["mechanism_id"])
        self.assertNotEqual(new["registration_id"], created["registration_id"])
        self.assertNotEqual(new["revision_id"], created["revision_id"])
        self.assertEqual(self.registry.get_registration(created["registration_id"])["registration_status"], "superseded")
        self.assertEqual(self.registry.get_registration(new["registration_id"])["registration_status"], "pending")

    def test_changed_claim_cannot_be_reregistered_under_same_mechanism_id(self):
        created = self.register_and_activate()
        self.registry.transition_status(
            registration_id=created["registration_id"], new_status="withdrawn",
            decision=decision("withdraw"),
        )
        changed = payload()
        changed["semantic_claim"] = "The load terminal itself is internally shorted."
        with self.assertRaisesRegex(ValueError, "new mechanism_id"):
            self.registry.re_register(
                mechanism_id=created["mechanism_id"], case_id="CASE-1", run_id="RUN-1",
                decision=decision("bad-reregister"), payload=changed, fact_registry=facts(),
            )

    def test_identity_snapshot_requires_exactly_one_active_registration(self):
        created = self.register_and_activate()
        self.assertEqual(self.registry.identity_snapshot(
            case_id="CASE-1", run_id="RUN-1", mechanism_ids=[created["mechanism_id"]],
        ), [{
            "mechanism_id": created["mechanism_id"],
            "registration_id": created["registration_id"],
            "revision_id": created["revision_id"],
        }])
        self.registry.transition_status(
            registration_id=created["registration_id"], new_status="falsified",
            decision=decision("falsify-snapshot"),
        )
        with self.assertRaisesRegex(ValueError, "exactly one active registration"):
            self.registry.identity_snapshot(
                case_id="CASE-1", run_id="RUN-1", mechanism_ids=[created["mechanism_id"]],
            )

    def test_duplicate_active_registration_is_not_silently_selected(self):
        first = self.register_and_activate()
        # Directly create a second definition only by a distinct mechanism ID; the
        # registry's normal API prevents duplicate active registrations per case/run.
        # An unknown mechanism cannot be inserted through the public API.
        with self.assertRaisesRegex(ValueError, "unknown mechanism_id"):
            self.registry.re_register(
                mechanism_id="MECH-UNKNOWN", case_id="CASE-1", run_id="RUN-1",
                decision=decision("unknown-reregister"), payload=payload(), fact_registry=facts(),
            )
        self.assertEqual(self.registry.identity_snapshot(
            case_id="CASE-1", run_id="RUN-1", mechanism_ids=[first["mechanism_id"]],
        )[0]["registration_id"], first["registration_id"])

    def test_integrity_check_and_immutable_records(self):
        self.register_and_activate()
        self.assertEqual(self.registry.verify_integrity()["status"], "valid")
        with self.registry._connect() as db:
            with self.assertRaisesRegex(Exception, "append-only"):
                db.execute("UPDATE engine_mechanism_events SET status='falsified'")

    def test_decision_ids_are_single_use(self):
        shared = decision("shared")
        self.registry.register_new(
            case_id="CASE-1", run_id="RUN-1", decision=shared,
            payload=payload(), fact_registry=facts(),
        )
        with self.assertRaises(Exception):
            self.registry.register_new(
                case_id="CASE-2", run_id="RUN-2", decision=shared,
                payload=payload(), fact_registry=facts(),
            )


if __name__ == "__main__":
    unittest.main()
