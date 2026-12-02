"""Strict runtime-event envelope validation and JSONL ingestion.

This module validates provenance and authority before passing diagnostic events
to the semantic contract oracle. It is an adapter boundary, not a production
engine implementation or a production-engine connector.
"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any, Iterable


ACTORS = {"engine", "knife", "knife_ledger", "l1", "runtime_adapter"}
IDENTITY_EVENTS = {
    "registration_created", "registration_transition", "mechanism_transition",
    "temp_exclusion", "recall",
}
ENGINE_OWNED_EVENTS = {
    "registration_created", "registration_transition", "mechanism_transition",
    "direction_excluded", "temp_exclusion", "recall",
}
KNIFE_EVENTS = {"knife_plan", "knife_execution_report"}
LEDGER_EVENTS = {"ledger_append"}

REQUIRED_PAYLOAD = {
    "registration_created": {"mechanism_id", "registration_id", "revision_id", "state"},
    "registration_transition": {"registration_id", "to_state", "cause"},
    "mechanism_transition": {"mechanism_id", "to_state", "cause"},
    "direction_excluded": {"direction_id", "evidence_scope"},
    "temp_exclusion": {
        "mechanism_id", "registration_id", "old_revision_id", "new_revision_id",
        "validity", "axis_overlap", "arithmetic_delta", "ledger_target",
    },
    "recall": {
        "mechanism_id", "registration_id", "old_revision_id", "new_revision_id",
        "reason", "to_state", "arithmetic_delta",
    },
    "knife_plan": {"action_id", "target_identity_snapshot", "unknown_to_distinguish"},
    "knife_execution_report": {"action_id", "target_identity_snapshot", "raw_observations", "execution_status"},
    "ledger_append": {"action_id", "target_identity_snapshot", "raw_observations"},
}


def _is_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except ValueError:
        return False


def validate_runtime_events(events: Iterable[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    previous_sequence = 0
    semantic_events: list[dict[str, Any]] = []

    for index, event in enumerate(events, start=1):
        prefix = f"runtime_event[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix}: event must be an object")
            continue

        event_id = event.get("event_id")
        if not isinstance(event_id, str) or not event_id.strip():
            errors.append(f"{prefix}: missing event_id")
        elif event_id in seen_ids:
            errors.append(f"{prefix}: duplicate event_id {event_id}")
        else:
            seen_ids.add(event_id)

        sequence = event.get("sequence")
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence <= previous_sequence:
            errors.append(f"{prefix}: sequence must be a strictly increasing positive integer")
        else:
            previous_sequence = sequence

        if not _is_timestamp(event.get("occurred_at")):
            errors.append(f"{prefix}: occurred_at must be an ISO-8601 timestamp with timezone")

        actor = event.get("actor_module")
        if actor not in ACTORS:
            errors.append(f"{prefix}: unknown actor_module {actor!r}")

        event_type = event.get("event_type")
        if event_type not in REQUIRED_PAYLOAD:
            errors.append(f"{prefix}: unknown event_type {event_type!r}")
            continue

        payload = event.get("payload")
        if not isinstance(payload, dict):
            errors.append(f"{prefix}: payload must be an object")
            continue
        missing = REQUIRED_PAYLOAD[event_type] - payload.keys()
        if missing:
            errors.append(f"{prefix}: missing payload fields {sorted(missing)}")

        if event_type in ENGINE_OWNED_EVENTS and actor != "engine":
            errors.append(f"{prefix}: {event_type} must be emitted by engine")
        if event_type in KNIFE_EVENTS and actor != "knife":
            errors.append(f"{prefix}: {event_type} must be emitted by knife")
        if event_type in LEDGER_EVENTS and actor != "knife_ledger":
            errors.append(f"{prefix}: ledger_append must be emitted by knife_ledger")

        if event_type in IDENTITY_EVENTS:
            snapshot = event.get("identity_snapshot")
            if not isinstance(snapshot, dict):
                errors.append(f"{prefix}: missing execution/current identity_snapshot")
            else:
                for key in ("mechanism_id", "registration_id", "revision_id"):
                    if not isinstance(snapshot.get(key), str) or not snapshot.get(key):
                        errors.append(f"{prefix}: identity_snapshot missing {key}")
                for key in ("mechanism_id", "registration_id", "revision_id"):
                    if key in payload and key in snapshot and payload[key] != snapshot[key]:
                        errors.append(f"{prefix}: payload {key} disagrees with identity_snapshot")

        if event_type in KNIFE_EVENTS | LEDGER_EVENTS:
            snapshot = payload.get("target_identity_snapshot")
            if not isinstance(snapshot, dict):
                errors.append(f"{prefix}: missing target_identity_snapshot")
            else:
                for key in ("mechanism_id", "registration_id", "revision_id"):
                    if not isinstance(snapshot.get(key), str) or not snapshot.get(key):
                        errors.append(f"{prefix}: target_identity_snapshot missing {key}")

        if event_type in ENGINE_OWNED_EVENTS and actor == "engine":
            semantic_events.append({"type": event_type, **payload})

    # Semantic validation runs only after provenance/authority envelope checks.
    if not errors:
        from test_contract_replay import validate_trace
        errors.extend(validate_trace({"events": semantic_events}))
    return errors


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_number}: invalid JSON: {exc.msg}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"line {line_number}: each JSONL line must be an object")
            events.append(value)
    return events


def validate_jsonl(path: str | Path) -> list[str]:
    try:
        events = load_jsonl(path)
    except (OSError, ValueError) as exc:
        return [str(exc)]
    if not events:
        return ["trace is empty"]
    return validate_runtime_events(events)
