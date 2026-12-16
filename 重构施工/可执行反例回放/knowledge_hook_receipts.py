"""Validation for engine-archived L1 knowledge and KB hook receipts.

Receipts are evidence records, not proof that a phone runtime executed a hook.
The validator checks the declared provenance and lifecycle fields only.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any, Iterable


KNOWLEDGE_EVENT = "knowledge_receipt_recorded"
HOOK_EVENT = "hook_receipt_recorded"

KNOWLEDGE_SOURCE_TYPES = {"l1", "internal_kb", "structure_asset"}
RETRIEVAL_STATUSES = {"not_triggered", "retrieved", "not_found", "unavailable", "read_failed"}
RETRIEVAL_METHODS = {"direct_read", "semantic_search", "hook_output"}
APPLICABILITY = {"applicable", "not_applicable", "unknown"}
DISPOSITIONS = {
    "hint_retained", "pending", "absorbed_as_mechanism_knowledge",
    "not_applicable", "rejected_reference",
}
TIMEPOINTS = {"T1", "T2", "T3", "T4"}
HOOK_STAGES = ("declared", "loaded", "fired", "returned", "verified")
HOOK_STATUS = {
    "declared": {"confirmed", "unverified", "unavailable"},
    "loaded": {"confirmed", "unverified", "unavailable", "not_applicable"},
    "fired": {"confirmed", "not_triggered", "unverified", "unavailable", "not_applicable"},
    "returned": {"confirmed", "unverified", "unavailable", "not_applicable"},
    "verified": {"verified", "not_verified", "unverified", "not_applicable"},
}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _list(value: Any) -> bool:
    return isinstance(value, list)


def _nonempty_list(value: Any) -> bool:
    return isinstance(value, list) and len(value) > 0


def _verification_status(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    if value in {"R×1", "⏳PENDING"}:
        return True
    if value.startswith("R×"):
        count = value[2:]
        return count.isdigit() and int(count) >= 2
    return False


def validate_knowledge_hook_receipts(events: Iterable[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    knowledge: dict[str, tuple[dict[str, Any], int]] = {}
    hooks: dict[str, tuple[dict[str, Any], int]] = {}

    for index, event in enumerate(events, 1):
        if not isinstance(event, dict):
            continue
        kind = event.get("event_type")
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        where = f"runtime_event[{index}]"

        if kind == KNOWLEDGE_EVENT:
            rid = payload.get("receipt_id")
            if not _text(rid):
                errors.append(f"{where}: knowledge receipt_id missing")
            elif rid in knowledge:
                errors.append(f"{where}: duplicate knowledge receipt_id")
            else:
                knowledge[rid] = (payload, index)

            source_type = payload.get("source_type")
            if not isinstance(source_type, str) or source_type not in KNOWLEDGE_SOURCE_TYPES:
                errors.append(f"{where}: invalid knowledge source_type")
            for field in ("source_file", "declared_version", "asset_section", "asset_locator",
                          "trigger_type", "retrieval_reason", "retrieval_query", "retrieval_method",
                          "source_provenance", "applicability_reason", "disposition_reason",
                          "verification_note"):
                if not _text(payload.get(field)):
                    errors.append(f"{where}: {field} missing")
            for field in ("triggering_fact_refs", "read_scope", "knowledge_claims",
                          "retrieval_result_refs", "supporting_conditions", "contradicting_conditions",
                          "blind_to", "safety_or_measurement_constraints"):
                if not _list(payload.get(field)):
                    errors.append(f"{where}: {field} must be an explicit list")

            method = payload.get("retrieval_method")
            if not isinstance(method, str) or method not in RETRIEVAL_METHODS:
                errors.append(f"{where}: invalid retrieval_method")
            status = payload.get("retrieval_status")
            if not isinstance(status, str) or status not in RETRIEVAL_STATUSES:
                errors.append(f"{where}: invalid retrieval_status")
            elif status == "retrieved":
                if not _nonempty_list(payload.get("read_scope")):
                    errors.append(f"{where}: retrieved knowledge requires non-empty read_scope")
                excerpt = payload.get("asset_excerpt")
                digest = payload.get("asset_excerpt_digest")
                if not _text(excerpt):
                    errors.append(f"{where}: retrieved knowledge requires the exact asset_excerpt")
                if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
                    errors.append(f"{where}: retrieved knowledge requires a valid SHA-256 excerpt digest")
                elif _text(excerpt):
                    actual = "sha256:" + hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
                    if digest != actual:
                        errors.append(f"{where}: asset_excerpt_digest does not match asset_excerpt")
                if not _nonempty_list(payload.get("knowledge_claims")):
                    errors.append(f"{where}: retrieved knowledge requires explicit knowledge_claims")
                if method == "semantic_search" and not _nonempty_list(payload.get("retrieval_result_refs")):
                    errors.append(f"{where}: semantic_search requires retrieval_result_refs")
                if method == "hook_output" and not _text(payload.get("hook_receipt_id")):
                    errors.append(f"{where}: hook_output requires hook_receipt_id")
            else:
                if payload.get("read_scope") not in ([], None):
                    errors.append(f"{where}: non-retrieved knowledge cannot claim a read_scope")
                if payload.get("asset_excerpt_digest") not in (None, ""):
                    errors.append(f"{where}: non-retrieved knowledge cannot claim an excerpt digest")
                if payload.get("asset_excerpt") not in (None, ""):
                    errors.append(f"{where}: non-retrieved knowledge cannot claim an asset_excerpt")
                if payload.get("retrieval_result_refs") not in ([], None):
                    errors.append(f"{where}: non-retrieved knowledge cannot claim retrieval results")
                if payload.get("knowledge_claims") not in ([], None):
                    errors.append(f"{where}: non-retrieved knowledge cannot claim read knowledge")
                if payload.get("engine_disposition") == "absorbed_as_mechanism_knowledge":
                    errors.append(f"{where}: non-retrieved knowledge cannot be absorbed")

            applicability = payload.get("applicability")
            if not isinstance(applicability, str) or applicability not in APPLICABILITY:
                errors.append(f"{where}: invalid applicability")
            disposition = payload.get("engine_disposition")
            if not isinstance(disposition, str) or disposition not in DISPOSITIONS:
                errors.append(f"{where}: invalid engine_disposition")
            timepoint = payload.get("verification_timepoint")
            if not isinstance(timepoint, str) or timepoint not in TIMEPOINTS:
                errors.append(f"{where}: verification_timepoint must be T1/T2/T3/T4")
            vstatus = payload.get("verification_status")
            if not _verification_status(vstatus):
                errors.append(f"{where}: verification_status must be R×N (N>=2), R×1 or ⏳PENDING; unmarked is invalid")
            elif vstatus == "R×1" and "未验证" not in str(payload.get("verification_note", "")):
                errors.append(f"{where}: R×1 knowledge must carry the [未验证] note")
            elif vstatus == "⏳PENDING" and not _text(payload.get("sidecar_adjudication_ref")):
                errors.append(f"{where}: ⏳PENDING knowledge requires sidecar_adjudication_ref")

            disposition = payload.get("engine_disposition")
            if disposition == "absorbed_as_mechanism_knowledge":
                if status != "retrieved" or payload.get("applicability") != "applicable":
                    errors.append(f"{where}: absorption requires retrieved and applicable knowledge")
                if not _nonempty_list(payload.get("knowledge_claims")):
                    errors.append(f"{where}: absorption requires explicit knowledge claims")

            hook_id = payload.get("hook_receipt_id")
            if hook_id not in (None, "") and not _text(hook_id):
                errors.append(f"{where}: hook_receipt_id must be null or non-empty text")

        elif kind == HOOK_EVENT:
            hid = payload.get("hook_receipt_id")
            if not _text(hid):
                errors.append(f"{where}: hook_receipt_id missing")
            elif hid in hooks:
                errors.append(f"{where}: duplicate hook_receipt_id")
            else:
                hooks[hid] = (payload, index)

            for field in ("hook_id", "hook_version", "source_file", "asset_locator",
                          "trigger_type", "source_provenance"):
                if not _text(payload.get(field)):
                    errors.append(f"{where}: {field} missing")
            if not _list(payload.get("triggering_fact_refs")):
                errors.append(f"{where}: triggering_fact_refs must be an explicit list")
            if not isinstance(payload.get("lifecycle"), dict):
                errors.append(f"{where}: lifecycle must be an object")
                continue

            lifecycle = payload["lifecycle"]
            if set(lifecycle) != set(HOOK_STAGES):
                errors.append(f"{where}: lifecycle must explicitly contain declared/loaded/fired/returned/verified")
                continue
            stage_values: dict[str, str] = {}
            for stage in HOOK_STAGES:
                item = lifecycle.get(stage)
                if not isinstance(item, dict):
                    errors.append(f"{where}: lifecycle.{stage} must be an object")
                    continue
                if set(item) != {"status", "evidence_refs", "limitation"}:
                    errors.append(f"{where}: lifecycle.{stage} must contain status/evidence_refs/limitation")
                stage_status = item.get("status")
                if not isinstance(stage_status, str):
                    errors.append(f"{where}: invalid lifecycle.{stage}.status")
                    continue
                stage_values[stage] = stage_status
                if stage_status not in HOOK_STATUS[stage]:
                    errors.append(f"{where}: invalid lifecycle.{stage}.status")
                if not _list(item.get("evidence_refs")):
                    errors.append(f"{where}: lifecycle.{stage}.evidence_refs must be a list")
                if stage_status in {"confirmed", "verified"} and not _nonempty_list(item.get("evidence_refs")):
                    errors.append(f"{where}: confirmed lifecycle.{stage} requires evidence_refs")
                if stage_status in {"unverified", "unavailable"} and not _text(item.get("limitation")):
                    errors.append(f"{where}: lifecycle.{stage} {stage_status} requires a limitation")
                if stage_status == "not_triggered":
                    if not _text(item.get("limitation")):
                        errors.append(f"{where}: lifecycle.fired not_triggered requires a reason")
                    if not _nonempty_list(item.get("evidence_refs")):
                        errors.append(f"{where}: lifecycle.fired not_triggered requires evidence of the no-match observation")

            declared = stage_values.get("declared")
            loaded = stage_values.get("loaded")
            fired = stage_values.get("fired")
            returned = stage_values.get("returned")
            verified = stage_values.get("verified")

            if loaded == "confirmed" and declared != "confirmed":
                errors.append(f"{where}: loaded cannot be confirmed unless declared is confirmed")
            if loaded == "confirmed" and not _text(payload.get("runtime_environment")):
                errors.append(f"{where}: confirmed loaded status requires runtime_environment")
            if fired in {"confirmed", "not_triggered"} and loaded != "confirmed":
                errors.append(f"{where}: fired status requires confirmed loaded status")
            if fired == "confirmed":
                for field in ("observed_input_ref", "matched_pattern", "matched_location"):
                    if not _text(payload.get(field)):
                        errors.append(f"{where}: confirmed fired status requires {field}")
                if not _nonempty_list(payload.get("triggering_fact_refs")):
                    errors.append(f"{where}: confirmed fired status requires triggering_fact_refs")
            if fired == "not_triggered" and returned != "not_applicable":
                errors.append(f"{where}: not-triggered hook must mark returned not_applicable")
            if returned == "confirmed":
                if fired != "confirmed":
                    errors.append(f"{where}: returned cannot be confirmed without confirmed fired status")
                if not _text(payload.get("output_ref")):
                    errors.append(f"{where}: confirmed returned status requires output_ref")
            elif payload.get("output_ref") not in (None, ""):
                errors.append(f"{where}: output_ref cannot be asserted when returned is not confirmed")
            if verified in {"verified", "not_verified"}:
                if returned != "confirmed":
                    errors.append(f"{where}: verification requires confirmed returned output")
                if not _text(payload.get("verification_method")) or not _text(payload.get("verification_rationale")):
                    errors.append(f"{where}: verification requires method and rationale")
            if verified == "verified" and not _nonempty_list(lifecycle["verified"].get("evidence_refs")):
                errors.append(f"{where}: verified status requires independent evidence_refs")
            if verified == "not_applicable" and returned == "confirmed":
                errors.append(f"{where}: returned output must be assessed as verified/not_verified/unverified")
            # A downstream success must never leap over an unobserved upstream stage.
            order = list(HOOK_STAGES)
            terminal_gap = False
            for stage in order:
                stage_status = stage_values.get(stage)
                if terminal_gap and stage_status in {"confirmed", "verified", "not_triggered"}:
                    errors.append(f"{where}: lifecycle.{stage} claims success after an unverified/unavailable prior stage")
                if stage_status in {"unverified", "unavailable"}:
                    terminal_gap = True
                if stage == "fired" and stage_status == "not_triggered":
                    terminal_gap = True

    # Cross-record references are checked only after the complete trace is read.
    for rid, (payload, index) in knowledge.items():
        hook_id = payload.get("hook_receipt_id")
        if hook_id is None or hook_id == "":
            continue
        if not _text(hook_id):
            continue
        linked = hooks.get(hook_id)
        where = f"runtime_event[{index}]"
        if linked is None:
            errors.append(f"{where}: knowledge receipt references unknown hook_receipt_id")
            continue
        hook_payload, hook_index = linked
        lifecycle = hook_payload.get("lifecycle", {})
        returned_item = lifecycle.get("returned", {}) if isinstance(lifecycle, dict) else {}
        verified_item = lifecycle.get("verified", {}) if isinstance(lifecycle, dict) else {}
        returned_status = returned_item.get("status") if isinstance(returned_item, dict) else None
        verified_status = verified_item.get("status") if isinstance(verified_item, dict) else None
        if hook_index >= index:
            errors.append(f"{where}: knowledge receipt must follow its linked hook receipt")
        if payload.get("retrieval_status") == "retrieved" and returned_status != "confirmed":
            errors.append(f"{where}: hook-linked knowledge cannot be retrieved without returned hook output")
        if (payload.get("engine_disposition") == "absorbed_as_mechanism_knowledge"
                and verified_status != "verified"):
            errors.append(f"{where}: absorption of hook-linked knowledge requires verified hook output")

    return errors
