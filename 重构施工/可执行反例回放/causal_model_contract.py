"""Fail-closed structural gate for Engine causal-model outputs.

This validates provenance, causal-claim structure, evidence boundaries and
conclusion resolution. It does NOT judge whether a physical mechanism is true.
"""
from __future__ import annotations

from typing import Any

SCHEMA_VERSION = "engine-causal-model/0.1"
RESOLUTIONS = {"A", "B", "C", "D", "U"}
FACT_KINDS = {"state", "relation", "boundary", "intervention", "inspection"}
SOURCE_TYPES = {"field_observation", "instrument_reading", "ledger_reading",
                "user_report", "maintenance_record", "external_reference", "model_inference"}
FACT_STATUSES = {"normal", "abnormal", "unknown", "not_reported"}
EVIDENCE_ROLES = {"symptom", "boundary_input", "boundary_output",
                  "direct_failure_confirmation", "intervention_result", "other"}
ORIGINS = {"observed", "reported", "inferred", "knowledge_supported", "field_confirmed", "unknown"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _refs(value: Any, minimum: int = 0) -> bool:
    return (isinstance(value, list) and len(value) >= minimum
            and all(_text(item) for item in value) and len(set(value)) == len(value))


def validate_causal_model(doc: dict[str, Any]) -> list[str]:
    """Return structural errors; [] means admissible for review, not physically true."""
    if not isinstance(doc, dict):
        return ["document must be an object"]
    errors: list[str] = []
    if doc.get("schema_version") != SCHEMA_VERSION:
        errors.append("invalid schema_version")
    for field in ("case_id", "revision_id"):
        if not _text(doc.get(field)):
            errors.append(f"{field} is required")

    facts = doc.get("facts")
    if not isinstance(facts, list) or not facts:
        errors.append("facts must be a non-empty list")
        facts = []
    fact_by_id: dict[str, dict[str, Any]] = {}
    for i, fact in enumerate(facts):
        p = f"facts[{i}]"
        if not isinstance(fact, dict):
            errors.append(f"{p} must be an object")
            continue
        fid = fact.get("id")
        if not _text(fid) or fid in fact_by_id:
            errors.append(f"{p}: id missing or duplicated")
            continue
        fact_by_id[fid] = fact
        for field in ("statement", "source_ref"):
            if not _text(fact.get(field)):
                errors.append(f"{p}: {field} is required")
        if fact.get("kind") not in FACT_KINDS:
            errors.append(f"{p}: invalid kind")
        if fact.get("source_type") not in SOURCE_TYPES:
            errors.append(f"{p}: invalid source_type")
        if fact.get("status") not in FACT_STATUSES:
            errors.append(f"{p}: invalid status")
        if fact.get("evidence_role") not in EVIDENCE_ROLES:
            errors.append(f"{p}: invalid evidence_role")
        if fact.get("origin") not in ORIGINS:
            errors.append(f"{p}: invalid origin")
        if fact.get("source_type") == "model_inference" and fact.get("status") in {"normal", "abnormal"}:
            errors.append(f"{p}: model inference cannot create observed normal/abnormal facts")
        if fact.get("origin") == "field_confirmed" and fact.get("source_type") == "model_inference":
            errors.append(f"{p}: model inference cannot be field-confirmed")

    relations = doc.get("relations", [])
    if not isinstance(relations, list):
        errors.append("relations must be a list")
        relations = []
    relation_ids: set[str] = set()
    for i, rel in enumerate(relations):
        p = f"relations[{i}]"
        if not isinstance(rel, dict):
            errors.append(f"{p} must be an object")
            continue
        rid = rel.get("id")
        if not _text(rid) or rid in relation_ids:
            errors.append(f"{p}: id missing or duplicated")
        relation_ids.add(rid)
        refs = rel.get("fact_refs")
        if not _refs(refs, 2):
            errors.append(f"{p}: at least two unique fact_refs required")
        else:
            for ref in refs:
                if ref not in fact_by_id:
                    errors.append(f"{p}: unknown fact reference {ref}")
        for field in ("relation_type", "derived_constraint", "falsifier"):
            if not _text(rel.get(field)):
                errors.append(f"{p}: {field} is required")

    model = doc.get("functional_model")
    if not isinstance(model, dict):
        errors.append("functional_model must be an object")
        model = {}
    nodes, edges = model.get("nodes"), model.get("edges")
    if not isinstance(nodes, list) or not nodes:
        errors.append("functional_model.nodes must be non-empty")
        nodes = []
    if not isinstance(edges, list):
        errors.append("functional_model.edges must be a list")
        edges = []
    node_ids: set[str] = set()
    for i, node in enumerate(nodes):
        p = f"functional_model.nodes[{i}]"
        if not isinstance(node, dict):
            errors.append(f"{p} must be an object")
            continue
        nid = node.get("id")
        if not _text(nid) or nid in node_ids:
            errors.append(f"{p}: id missing or duplicated")
        node_ids.add(nid)
        if not _text(node.get("function")):
            errors.append(f"{p}: function is required")
        if node.get("origin") not in ORIGINS:
            errors.append(f"{p}: invalid origin")
        refs = node.get("source_refs")
        if not _refs(refs, 1):
            errors.append(f"{p}: source_refs required")
        else:
            for ref in refs:
                if ref not in fact_by_id:
                    errors.append(f"{p}: unknown source reference {ref}")

    edge_ids: set[str] = set()
    edge_by_id: dict[str, dict[str, Any]] = {}
    for i, edge in enumerate(edges):
        p = f"functional_model.edges[{i}]"
        if not isinstance(edge, dict):
            errors.append(f"{p} must be an object")
            continue
        eid = edge.get("id")
        if not _text(eid) or eid in edge_ids:
            errors.append(f"{p}: id missing or duplicated")
        edge_ids.add(eid)
        edge_by_id[eid] = edge
        if edge.get("from") not in node_ids or edge.get("to") not in node_ids:
            errors.append(f"{p}: from/to must reference known nodes")
        for field in ("transfer_type", "normal_relation"):
            if not _text(edge.get(field)):
                errors.append(f"{p}: {field} is required")
        if edge.get("origin") not in ORIGINS:
            errors.append(f"{p}: invalid origin")
        refs = edge.get("source_refs")
        if not _refs(refs, 1):
            errors.append(f"{p}: source_refs required")
        else:
            for ref in refs:
                if ref not in fact_by_id:
                    errors.append(f"{p}: unknown source reference {ref}")

    mechanisms = doc.get("mechanisms")
    if not isinstance(mechanisms, list) or not mechanisms:
        errors.append("mechanisms must be a non-empty list")
        mechanisms = []
    mechanism_by_id: dict[str, dict[str, Any]] = {}
    for i, mech in enumerate(mechanisms):
        p = f"mechanisms[{i}]"
        if not isinstance(mech, dict):
            errors.append(f"{p} must be an object")
            continue
        mid = mech.get("id")
        if not _text(mid) or mid in mechanism_by_id:
            errors.append(f"{p}: id missing or duplicated")
            continue
        mechanism_by_id[mid] = mech
        for field in ("interface", "failure_mode", "trigger_condition", "changed_variable",
                      "direction", "causal_explanation", "falsifier"):
            if not _text(mech.get(field)):
                errors.append(f"{p}: {field} is required")
        path = mech.get("causal_path_edge_refs")
        if not _refs(path, 1):
            errors.append(f"{p}: causal_path_edge_refs required")
        else:
            path_edges = []
            for ref in path:
                if ref not in edge_by_id:
                    errors.append(f"{p}: unknown causal path edge {ref}")
                else:
                    path_edges.append(edge_by_id[ref])
            for left, right in zip(path_edges, path_edges[1:]):
                if left.get("to") != right.get("from"):
                    errors.append(f"{p}: causal path edges are not contiguous")
        for field in ("support_refs", "contradiction_refs"):
            refs = mech.get(field)
            if not _refs(refs):
                errors.append(f"{p}: {field} must be a list of unique references")
            else:
                for ref in refs:
                    if ref not in fact_by_id:
                        errors.append(f"{p}: unknown {field} reference {ref}")
        if not isinstance(mech.get("residuals"), list):
            errors.append(f"{p}: residuals must be a list")
        if not isinstance(mech.get("hard_residuals"), list):
            errors.append(f"{p}: hard_residuals must be a list")
        preds = mech.get("predictions")
        if not isinstance(preds, list) or not preds:
            errors.append(f"{p}: at least one falsifiable prediction is required")
        else:
            for j, pred in enumerate(preds):
                if not isinstance(pred, dict) or not all(_text(pred.get(k)) for k in ("observation", "expected_if_true")):
                    errors.append(f"{p}: predictions[{j}] requires observation and expected_if_true")

    observation = doc.get("next_observation")
    if observation is not None:
        if not isinstance(observation, dict):
            errors.append("next_observation must be an object or null")
        else:
            for field in ("target_boundary", "trigger_window", "measurement_plan", "safety_constraints"):
                if not _text(observation.get(field)):
                    errors.append(f"next_observation: {field} is required")
            preds = observation.get("model_predictions")
            if not isinstance(preds, list) or len(preds) < 2:
                errors.append("next_observation must compare at least two mechanisms")
            else:
                seen, outcomes = set(), set()
                for pred in preds:
                    if (not isinstance(pred, dict) or pred.get("mechanism_id") not in mechanism_by_id
                            or not _text(pred.get("expected_result"))):
                        errors.append("next_observation contains an invalid model prediction")
                        continue
                    seen.add(pred["mechanism_id"])
                    outcomes.add(pred["expected_result"].strip().casefold())
                if len(seen) < 2 or len(outcomes) < 2:
                    errors.append("next_observation predictions do not discriminate between mechanisms")

    conclusion = doc.get("conclusion")
    if not isinstance(conclusion, dict):
        errors.append("conclusion must be an object")
        conclusion = {}
    resolution = conclusion.get("resolution")
    if resolution not in RESOLUTIONS:
        errors.append("conclusion.resolution must be A/B/C/D/U")
    if not _text(conclusion.get("reason")):
        errors.append("conclusion.reason is required")
    selected = conclusion.get("mechanism_id")
    if selected is not None and selected not in mechanism_by_id:
        errors.append("conclusion.mechanism_id must reference a known mechanism")
    for field in ("support_refs", "discriminating_refs", "weakened_competitor_refs", "unresolved_hard_residuals"):
        if not isinstance(conclusion.get(field), list):
            errors.append(f"conclusion.{field} must be a list")
    for field in ("support_refs", "discriminating_refs"):
        for ref in conclusion.get(field, []) if isinstance(conclusion.get(field), list) else []:
            if ref not in fact_by_id:
                errors.append(f"conclusion.{field} contains unknown fact reference {ref}")
    for ref in conclusion.get("weakened_competitor_refs", []) if isinstance(conclusion.get("weakened_competitor_refs"), list) else []:
        if ref not in mechanism_by_id or ref == selected:
            errors.append(f"conclusion.weakened_competitor_refs contains invalid competitor {ref}")
        elif isinstance(conclusion.get("discriminating_refs"), list):
            competitor_counterevidence = set(mechanism_by_id[ref].get("contradiction_refs", []))
            if not competitor_counterevidence.intersection(conclusion.get("discriminating_refs", [])):
                errors.append(f"conclusion weakened competitor {ref} has no linked counterevidence")

    if resolution == "A":
        if not _text(conclusion.get("root_cause")) or not _text(selected):
            errors.append("A requires a specific root_cause and selected mechanism_id")
        if selected in mechanism_by_id:
            mech = mechanism_by_id[selected]
            support = set(conclusion.get("support_refs", []))
            if not support or not support.issubset(set(mech.get("support_refs", []))):
                errors.append("A support_refs must belong to the selected mechanism")
            direct = [fact_by_id[r] for r in support if r in fact_by_id
                      and fact_by_id[r].get("source_type") != "model_inference"
                      and fact_by_id[r].get("origin") in {"observed", "reported", "field_confirmed"}]
            if not direct:
                errors.append("A requires direct non-inferred case evidence")
            inputs = [f for f in direct if f.get("evidence_role") == "boundary_input"]
            outputs = [f for f in direct if f.get("evidence_role") == "boundary_output"]
            paired = any(a.get("boundary_id") and a.get("boundary_id") == b.get("boundary_id")
                         and a.get("condition_ref") and a.get("condition_ref") == b.get("condition_ref")
                         and a.get("time_ref") and a.get("time_ref") == b.get("time_ref")
                         for a in inputs for b in outputs)
            confirmed = any(f.get("evidence_role") == "direct_failure_confirmation" for f in direct)
            intervention = any(f.get("evidence_role") == "intervention_result" for f in direct)
            if not (paired or confirmed or intervention):
                errors.append("A requires a same-condition boundary pair, direct failure confirmation, or intervention result")
        if not conclusion.get("discriminating_refs"):
            errors.append("A requires discriminating evidence against a competitor")
        if not conclusion.get("weakened_competitor_refs"):
            errors.append("A requires at least one weakened competitor")
        if conclusion.get("unresolved_hard_residuals"):
            errors.append("A is forbidden while hard causal residuals remain unresolved")
        if selected in mechanism_by_id and mechanism_by_id[selected].get("hard_residuals"):
            errors.append("A is forbidden while the selected mechanism has hard residuals")
    elif resolution in {"B", "C", "U"} and conclusion.get("root_cause"):
        errors.append("B/C/U cannot claim a settled root_cause; use a leading hypothesis")

    return errors
