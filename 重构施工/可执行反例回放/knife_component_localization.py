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

def validate_component_localization(
    *, assessment: Any, topology_snapshot: dict[str, Any] | None,
    allowed_basis_refs: list[str],
) -> dict[str, Any]:
    if not isinstance(assessment, dict):
        raise KnifeLocalizationError("explicit component localization assessment required")
    required = ("localization_status", "target_node_ids", "target_component_ids",
                "basis_refs", "rationale", "unresolved_boundary")
    missing = [key for key in required if key not in assessment]
    if missing:
        raise KnifeLocalizationError(f"localization assessment missing fields: {missing}")
    status = assessment.get("localization_status")
    if status not in STATUSES:
        raise KnifeLocalizationError("localization_status must be unlocalized/zone_hypothesis/component_hypothesis")
    for key in ("target_node_ids", "target_component_ids", "basis_refs"):
        if not _text_list(assessment.get(key)):
            raise KnifeLocalizationError(f"{key} must be a unique text list")
    for key in ("rationale", "unresolved_boundary"):
        if not _text(assessment.get(key)):
            raise KnifeLocalizationError(f"{key} must be non-empty text")
    if not set(assessment["basis_refs"]).issubset(set(allowed_basis_refs)):
        raise KnifeLocalizationError("localization basis contains a reference outside the sealed handoff")

    if status == "unlocalized":
        if assessment["target_node_ids"] or assessment["target_component_ids"]:
            raise KnifeLocalizationError("unlocalized assessment cannot name nodes or components")
        return {
            "localization_status": "unlocalized",
            "target_node_ids": [],
            "target_component_ids": [],
            "physical_localization_status": "not_established",
            "field_verified": False,
        }

    if not isinstance(topology_snapshot, dict) or not _text(topology_snapshot.get("snapshot_id")):
        raise KnifeLocalizationError("host asset topology snapshot required for any localized hypothesis")
    nodes = topology_snapshot.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        raise KnifeLocalizationError("topology snapshot must contain explicit nodes")
    node_index = {}
    component_index = {}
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

    if not assessment["target_node_ids"]:
        raise KnifeLocalizationError("localized hypothesis must name topology node IDs")
    if not set(assessment["target_node_ids"]).issubset(node_index):
        raise KnifeLocalizationError("localization references a node absent from host topology")
    if status == "zone_hypothesis" and assessment["target_component_ids"]:
        raise KnifeLocalizationError("zone_hypothesis cannot claim specific component IDs")
    if status == "component_hypothesis":
        if not assessment["target_component_ids"]:
            raise KnifeLocalizationError("component_hypothesis requires explicit component IDs")
        if not set(assessment["target_component_ids"]).issubset(component_index):
            raise KnifeLocalizationError("localization references a component absent from host topology")
        valid_nodes = set().union(*(component_index[c] for c in assessment["target_component_ids"]))
        if not set(assessment["target_node_ids"]).issubset(valid_nodes):
            raise KnifeLocalizationError("target nodes do not belong to the named topology components")

    required_source_refs = {node_index[n]["source_ref"] for n in assessment["target_node_ids"]}
    if not required_source_refs.issubset(set(assessment["basis_refs"])):
        raise KnifeLocalizationError("localization must cite source refs for every targeted topology node")
    return {
        "localization_status": status,
        "topology_snapshot_ref": topology_snapshot["snapshot_id"],
        "target_node_ids": list(assessment["target_node_ids"]),
        "target_component_ids": list(assessment["target_component_ids"]),
        "physical_localization_status": "hypothesis_only_not_field_verified",
        "field_verified": False,
    }
