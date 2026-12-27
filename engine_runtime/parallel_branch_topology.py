"""Evidence-bound graph reconciliation for the L0 parallel-branch STOP gate.

This validates a declared downstream topology as a connected graph and requires
every load node to map to exactly one branch ledger row. It cannot independently
prove that a field inventory is physically complete or authoritative.
"""
from __future__ import annotations

from collections import deque
from typing import Any


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_parallel_branch_topology(
    branch_gate: dict[str, Any],
    candidate_claims: set[str],
) -> dict[str, Any]:
    errors: list[str] = []
    inventory = branch_gate.get("topology_inventory")
    if not isinstance(inventory, dict):
        return {"status": "blocked", "errors": [
            "triggered parallel-branch gate requires a graph-based topology_inventory"
        ]}

    required = ("inventory_id", "source_ref", "scope_statement", "completeness_basis",
                "protected_device_node_id", "inventory_fact_ids")
    for field in required:
        if field == "inventory_fact_ids":
            if not isinstance(inventory.get(field), list) or not inventory[field]:
                errors.append("topology inventory requires observed inventory_fact_ids")
        elif not _text(inventory.get(field)):
            errors.append(f"topology inventory requires {field}")

    if inventory.get("inventory_status") != "complete":
        errors.append("triggered parallel-branch topology must be complete; incomplete inventory cannot pass candidate release")

    nodes = inventory.get("nodes")
    edges = inventory.get("edges")
    if not isinstance(nodes, list) or not nodes:
        errors.append("topology inventory requires a non-empty node list")
        nodes = []
    if not isinstance(edges, list) or not edges:
        errors.append("topology inventory requires a non-empty directed edge list")
        edges = []

    node_map: dict[str, dict[str, Any]] = {}
    for i, node in enumerate(nodes):
        if not isinstance(node, dict) or not _text(node.get("node_id")):
            errors.append(f"topology node {i} requires node_id")
            continue
        node_id = node["node_id"]
        if node_id in node_map:
            errors.append(f"duplicate topology node_id: {node_id}")
            continue
        node_map[node_id] = node
        if node.get("node_type") not in ("protected_device", "junction", "load"):
            errors.append(f"topology node {node_id} has invalid node_type")
        if not _text(node.get("name")):
            errors.append(f"topology node {node_id} requires a physical name")
        if not isinstance(node.get("observed_fact_ids"), list) or not node["observed_fact_ids"]:
            errors.append(f"topology node {node_id} requires observed_fact_ids")

    protected_id = inventory.get("protected_device_node_id")
    protected_nodes = [n for n in node_map.values() if n.get("node_type") == "protected_device"]
    if len(protected_nodes) != 1 or (protected_nodes and protected_nodes[0].get("node_id") != protected_id):
        errors.append("topology must contain exactly one protected_device node matching protected_device_node_id")
    elif _text(branch_gate.get("protected_device")):
        protected_node = protected_nodes[0]
        declared = branch_gate["protected_device"].strip().casefold()
        if declared not in (protected_node["node_id"].casefold(), protected_node.get("name", "").strip().casefold()):
            errors.append("branch_gate protected_device must match the topology's protected-device node identity")

    edge_map: dict[str, dict[str, Any]] = {}
    adjacency: dict[str, list[str]] = {}
    edge_pairs: dict[tuple[str, str], list[str]] = {}
    for i, edge in enumerate(edges):
        if not isinstance(edge, dict) or not _text(edge.get("edge_id")):
            errors.append(f"topology edge {i} requires edge_id")
            continue
        edge_id = edge["edge_id"]
        if edge_id in edge_map:
            errors.append(f"duplicate topology edge_id: {edge_id}")
            continue
        edge_map[edge_id] = edge
        source, target = edge.get("from_node_id"), edge.get("to_node_id")
        if source not in node_map or target not in node_map:
            errors.append(f"topology edge {edge_id} references a missing endpoint node")
            continue
        if source == target:
            errors.append(f"topology edge {edge_id} cannot loop to itself")
        if edge.get("relation") not in ("feeds", "branches_to", "supplies", "energizes", "powers", "connects_to"):
            errors.append(f"topology edge {edge_id} requires a recognized directed physical-feed relation")
        if not isinstance(edge.get("observed_fact_ids"), list) or not edge["observed_fact_ids"]:
            errors.append(f"topology edge {edge_id} requires observed_fact_ids")
        adjacency.setdefault(source, []).append(target)
        edge_pairs.setdefault((source, target), []).append(edge_id)

    reachable: set[str] = set()
    if protected_id in node_map:
        queue = deque([protected_id])
        while queue:
            current = queue.popleft()
            if current in reachable:
                continue
            reachable.add(current)
            queue.extend(adjacency.get(current, []))
    reachable_loads = {
        node_id for node_id, node in node_map.items()
        if node.get("node_type") == "load" and node_id in reachable
    }
    orphan_nodes = set(node_map) - reachable
    if orphan_nodes:
        errors.append(f"topology inventory contains nodes disconnected from the protected device: {sorted(orphan_nodes)}")

    branches = branch_gate.get("branches")
    if not isinstance(branches, list):
        branches = []
    branch_loads: list[str] = []
    for i, branch in enumerate(branches):
        if not isinstance(branch, dict):
            errors.append(f"parallel branch {i} must be an object")
            continue
        branch_id = branch.get("branch_id", f"branch[{i}]")
        load_id = branch.get("load_node_id")
        path_nodes = branch.get("path_node_ids")
        path_edges = branch.get("path_edge_ids")
        if load_id not in node_map or node_map.get(load_id, {}).get("node_type") != "load":
            errors.append(f"parallel branch {branch_id} must identify an actual load_node_id")
        else:
            branch_loads.append(load_id)
        if not isinstance(path_nodes, list) or len(path_nodes) < 2:
            errors.append(f"parallel branch {branch_id} requires a complete path_node_ids from protection to load")
        elif path_nodes[0] != protected_id or path_nodes[-1] != load_id:
            errors.append(f"parallel branch {branch_id} path must start at protected device and end at its load")
        if not isinstance(path_edges, list) or len(path_edges) != max(0, len(path_nodes or []) - 1):
            errors.append(f"parallel branch {branch_id} path_edge_ids must connect every adjacent node pair")
        elif isinstance(path_nodes, list):
            for j, edge_id in enumerate(path_edges):
                edge = edge_map.get(edge_id)
                if edge is None:
                    errors.append(f"parallel branch {branch_id} references missing topology edge {edge_id}")
                elif (edge.get("from_node_id"), edge.get("to_node_id")) != (path_nodes[j], path_nodes[j + 1]):
                    errors.append(f"parallel branch {branch_id} edge {edge_id} does not connect its declared adjacent path nodes")
        if not isinstance(branch.get("basis_fact_ids"), list) or not branch["basis_fact_ids"]:
            errors.append(f"parallel branch {branch_id} requires observed basis_fact_ids")
        for field in ("action_engagement_fact_ids", "explanation_fact_ids"):
            value = branch.get(field)
            if not isinstance(value, list) or not value:
                errors.append(f"parallel branch {branch_id} requires {field} for its field judgment")
        if branch.get("action_engagement") == "not_applicable" and not _text(branch.get("not_applicable_reason")):
            errors.append(f"parallel branch {branch_id} not_applicable requires a reason")
        if branch.get("explains_all_symptoms") == "yes":
            claim = branch.get("candidate_claim")
            if claim not in candidate_claims:
                errors.append(f"parallel branch {branch_id} explains all symptoms but has no main candidate claim")

    if len(branch_loads) != len(set(branch_loads)):
        errors.append("each physical load node must map to exactly one parallel branch row")
    if set(branch_loads) != reachable_loads:
        errors.append(
            "parallel branch rows must enumerate every reachable downstream load exactly once; "
            f"missing={sorted(reachable_loads - set(branch_loads))}, "
            f"extra={sorted(set(branch_loads) - reachable_loads)}"
        )
    if branch_gate.get("enumerated_count") != len(branches):
        errors.append("parallel branch enumerated_count must equal the graph-mapped branch row count")

    return {
        "status": "blocked" if errors else "graph_reconciled",
        "errors": errors,
        "inventory_id": inventory.get("inventory_id"),
        "node_count": len(node_map),
        "edge_count": len(edge_map),
        "reachable_load_node_ids": sorted(reachable_loads),
        "branch_load_node_ids": sorted(branch_loads),
        "graph_completeness": "declared_complete_not_independently_physically_verified",
    }
