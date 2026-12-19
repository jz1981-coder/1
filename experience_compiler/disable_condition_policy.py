"""Typed, Engine-owned disable-condition policy evaluation for Knife operators.

This module deliberately does not interpret natural-language condition text.
A policy must be explicitly compiled into one of three typed forms before it
can govern execution. Missing or ambiguous Engine assessments fail closed.
"""
from __future__ import annotations

from typing import Any

KINDS = {"case_predicate", "action_invariant", "safety_gate"}
CASE_STATES = {"triggered", "not_triggered", "unknown"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def evaluate_disable_condition_policy(
    policy: list[dict[str, Any]],
    engine_context: dict[str, Any],
    operator_id: str,
) -> dict[str, Any]:
    """Evaluate a typed policy against one Engine snapshot; never trust model claims."""
    errors: list[str] = []
    if not _text(operator_id):
        return {"status": "error", "errors": ["operator_id is required"], "operator_allowed": False}
    if not isinstance(policy, list) or not policy:
        return {"status": "error", "errors": ["typed disable-condition policy is required"], "operator_allowed": False}
    if not isinstance(engine_context, dict) or engine_context.get("owner") != "Engine":
        return {"status": "error", "errors": ["condition context must be Engine-owned"], "operator_allowed": False}
    snapshot_id = engine_context.get("snapshot_id")
    if not _text(snapshot_id):
        return {"status": "error", "errors": ["Engine snapshot_id is required"], "operator_allowed": False}

    fact_rows = engine_context.get("engine_fact_registry")
    if not isinstance(fact_rows, list):
        return {"status": "error", "errors": ["Engine fact registry is required"], "operator_allowed": False}
    facts: dict[str, dict[str, Any]] = {}
    for row in fact_rows:
        if not isinstance(row, dict) or not _text(row.get("fact_id")) or row.get("fact_id") in facts:
            errors.append("Engine fact registry contains malformed or duplicate facts")
            continue
        if row.get("epistemic_status") not in ("observed", "unknown") or not _text(row.get("fact_type")):
            errors.append(f"Engine fact {row.get('fact_id')} lacks epistemic_status or fact_type")
            continue
        facts[row["fact_id"]] = row
    if errors:
        return {"status": "error", "errors": errors, "operator_allowed": False}

    assessments = engine_context.get("disable_condition_assessments")
    if not isinstance(assessments, list):
        return {"status": "error", "errors": ["Engine disable_condition_assessments are required"], "operator_allowed": False}
    by_id: dict[str, dict[str, Any]] = {}
    for row in assessments:
        if not isinstance(row, dict) or not _text(row.get("condition_id")) or row["condition_id"] in by_id:
            errors.append("Engine condition assessments contain malformed or duplicate condition_id")
            continue
        if row.get("snapshot_id") != snapshot_id:
            errors.append(f"condition assessment {row.get('condition_id')} belongs to another snapshot")
            continue
        by_id[row["condition_id"]] = row
    if errors:
        return {"status": "error", "errors": errors, "operator_allowed": False}

    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    blocked = False
    for index, item in enumerate(policy):
        if not isinstance(item, dict):
            errors.append(f"policy[{index}] must be an object")
            continue
        cid, kind = item.get("condition_id"), item.get("kind")
        if not _text(cid) or cid in seen:
            errors.append(f"policy[{index}] condition_id must be unique non-empty text")
            continue
        seen.add(cid)
        if kind not in KINDS:
            errors.append(f"{cid} has unsupported condition kind")
            continue

        if kind == "action_invariant":
            if not _text(item.get("constraint")) or item.get("overridable") is not False or not _text(item.get("enforcement_scope")):
                errors.append(f"{cid} action_invariant must have a constraint and overridable=false")
                continue
            results.append({"condition_id": cid, "kind": kind, "status": "always_enforced",
                            "constraint": item["constraint"]})
            continue

        assessment = by_id.get(cid)
        if assessment is None:
            results.append({"condition_id": cid, "kind": kind, "status": "unknown"})
            blocked = True
            continue
        basis_ids = assessment.get("basis_fact_ids")
        if not isinstance(basis_ids, list) or not basis_ids or any(fid not in facts for fid in basis_ids):
            results.append({"condition_id": cid, "kind": kind, "status": "unsupported_evidence"})
            blocked = True
            continue
        expected_types = item.get("required_fact_types")
        if not isinstance(expected_types, list) or not expected_types or any(not _text(x) for x in expected_types):
            errors.append(f"{cid} requires explicit required_fact_types")
            continue
        basis = [facts[fid] for fid in basis_ids]
        if any(f.get("epistemic_status") != "observed" for f in basis):
            results.append({"condition_id": cid, "kind": kind, "status": "unknown"})
            blocked = True
            continue
        if not set(expected_types).issubset({f.get("fact_type") for f in basis}):
            results.append({"condition_id": cid, "kind": kind, "status": "wrong_fact_type"})
            blocked = True
            continue

        if kind == "case_predicate":
            state = assessment.get("status")
            if state not in CASE_STATES:
                results.append({"condition_id": cid, "kind": kind, "status": "unknown"})
                blocked = True
            elif state == "triggered":
                results.append({"condition_id": cid, "kind": kind, "status": "triggered"})
                blocked = True
            elif state == "unknown":
                results.append({"condition_id": cid, "kind": kind, "status": "unknown"})
                blocked = True
            else:
                results.append({"condition_id": cid, "kind": kind, "status": "not_triggered"})
        else:
            state = assessment.get("status")
            if state != "pass":
                results.append({"condition_id": cid, "kind": kind, "status": "not_passed"})
                blocked = True
            else:
                results.append({"condition_id": cid, "kind": kind, "status": "pass"})

    if errors:
        return {"status": "error", "errors": errors, "operator_allowed": False, "results": results}
    return {
        "status": "blocked" if blocked else "evaluated",
        "snapshot_id": snapshot_id,
        "operator_id": operator_id,
        "operator_allowed": not blocked,
        "results": results,
        "non_overridable_constraints": [r["constraint"] for r in results if r["kind"] == "action_invariant"],
        "note": "This evaluator validates typed evidence binding, not the physical truth of Engine assessments."
    }
