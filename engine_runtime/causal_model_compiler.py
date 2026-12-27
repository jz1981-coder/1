"""Compile explicit Engine physical-causal graph proposals into testable predictions.

The compiler propagates signed perturbations through a grounded directed graph.
It does not invent components, causal edges, thresholds, or field facts. Model
proposals must cite Engine observed/inferred facts for every causal edge.
"""
from __future__ import annotations

import copy
from typing import Any

from engine_runtime.prediction_adjudicator import _validate_prediction


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _flip(direction: str) -> str:
    if direction == "increase":
        return "decrease"
    if direction == "decrease":
        return "increase"
    raise ValueError("initiating_direction must be increase or decrease")


def _path_edges(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]],
    source: str, target: str,
) -> list[dict[str, Any]]:
    node_ids = {row["node_id"] for row in nodes}
    if source not in node_ids or target not in node_ids:
        raise ValueError("causal path source and target must exist in graph nodes")
    if source == target:
        raise ValueError("causal path must include at least one physical transition")
    outgoing: dict[str, list[dict[str, Any]]] = {}
    for edge in edges:
        outgoing.setdefault(edge["from_node"], []).append(edge)
    paths: list[list[dict[str, Any]]] = []

    def walk(current: str, visited: set[str], path: list[dict[str, Any]]) -> None:
        if current == target:
            paths.append(path)
            return
        for edge in outgoing.get(current, []):
            nxt = edge["to_node"]
            if nxt not in visited:
                walk(nxt, visited | {nxt}, path + [edge])

    walk(source, {source}, [])
    if len(paths) != 1:
        raise ValueError("each prediction target must have exactly one directed causal path")
    return paths[0]


def compile_physical_causal_hypotheses(packet: dict[str, Any]) -> dict[str, Any]:
    """Compile model-proposed causal graphs into Engine physical models/predictions."""
    if not isinstance(packet, dict) or packet.get("owner") != "Engine":
        return {"status": "blocked", "errors": ["Engine-owned packet required"]}
    facts = packet.get("engine_fact_registry")
    proposals = packet.get("physical_causal_hypotheses")
    if not isinstance(facts, list) or not isinstance(proposals, list) or not proposals:
        return {"status": "blocked", "errors": ["Engine facts and physical_causal_hypotheses are required"]}

    fact_status = {
        row.get("fact_id"): row.get("epistemic_status")
        for row in facts if isinstance(row, dict) and _text(row.get("fact_id"))
    }
    errors: list[str] = []
    models: list[dict[str, Any]] = []
    predictions: list[dict[str, Any]] = []
    policies: list[dict[str, Any]] = []
    seen_mechanisms: set[str] = set()
    seen_predictions: set[str] = set()

    for index, proposal in enumerate(copy.deepcopy(proposals)):
        prefix = f"hypothesis[{index}]"
        if not isinstance(proposal, dict):
            errors.append(f"{prefix} must be an object")
            continue
        mid = proposal.get("mechanism_id")
        pid = proposal.get("prediction_id")
        if not _text(mid) or mid in seen_mechanisms:
            errors.append(f"{prefix}.mechanism_id must be unique non-empty text")
            continue
        if not _text(pid) or pid in seen_predictions:
            errors.append(f"{prefix}.prediction_id must be unique non-empty text")
            continue
        seen_mechanisms.add(mid)
        seen_predictions.add(pid)

        required_text = ("registration_id", "revision_id", "initiating_condition",
                         "initiating_variable", "initiating_direction", "failure_mode",
                         "physical_process", "source_node_id", "target_node_id")
        missing_fields = [field for field in required_text if not _text(proposal.get(field))]
        if missing_fields:
            errors.append(f"{prefix} missing required Engine mechanism identity/physical fields: {missing_fields}")
            continue
        if proposal["initiating_direction"] not in ("increase", "decrease"):
            errors.append(f"{prefix}.initiating_direction must be increase or decrease")
            continue

        nodes, edges = proposal.get("causal_nodes"), proposal.get("causal_edges")
        if not isinstance(nodes, list) or not nodes or not isinstance(edges, list) or not edges:
            errors.append(f"{prefix} requires causal_nodes and causal_edges")
            continue
        node_by_id: dict[str, dict[str, Any]] = {}
        for node in nodes:
            if not isinstance(node, dict) or not _text(node.get("node_id")) or not _text(node.get("variable")):
                errors.append(f"{prefix} graph nodes require node_id and variable")
                continue
            if node["node_id"] in node_by_id:
                errors.append(f"{prefix} has duplicate causal node ID")
            node_by_id[node["node_id"]] = node
        normalized_edges = []
        for edge in edges:
            if not isinstance(edge, dict):
                errors.append(f"{prefix} causal edge must be an object")
                continue
            if (not _text(edge.get("edge_id")) or edge.get("from_node") not in node_by_id
                    or edge.get("to_node") not in node_by_id
                    or edge.get("polarity") not in ("positive", "negative")):
                errors.append(f"{prefix} causal edges need unique IDs, valid endpoints and positive/negative polarity")
                continue
            basis = edge.get("basis_fact_ids")
            if not isinstance(basis, list) or not basis or any(
                fact_status.get(fid) not in ("observed", "inferred") for fid in basis
            ):
                errors.append(f"{prefix} each causal edge must cite Engine observed/inferred fact IDs")
                continue
            normalized_edges.append(edge)
        if len({e["edge_id"] for e in normalized_edges}) != len(normalized_edges):
            errors.append(f"{prefix} has duplicate causal edge IDs")
            continue
        if errors:
            continue

        source, target = proposal["source_node_id"], proposal["target_node_id"]
        if node_by_id.get(source, {}).get("variable") != proposal["initiating_variable"]:
            errors.append(f"{prefix} source node variable does not match initiating_variable")
            continue
        target_spec = proposal.get("prediction_target")
        if not isinstance(target_spec, dict):
            errors.append(f"{prefix}.prediction_target is required")
            continue
        target_variable = target_spec.get("variable")
        if not _text(target_variable) or node_by_id.get(target, {}).get("variable") != target_variable:
            errors.append(f"{prefix} target node variable does not match prediction_target.variable")
            continue
        try:
            path = _path_edges(nodes, normalized_edges, source, target)
        except ValueError as exc:
            errors.append(f"{prefix}: {exc}")
            continue
        direction = proposal["initiating_direction"]
        for edge in path:
            if edge["polarity"] == "negative":
                direction = _flip(direction)
        if target_spec.get("expected_direction") != direction:
            errors.append(f"{prefix} proposed direction disagrees with signed causal-path propagation ({direction})")
            continue
        selector = target_spec.get("observation_selector")
        outcomes = target_spec.get("outcomes")
        if not isinstance(selector, dict) or any(not _text(selector.get(k)) for k in ("kind", "source", "unit", "window_id")):
            errors.append(f"{prefix} prediction target requires exact observation selector")
            continue
        if not isinstance(outcomes, list) or len(outcomes) < 2:
            errors.append(f"{prefix} prediction target requires at least two outcome branches")
            continue
        if any(not isinstance(row, dict) or not _text(row.get("outcome_id"))
               or not isinstance(row.get("predicate"), dict)
               or row.get("interpretation") not in ("supports", "contradicts", "unresolved")
               for row in outcomes):
            errors.append(f"{prefix} outcomes require unique IDs, predicates and valid interpretations")
            continue
        if len({row["outcome_id"] for row in outcomes}) != len(outcomes):
            errors.append(f"{prefix} outcome IDs must be unique")
            continue
        necessary = proposal.get("necessary_conditions")
        if not isinstance(necessary, list) or not necessary or any(not _text(x) for x in necessary):
            errors.append(f"{prefix} necessary_conditions must be explicit")
            continue

        compiled_prediction = {
            "prediction_id": pid,
            "mechanism_id": mid,
            "observation_selector": selector,
            "outcomes": outcomes,
        }
        predicate_errors = _validate_prediction(compiled_prediction, index)
        if predicate_errors:
            errors.extend(f"{prefix}: {message}" for message in predicate_errors)
            continue

        models.append({
            "mechanism_id": mid,
            "initiating_condition": proposal["initiating_condition"],
            "physical_process": proposal["physical_process"],
            "failure_mode": proposal["failure_mode"],
            "affected_variable": target_variable,
            "predicted_direction": direction,
            "necessary_conditions": necessary,
            "causal_path_edge_ids": [edge["edge_id"] for edge in path],
            "causal_path_basis_fact_ids": sorted({
                fid for edge in path for fid in edge["basis_fact_ids"]
            }),
        })
        predictions.append({
            "prediction_id": pid,
            "mechanism_id": mid,
            "registration_id": proposal["registration_id"],
            "revision_id": proposal["revision_id"],
            "causal_link": {
                "physical_step": " -> ".join(
                    [node_by_id[source]["variable"]] +
                    [node_by_id[edge["to_node"]]["variable"] for edge in path]
                ),
                "variable": target_variable,
                "expected_direction": direction,
                "necessity": "necessary_condition",
            },
            "observation_selector": selector,
            "outcomes": outcomes,
            "causal_path_edge_ids": [edge["edge_id"] for edge in path],
            "causal_path_basis_fact_ids": sorted({
                fid for edge in path for fid in edge["basis_fact_ids"]
            }),
        })
        policies.append({
            "mechanism_id": mid,
            "rule": "all_required_predictions_contradicted",
            "required_prediction_ids": [pid],
        })

    if errors:
        return {"status": "blocked", "errors": errors}
    return {
        "status": "compiled",
        "mechanism_physical_models": models,
        "mechanism_predictions": predictions,
        "mechanism_falsification_policies": policies,
        "provenance": {
            "owner": "Engine",
            "source": "physical_causal_hypothesis_proposals",
            "compiler": "signed_directed_causal_path_v1",
            "notice": "Compilation verifies graph structure and sign propagation only; it does not establish truth of the proposed physical laws or calibrate outcome thresholds.",
        },
    }
