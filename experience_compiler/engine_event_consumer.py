"""Engine-side atomic event-consumption boundary.

This adapter verifies immutable Knife provenance, then delegates receipt verification,
idempotency, compare-and-swap, evidence adjudication and state persistence to ONE
Engine-owned atomic transaction. A protocol/test double is not a production Engine.
"""
from __future__ import annotations

import copy
from typing import Any, Protocol

from knife_ledger_store import KnifeLedgerStore
from prediction_identity import prediction_identity_digest


class EngineAuthorityPort(Protocol):
    def consume_knife_execution_event_atomically(
        self, request: dict[str, Any], ledger_event: dict[str, Any]
    ) -> dict[str, Any]:
        """One DB transaction must verify receipt + CAS state + dedupe + adjudicate + persist.

        Required transaction guarantees:
        - unique idempotency keys for ledger_event_id and action_result_id;
        - persisted Engine-owned receipt validation against exact case/run/state/snapshot and full prediction identity digest;
        - compare-and-swap expected state_version AND state_sequence;
        - evidence adjudication and fact/event/state-packet persistence in the same commit;
        - replay of the same event returns the original committed result without reapplying;
        - same idempotency key with different event identity is rejected.
        """


def _error(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def consume_knife_ledger_event(
    request: dict[str, Any],
    *,
    ledger_store: KnifeLedgerStore,
    engine_authority: EngineAuthorityPort,
) -> dict[str, Any]:
    """Verify Knife ledger provenance and require a single Engine atomic transaction."""
    if (not isinstance(request, dict)
            or request.get("contract") != "EngineKnifeExecutionIngestionRequest"
            or request.get("contract_version") != "0.2"):
        return _error("unsupported Engine ingestion request or contract version")
    if request.get("status") != "ready_for_engine_consumer":
        return _error("request is not marked ready for Engine consumption")
    if request.get("write_authority") != "Engine_only" or request.get("evidence_adjudication_owner") != "Engine":
        return _error("Engine-only adjudication and write authority are mandatory")
    if request.get("raw_observation_source") != "knife_ledger_only":
        return _error("raw observations must be read from the Knife ledger")
    if not isinstance(ledger_store, KnifeLedgerStore):
        return _error("authoritative KnifeLedgerStore is required")
    if engine_authority is None or not callable(
        getattr(engine_authority, "consume_knife_execution_event_atomically", None)
    ):
        return _error("a single-transaction EngineAuthorityPort implementation is required")

    for field in ("case_id", "run_id", "action_result_id", "action_id",
                  "action_plan_receipt_id", "candidate_view_snapshot_id", "ledger_event_id",
                  "prediction_identity_digest"):
        if not isinstance(request.get(field), str) or not request[field].strip():
            return _error(f"{field} must be non-empty text")
    if not _is_int(request.get("expected_engine_state_version")) or not _is_int(
        request.get("expected_engine_state_sequence")
    ):
        return _error("expected Engine state version and sequence must be integers")
    if not _is_int(request.get("ledger_sequence")) or request["ledger_sequence"] < 1:
        return _error("ledger_sequence must be a positive integer")
    if not isinstance(request.get("ledger_event_hash"), str) or len(request["ledger_event_hash"]) != 64:
        return _error("ledger_event_hash must be a SHA-256 hex digest")
    prediction_digest = request["prediction_identity_digest"]
    if len(prediction_digest) != 64 or any(ch not in "0123456789abcdef" for ch in prediction_digest):
        return _error("prediction_identity_digest must be a lowercase SHA-256 digest")
    if not isinstance(request.get("raw_observation_ids"), list) or not request["raw_observation_ids"]:
        return _error("raw_observation_ids must be a non-empty list")
    if not isinstance(request.get("mechanism_identity_refs"), list) or not request["mechanism_identity_refs"]:
        return _error("mechanism_identity_refs are required")
    if not isinstance(request.get("prediction_identity_refs"), list) or not request["prediction_identity_refs"]:
        return _error("prediction_identity_refs are required")

    try:
        event = ledger_store.get_verified_event(
            request["ledger_event_id"],
            expected_hash=request["ledger_event_hash"],
            expected_sequence=request["ledger_sequence"],
        )
    except (ValueError, RuntimeError) as exc:
        return _error("Knife ledger event verification failed: " + str(exc))
    if event is None:
        return _error("Knife ledger event does not exist in the authoritative ledger")

    payload = event["payload"]
    expected_fields = {
        "case_id": request["case_id"], "run_id": request["run_id"],
        "action_result_id": request["action_result_id"], "action_id": request["action_id"],
        "action_plan_receipt_id": request["action_plan_receipt_id"],
        "candidate_view_snapshot_id": request["candidate_view_snapshot_id"],
        "execution_status": request.get("execution_status"),
    }
    for field, expected in expected_fields.items():
        if payload.get(field) != expected:
            return _error(f"ledger event {field} does not match request")
    observation_ids = [item.get("observation_id") for item in payload.get("observations", [])
                       if isinstance(item, dict)]
    if observation_ids != request["raw_observation_ids"]:
        return _error("raw observation IDs do not exactly match the immutable ledger event")
    if payload.get("mechanism_identity_refs") != request["mechanism_identity_refs"]:
        return _error("mechanism identity references do not match the immutable ledger event")
    if payload.get("prediction_identity_refs") != request["prediction_identity_refs"]:
        return _error("prediction identity references do not match the immutable ledger event")
    if payload.get("prediction_identity_digest") != request["prediction_identity_digest"]:
        return _error("complete Engine prediction revision digest does not match the immutable ledger event")
    try:
        selected_digest = prediction_identity_digest(request["prediction_identity_refs"])
    except (TypeError, ValueError) as exc:
        return _error("selected prediction identity references are invalid: " + str(exc))
    if not isinstance(selected_digest, str) or len(selected_digest) != 64:
        return _error("selected prediction identity digest is invalid")
    if payload.get("quality_flags", []) != request.get("quality_flags", []):
        return _error("quality flags do not match the immutable ledger event")

    try:
        result = engine_authority.consume_knife_execution_event_atomically(
            copy.deepcopy(request), copy.deepcopy(event)
        )
    except Exception as exc:
        return _error(f"Engine atomic transaction failed: {type(exc).__name__}")
    if not isinstance(result, dict):
        return _error("Engine atomic transaction returned no structured commit receipt")
    if result.get("transaction_status") not in ("committed", "idempotent_replay"):
        return _error("Engine did not confirm a committed or identical idempotent replay")
    if result.get("atomic_commit") is not True or result.get("receipt_verified") is not True:
        return _error("Engine transaction did not attest atomic commit and receipt verification")
    if result.get("ledger_event_id") != request["ledger_event_id"] or result.get("ledger_event_hash") != request["ledger_event_hash"]:
        return _error("Engine transaction receipt is not bound to this exact ledger event")
    if result.get("action_result_id") != request["action_result_id"]:
        return _error("Engine transaction receipt is not bound to this action_result_id")
    if result.get("expected_state_version") != request["expected_engine_state_version"] or result.get(
        "expected_state_sequence"
    ) != request["expected_engine_state_sequence"]:
        return _error("Engine transaction did not compare against the requested prior state")
    if not isinstance(result.get("transaction_id"), str) or not result["transaction_id"].strip():
        return _error("Engine transaction_id is required")
    packet = result.get("new_engine_state_packet")
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return _error("Engine transaction did not return an Engine-owned state packet")
    if packet.get("case_id") != request["case_id"] or packet.get("run_id") != request["run_id"]:
        return _error("returned Engine state packet case/run identity mismatch")
    if not _is_int(packet.get("state_version")) or not _is_int(packet.get("state_sequence")):
        return _error("returned Engine state version/sequence must be integers")
    if packet["state_version"] <= request["expected_engine_state_version"] or packet["state_sequence"] <= request["expected_engine_state_sequence"]:
        return _error("Engine state version and sequence must both advance")
    if packet.get("last_consumed_action_result_id") != request["action_result_id"]:
        return _error("new Engine state packet is not linked to this action_result_id")
    if packet.get("last_consumed_ledger_event_id") != request["ledger_event_id"]:
        return _error("new Engine state packet is not linked to this ledger event")
    status = "engine_state_advanced" if result["transaction_status"] == "committed" else "idempotent_replay"
    return {
        "status": status, "transaction_id": result["transaction_id"],
        "case_id": request["case_id"], "run_id": request["run_id"],
        "action_result_id": request["action_result_id"],
        "consumed_ledger_event_id": request["ledger_event_id"],
        "new_engine_state_packet": copy.deepcopy(packet),
        "next_step": "Discard prior rankings and predictions; rebuild the physical causal model and action pool from the returned Engine state.",
    }
