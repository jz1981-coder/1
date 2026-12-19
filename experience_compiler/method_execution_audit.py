"""Auditable execution contract for experience-driven Knife reasoning.

This module validates provenance and paired-run deltas. It cannot prove semantic
quality or that an LLM genuinely reasoned; those require frozen, independent runs.
"""
from __future__ import annotations

from typing import Any


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_method_execution_trace(
    trace: dict[str, Any],
    requests: list[dict[str, Any]],
    fact_registry: list[dict[str, Any]],
    functional_path: dict[str, Any],
    retrieved_operators: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Validate that each applied library operator is linked to real request objects."""
    errors: list[str] = []
    if not isinstance(trace, dict) or trace.get("schema_version") != "method_execution_v2":
        return ["method_execution_trace.schema_version must be method_execution_v2"]

    retrieved = retrieved_operators if retrieved_operators is not None else trace.get("retrieved_operators")
    applications = trace.get("applications")
    evaluated = trace.get("evaluated_operator_ids")
    if not isinstance(retrieved, list) or not isinstance(applications, list):
        return ["method_execution_trace requires retrieved_operators and applications lists"]
    if not isinstance(evaluated, list) or any(not _text(x) for x in evaluated):
        return ["method_execution_trace.evaluated_operator_ids must be a list of operator IDs"]

    operator_by_id: dict[str, dict[str, Any]] = {}
    for index, operator in enumerate(retrieved):
        if not isinstance(operator, dict) or not _text(operator.get("operator_id")):
            errors.append(f"retrieved_operators[{index}] requires operator_id")
            continue
        oid = operator["operator_id"]
        if oid in operator_by_id:
            errors.append(f"duplicate retrieved operator_id: {oid}")
        operator_by_id[oid] = operator
    if set(evaluated) != set(operator_by_id) or len(evaluated) != len(set(evaluated)):
        errors.append("every retrieved operator must be explicitly evaluated exactly once")

    facts: dict[str, str] = {}
    if not isinstance(fact_registry, list):
        errors.append("Engine fact registry must be a list")
        fact_registry = []
    for row in fact_registry:
        if isinstance(row, dict) and _text(row.get("fact_id")):
            facts[row["fact_id"]] = row.get("epistemic_status")

    path_roles = {
        node.get("role") for node in functional_path.get("nodes", [])
        if isinstance(node, dict) and _text(node.get("role"))
    } if isinstance(functional_path, dict) else set()

    request_by_id: dict[str, dict[str, Any]] = {}
    for req in requests:
        if isinstance(req, dict) and _text(req.get("request_id")):
            request_by_id[req["request_id"]] = req

    app_by_id: dict[str, dict[str, Any]] = {}
    application_operator_ids: list[str] = []
    claimed_request_ids: set[str] = set()
    for index, app in enumerate(applications):
        if not isinstance(app, dict):
            errors.append(f"applications[{index}] must be an object")
            continue
        aid, oid, atom = app.get("application_id"), app.get("operator_id"), app.get("source_atom_id")
        if not all(_text(x) for x in (aid, oid, atom)):
            errors.append(f"applications[{index}] requires application_id, operator_id and source_atom_id")
            continue
        if aid in app_by_id:
            errors.append(f"duplicate application_id: {aid}")
            continue
        app_by_id[aid] = app
        application_operator_ids.append(oid)
        operator = operator_by_id.get(oid)
        if not operator:
            errors.append(f"application {aid} uses an operator not retrieved for this Engine snapshot")
            continue
        if atom not in operator.get("source_atom_ids", []):
            errors.append(f"application {aid} source atom is not linked to operator {oid}")
        matched_tags = app.get("matched_signal_tags")
        if not isinstance(matched_tags, list) or matched_tags != operator.get("matched_signal_tags", []):
            errors.append(f"application {aid} matched_signal_tags must exactly match Engine retrieval")

        status = app.get("status")
        if status not in ("applied", "not_applicable", "rejected"):
            errors.append(f"application {aid} has invalid status")
            continue
        if status != "applied":
            if not _text(app.get("reason")):
                errors.append(f"application {aid} requires a case-grounded reason when not applied")
            if app.get("generated_request_ids", []) not in ([], None):
                errors.append(f"non-applied application {aid} cannot claim generated requests")
            continue

        for field in ("transferable_invariant", "nontransferable_boundary"):
            if not _text(app.get(field)):
                errors.append(f"application {aid} requires {field}")
        mapping = app.get("target_mapping")
        if not isinstance(mapping, dict):
            errors.append(f"application {aid} requires target_mapping")
        if isinstance(mapping, dict):
            if not _text(mapping.get("source_role")) or mapping.get("target_role") not in path_roles:
                errors.append(f"application {aid} target_mapping must map to a role in the current functional path")

        trigger_ids = app.get("trigger_fact_ids")
        if not isinstance(trigger_ids, list) or not trigger_ids:
            errors.append(f"application {aid} requires Engine trigger_fact_ids")
        else:
            for fid in trigger_ids:
                if not _text(fid) or facts.get(fid) != "observed":
                    errors.append(f"application {aid} trigger fact {fid!r} is not an Engine-registered observed fact")
        disable_conditions = operator.get("disable_conditions", [])
        disable_checks = app.get("disable_condition_checks")
        if not isinstance(disable_checks, list) or len(disable_checks) != len(disable_conditions):
            errors.append(f"application {aid} must assess every retrieved operator disable condition")
        else:
            for check_index, check in enumerate(disable_checks):
                if (not isinstance(check, dict)
                        or check.get("condition") != disable_conditions[check_index]
                        or check.get("status") not in ("not_triggered", "mitigated")):
                    errors.append(f"application {aid} has unresolved or mismatched disable condition {check_index}")
        unknown_ids = app.get("target_unknown_fact_ids", [])
        if not isinstance(unknown_ids, list):
            errors.append(f"application {aid} target_unknown_fact_ids must be a list")
        else:
            for fid in unknown_ids:
                if not _text(fid) or facts.get(fid) != "unknown":
                    errors.append(f"application {aid} target unknown {fid!r} is not Engine-registered as unknown")

        generated = app.get("generated_request_ids")
        if not isinstance(generated, list) or not generated or any(not _text(x) for x in generated):
            errors.append(f"applied application {aid} must generate at least one concrete request")
            continue
        if len(generated) != len(set(generated)):
            errors.append(f"application {aid} has duplicate generated_request_ids")
        for rid in generated:
            if rid in claimed_request_ids:
                errors.append(f"request {rid} is claimed by multiple applications")
            claimed_request_ids.add(rid)
            req = request_by_id.get(rid)
            if not req:
                errors.append(f"application {aid} claims missing request {rid}")
                continue
            provenance = req.get("method_provenance")
            matches = [
                p for p in provenance if isinstance(p, dict)
                and p.get("application_id") == aid
                and p.get("operator_id") == oid
                and p.get("source_atom_id") == atom
            ] if isinstance(provenance, list) else []
            if len(matches) != 1:
                errors.append(f"request {rid} must carry exactly one matching method_provenance record")
                continue
            if set(matches[0].get("trigger_fact_ids", [])) != set(trigger_ids if isinstance(trigger_ids, list) else []):
                errors.append(f"request {rid} provenance trigger facts do not match application {aid}")
            expected_branches = {
                row.get("branch_id") for row in operator.get("result_branches", [])
                if isinstance(row, dict) and _text(row.get("branch_id"))
            }
            outcomes = req.get("expected_outcomes", [])
            mapped_branches = [row.get("operator_branch_id") for row in outcomes if isinstance(row, dict)]
            if (not expected_branches or len(mapped_branches) != len(outcomes)
                    or set(mapped_branches) != expected_branches
                    or len(mapped_branches) != len(set(mapped_branches))):
                errors.append(f"request {rid} must map every retrieved operator result branch exactly once")

    if set(application_operator_ids) != set(operator_by_id) or len(application_operator_ids) != len(set(application_operator_ids)):
        errors.append("each retrieved operator must have exactly one explicit case application or rejection")

    for req in requests:
        if not isinstance(req, dict):
            continue
        rid = req.get("request_id")
        provenance = req.get("method_provenance", [])
        if provenance is None:
            provenance = []
        if not isinstance(provenance, list):
            errors.append(f"request {rid} method_provenance must be a list")
            continue
        for p in provenance:
            if not isinstance(p, dict) or p.get("application_id") not in app_by_id:
                errors.append(f"request {rid} contains orphan method provenance")
                continue
            app = app_by_id[p["application_id"]]
            if rid not in app.get("generated_request_ids", []):
                errors.append(f"request {rid} is not listed by its claimed method application")

    # Exact set equality prevents both fake generated IDs and silently unlinked requests.
    for aid, app in app_by_id.items():
        if app.get("status") != "applied":
            continue
        actual = {
            req.get("request_id") for req in requests if isinstance(req, dict)
            and any(isinstance(p, dict) and p.get("application_id") == aid
                    for p in req.get("method_provenance", []))
        }
        if actual != set(app.get("generated_request_ids", [])):
            errors.append(f"application {aid} generated_request_ids do not equal actual linked requests")
    return errors


def compare_method_runs(baseline_requests: list[dict[str, Any]],
                        experience_requests: list[dict[str, Any]]) -> dict[str, Any]:
    """Calculate observed request-set changes; never trust model-declared deltas."""
    def signature(req: dict[str, Any]) -> tuple[Any, ...]:
        outcomes = tuple(sorted(
            (str(row.get("outcome")), str(row.get("next_path")),
             tuple(sorted((str(e.get("mechanism_id")), str(e.get("interpretation")))
                          for e in row.get("mechanism_effects", []) if isinstance(e, dict))))
            for row in req.get("expected_outcomes", []) if isinstance(row, dict)
        ))
        return (req.get("target_unknown"), req.get("question"), req.get("source_type"), outcomes)

    base = {signature(x) for x in baseline_requests if isinstance(x, dict)}
    exp = {signature(x) for x in experience_requests if isinstance(x, dict)}
    return {
        "baseline_request_count": len(base),
        "experience_request_count": len(exp),
        "added_request_signatures": sorted(map(repr, exp - base)),
        "removed_request_signatures": sorted(map(repr, base - exp)),
        "request_set_changed": base != exp,
        "quality_judgment": "not_evaluated",
        "note": "A changed request set is observable contribution evidence, not proof of improved diagnostic quality."
    }
