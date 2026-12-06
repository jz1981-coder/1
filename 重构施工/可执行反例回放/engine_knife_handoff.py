"""Trusted Engine-side builder for a Knife candidate handoff.

Only host-verified registration-store records and a trusted axis-source resolver
may populate this handoff. Knife-authored candidate text is never a definition.
"""
from __future__ import annotations
from typing import Any, Callable

from knife_prediction_derivation import build_knife_prediction_context, KnifePredictionError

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
    if not isinstance(candidate_snapshot, dict) or candidate_snapshot.get("case_id") != case_id:
        raise EngineKnifeHandoffError("candidate snapshot case mismatch")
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
            if (reg.get("mechanism_id") != mid or reg.get("lifecycle_revision_id") != rev
                    or reg.get("lifecycle_state") != "active"):
                raise EngineKnifeHandoffError(f"{rid}: candidate identity is not the current active registration")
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
