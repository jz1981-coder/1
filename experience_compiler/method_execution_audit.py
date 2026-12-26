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
    operator_retrieval_audit: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Validate that each applied library operator is linked to real request objects."""
    errors: list[str] = []
    if not isinstance(trace, dict) or trace.get("schema_version") != "method_execution_v2":
        return ["method_execution_trace.schema_version must be method_execution_v2"]

    retrieved = retrieved_operators if retrieved_operators is not None else trace.get("retrieved_operators")
    if retrieved_operators is not None:
        trace_retrieved = trace.get("retrieved_operators")
        if (not isinstance(trace_retrieved, list)
                or [row.get("operator_id") for row in trace_retrieved if isinstance(row, dict)]
                != [row.get("operator_id") for row in retrieved if isinstance(row, dict)]):
            errors.append("method_execution_trace.retrieved_operators must exactly match host Engine retrieval")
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
    no_eligible_operator = not operator_by_id
    if operator_retrieval_audit is not None:
        expected_operator_ids = {f"K{index:02d}" for index in range(1, 20)}
        audit_ids = [
            row.get("operator_id") for row in operator_retrieval_audit
            if isinstance(row, dict) and _text(row.get("operator_id"))
        ]
        if (len(operator_retrieval_audit) != len(expected_operator_ids)
                or set(audit_ids) != expected_operator_ids
                or len(audit_ids) != len(set(audit_ids))):
            errors.append("operator_retrieval_audit must cover K01-K19 exactly once")
        elif any(not isinstance(row.get("eligible"), bool) for row in operator_retrieval_audit):
            errors.append("operator_retrieval_audit eligibility must be explicit for every K operator")
        else:
            eligible_ids = {
                row["operator_id"] for row in operator_retrieval_audit if row["eligible"] is True
            }
            if eligible_ids != set(operator_by_id):
                errors.append("retrieved operators must exactly match the eligible IDs in the complete retrieval audit")

    if no_eligible_operator:
        if operator_retrieval_audit is None:
            errors.append("empty operator retrieval requires a complete K01-K19 negative retrieval audit")
        if applications:
            errors.append("no-applicable-operator trace cannot contain applications")
        if evaluated:
            errors.append("no-applicable-operator trace must have an empty evaluated_operator_ids list")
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
                basis_ids = check.get("basis_fact_ids", []) if isinstance(check, dict) else []
                if (not isinstance(check, dict)
                        or check.get("condition") != disable_conditions[check_index]
                        or check.get("status") not in ("not_triggered", "mitigated")
                        or not isinstance(basis_ids, list) or not basis_ids
                        or any(not _text(fid) or facts.get(fid) != "observed" for fid in basis_ids)):
                    errors.append(f"application {aid} has unresolved, mismatched or unsupported disable condition {check_index}")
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
    if not any(app.get("status") == "applied" for app in app_by_id.values()):
        if not _text(trace.get("no_applicable_operator_reason")):
            errors.append("when no retrieved operator is applied, a case-grounded no_applicable_operator_reason is required")
        method_attributed_requests = [
            req.get("request_id") for req in requests if isinstance(req, dict)
            and (req.get("experience_atom_id") is not None
                 or req.get("strategy_operator_id") is not None
                 or bool(req.get("method_provenance")))
        ]
        if method_attributed_requests:
            errors.append("requests cannot claim method/atom provenance when no K operator was applied")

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


def _diagnostic_quality(requests: list[dict[str, Any]], mechanism_ids: list[str]) -> tuple[Any, ...] | None:
    if not requests:
        return None
    ranked = []
    for req in requests:
        branches = req.get('expected_outcomes', []) if isinstance(req, dict) else []
        if not isinstance(branches, list) or not branches:
            continue
        signatures = []
        valid = True
        for branch in branches:
            effects = branch.get('mechanism_effects') if isinstance(branch, dict) else None
            if not isinstance(effects, list):
                valid = False
                break
            by_id = {row.get('mechanism_id'): row.get('interpretation') for row in effects if isinstance(row, dict)}
            if set(by_id) != set(mechanism_ids) or any(value not in ('supports', 'conflicts', 'unresolved') for value in by_id.values()):
                valid = False
                break
            signatures.append(tuple(by_id[mid] for mid in mechanism_ids))
        if not valid:
            continue
        survivors = [sum(value != 'conflicts' for value in sig) for sig in signatures]
        profiles = {mid: tuple(sig[index] for sig in signatures) for index, mid in enumerate(mechanism_ids)}
        separated = sum(profiles[a] != profiles[b] for index, a in enumerate(mechanism_ids) for b in mechanism_ids[index + 1:])
        distinct = len(set(signatures))
        discriminating = sum(len(set(sig)) > 1 for sig in signatures)
        total = sum(survivors)
        next_paths = [
            branch.get('next_path') for branch in branches
            if isinstance(branch, dict) and _text(branch.get('next_path'))
        ]
        distinct_next_paths = len(set(next_paths))
        burden = req.get('burden_level', 3)
        intrusion = req.get('intrusion_level', 3)
        if not isinstance(burden, int) or isinstance(burden, bool) or not 0 <= burden <= 5:
            burden = 3
        if not isinstance(intrusion, int) or isinstance(intrusion, bool) or not 0 <= intrusion <= 5:
            intrusion = 3
        ranked.append((max(survivors), -separated, -distinct, -discriminating,
                       -distinct_next_paths, total, burden * 10 + intrusion))
    return min(ranked) if ranked else None


def compare_method_runs(baseline_requests: list[dict[str, Any]],
                        experience_requests: list[dict[str, Any]],
                        mechanism_ids: list[str] | None = None) -> dict[str, Any]:
    """Compare paired runs for both request-set change and actual diagnostic utility."""
    def signature(req: dict[str, Any]) -> tuple[Any, ...]:
        outcomes = tuple(sorted(
            (str(row.get('outcome')), str(row.get('next_path')),
             tuple(sorted((str(e.get('mechanism_id')), str(e.get('interpretation')))
                          for e in row.get('mechanism_effects', []) if isinstance(e, dict))))
            for row in req.get('expected_outcomes', []) if isinstance(row, dict)
        ))
        return (req.get('target_unknown'), req.get('question'), req.get('source_type'), outcomes)

    base_rows = [x for x in baseline_requests if isinstance(x, dict)]
    exp_rows = [x for x in experience_requests if isinstance(x, dict)]
    base = {signature(x) for x in base_rows}
    exp = {signature(x) for x in exp_rows}
    if mechanism_ids is None:
        ids = {row.get('mechanism_id') for req in base_rows + exp_rows
               for branch in req.get('expected_outcomes', []) if isinstance(branch, dict)
               for row in branch.get('mechanism_effects', []) if isinstance(row, dict)}
        mechanism_ids = sorted(ids) if ids and all(isinstance(x, str) and x for x in ids) else []
    else:
        mechanism_ids = list(mechanism_ids)
    base_quality = _diagnostic_quality(base_rows, mechanism_ids) if mechanism_ids else None
    exp_quality = _diagnostic_quality(exp_rows, mechanism_ids) if mechanism_ids else None
    if base_quality is None or exp_quality is None:
        judgment = 'incomparable'
    elif exp_quality < base_quality:
        judgment = 'improved'
    elif exp_quality > base_quality:
        judgment = 'degraded'
    else:
        judgment = 'unchanged'
    return {
        'baseline_request_count': len(base),
        'experience_request_count': len(exp),
        'added_request_signatures': sorted(map(repr, exp - base)),
        'removed_request_signatures': sorted(map(repr, base - exp)),
        'request_set_changed': base != exp,
        'mechanism_ids': mechanism_ids,
        'baseline_best_quality': list(base_quality) if base_quality is not None else None,
        'experience_best_quality': list(exp_quality) if exp_quality is not None else None,
        'quality_judgment': judgment,
        'note': 'Paired-run quality compares the best request using common Engine mechanisms; it does not prove semantic correctness or field safety.'
    }
