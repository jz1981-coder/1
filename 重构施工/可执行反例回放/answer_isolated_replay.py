"""Answer-isolated, stage-by-stage replay controller.

This is a host-side sequencing and audit primitive. It does not perform Engine
reasoning, Knife prediction, physical execution, or semantic root-cause scoring.
The answer itself is deliberately not accepted by the constructor: only a
salted commitment is present until the organizer reveals the answer after all
rounds have been sealed.
"""
from __future__ import annotations

import copy
import hashlib
import json
from typing import Any


class ReplayProtocolError(ValueError):
    """Raised when an answer-isolated replay attempts an invalid transition."""


_ZERO_HASH = "0" * 64
_FORBIDDEN_KEYS = {
    "answer", "sealed_answer", "ground_truth", "root_cause",
    "final_cause", "diagnosis_answer", "repair_result",
}


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ReplayProtocolError("replay payload must be finite JSON data") from exc


def _reject_answer_fields(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str) and key.strip().lower() in _FORBIDDEN_KEYS:
                raise ReplayProtocolError(
                    f"answer-bearing field is forbidden in blind context: {path}.{key}"
                )
            _reject_answer_fields(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_answer_fields(item, f"{path}[{index}]")


def answer_commitment(answer: Any, salt: str) -> str:
    """Create the organizer-side commitment without giving the answer to a model."""
    if not isinstance(salt, str) or not salt:
        raise ReplayProtocolError("non-empty organizer salt is required")
    return hashlib.sha256(salt.encode("utf-8") + b"\0" + _canonical(answer)).hexdigest()


class AnswerIsolatedReplay:
    """Enforce Engine -> Knife -> one evidence release -> Engine -> Knife rounds.

    The constructor receives only a commitment, never the answer. The organizer
    must keep the answer in a separate file/process and pass it to reveal_answer
    only after every evidence round is sealed. This class is a sequencing gate,
    not a security sandbox against a malicious process with Python introspection.
    """

    def __init__(
        self,
        *,
        case_id: str,
        symptom_packet: dict[str, Any],
        evidence_stages: list[dict[str, Any]],
        answer_commitment_hex: str,
        commitment_salt: str,
        session_id: str,
    ) -> None:
        if not isinstance(case_id, str) or not case_id.strip():
            raise ReplayProtocolError("case_id is required")
        if not isinstance(session_id, str) or not session_id.strip():
            raise ReplayProtocolError("session_id is required")
        if not isinstance(symptom_packet, dict):
            raise ReplayProtocolError("symptom_packet must be an object")
        _reject_answer_fields(symptom_packet)
        if not isinstance(evidence_stages, list):
            raise ReplayProtocolError("evidence_stages must be a list")
        if not isinstance(answer_commitment_hex, str) or len(answer_commitment_hex) != 64:
            raise ReplayProtocolError("answer commitment must be a SHA-256 hex digest")
        if any(ch not in "0123456789abcdef" for ch in answer_commitment_hex):
            raise ReplayProtocolError("answer commitment must be lowercase hexadecimal")
        if not isinstance(commitment_salt, str) or not commitment_salt:
            raise ReplayProtocolError("commitment_salt is required")

        stages: list[dict[str, Any]] = []
        seen: set[str] = set()
        for index, stage in enumerate(evidence_stages, 1):
            if not isinstance(stage, dict):
                raise ReplayProtocolError(f"evidence_stages[{index - 1}] must be an object")
            _reject_answer_fields(stage, f"evidence_stages[{index - 1}]")
            stage_id = stage.get("stage_id")
            source_ref = stage.get("source_ref")
            excerpt = stage.get("raw_excerpt")
            if not all(isinstance(x, str) and x.strip()
                       for x in (stage_id, source_ref, excerpt)):
                raise ReplayProtocolError(
                    f"evidence_stages[{index - 1}] requires stage_id, source_ref and raw_excerpt"
                )
            if stage_id in seen:
                raise ReplayProtocolError(f"duplicate evidence stage_id: {stage_id}")
            seen.add(stage_id)
            stages.append(copy.deepcopy(stage))

        self.case_id = case_id
        self.session_id = session_id
        self._symptom_packet = copy.deepcopy(symptom_packet)
        self._stages = stages
        self._answer_commitment = answer_commitment_hex
        self._commitment_salt = commitment_salt
        self._stage_index = 0
        self._current_stage: dict[str, Any] | None = None
        self._current_engine_event_id: str | None = None
        self._current_knife_event_id: str | None = None
        self._phase = "await_initial_seal"
        self._events: list[dict[str, Any]] = []
        self._last_hash = _ZERO_HASH
        self._revealed = False

    @property
    def phase(self) -> str:
        return self._phase

    @property
    def completed_rounds(self) -> int:
        return sum(event["event_type"] == "round_sealed" for event in self._events)

    @property
    def events(self) -> list[dict[str, Any]]:
        return copy.deepcopy(self._events)

    def opening_packet(self) -> dict[str, Any]:
        """Return only symptom-side context; no staged or answer material."""
        return {
            "protocol": "answer_isolated_replay_v0.1",
            "case_id": self.case_id,
            "session_id": self.session_id,
            "symptom_packet": copy.deepcopy(self._symptom_packet),
            "evidence_stage_count": len(self._stages),
            "answer_status": "sealed_not_loaded",
        }

    def seal_initial(self, *, engine_state: dict[str, Any],
                     knife_first_decision: dict[str, Any]) -> dict[str, Any]:
        if self._phase != "await_initial_seal":
            raise ReplayProtocolError("initial Engine state and Knife decision may be sealed once")
        if not isinstance(engine_state, dict) or not isinstance(knife_first_decision, dict):
            raise ReplayProtocolError("initial Engine state and Knife decision must be objects")
        _reject_answer_fields(engine_state, "$.engine_state")
        _reject_answer_fields(knife_first_decision, "$.knife_first_decision")
        event = self._append(
            "initial_state_and_first_knife_decision_sealed",
            "host",
            {
                "engine_owner": "engine",
                "engine_state": engine_state,
                "knife_owner": "knife",
                "knife_first_decision": knife_first_decision,
            },
        )
        self._phase = "ready_for_evidence"
        return copy.deepcopy(event)

    def release_next_evidence(self) -> dict[str, Any]:
        if self._phase != "ready_for_evidence":
            raise ReplayProtocolError(
                "next evidence is locked until the preceding Engine/Knife round is sealed"
            )
        if self._stage_index >= len(self._stages):
            raise ReplayProtocolError("all evidence stages have already been released")
        stage = copy.deepcopy(self._stages[self._stage_index])
        digest = hashlib.sha256(_canonical(stage)).hexdigest()
        self._current_stage = stage
        self._current_engine_event_id = None
        self._current_knife_event_id = None
        event = self._append(
            "single_evidence_stage_released",
            "host",
            {
                "round_no": self._stage_index + 1,
                "stage_id": stage["stage_id"],
                "source_ref": stage["source_ref"],
                "raw_excerpt": stage["raw_excerpt"],
                "stage_digest": digest,
                "future_stages_withheld": len(self._stages) - self._stage_index - 1,
            },
        )
        self._phase = "await_engine_adjudication"
        return {
            "case_id": self.case_id,
            "round_no": self._stage_index + 1,
            "stage": stage,
            "stage_digest": digest,
            "release_event_id": event["event_id"],
        }

    def record_engine_adjudication(self, adjudication: dict[str, Any]) -> dict[str, Any]:
        if self._phase == "await_knife_decision":
            raise ReplayProtocolError("Knife decision is required before another Engine adjudication")
        if self._phase != "await_engine_adjudication" or self._current_stage is None:
            raise ReplayProtocolError("Engine adjudication requires one currently released evidence stage")
        if not isinstance(adjudication, dict):
            raise ReplayProtocolError("Engine adjudication must be an object")
        _reject_answer_fields(adjudication, "$.engine_adjudication")
        event = self._append(
            "engine_adjudication_sealed",
            "engine",
            {
                "round_no": self._stage_index + 1,
                "stage_id": self._current_stage["stage_id"],
                "adjudication": adjudication,
            },
        )
        self._current_engine_event_id = event["event_id"]
        self._phase = "await_knife_decision"
        return copy.deepcopy(event)

    def record_knife_decision(self, decision: dict[str, Any]) -> dict[str, Any]:
        if self._phase != "await_knife_decision" or self._current_stage is None:
            raise ReplayProtocolError(
                "Engine adjudication is required before the Knife decision"
            )
        if not isinstance(decision, dict):
            raise ReplayProtocolError("Knife decision must be an object")
        _reject_answer_fields(decision, "$.knife_decision")
        event = self._append(
            "knife_next_step_sealed",
            "knife",
            {
                "round_no": self._stage_index + 1,
                "stage_id": self._current_stage["stage_id"],
                "decision": decision,
            },
        )
        self._current_knife_event_id = event["event_id"]
        self._phase = "ready_to_seal_round"
        return copy.deepcopy(event)

    def seal_round(self) -> dict[str, Any]:
        if (self._phase != "ready_to_seal_round" or self._current_stage is None
                or self._current_engine_event_id is None
                or self._current_knife_event_id is None):
            raise ReplayProtocolError(
                "round requires a released stage, Engine adjudication and Knife decision"
            )
        event = self._append(
            "round_sealed",
            "host",
            {
                "round_no": self._stage_index + 1,
                "stage_id": self._current_stage["stage_id"],
                "engine_adjudication_event_id": self._current_engine_event_id,
                "knife_decision_event_id": self._current_knife_event_id,
            },
        )
        self._stage_index += 1
        self._current_stage = None
        self._current_engine_event_id = None
        self._current_knife_event_id = None
        self._phase = (
            "complete" if self._stage_index == len(self._stages)
            else "ready_for_evidence"
        )
        return copy.deepcopy(event)

    def reveal_answer(self, answer: Any) -> dict[str, Any]:
        if self._phase != "complete" or self._revealed:
            raise ReplayProtocolError(
                "answer reveal is allowed once, only after every evidence round is sealed"
            )
        actual = answer_commitment(answer, self._commitment_salt)
        if actual != self._answer_commitment:
            raise ReplayProtocolError("revealed answer does not match the sealed commitment")
        event = self._append(
            "answer_revealed_after_completion",
            "organizer",
            {"answer": answer, "answer_commitment": actual},
        )
        self._revealed = True
        self._phase = "revealed"
        return {
            "case_id": self.case_id,
            "answer": copy.deepcopy(answer),
            "answer_commitment": actual,
            "reveal_event_id": event["event_id"],
            "event_chain_valid": self.verify_chain(),
        }

    def verify_chain(self) -> bool:
        return self.verify_event_chain(self._events)

    @staticmethod
    def verify_event_chain(events: list[dict[str, Any]]) -> bool:
        if not isinstance(events, list):
            return False
        previous = _ZERO_HASH
        for sequence, event in enumerate(events, 1):
            if not isinstance(event, dict):
                return False
            body = {key: value for key, value in event.items() if key != "event_hash"}
            if (body.get("sequence") != sequence
                    or body.get("previous_hash") != previous
                    or not isinstance(event.get("event_hash"), str)):
                return False
            expected = hashlib.sha256(_canonical(body)).hexdigest()
            if event["event_hash"] != expected:
                return False
            previous = expected
        return True

    def _append(self, event_type: str, actor: str,
                payload: dict[str, Any]) -> dict[str, Any]:
        body = {
            "event_id": f"{self.session_id}:{len(self._events) + 1:06d}",
            "sequence": len(self._events) + 1,
            "actor_module": actor,
            "event_type": event_type,
            "payload": copy.deepcopy(payload),
            "previous_hash": self._last_hash,
        }
        digest = hashlib.sha256(_canonical(body)).hexdigest()
        event = {**body, "event_hash": digest}
        self._events.append(event)
        self._last_hash = digest
        return event
