from __future__ import annotations

import copy
import unittest

from answer_isolated_replay import (
    AnswerIsolatedReplay,
    ReplayProtocolError,
    answer_commitment,
)


SALT = "organizer-only-test-salt"
ANSWER = {"cause_family": "sealed-test-only", "detail": "not passed to Engine or Knife"}
SYMPTOMS = {
    "facts": [
        {"fact_id": "S1", "text": "machine stalls at station 3"},
        {"fact_id": "S2", "text": "overload protection trips"},
    ],
}
STAGES = [
    {"stage_id": "R1", "source_ref": "case://R1", "raw_excerpt": "inspection report: condition A"},
    {"stage_id": "R2", "source_ref": "case://R2", "raw_excerpt": "inspection report: condition B"},
]


def make_session():
    return AnswerIsolatedReplay(
        case_id="CASE-BLIND-01",
        symptom_packet=SYMPTOMS,
        evidence_stages=STAGES,
        answer_commitment_hex=answer_commitment(ANSWER, SALT),
        commitment_salt=SALT,
        session_id="SESSION-BLIND-01",
    )


def complete_round(session, adjudication=None, decision=None):
    released = session.release_next_evidence()
    session.record_engine_adjudication(adjudication or {
        "candidate_judgements": [{"candidate_ref": "C-1", "judgement": "待核"}],
        "state_change": "none",
    })
    session.record_knife_decision(decision or {
        "status": "blocked_no_plan",
        "reason": "offline replay has no authorized physical action",
    })
    session.seal_round()
    return released


class AnswerIsolatedReplayTests(unittest.TestCase):
    def test_opening_packet_contains_only_symptom_side_context(self):
        session = make_session()
        packet = session.opening_packet()
        serialized = repr(packet)
        self.assertEqual("sealed_not_loaded", packet["answer_status"])
        self.assertIn("machine stalls", serialized)
        self.assertNotIn("sealed-test-only", serialized)
        self.assertNotIn("condition A", serialized)
        self.assertNotIn("condition B", serialized)

    def test_answer_material_is_rejected_from_blind_inputs(self):
        with self.assertRaisesRegex(ReplayProtocolError, "answer-bearing field"):
            AnswerIsolatedReplay(
                case_id="CASE-X",
                symptom_packet={"facts": [], "root_cause": "leaked"},
                evidence_stages=[],
                answer_commitment_hex=answer_commitment(ANSWER, SALT),
                commitment_salt=SALT,
                session_id="SESSION-X",
            )

    def test_initial_seal_is_required_before_any_evidence_release(self):
        session = make_session()
        with self.assertRaisesRegex(ReplayProtocolError, "preceding Engine/Knife"):
            session.release_next_evidence()
        session.seal_initial(
            engine_state={"candidate_rows": [{"candidate_ref": "C-1", "state": "待核"}]},
            knife_first_decision={"status": "blocked_no_plan", "reason": "offline"},
        )
        released = session.release_next_evidence()
        self.assertEqual("R1", released["stage"]["stage_id"])
        self.assertNotIn("R2", repr(released))

    def test_next_stage_is_blocked_until_engine_then_knife_round_is_sealed(self):
        session = make_session()
        session.seal_initial(engine_state={"candidate_rows": []},
                             knife_first_decision={"status": "blocked_no_plan"})
        first = session.release_next_evidence()
        with self.assertRaisesRegex(ReplayProtocolError, "preceding Engine/Knife"):
            session.release_next_evidence()
        with self.assertRaisesRegex(ReplayProtocolError, "Engine adjudication"):
            session.record_knife_decision({"status": "blocked_no_plan"})
        session.record_engine_adjudication({"judgement": "待核"})
        with self.assertRaisesRegex(ReplayProtocolError, "Knife decision"):
            session.record_engine_adjudication({"judgement": "待核"})
        session.record_knife_decision({"status": "blocked_no_plan"})
        with self.assertRaisesRegex(ReplayProtocolError, "preceding Engine/Knife"):
            session.release_next_evidence()
        session.seal_round()
        second = session.release_next_evidence()
        self.assertEqual("R2", second["stage"]["stage_id"])
        self.assertEqual("R1", first["stage"]["stage_id"])

    def test_answer_cannot_be_revealed_until_every_round_is_sealed(self):
        session = make_session()
        session.seal_initial(engine_state={"candidate_rows": []},
                             knife_first_decision={"status": "blocked_no_plan"})
        with self.assertRaisesRegex(ReplayProtocolError, "only after every evidence round"):
            session.reveal_answer(ANSWER)
        complete_round(session)
        with self.assertRaisesRegex(ReplayProtocolError, "only after every evidence round"):
            session.reveal_answer(ANSWER)
        complete_round(session)
        self.assertEqual("complete", session.phase)

    def test_wrong_answer_fails_commitment_without_opening_session(self):
        session = make_session()
        session.seal_initial(engine_state={"candidate_rows": []},
                             knife_first_decision={"status": "blocked_no_plan"})
        complete_round(session)
        complete_round(session)
        with self.assertRaisesRegex(ReplayProtocolError, "does not match"):
            session.reveal_answer({"cause_family": "wrong"})
        self.assertEqual("complete", session.phase)
        self.assertFalse(session.events[-1]["event_type"].startswith("answer_revealed"))

    def test_valid_answer_reveals_once_after_complete_chain(self):
        session = make_session()
        session.seal_initial(engine_state={"candidate_rows": []},
                             knife_first_decision={"status": "blocked_no_plan"})
        complete_round(session)
        complete_round(session)
        result = session.reveal_answer(ANSWER)
        self.assertEqual(ANSWER, result["answer"])
        self.assertTrue(result["event_chain_valid"])
        self.assertEqual("revealed", session.phase)
        with self.assertRaisesRegex(ReplayProtocolError, "allowed once"):
            session.reveal_answer(ANSWER)

    def test_event_chain_detects_tampering_and_public_events_are_detached(self):
        session = make_session()
        session.seal_initial(engine_state={"candidate_rows": [{"state": "待核"}]},
                             knife_first_decision={"status": "blocked_no_plan"})
        events = session.events
        events[0]["payload"]["engine_state"]["candidate_rows"][0]["state"] = "成立"
        self.assertTrue(session.verify_chain())
        self.assertFalse(session.verify_event_chain(events))

    def test_actor_ownership_and_round_order_are_explicit(self):
        session = make_session()
        session.seal_initial(
            engine_state={"candidate_rows": []},
            knife_first_decision={"status": "blocked_no_plan"},
        )
        complete_round(session)
        events = session.events
        types = [item["event_type"] for item in events]
        self.assertEqual([
            "initial_state_and_first_knife_decision_sealed",
            "single_evidence_stage_released",
            "engine_adjudication_sealed",
            "knife_next_step_sealed",
            "round_sealed",
        ], types)
        self.assertEqual("engine", events[2]["actor_module"])
        self.assertEqual("knife", events[3]["actor_module"])
        self.assertTrue(session.verify_chain())


if __name__ == "__main__":
    unittest.main()
