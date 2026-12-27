"""Normalize traceable physical-connection records without inventing topology.

Drawing-only records remain proposed. Only case/run-bound field tracing or
instrument measurements can become verified edges, and only when the source
artifact/revision/locator and both terminal identities are explicit.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any


SOURCE_KINDS = {"wiring_diagram", "terminal_schedule", "field_trace", "continuity_test", "voltage_test"}
VERIFICATION_LEVEL = {
    "wiring_diagram": "drawing_only",
    "terminal_schedule": "drawing_only",
    "field_trace": "field_traced",
    "continuity_test": "measurement_verified",
    "voltage_test": "measurement_verified",
}
VERIFIED_LEVELS = {"field_traced", "measurement_verified"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def normalize_physical_connection_evidence(
    *,
    case_id: str,
    run_id: str,
    records: Any,
    source_artifacts: Any,
    current_source_revisions: Any = None,
    terminal_inventory: Any = None,
    inventory_declared_complete: bool = False,
) -> dict[str, Any]:
    """Return proposed/verified edges and unresolved gaps from explicit records.

    Input records are deliberately strict and case/run scoped. No free-text
    parsing, equipment-typical assumptions, or implicit endpoint completion is
    performed here.
    """
    errors: list[str] = []
    proposed: list[dict[str, Any]] = []
    verified: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    untraceable: list[dict[str, Any]] = []
    if not isinstance(source_artifacts, list):
        source_artifacts = []
        errors.append("source_artifacts must be a list of traceable source artifact records")
    artifacts = {
        row.get("artifact_id"): row for row in source_artifacts
        if isinstance(row, dict) and _text(row.get("artifact_id"))
    }
    if not isinstance(records, list):
        records = []
        errors.append("connection records must be supplied as a list")
    if current_source_revisions is None:
        current_source_revisions = {}
    if not isinstance(current_source_revisions, dict):
        current_source_revisions = {}
        errors.append("current_source_revisions must be a mapping of artifact_id to current revision")

    seen_record_ids: set[str] = set()
    edge_rows: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for index, row in enumerate(records):
        prefix = f"records[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        required = ("record_id", "case_id", "run_id", "source_artifact_id",
                    "source_revision", "source_locator", "evidence_type",
                    "from_device", "from_terminal", "to_device", "to_terminal")
        missing = [key for key in required if not _text(row.get(key))]
        if missing:
            errors.append(f"{prefix} missing required fields: {', '.join(missing)}")
            untraceable.append({"record_index": index, "missing_fields": missing})
            continue
        record_id = row["record_id"]
        if record_id in seen_record_ids:
            errors.append(f"duplicate record_id: {record_id}")
            continue
        seen_record_ids.add(record_id)
        if row["case_id"] != case_id or row["run_id"] != run_id:
            errors.append(f"{prefix} case_id/run_id does not match active case/run")
            continue
        kind = row["evidence_type"]
        if kind not in SOURCE_KINDS:
            errors.append(f"{prefix} unsupported evidence_type: {kind}")
            continue
        artifact = artifacts.get(row["source_artifact_id"])
        if not isinstance(artifact, dict):
            errors.append(f"{prefix} references missing source artifact {row['source_artifact_id']}")
            continue
        if not _text(artifact.get("revision")) or artifact.get("revision") != row["source_revision"]:
            errors.append(f"{prefix} source artifact revision does not match the cited record revision")
            continue
        expected_revision = current_source_revisions.get(row["source_artifact_id"])
        if expected_revision is not None and expected_revision != row["source_revision"]:
            errors.append(f"{prefix} cites stale revision {row['source_revision']}; current is {expected_revision}")
            continue
        if artifact.get("case_id") not in (None, case_id):
            errors.append(f"{prefix} source artifact belongs to another case")
            continue
        if artifact.get("run_id") not in (None, run_id):
            errors.append(f"{prefix} source artifact belongs to another run")
            continue
        if row.get("epistemic_status") != "observed":
            errors.append(f"{prefix} physical relation must be an observed record, not inferred/unknown")
            continue
        source_locator = row["source_locator"]
        if not (_text(artifact.get("artifact_uri")) or _text(artifact.get("artifact_id"))):
            errors.append(f"{prefix} source artifact lacks a stable artifact identity")
            continue
        if kind in {"continuity_test", "voltage_test"} and not _text(row.get("measurement_id")):
            errors.append(f"{prefix} measurement evidence requires measurement_id")
            continue
        from_terminal = f'{row["from_device"]}:{row["from_terminal"]}'
        to_terminal = f'{row["to_device"]}:{row["to_terminal"]}'
        if from_terminal.casefold() == to_terminal.casefold():
            errors.append(f"{prefix} self-loop terminal relation is invalid")
            continue
        edge = {
            "record_ids": [record_id],
            "case_id": case_id,
            "run_id": run_id,
            "from_device": row["from_device"],
            "from_terminal": row["from_terminal"],
            "to_device": row["to_device"],
            "to_terminal": row["to_terminal"],
            "wire_id": row.get("wire_id"),
            "relation": row.get("relation", "connects_to"),
            "evidence_type": kind,
            "verification_level": VERIFICATION_LEVEL[kind],
            "source_artifact_id": row["source_artifact_id"],
            "source_revision": row["source_revision"],
            "source_locator": source_locator,
            "observed_fact_ids": row.get("observed_fact_ids"),
            "measurement_id": row.get("measurement_id"),
            "observed_at": row.get("observed_at"),
            "operator_id": row.get("operator_id"),
        }
        key = tuple(sorted((from_terminal.casefold(), to_terminal.casefold())))
        edge_rows[key].append(edge)

    for key, group in edge_rows.items():
        directions = {(row["from_device"].casefold(), row["from_terminal"].casefold(),
                       row["to_device"].casefold(), row["to_terminal"].casefold()) for row in group}
        if len(directions) > 1:
            conflicts.append({
                "terminal_pair": list(key),
                "record_ids": [rid for row in group for rid in row["record_ids"]],
                "reason": "conflicting directed endpoint declarations; retain unresolved",
            })
            continue
        # Keep independent provenance receipts; do not collapse evidence classes.
        for row in group:
            if row["verification_level"] in VERIFIED_LEVELS:
                verified.append(row)
            else:
                proposed.append(row)

    inventory = terminal_inventory if isinstance(terminal_inventory, list) else []
    inventory_display = {
        f'{row.get("device")}:{row.get("terminal")}'.casefold():
            f'{row.get("device")}:{row.get("terminal")}'
        for row in inventory if isinstance(row, dict)
        and _text(row.get("device")) and _text(row.get("terminal"))
    }
    referenced_display = {
        f'{row.get(key_device)}:{row.get(key_terminal)}'.casefold():
            f'{row.get(key_device)}:{row.get(key_terminal)}'
        for row in records if isinstance(row, dict)
        for key_device, key_terminal in (("from_device", "from_terminal"), ("to_device", "to_terminal"))
        if _text(row.get(key_device)) and _text(row.get(key_terminal))
    }
    inventory_ids = set(inventory_display)
    referenced_ids = set(referenced_display)
    untraced = sorted(inventory_display[key] for key in inventory_ids - referenced_ids)
    orphan_refs = sorted(referenced_display[key] for key in referenced_ids - inventory_ids) if inventory else []
    if untraced:
        errors.append("terminal inventory contains untraced terminals")
    if orphan_refs:
        errors.append("connection records reference terminals absent from supplied inventory")
    inventory_complete = bool(inventory_declared_complete and inventory and not untraced and not orphan_refs
                              and not conflicts and not errors)
    return {
        "status": "verified_connections_present" if verified else "no_verified_connections",
        "case_id": case_id,
        "run_id": run_id,
        "proposed_edges": proposed,
        "verified_edges": verified,
        "conflicts": conflicts,
        "untraceable_records": untraceable,
        "untraced_terminals": untraced,
        "terminals_missing_from_inventory": orphan_refs,
        "inventory_declared_complete": bool(inventory_declared_complete),
        "inventory_complete": inventory_complete,
        "topology_completeness": "complete" if inventory_complete else "not_proven",
        "physical_verification": "partially_verified" if verified else "not_performed",
        "errors": errors,
        "notices": [
            "A drawing or terminal schedule is a proposed connection, not field verification.",
            "Field tracing and instrument measurements are retained as separate evidence records.",
            "No missing load, terminal, direction, wire, or connection is inferred.",
            "A complete topology requires an explicitly complete terminal inventory with every terminal reconciled.",
        ],
    }


def build_parallel_branch_topology_inventory(
    *,
    receipt: dict[str, Any],
    inventory_manifest: Any,
) -> dict[str, Any]:
    """Project verified terminal evidence into Phase115's graph schema.

    Node identity/type and completeness are supplied by an explicit manifest;
    edges come only from verified source-bound records. No graph nodes or
    directed feed edges are guessed from equipment names.
    """
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return {"status": "blocked", "errors": ["physical evidence receipt is required"]}
    if receipt.get("inventory_complete") is not True:
        errors.append("physical terminal inventory is not reconciled and explicitly complete")
    if receipt.get("errors"):
        errors.append("physical evidence receipt contains validation errors")
    if receipt.get("conflicts"):
        errors.append("physical evidence receipt contains conflicting endpoint declarations")
    if not isinstance(inventory_manifest, dict):
        return {"status": "blocked", "errors": errors + ["topology inventory manifest is required"]}
    required = ("inventory_id", "source_ref", "scope_statement", "completeness_basis",
                "protected_device_node_id", "inventory_fact_ids")
    for field in required:
        value = inventory_manifest.get(field)
        if field == "inventory_fact_ids":
            if not isinstance(value, list) or not value or any(not _text(x) for x in value):
                errors.append("topology manifest requires observed inventory_fact_ids")
        elif not _text(value):
            errors.append(f"topology manifest requires {field}")
    manifest_nodes = inventory_manifest.get("nodes")
    if not isinstance(manifest_nodes, list) or not manifest_nodes:
        errors.append("topology manifest requires explicit terminal-to-node inventory")
        manifest_nodes = []
    nodes: list[dict[str, Any]] = []
    terminal_to_node: dict[str, str] = {}
    for index, row in enumerate(manifest_nodes):
        if not isinstance(row, dict):
            errors.append(f"manifest nodes[{index}] must be an object")
            continue
        for field in ("node_id", "node_type", "name", "device", "terminal", "observed_fact_ids"):
            value = row.get(field)
            if field == "observed_fact_ids":
                if not isinstance(value, list) or not value or any(not _text(x) for x in value):
                    errors.append(f"manifest node {index} requires observed_fact_ids")
            elif not _text(value):
                errors.append(f"manifest node {index} requires {field}")
        if row.get("node_type") not in ("protected_device", "junction", "load"):
            errors.append(f"manifest node {index} has invalid node_type")
        if not all(_text(row.get(field)) for field in ("device", "terminal", "node_id")):
            continue
        terminal_key = f'{row["device"]}:{row["terminal"]}'.casefold()
        if terminal_key in terminal_to_node:
            errors.append(f"duplicate terminal mapping in topology manifest: {row['device']}:{row['terminal']}")
            continue
        terminal_to_node[terminal_key] = row["node_id"]
        nodes.append({
            "node_id": row["node_id"], "node_type": row["node_type"],
            "name": row["name"], "observed_fact_ids": row.get("observed_fact_ids", []),
        })
    protected_nodes = [row for row in nodes if row.get("node_type") == "protected_device"]
    protected_id = inventory_manifest.get("protected_device_node_id")
    if len(protected_nodes) != 1 or protected_nodes[0].get("node_id") != protected_id:
        errors.append("manifest must identify exactly one protected-device node matching protected_device_node_id")

    edges: list[dict[str, Any]] = []
    seen_edge_ids: set[str] = set()
    for index, row in enumerate(receipt.get("verified_edges", [])):
        if not isinstance(row, dict):
            errors.append(f"verified_edges[{index}] must be an object")
            continue
        record_ids = row.get("record_ids")
        if not isinstance(record_ids, list) or len(record_ids) != 1 or not _text(record_ids[0]):
            errors.append(f"verified edge {index} requires one stable record_id")
            continue
        record_id = record_ids[0]
        if record_id in seen_edge_ids:
            errors.append(f"duplicate verified edge record_id: {record_id}")
            continue
        seen_edge_ids.add(record_id)
        from_key = f'{row.get("from_device")}:{row.get("from_terminal")}'.casefold()
        to_key = f'{row.get("to_device")}:{row.get("to_terminal")}'.casefold()
        source, target = terminal_to_node.get(from_key), terminal_to_node.get(to_key)
        if not source or not target:
            errors.append(f"verified edge {record_id} endpoint is absent from terminal-to-node manifest")
            continue
        fact_ids = row.get("observed_fact_ids")
        if not isinstance(fact_ids, list) or not fact_ids or any(not _text(x) for x in fact_ids):
            errors.append(f"verified edge {record_id} requires observed_fact_ids")
            continue
        relation = row.get("relation")
        if relation not in ("feeds", "branches_to", "supplies", "energizes", "powers", "connects_to"):
            errors.append(f"verified edge {record_id} requires an explicit recognized relation")
            continue
        edges.append({
            "edge_id": record_id, "from_node_id": source, "to_node_id": target,
            "relation": relation, "observed_fact_ids": fact_ids,
            "source_artifact_id": row.get("source_artifact_id"),
            "source_revision": row.get("source_revision"),
            "source_locator": row.get("source_locator"),
            "verification_level": row.get("verification_level"),
        })
    if not edges:
        errors.append("no source-bound verified physical edges are available for graph projection")
    if errors:
        return {"status": "blocked", "errors": errors}
    return {
        "status": "projected",
        "topology_inventory": {
            "inventory_id": inventory_manifest["inventory_id"],
            "inventory_status": "complete",
            "source_ref": inventory_manifest["source_ref"],
            "scope_statement": inventory_manifest["scope_statement"],
            "completeness_basis": inventory_manifest["completeness_basis"],
            "protected_device_node_id": protected_id,
            "inventory_fact_ids": inventory_manifest["inventory_fact_ids"],
            "nodes": nodes,
            "edges": edges,
        },
        "notice": "Graph edges are projected only from verified source-bound records; node roles and inventory scope come from the explicit manifest.",
    }
