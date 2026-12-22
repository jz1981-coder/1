"""Engine-side consumer adapter contract for Knife ledger events.

The Engine remains the sole authority for receipt verification, evidence adjudication,
fact persistence, candidate reassessment, and state packet production. This module is
an adapter/orchestrator; it does not pretend to provide the Engine's persistence layer.
"""
from __future__ import annotations

import copy
from typing import Any, Protocol

from knife_ledger_store import KnifeLedgerStore


class EngineAuthorityPort(Protocol):
    """Implemented by the actual Engine service/repository, never by Knife."""

    def verify_action_plan_receipt(self, receipt_id: str, request: dict[str, Any]) -> bool:
        """Verify the Engine-owned, persisted receipt against the frozen state identity."""

    def apply_knife_execution_event(
        self, request: dict[str, Any], ledger_event: dict[str, Any]
    ) -> dict[str, Any]:
        """Atomically adjudicate evidence, persist Engine events, and return a new Engine packet."""


def consume_knife_ledger_event(
    request: dict[str, Any],
    *,
    ledger_store: KnifeLedgerStore,
    engine_authority: EngineAuthorityPort,
) -> dict[str, Any]:
    """Verify both authorities, then delegate the state transition to the Engine port."""
    if not isinstance(request, dict) or request.get("contract") != "EngineKnifeExecutionIngestionRequest":
        return {"status": "error", "errors": ["unsupported Engine ingestion request"]}
    if request.get("status") != "ready_for_engine_consumer":
        return {"status": "error", "errors": ["request is not marked ready for Engine consumption"]}
    if request.get("write_authority") != "Engine_only" or request.get("evidence_adjudication_owner") != "Engine":
        return {"status": "error", "errors": ["Engine-only adjudication and write authority are mandatory"]}
    if request.get("raw_observation_source") != "knife_ledger_only":
        return {"status": "error", "errors": ["raw observations must be read from the Knife ledger"]}
    if not isinstance(ledger_store, KnifeLedgerStore):
        return {"status": "error", "errors": ["authoritative KnifeLedgerStore is required"]}
    if engine_authority is None or not callable(getattr(engine_authority, "verify_action_plan_receipt", None)) or not callable(
        getattr(engine_authority, "apply_knife_execution_event", None)
    ):
        return {"status": "error", "errors": ["a real EngineAuthorityPort implementation is required"]}

    event_id = request.get("ledger_event_id")
    event = ledger_store.get_event(event_id) if isinstance(event_id, str) else None
    if event is None:
        return {"status": "error", "errors": ["referenced Knife ledger event does not exist"]}
    verification = ledger_store.verify_event(event_id, event["payload"])
    if verification.get("status") != "valid":
        return {"status": "error", "errors": verification.get("errors", ["Knife ledger verification failed"])}
    if event.get("event_hash") != request.get("ledger_event_hash") or event.get("sequence") != request.get("ledger_sequence"):
        return {"status": "error", "errors": ["ledger event hash or sequence does not match the hand-off request"]}

    payload = event["payload"]
    expected_fields = {
        "case_id": request.get("case_id"),
        "run_id": request.get("run_id"),
        "action_result_id": request.get("action_result_id"),
        "action_id": request.get("action_id"),
        "action_plan_receipt_id": request.get("action_plan_receipt_id"),
        "candidate_view_snapshot_id": request.get("candidate_view_snapshot_id"),
        "execution_status": request.get("execution_status"),
    }
    for field, expected in expected_fields.items():
        if payload.get(field) != expected:
            return {"status": "error", "errors": [f"ledger event {field} does not match request"]}

    try:
        receipt_valid = engine_authority.verify_action_plan_receipt(
            request["action_plan_receipt_id"], copy.deepcopy(request)
        )
    except Exception as exc:
        return {"status": "error", "errors": [f"Engine receipt verification failed: {type(exc).__name__}"]}
    if receipt_valid is not True:
        return {"status": "error", "errors": ["Engine did not verify the authoritative action-plan receipt"]}

    try:
        new_packet = engine_authority.apply_knife_execution_event(copy.deepcopy(request), copy.deepcopy(event))
    except Exception as exc:
        return {"status": "error", "errors": [f"Engine event transaction failed: {type(exc).__name__}"]}
    if not isinstance(new_packet, dict) or new_packet.get("owner") != "Engine":
        return {"status": "error", "errors": ["Engine consumer did not return an Engine-owned state packet"]}
    if new_packet.get("case_id") != request.get("case_id") or new_packet.get("run_id") != request.get("run_id"):
        return {"status": "error", "errors": ["returned Engine state packet case/run identity mismatch"]}
    if not isinstance(new_packet.get("state_version"), int) or new_packet["state_version"] <= request.get("expected_engine_state_version", -1):
        return {"status": "error", "errors": ["Engine state_version did not advance"]}
    if not isinstance(new_packet.get("state_sequence"), int) or new_packet["state_sequence"] <= request.get("expected_engine_state_sequence", -1):
        return {"status": "error", "errors": ["Engine state_sequence did not advance"]}
    if new_packet.get("last_consumed_action_result_id") != request.get("action_result_id"):
        return {"status": "error", "errors": ["new Engine state packet is not linked to this action_result_id"]}
    return {
        "status": "engine_state_advanced",
        "case_id": request["case_id"],
        "run_id": request["run_id"],
        "action_result_id": request["action_result_id"],
        "consumed_ledger_event_id": event_id,
        "new_engine_state_packet": new_packet,
        "next_step": "Discard prior action rankings and predictions; rebuild the physical causal model and action pool from this new Engine state.",
    }
