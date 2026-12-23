"""Engine ingestion boundary contract for immutable Knife ledger events.

This module creates a hand-off envelope only. It does not persist ledger events,
write Engine facts, adjudicate evidence, or mutate Engine state.
"""
from __future__ import annotations

import copy
from typing import Any

from knife_ledger_store import KnifeLedgerStore
from prediction_identity import prediction_identity_digest


def _error(message: str) -> dict[str, Any]:
    return {"status": "error", "errors": [message]}


def build_engine_ingestion_request(
    engine_packet: dict[str, Any],
    result_record: dict[str, Any],
    *,
    ledger_event_id: str,
    action_plan_receipt_id: str,
    ledger_store: KnifeLedgerStore,
) -> dict[str, Any]:
    """Build a reference-only request for the Engine's authoritative event consumer."""
    if not isinstance(engine_packet, dict) or engine_packet.get("owner") != "Engine":
        return _error("engine_packet must be explicitly Engine-owned")
    if not isinstance(result_record, dict) or result_record.get("record_type") != "KnifeExecutionFactRecord":
        return _error("result_record must be a KnifeExecutionFactRecord")
    for name, value in (("ledger_event_id", ledger_event_id),
                        ("action_plan_receipt_id", action_plan_receipt_id)):
        if not isinstance(value, str) or not value.strip():
            return _error(f"{name} must be non-empty text")
    if result_record.get("action_plan_receipt_id") != action_plan_receipt_id:
        return _error("result record action_plan_receipt_id does not match the supplied receipt")
    if not isinstance(ledger_store, KnifeLedgerStore):
        return _error("an authoritative KnifeLedgerStore instance is required")
    ledger_verification = ledger_store.verify_event(ledger_event_id, result_record)
    if ledger_verification.get("status") != "valid":
        return _error("Knife ledger event verification failed: " + "; ".join(ledger_verification.get("errors", [])))
    if result_record.get("case_id") != engine_packet.get("case_id"):
        return _error("result record case_id does not match Engine packet")
    if result_record.get("run_id") != engine_packet.get("run_id"):
        return _error("result record run_id does not match Engine packet")
    if result_record.get("engine_state_version_at_selection") != engine_packet.get("state_version"):
        return _error("result record was not captured against this Engine state_version")
    if result_record.get("engine_state_sequence_at_selection") != engine_packet.get("state_sequence"):
        return _error("result record was not captured against this Engine state_sequence")
    if result_record.get("execution_status") not in ("executed", "partially_executed"):
        return _error("only executed or partially_executed records can be handed to Engine")
    if result_record.get("interpretation_authority") != "Engine_only":
        return _error("Engine must retain evidence interpretation authority")
    if result_record.get("knife_evidence_adjudication") != "PROHIBITED":
        return _error("Knife evidence adjudication must remain prohibited")
    if not isinstance(result_record.get("observations"), list) or not result_record["observations"]:
        return _error("result record must reference at least one recorded observation")
    if not isinstance(result_record.get("mechanism_identity_refs"), list) or not result_record["mechanism_identity_refs"]:
        return _error("result record is missing execution-time mechanism identity snapshots")
    if not isinstance(result_record.get("prediction_identity_refs"), list) or not result_record["prediction_identity_refs"]:
        return _error("result record is missing execution-time prediction identity snapshots")
    views = engine_packet.get("candidate_views")
    if not isinstance(views, dict) or result_record.get("candidate_view_snapshot_id") != views.get("snapshot_id"):
        return _error("result record candidate view snapshot does not match Engine packet")
    receipts = engine_packet.get("action_plan_receipts")
    if not isinstance(receipts, list):
        return _error("Engine action_plan_receipts must be a list")
    matching_receipts = [
        item for item in receipts
        if isinstance(item, dict)
        and item.get("owner") == "Engine"
        and item.get("action_plan_receipt_id") == action_plan_receipt_id
        and item.get("case_id") == engine_packet.get("case_id")
        and item.get("run_id") == engine_packet.get("run_id")
        and item.get("state_version") == engine_packet.get("state_version")
        and item.get("state_sequence") == engine_packet.get("state_sequence")
        and item.get("candidate_view_snapshot_id") == views.get("snapshot_id")
    ]
    if len(matching_receipts) != 1:
        return _error("action-plan receipt is absent, stale, or not uniquely verifiable in the Engine packet")
    try:
        engine_prediction_refs = [
            {field: row.get(field) for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id")}
            for row in engine_packet.get("mechanism_predictions", [])
            if isinstance(row, dict)
        ]
        prediction_digest = prediction_identity_digest(engine_prediction_refs)
        selected_prediction_digest = prediction_identity_digest(result_record["prediction_identity_refs"])
    except (TypeError, ValueError) as exc:
        return _error("Engine or execution prediction identity references are invalid: " + str(exc))
    if (result_record.get("prediction_identity_digest") != prediction_digest
            or matching_receipts[0].get("prediction_identity_digest") != prediction_digest):
        return _error("execution record and Engine receipt do not bind the complete current Engine prediction revision set")
    engine_by_id = {ref["prediction_id"]: ref for ref in engine_prediction_refs}
    for selected_ref in result_record["prediction_identity_refs"]:
        if engine_by_id.get(selected_ref.get("prediction_id")) != selected_ref:
            return _error("selected action prediction revision does not exactly match the current Engine prediction set")

    # Per the state/event interface, raw readings remain in the Knife ledger.
    # This envelope carries references and provenance, never a second editable copy.
    request = {
        "contract": "EngineKnifeExecutionIngestionRequest",
        "contract_version": "0.1",
        "command": "consume_knife_ledger_event",
        "case_id": engine_packet["case_id"],
        "run_id": engine_packet["run_id"],
        "expected_engine_state_version": engine_packet["state_version"],
        "expected_engine_state_sequence": engine_packet["state_sequence"],
        "ledger_event_id": ledger_event_id,
        "ledger_event_hash": ledger_verification["event"]["event_hash"],
        "ledger_sequence": ledger_verification["event"]["sequence"],
        "action_result_id": result_record["action_result_id"],
        "action_id": result_record["action_id"],
        "action_plan_receipt_id": result_record["action_plan_receipt_id"],
        "candidate_view_snapshot_id": result_record["candidate_view_snapshot_id"],
        "mechanism_identity_refs": copy.deepcopy(result_record["mechanism_identity_refs"]),
        "prediction_identity_refs": copy.deepcopy(result_record["prediction_identity_refs"]),
        "prediction_identity_digest": prediction_digest,
        "execution_status": result_record["execution_status"],
        "quality_flags": copy.deepcopy(result_record.get("quality_flags", [])),
        "raw_observation_source": "knife_ledger_only",
        "raw_observation_ids": [item.get("observation_id") for item in result_record["observations"]
                                if isinstance(item, dict)],
        "evidence_adjudication_owner": "Engine",
        "requested_engine_outputs": [
            "facts_ledger_event_reference",
            "evidence_applicability_assessment",
            "mechanism_state_reassessment",
            "candidate_view_reassessment",
            "state_events_append",
            "new_state_packet",
        ],
        "write_authority": "Engine_only",
        "status": "ready_for_engine_consumer",
        "limitations": [
            "This is a hand-off contract, not an Engine persistence or event-consumer implementation.",
            "The receiving Engine must independently verify the ledger event hash and action-plan receipt against authoritative stores.",
            "The receiving Engine must return a newer Engine-owned state packet linked to action_result_id.",
        ],
    }
    return {"status": "request_built", "request": request}
