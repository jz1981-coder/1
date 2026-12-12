"""Trusted Engine-side builder for a Knife candidate handoff.

Only host-verified registration-store records and a trusted axis-source resolver
may populate this handoff. Knife-authored candidate text is never a definition.
"""
from __future__ import annotations
import hashlib
import json
import re
from typing import Any, Callable

from knife_prediction_derivation import build_knife_prediction_context, KnifePredictionError
from candidate_view_contract import TERMINAL_STATES

class EngineKnifeHandoffError(ValueError):
    pass

AxisSourceResolver = Callable[[dict[str, str], str], str]

def build_engine_knife_handoff(*, case_id: str, state_packet_ref: str,
                               candidate_snapshot: dict[str, Any],
                               symptom_facts: list[dict[str, Any]],
                               registration_store: Any,
                               resolve_axis_source: AxisSourceResolver,
                               resolve_knowledge_refs: Callable[[dict[str, str]], list[str]]) -> dict[str, Any]:
    if not isinstance(case_id, str) or not case_id.strip():
        raise EngineKnifeHandoffError("case_id required")
    if not isinstance(state_packet_ref, str) or not state_packet_ref.strip():
        raise EngineKnifeHandoffError("state_packet_ref required")
    if not callable(getattr(registration_store, "list_registrations", None)) or not callable(
        getattr(registration_store, "get_identity", None)
    ) or not callable(getattr(registration_store, "list_receipts", None)):
        raise TypeError("trusted registration store interface required")
    if not callable(resolve_axis_source):
        raise TypeError("trusted axis source resolver required")
    if not callable(resolve_knowledge_refs):
        raise TypeError("trusted knowledge reference resolver required")
    if (not isinstance(candidate_snapshot, dict) or candidate_snapshot.get("case_id") != case_id
            or not isinstance(candidate_snapshot.get("rows"), list) or not candidate_snapshot["rows"]):
        raise EngineKnifeHandoffError("candidate snapshot case mismatch or no candidate rows available for Knife")
    registrations = registration_store.list_registrations()
    receipts = registration_store.list_receipts()
    if not isinstance(registrations, list) or not isinstance(receipts, list):
        raise EngineKnifeHandoffError("registration store returned malformed data")
    definitions = {}
    for row in candidate_snapshot.get("rows", []):
        if not isinstance(row, dict) or not isinstance(row.get("member_registrations"), list):
            raise EngineKnifeHandoffError("candidate member registrations missing")
        for member in row["member_registrations"]:
            if not isinstance(member, dict):
                raise EngineKnifeHandoffError("candidate member must be an object")
            identity = {k: member.get(k) for k in ("mechanism_id", "registration_id", "revision_id")}
            if any(not isinstance(v, str) or not v.strip() for v in identity.values()):
                raise EngineKnifeHandoffError("candidate member identity incomplete")
            rid, mid, rev = identity["registration_id"], identity["mechanism_id"], identity["revision_id"]
            current = [x for x in registrations if isinstance(x, dict) and x.get("registration_id") == rid]
            if len(current) != 1:
                raise EngineKnifeHandoffError(f"{rid}: registration must resolve exactly once")
            reg = current[0]
            lifecycle_state = reg.get("lifecycle_state")
            if (reg.get("mechanism_id") != mid or reg.get("lifecycle_revision_id") != rev
                    or reg.get("case_id") != case_id
                    or not isinstance(lifecycle_state, str) or not lifecycle_state.strip()
                    or lifecycle_state in TERMINAL_STATES):
                raise EngineKnifeHandoffError(f"{rid}: candidate identity is not the current non-terminal registration")
            snapshot_registration_state = member.get("registration_state")
            if snapshot_registration_state is not None and snapshot_registration_state != reg.get("lifecycle_state"):
                raise EngineKnifeHandoffError(f"{rid}: candidate snapshot registration state is stale against the current lifecycle projection")
            identity_row = registration_store.get_identity(mid)
            if not isinstance(identity_row, dict) or not isinstance(identity_row.get("definition_projection"), dict):
                raise EngineKnifeHandoffError(f"{rid}: immutable mechanism definition unavailable")
            matching_receipts = [
                x for x in receipts
                if getattr(x, "registration_id", None) == rid
                and getattr(x, "mechanism_id", None) == mid
                and getattr(x, "registration_revision_id", None) == rev
                and getattr(x, "case_id", None) == case_id
                and isinstance(getattr(x, "resolution_artifact_ref", None), str)
                and getattr(x, "resolution_artifact_ref").strip()
            ]
            source_refs = {x.resolution_artifact_ref for x in matching_receipts}
            if not matching_receipts or len(source_refs) != 1:
                raise EngineKnifeHandoffError(f"{rid}: unique host-verified registration source receipt required")
            projection = identity_row["definition_projection"]
            axes = projection.get("falsifiable_axis")
            if not isinstance(axes, list) or not axes:
                raise EngineKnifeHandoffError(f"{rid}: formal falsifiable axes missing")
            axis_sources = {}
            for axis in axes:
                try:
                    ref = resolve_axis_source(identity, axis)
                except Exception as exc:
                    raise EngineKnifeHandoffError(f"{rid}: axis source resolution failed") from exc
                if not isinstance(ref, str) or not ref.strip():
                    raise EngineKnifeHandoffError(f"{rid}: formal axis source reference missing")
                axis_sources[axis] = ref
            try:
                knowledge_refs = resolve_knowledge_refs(identity)
            except Exception as exc:
                raise EngineKnifeHandoffError(f"{rid}: knowledge source resolution failed") from exc
            if (not isinstance(knowledge_refs, list) or not knowledge_refs
                    or any(not isinstance(x, str) or not x.strip() for x in knowledge_refs)
                    or len(knowledge_refs) != len(set(knowledge_refs))):
                raise EngineKnifeHandoffError(f"{rid}: trusted knowledge references missing or ambiguous")
            definitions[rid] = {
                "identity_snapshot": identity,
                "definition_projection": projection,
                "definition_source_ref": next(iter(source_refs)),
                "axis_sources": axis_sources,
                "knowledge_refs": knowledge_refs,
            }
    handoff = {
        "case_id": case_id, "state_packet_ref": state_packet_ref,
        "candidate_snapshot": candidate_snapshot,
        "symptom_facts": symptom_facts,
        "mechanism_definitions": definitions,
    }
    try:
        build_knife_prediction_context(handoff)
    except KnifePredictionError as exc:
        raise EngineKnifeHandoffError(str(exc)) from exc
    return handoff


def _handoff_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def resolve_candidate_snapshot_from_event_store(
    *,
    event_store: Any,
    candidate_snapshot_ref: str,
    case_id: str,
) -> dict[str, Any]:
    """Resolve one Engine candidate snapshot from the verified append-only event store.

    SQLiteRuntimeEventStore.list_events() verifies the event hash chain before
    returning. Candidate-view replay additionally verifies the D1-D7 event
    lineage and snapshot payload semantics.
    """
    if not callable(getattr(event_store, "list_verified_event_records", None)):
        raise TypeError("verified runtime event store with list_verified_event_records required")
    if not isinstance(candidate_snapshot_ref, str) or not candidate_snapshot_ref.strip():
        raise EngineKnifeHandoffError("candidate_snapshot_ref required")
    if not isinstance(case_id, str) or not case_id.strip():
        raise EngineKnifeHandoffError("case_id required")
    try:
        records = event_store.list_verified_event_records()
    except Exception as exc:
        raise EngineKnifeHandoffError("runtime event store chain verification failed") from exc
    if not isinstance(records, list) or not records:
        raise EngineKnifeHandoffError("runtime event store returned no verified event records")
    if any(
        not isinstance(record, dict) or not isinstance(record.get("event"), dict)
        or not isinstance(record.get("event_hash"), str)
        or re.fullmatch(r"[0-9a-f]{64}", record["event_hash"]) is None
        for record in records
    ):
        raise EngineKnifeHandoffError("runtime event store returned malformed verified hash records")
    events = [record["event"] for record in records]
    from candidate_view_contract import validate_candidate_view_events, validate_candidate_payload
    errors = validate_candidate_view_events(events)
    if errors:
        raise EngineKnifeHandoffError("candidate view event lineage invalid: " + "; ".join(errors))
    matches = [
        record for record in records
        if record["event"].get("actor_module") == "engine"
        and record["event"].get("event_type") in {"candidate_view_snapshot_created", "candidate_view_rebuilt"}
        and isinstance(record["event"].get("payload"), dict)
        and record["event"]["payload"].get("snapshot_id") == candidate_snapshot_ref
        and record["event"]["payload"].get("case_id") == case_id
    ]
    if len(matches) != 1:
        raise EngineKnifeHandoffError("candidate snapshot must resolve to exactly one Engine event in this case")
    record = matches[0]
    event = record["event"]
    payload = event["payload"]
    payload_errors = validate_candidate_payload(payload, where="resolved_candidate_snapshot")
    if payload_errors:
        raise EngineKnifeHandoffError("candidate snapshot payload invalid: " + "; ".join(payload_errors))
    event_hash = record.get("event_hash")
    event_ref = event.get("event_id")
    if (not isinstance(event_ref, str) or not event_ref.strip()
            or not isinstance(event_hash, str) or re.fullmatch(r"[0-9a-f]{64}", event_hash) is None):
        raise EngineKnifeHandoffError(
            "candidate snapshot event hash/ref missing from verified event store: "
            f"event_ref={event_ref!r}, event_hash_type={type(event_hash).__name__}, "
            f"event_hash_length={len(event_hash) if isinstance(event_hash, str) else None}"
        )
    return {
        "host_verified": True,
        "candidate_snapshot_ref": candidate_snapshot_ref,
        "candidate_snapshot_event_ref": event_ref,
        "candidate_snapshot_event_hash": event_hash,
        "event_store_chain_verified": True,
        "snapshot": payload,
    }


def build_engine_knife_handoff_from_trusted_state(
    *,
    state_packet_ref: str,
    resolve_state_packet: Callable[[str], dict[str, Any]],
    resolve_candidate_snapshot: Callable[[str], dict[str, Any]] | None = None,
    event_store: Any | None = None,
    registration_store: Any,
    resolve_axis_source: AxisSourceResolver,
    resolve_knowledge_refs: Callable[[dict[str, str]], list[str]],
) -> dict[str, Any]:
    """Resolve a host-verified state packet and snapshot before Knife handoff.

    Both resolvers are trusted host adapters. Their results must attest that
    they were read from the verified, append-only Engine event/artifact store.
    Never wire model-authored JSON directly to these callbacks.
    """
    if not isinstance(state_packet_ref, str) or not state_packet_ref.strip():
        raise EngineKnifeHandoffError("state_packet_ref required")
    if not callable(resolve_state_packet):
        raise TypeError("trusted state-packet resolver required")
    if resolve_candidate_snapshot is not None and not callable(resolve_candidate_snapshot):
        raise TypeError("resolve_candidate_snapshot must be callable when provided")
    if resolve_candidate_snapshot is None and not callable(getattr(event_store, "list_events", None)):
        raise TypeError("provide a trusted candidate snapshot resolver or verified event_store")
    try:
        packet = resolve_state_packet(state_packet_ref)
    except Exception as exc:
        raise EngineKnifeHandoffError("trusted state packet resolution failed") from exc
    if not isinstance(packet, dict) or packet.get("host_verified") is not True:
        raise EngineKnifeHandoffError("state packet is not host-verified")
    if (packet.get("state_packet_ref") != state_packet_ref
            or not isinstance(packet.get("state_packet_artifact_ref"), str)
            or not packet["state_packet_artifact_ref"].strip()
            or packet.get("event_store_chain_verified") is not True
            or not isinstance(packet.get("state_packet_event_hash"), str)
            or re.fullmatch(r"[0-9a-f]{64}", packet["state_packet_event_hash"]) is None):
        raise EngineKnifeHandoffError("state packet provenance/chain verification is incomplete")
    case_id = packet.get("case_id")
    snapshot_ref = packet.get("candidate_snapshot_ref")
    symptom_facts = packet.get("symptom_facts")
    if not isinstance(case_id, str) or not case_id.strip():
        raise EngineKnifeHandoffError("trusted state packet case_id missing")
    if not isinstance(snapshot_ref, str) or not snapshot_ref.strip():
        raise EngineKnifeHandoffError("trusted state packet candidate_snapshot_ref missing")
    if not isinstance(symptom_facts, list) or not symptom_facts:
        raise EngineKnifeHandoffError("trusted state packet symptom_facts missing")
    try:
        if resolve_candidate_snapshot is not None:
            snapshot_source = resolve_candidate_snapshot(snapshot_ref)
        else:
            snapshot_source = resolve_candidate_snapshot_from_event_store(
                event_store=event_store, candidate_snapshot_ref=snapshot_ref, case_id=case_id
            )
    except Exception as exc:
        raise EngineKnifeHandoffError("trusted candidate snapshot resolution failed") from exc
    if not isinstance(snapshot_source, dict) or snapshot_source.get("host_verified") is not True:
        raise EngineKnifeHandoffError("candidate snapshot is not host-verified")
    snapshot = snapshot_source.get("snapshot")
    snapshot_event_ref = snapshot_source.get("candidate_snapshot_event_ref")
    snapshot_event_hash = snapshot_source.get("candidate_snapshot_event_hash")
    if (snapshot_source.get("candidate_snapshot_ref") != snapshot_ref
            or snapshot_source.get("event_store_chain_verified") is not True
            or not isinstance(snapshot_event_ref, str) or not snapshot_event_ref.strip()
            or not isinstance(snapshot_event_hash, str)
            or re.fullmatch(r"[0-9a-f]{64}", snapshot_event_hash) is None):
        raise EngineKnifeHandoffError("candidate snapshot event provenance/chain verification is incomplete")
    if (not isinstance(snapshot, dict) or snapshot.get("snapshot_id") != snapshot_ref
            or snapshot.get("case_id") != case_id):
        raise EngineKnifeHandoffError("resolved candidate snapshot identity/case mismatch")
    from candidate_view_contract import validate_candidate_payload
    errors = validate_candidate_payload(snapshot, where="trusted_candidate_snapshot")
    if errors:
        raise EngineKnifeHandoffError("candidate snapshot contract invalid: " + "; ".join(errors))
    if any(row.get("row_status") != "active" for row in snapshot["rows"]):
        raise EngineKnifeHandoffError("trusted candidate snapshot includes a non-active candidate row")
    handoff = build_engine_knife_handoff(
        case_id=case_id,
        state_packet_ref=state_packet_ref,
        candidate_snapshot=snapshot,
        symptom_facts=symptom_facts,
        registration_store=registration_store,
        resolve_axis_source=resolve_axis_source,
        resolve_knowledge_refs=resolve_knowledge_refs,
    )
    topology = packet.get("asset_topology_snapshot")
    if topology is not None:
        if (not isinstance(topology, dict) or not isinstance(topology.get("snapshot_id"), str)
                or not topology["snapshot_id"].strip()
                or not isinstance(topology.get("nodes"), list)):
            raise EngineKnifeHandoffError("host state packet asset_topology_snapshot is malformed")
        handoff["asset_topology_snapshot"] = topology
    fact_ids = [item["fact_id"] for item in symptom_facts]
    handoff["engine_source_attestation"] = {
        "verification_status": "host_verified",
        "state_packet_ref": state_packet_ref,
        "state_packet_artifact_ref": packet["state_packet_artifact_ref"],
        "state_packet_event_hash": packet.get("state_packet_event_hash"),
        "candidate_snapshot_ref": snapshot_ref,
        "candidate_snapshot_event_ref": snapshot_event_ref,
        "candidate_snapshot_event_hash": snapshot_event_hash,
        "event_store_chain_verified": True,
        "case_id": case_id,
        "symptom_fact_ids": fact_ids,
        "symptom_facts_digest": _handoff_digest(symptom_facts),
        "candidate_snapshot_digest": _handoff_digest(snapshot),
        "mechanism_definitions_digest": _handoff_digest(handoff["mechanism_definitions"]),
        "asset_topology_snapshot_digest": (
            _handoff_digest(topology) if topology is not None else None
        ),
    }
    return handoff
