"""Engine-owned generation-to-authority publication boundary.

This module does not invent candidate rows, mechanism identities, facts, or field
thresholds. It accepts an already Engine-prepared packet and only publishes a
model-generated physical hypothesis set when every generated mechanism identity
matches the Engine's pre-existing registration snapshot.
"""
from __future__ import annotations

import copy
from typing import Any, Callable

from engine_runtime.hypothesis_generation import invoke_physical_hypothesis_model
from engine_runtime.physical_model_validator import validate_engine_physical_models
from engine_runtime.knife_prediction_projection import project_engine_predictions_to_knife
from engine_runtime.candidate_generation_audit import validate_candidate_generation_audit


REQUIRED_PUBLICATION_FIELDS = (
    "owner", "case_id", "run_id", "state_version", "state_sequence",
    "engine_mechanism_ids", "candidate_views", "mechanism_identity_snapshots",
    "experiences", "actions", "equipment_context", "engine_fact_registry",
)


def _identity_map(packet: dict[str, Any]) -> dict[str, tuple[str, str]]:
    mechanism_ids = packet.get("engine_mechanism_ids")
    snapshots = packet.get("mechanism_identity_snapshots")
    if not isinstance(mechanism_ids, list) or not mechanism_ids:
        raise ValueError("Engine mechanism IDs must be a non-empty list")
    if any(not isinstance(item, str) or not item.strip() for item in mechanism_ids):
        raise ValueError("Engine mechanism IDs must be non-empty text")
    if len(set(mechanism_ids)) != len(mechanism_ids):
        raise ValueError("Engine mechanism IDs must be unique")
    if not isinstance(snapshots, list) or not snapshots:
        raise ValueError("Engine mechanism identity snapshots are required")
    result: dict[str, tuple[str, str]] = {}
    for row in snapshots:
        if not isinstance(row, dict):
            raise ValueError("mechanism identity snapshot rows must be objects")
        mid, registration, revision = (
            row.get("mechanism_id"), row.get("registration_id"), row.get("revision_id")
        )
        if any(not isinstance(value, str) or not value.strip()
               for value in (mid, registration, revision)):
            raise ValueError("mechanism identity snapshot requires mechanism, registration and revision IDs")
        if mid in result:
            raise ValueError("duplicate mechanism identity snapshot")
        result[mid] = (registration, revision)
    if set(result) != set(mechanism_ids):
        raise ValueError("mechanism identity snapshots must exactly cover Engine mechanism IDs")
    return result


def publish_generated_engine_state(
    packet: dict[str, Any],
    authority_store: Any,
    model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]],
) -> dict[str, Any]:
    """Generate, validate, and persist physical models against Engine-owned identities.

    The input packet must already contain complete candidate, experience and action
    context. A missing identity, fact, candidate snapshot, or model threshold blocks
    publication. This function never manufactures those fields.
    """
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return {"status": "rejected", "errors": ["Engine-owned packet required"]}
    missing = [field for field in REQUIRED_PUBLICATION_FIELDS if field not in packet]
    if missing:
        return {"status": "engine_packet_incomplete", "errors": missing}
    if not isinstance(packet.get("case_id"), str) or not packet["case_id"].strip():
        return {"status": "rejected", "errors": ["case_id is required"]}
    if not isinstance(packet.get("run_id"), str) or not packet["run_id"].strip():
        return {"status": "rejected", "errors": ["run_id is required"]}
    for field in ("state_version", "state_sequence"):
        value = packet.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            return {"status": "rejected", "errors": [field + " must be a positive integer"]}
    views = packet.get("candidate_views")
    if not isinstance(views, dict) or not isinstance(views.get("snapshot_id"), str) or not views["snapshot_id"].strip():
        return {"status": "rejected", "errors": ["Engine candidate snapshot identity is required"]}
    if not isinstance(views.get("rows"), list) or not views["rows"]:
        return {"status": "rejected", "errors": ["complete non-empty Engine candidate view rows are required"]}
    declared_capacity = views.get("declared_main_area_capacity")
    if (not isinstance(declared_capacity, int) or isinstance(declared_capacity, bool)
            or declared_capacity < 1
            or not isinstance(views.get("capacity_decision_id"), str)
            or not views.get("capacity_decision_id", "").strip()):
        return {"status": "rejected", "errors": [
            "candidate view requires a positive Engine-declared main-area capacity and decision identity"
        ]}
    if len(views["rows"]) > declared_capacity:
        return {"status": "rejected", "errors": [
            "candidate view exceeds its declared main-area capacity; no truncation or demotion is permitted"
        ]}
    rows = views["rows"]
    if views.get("candidate_count") != len(rows):
        return {"status": "rejected", "errors": ["candidate_views.candidate_count must equal row count"]}
    if views.get("generation_audit_status") != "structurally_complete":
        return {"status": "blocked_candidate_generation_audit", "errors": [
            "candidate view has no structurally complete mandatory L0 G1-G8 generation audit"
        ]}
    generation_audit = validate_candidate_generation_audit(
        case_id=packet["case_id"], run_id=packet["run_id"], candidate_rows=rows,
        audit=views.get("generation_audit"), fact_registry=packet.get("engine_fact_registry"),
        symptom_fact_ids=views.get("required_symptom_fact_ids"),
    )
    if generation_audit.get("status") != "structurally_complete":
        return {"status": "blocked_candidate_generation_audit",
                "errors": generation_audit.get("errors", ["candidate generation audit revalidation failed"])}
    audit_capacity = views.get("generation_audit", {}).get("g6_capacity_declaration", {})
    if (audit_capacity.get("declared_capacity") != declared_capacity
            or audit_capacity.get("decision_id") != views.get("capacity_decision_id")):
        return {"status": "blocked_candidate_generation_audit", "errors": [
            "published G6 audit capacity and decision identity do not match the compiled candidate view"
        ]}
    if views.get("s6_capacity_state") == "original_rule_undefined_for_this_combination":
        return {"status": "blocked_s6_original_rule_undefined", "errors": [
            "L0 S6 does not define this candidate-count/sigma combination; preserve the complete candidate view and record the undefined cell without publishing a Knife-authorizing state"
        ]}
    try:
        scores = [row.get("confidence_value") for row in rows]
        if any(not isinstance(score, (int, float)) or isinstance(score, bool)
               or not 0 <= score <= 1 for score in scores):
            raise ValueError
        if abs(float(views.get("sigma")) - sum(float(score) for score in scores)) > 1e-9:
            raise ValueError
    except (TypeError, ValueError):
        return {"status": "rejected", "errors": ["candidate view confidence scores and sigma are inconsistent"]}
    candidate_row_ids = [row.get("view_row_id") if isinstance(row, dict) else None for row in rows]
    if any(not isinstance(value, str) or not value.strip() for value in candidate_row_ids):
        return {"status": "rejected", "errors": ["every candidate view row requires view_row_id"]}
    if "candidate_ids" in packet and packet.get("candidate_ids") != candidate_row_ids:
        return {"status": "rejected", "errors": ["candidate_ids must match candidate view row IDs in order"]}
    if not isinstance(packet.get("experiences"), list) or not isinstance(packet.get("actions"), list):
        return {"status": "rejected", "errors": ["Engine experiences and actions must be lists"]}
    if any(field in packet for field in (
        "mechanism_predictions", "mechanism_physical_models",
        "mechanism_falsification_policies", "physical_causal_hypotheses",
        "causal_model_compilation", "action_plan_receipts", "strategy_reasoning",
    )):
        return {"status": "rejected", "errors": [
            "generation input must not contain pre-existing predictions, physical models, hypotheses, compilation provenance or receipts"
        ]}

    try:
        identities = _identity_map(packet)
    except ValueError as exc:
        return {"status": "rejected", "errors": [str(exc)]}
    for index, row in enumerate(rows):
        members = row.get("member_registrations") if isinstance(row, dict) else None
        if not isinstance(members, list) or not members:
            return {"status": "rejected", "errors": [f"candidate row {index} requires Engine member registrations"]}
        for member in members:
            if not isinstance(member, dict):
                return {"status": "rejected", "errors": [f"candidate row {index} member registration must be an object"]}
            mid = member.get("mechanism_id")
            if mid not in identities or (member.get("registration_id"), member.get("revision_id")) != identities[mid]:
                return {"status": "rejected", "errors": [f"candidate row {index} member identity does not match Engine registry"]}

    generated = invoke_physical_hypothesis_model(packet, model_adapter)
    if generated.get("status") != "validated":
        return {
            "status": generated.get("status", "rejected"),
            "errors": generated.get("errors", []),
            "reason": generated.get("reason"),
            "request_id": generated.get("request_id"),
            "provider_invocation": generated.get("provider_invocation"),
        }

    for prediction in generated["mechanism_predictions"]:
        mid = prediction.get("mechanism_id")
        expected = identities.get(mid)
        actual = (prediction.get("registration_id"), prediction.get("revision_id"))
        if expected is None or actual != expected:
            return {"status": "identity_mismatch", "errors": [
                "generated prediction identity does not match the Engine registration snapshot: " + str(mid)
            ], "request_id": generated["request_id"]}

    generated_mechanisms = {
        row.get("mechanism_id") for row in generated["mechanism_predictions"]
        if isinstance(row, dict)
    }
    if generated_mechanisms != set(packet["engine_mechanism_ids"]):
        return {"status": "mechanism_coverage_error", "errors": [
            "generated predictions must cover the exact Engine mechanism set"
        ], "request_id": generated["request_id"]}

    knife_projection = project_engine_predictions_to_knife(
        packet, generated["mechanism_predictions"]
    )
    candidate_packet = copy.deepcopy(packet)
    if knife_projection.get("status") == "projected":
        candidate_packet["mechanism_predictions"] = copy.deepcopy(
            knife_projection["mechanism_predictions"]
        )
        knife_runtime_status = "prediction_contract_projected_pending_action_pool_audit"
    else:
        candidate_packet["mechanism_predictions"] = copy.deepcopy(generated["mechanism_predictions"])
        knife_runtime_status = "blocked_missing_or_invalid_diagnostic_contract"
    candidate_packet["mechanism_physical_models"] = copy.deepcopy(generated["mechanism_physical_models"])
    candidate_packet["mechanism_falsification_policies"] = copy.deepcopy(
        generated["mechanism_falsification_policies"]
    )
    candidate_packet["causal_model_compilation"] = copy.deepcopy(generated["provenance"])
    physical = validate_engine_physical_models(candidate_packet)
    if physical.get("status") != "validated":
        return {"status": "physical_model_blocked", "errors": physical.get("errors", []),
                "request_id": generated["request_id"]}

    if authority_store is None or not callable(getattr(authority_store, "install_initial_state", None)):
        return {"status": "rejected", "errors": ["Engine authority store is required"]}

    try:
        installed = authority_store.install_initial_state(candidate_packet)
        persisted = authority_store.get_state_packet(packet["case_id"], packet["run_id"])
    except Exception as exc:
        return {"status": "persistence_rejected", "errors": [str(exc)],
                "request_id": generated["request_id"]}

    if not isinstance(persisted, dict):
        return {"status": "persistence_rejected", "errors": ["persisted Engine state could not be read back"]}
    if (persisted.get("candidate_views", {}).get("snapshot_id") != views["snapshot_id"]
            or persisted.get("case_id") != packet["case_id"]
            or persisted.get("run_id") != packet["run_id"]):
        return {"status": "persistence_rejected", "errors": ["persisted Engine state identity mismatch"]}
    persisted_validation = validate_engine_physical_models(persisted)
    if persisted_validation.get("status") != "validated":
        return {"status": "persistence_rejected", "errors": persisted_validation.get("errors", [])}

    return {
        "status": "engine_state_persisted",
        "knife_runtime_status": knife_runtime_status,
        "knife_projection_errors": knife_projection.get("errors", []),
        "case_id": packet["case_id"],
        "run_id": packet["run_id"],
        "candidate_snapshot_id": views["snapshot_id"],
        "request_id": generated["request_id"],
        "hypothesis_count": generated["hypothesis_count"],
        "mechanism_ids": sorted({row["mechanism_id"] for row in generated["mechanism_predictions"]}),
        "persistence_status": installed.get("status"),
        "physical_validation": persisted_validation,
        "notice": (
            "Publication proves identity-bound structural compilation and durable Engine persistence only; "
            "it does not prove physical truth, action quality, target-model reliability or root-cause accuracy."
        ),
    }

def publish_registered_engine_state(
    packet: dict[str, Any],
    mechanism_registry: Any,
    authority_store: Any,
    model_adapter: Callable[[dict[str, Any]], str | dict[str, Any]],
) -> dict[str, Any]:
    """Bind a prepared candidate view to registry-issued active identities, then publish.

    Candidate explanations, membership, confidence values and scores must already
    be Engine-produced. This bridge issues no candidate rows and assigns no scores.
    """
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return {"status": "rejected", "errors": ["Engine-owned packet required"]}
    case_id, run_id = packet.get("case_id"), packet.get("run_id")
    mechanism_ids = packet.get("engine_mechanism_ids")
    if not isinstance(mechanism_ids, list) or not mechanism_ids:
        return {"status": "rejected", "errors": ["Engine mechanism IDs are required"]}
    if (not callable(getattr(mechanism_registry, "active_mechanism_ids", None))
            or not callable(getattr(mechanism_registry, "identity_snapshot", None))):
        return {"status": "rejected", "errors": ["Engine mechanism registry interface is required"]}
    registry_path = getattr(mechanism_registry, "database_path", None)
    authority_path = getattr(authority_store, "database_path", None)
    if (not isinstance(registry_path, str) or not isinstance(authority_path, str)
            or registry_path != authority_path):
        return {"status": "rejected", "errors": [
            "mechanism registry and EngineAuthorityStore must share the same durable Engine database"
        ]}
    try:
        active_ids = mechanism_registry.active_mechanism_ids(case_id=case_id, run_id=run_id)
        if sorted(mechanism_ids) != active_ids:
            return {"status": "mechanism_set_mismatch", "errors": [
                "candidate packet mechanism IDs must exactly match all active Engine registrations"
            ]}
        identities = mechanism_registry.identity_snapshot(
            case_id=case_id, run_id=run_id, mechanism_ids=mechanism_ids
        )
    except (ValueError, RuntimeError, TypeError) as exc:
        return {"status": "mechanism_identity_blocked", "errors": [str(exc)]}

    identity_by_id = {row["mechanism_id"]: row for row in identities}
    supplied_snapshots = packet.get("mechanism_identity_snapshots")
    if supplied_snapshots is not None and supplied_snapshots != identities:
        return {"status": "identity_snapshot_mismatch", "errors": [
            "caller-supplied mechanism identity snapshot differs from Engine registry"
        ]}

    views = packet.get("candidate_views")
    rows = views.get("rows") if isinstance(views, dict) else None
    if not isinstance(rows, list) or not rows:
        return {"status": "candidate_view_blocked", "errors": [
            "an Engine-produced candidate view with explicit mechanism membership is required"
        ]}
    projected_rows = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return {"status": "candidate_view_blocked", "errors": [
                f"candidate row {index} must be an object"
            ]}
        members = row.get("mechanism_ids")
        if not isinstance(members, list) or not members or len(set(members)) != len(members):
            return {"status": "candidate_view_blocked", "errors": [
                f"candidate row {index} requires unique explicit mechanism_ids"
            ]}
        if any(mid not in identity_by_id for mid in members):
            return {"status": "candidate_view_blocked", "errors": [
                f"candidate row {index} references a mechanism without an active Engine registration"
            ]}
        expected_members = [identity_by_id[mid] for mid in members]
        supplied_members = row.get("member_registrations")
        if supplied_members is not None:
            if not isinstance(supplied_members, list) or len(supplied_members) != len(expected_members):
                return {"status": "candidate_member_identity_mismatch", "errors": [
                    f"candidate row {index} member registrations do not match Engine registry"
                ]}
            supplied_by_id = {
                item.get("mechanism_id"): item for item in supplied_members
                if isinstance(item, dict)
            }
            if len(supplied_by_id) != len(supplied_members):
                return {"status": "candidate_member_identity_mismatch", "errors": [
                    f"candidate row {index} member registrations contain duplicate or malformed members"
                ]}
            enriched_members = []
            for expected in expected_members:
                supplied = supplied_by_id.get(expected["mechanism_id"])
                identity = {key: supplied.get(key) for key in (
                    "mechanism_id", "registration_id", "revision_id"
                )} if isinstance(supplied, dict) else None
                if identity != expected:
                    return {"status": "candidate_member_identity_mismatch", "errors": [
                        f"candidate row {index} member identity does not match Engine registry"
                    ]}
                enriched_members.append({
                    **expected,
                    **{key: value for key, value in supplied.items()
                       if key not in ("mechanism_id", "registration_id", "revision_id")},
                })
            expected_members = enriched_members
        projected = copy.deepcopy(row)
        projected["member_registrations"] = expected_members
        projected_rows.append(projected)

    candidate_packet = copy.deepcopy(packet)
    candidate_packet["mechanism_identity_snapshots"] = identities
    candidate_packet["candidate_views"]["rows"] = projected_rows
    return publish_generated_engine_state(candidate_packet, authority_store, model_adapter)

