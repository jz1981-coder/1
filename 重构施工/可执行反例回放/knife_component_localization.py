"""Evidence-bounded component localization for Knife.

This contract prevents Knife from inventing asset nodes/components. It only
validates references against a host-supplied topology snapshot; a structurally
valid localization remains a hypothesis, never field verification.
"""
from __future__ import annotations
from typing import Any

class KnifeLocalizationError(ValueError):
    pass

STATUSES = {"unlocalized", "zone_hypothesis", "component_hypothesis"}

def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _text_list(value: Any) -> bool:
    return (isinstance(value, list) and all(_text(x) for x in value)
            and len(value) == len(set(value)))

def _validate_one_localization(*, item: Any, topology_snapshot: dict[str, Any] | None,
                               allowed_basis_refs: set[str], where: str,
                               required_role: dict[str, Any] | None = None) -> dict[str, Any]:
    if not isinstance(item, dict):
        raise KnifeLocalizationError(f"{where} must be an object")
    required = ("localization_status", "target_node_ids", "target_component_ids",
                "basis_refs", "rationale", "unresolved_boundary")
    missing = [key for key in required if key not in item]
    if missing:
        raise KnifeLocalizationError(f"{where} missing fields: {missing}")
    status = item.get("localization_status")
    if status not in STATUSES:
        raise KnifeLocalizationError(f"{where}.localization_status must be unlocalized/zone_hypothesis/component_hypothesis")
    for key in ("target_node_ids", "target_component_ids", "basis_refs"):
        if not _text_list(item.get(key)):
            raise KnifeLocalizationError(f"{where}.{key} must be a unique text list")
    for key in ("rationale", "unresolved_boundary"):
        if not _text(item.get(key)):
            raise KnifeLocalizationError(f"{where}.{key} must be non-empty text")
    if not set(item["basis_refs"]).issubset(allowed_basis_refs):
        raise KnifeLocalizationError(f"{where} basis contains a reference outside the sealed handoff")

    if required_role is not None:
        for field in ("registration_id", "causal_role", "causal_role_type"):
            if item.get(field) != required_role.get(field):
                raise KnifeLocalizationError(f"{where}.{field} does not match the Engine-owned member role")
    if status == "unlocalized":
        if item["target_node_ids"] or item["target_component_ids"]:
            raise KnifeLocalizationError(f"{where}: unlocalized assessment cannot name nodes or components")
        return {
            "localization_status": "unlocalized",
            "target_node_ids": [],
            "target_component_ids": [],
            "physical_localization_status": "not_established",
            "field_verified": False,
        }

    if not isinstance(topology_snapshot, dict) or not _text(topology_snapshot.get("snapshot_id")):
        raise KnifeLocalizationError(f"{where}: host asset topology snapshot required for any localized hypothesis")
    nodes = topology_snapshot.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        raise KnifeLocalizationError("topology snapshot must contain explicit nodes")
    node_index: dict[str, dict[str, Any]] = {}
    component_index: dict[str, set[str]] = {}
    for node in nodes:
        if not isinstance(node, dict) or not _text(node.get("node_id")):
            raise KnifeLocalizationError("topology node identity missing")
        node_id = node["node_id"]
        if node_id in node_index:
            raise KnifeLocalizationError("duplicate topology node_id")
        if not _text(node.get("source_ref")) or node["source_ref"] not in allowed_basis_refs:
            raise KnifeLocalizationError("topology node source_ref is not present in sealed handoff")
        node_index[node_id] = node
        component_id = node.get("component_id")
        if _text(component_id):
            component_index.setdefault(component_id, set()).add(node_id)

    if not item["target_node_ids"]:
        raise KnifeLocalizationError(f"{where}: localized hypothesis must name topology node IDs")
    if not set(item["target_node_ids"]).issubset(node_index):
        raise KnifeLocalizationError(f"{where}: localization references a node absent from host topology")
    if status == "zone_hypothesis" and item["target_component_ids"]:
        raise KnifeLocalizationError(f"{where}: zone_hypothesis cannot claim specific component IDs")
    if status == "component_hypothesis":
        if not item["target_component_ids"]:
            raise KnifeLocalizationError(f"{where}: component_hypothesis requires explicit component IDs")
        if not set(item["target_component_ids"]).issubset(component_index):
            raise KnifeLocalizationError(f"{where}: localization references a component absent from host topology")
        valid_nodes = set().union(*(component_index[c] for c in item["target_component_ids"]))
        if not set(item["target_node_ids"]).issubset(valid_nodes):
            raise KnifeLocalizationError(f"{where}: target nodes do not belong to the named topology components")

    required_source_refs = {node_index[n]["source_ref"] for n in item["target_node_ids"]}
    if not required_source_refs.issubset(set(item["basis_refs"])):
        raise KnifeLocalizationError(f"{where}: localization must cite source refs for every targeted topology node")
    return {
        "localization_status": status,
        "topology_snapshot_ref": topology_snapshot["snapshot_id"],
        "target_node_ids": list(item["target_node_ids"]),
        "target_component_ids": list(item["target_component_ids"]),
        "physical_localization_status": "hypothesis_only_not_field_verified",
        "field_verified": False,
    }

def validate_component_localization(
    *, assessment: Any, topology_snapshot: dict[str, Any] | None,
    allowed_basis_refs: list[str],
    required_member_roles: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if not isinstance(assessment, dict):
        raise KnifeLocalizationError("explicit component localization assessment required")
    required = ("localization_status", "target_node_ids", "target_component_ids",
                "basis_refs", "rationale", "unresolved_boundary")
    missing = [key for key in required if key not in assessment]
    if missing:
        raise KnifeLocalizationError(f"localization assessment missing fields: {missing}")
    if not _text_list(allowed_basis_refs):
        raise KnifeLocalizationError("allowed_basis_refs must be a unique text list")
    allowed = set(allowed_basis_refs)
    global_result = _validate_one_localization(
        item=assessment, topology_snapshot=topology_snapshot,
        allowed_basis_refs=allowed, where="localization_assessment",
    )
    required_member_roles = required_member_roles or {}
    if not isinstance(required_member_roles, dict):
        raise KnifeLocalizationError("required_member_roles must be a registration-keyed object")
    if not required_member_roles:
        return global_result
    member_items = assessment.get("member_localizations")
    if not isinstance(member_items, list):
        raise KnifeLocalizationError("joint candidate localization requires explicit member_localizations")
    expected_ids = set(required_member_roles)
    observed: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(member_items):
        if not isinstance(item, dict) or not _text(item.get("registration_id")):
            raise KnifeLocalizationError(f"member_localizations[{index}] needs registration_id")
        rid = item["registration_id"]
        if rid in observed:
            raise KnifeLocalizationError(f"duplicate member localization for {rid}")
        if rid not in required_member_roles:
            raise KnifeLocalizationError(f"member localization references non-member registration {rid}")
        observed[rid] = item
    if set(observed) != expected_ids:
        raise KnifeLocalizationError(
            f"member localization coverage mismatch missing={sorted(expected_ids-set(observed))} "
            f"extra={sorted(set(observed)-expected_ids)}"
        )
    member_receipts = []
    for rid in sorted(expected_ids):
        role = required_member_roles[rid]
        member = observed[rid]
        result = _validate_one_localization(
            item=member, topology_snapshot=topology_snapshot,
            allowed_basis_refs=allowed, where=f"member_localizations[{rid}]",
            required_role={"registration_id": rid, **role},
        )
        result["registration_id"] = rid
        result["causal_role"] = role["causal_role"]
        result["causal_role_type"] = role["causal_role_type"]
        member_receipts.append(result)
    global_result["member_localizations"] = member_receipts
    global_result["localization_scope"] = "every_joint_member_separately_assessed"
    return global_result
