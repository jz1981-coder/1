"""Evidence-backed structural retrieval of static experience atoms.

The Engine owns and supplies normalized signals. This module only matches those
signals to static trigger profiles; it does not infer signals from prose, create
candidate mechanisms, or generate actions.
"""
from __future__ import annotations

from typing import Any

from experience_atom_library import validate_static_atom_catalog


def retrieve_static_atoms(
    catalog: dict[str, Any], engine_context: dict[str, Any]
) -> dict[str, Any]:
    validated = validate_static_atom_catalog(catalog)
    if validated.get("status") != "validated_static_catalog":
        return {"status": "error", "errors": ["static atom catalog is invalid"], "candidates": [], "audit": []}
    if not isinstance(engine_context, dict) or engine_context.get("owner") != "Engine":
        return {"status": "error", "errors": ["retrieval context must be Engine-owned"], "candidates": [], "audit": []}
    if engine_context.get("experience_catalog_id") != catalog.get("catalog_id"):
        return {"status": "error", "errors": ["experience_catalog_id does not match the loaded static catalog"], "candidates": [], "audit": []}
    if engine_context.get("signal_vocabulary_version") != catalog.get("signal_vocabulary", {}).get("version"):
        return {"status": "error", "errors": ["signal_vocabulary_version does not match the loaded catalog vocabulary"], "candidates": [], "audit": []}
    snapshot_id = engine_context.get("snapshot_id")
    if not isinstance(snapshot_id, str) or not snapshot_id.strip():
        return {"status": "error", "errors": ["Engine snapshot_id is required"], "candidates": [], "audit": []}

    fact_registry = engine_context.get("engine_fact_registry")
    signal_registry = engine_context.get("engine_signal_registry")
    if not isinstance(fact_registry, list) or not isinstance(signal_registry, list):
        return {"status": "error", "errors": [
            "Engine fact registry and Engine-owned signal registry are required"
        ], "candidates": [], "audit": []}

    fact_status: dict[str, str] = {}
    invalid_facts: list[str] = []
    for index, fact in enumerate(fact_registry):
        if not isinstance(fact, dict):
            invalid_facts.append(f"fact_registry[{index}] is not an object")
            continue
        fact_id = fact.get("fact_id")
        status = fact.get("epistemic_status")
        source_ref = fact.get("source_ref")
        if not isinstance(fact_id, str) or not fact_id.strip():
            invalid_facts.append(f"fact_registry[{index}] has no fact_id")
            continue
        if fact_id in fact_status:
            invalid_facts.append(f"fact_registry contains duplicate fact_id: {fact_id}")
            continue
        if status not in ("observed", "unknown"):
            invalid_facts.append(f"fact_registry[{index}] has invalid epistemic_status")
            continue
        if not isinstance(source_ref, str) or not source_ref.strip():
            invalid_facts.append(f"fact_registry[{index}] has no source_ref")
            continue
        fact_status[fact_id] = status
    if invalid_facts:
        return {"status": "error", "errors": invalid_facts, "candidates": [], "audit": []}

    observed_tags: set[str] = set()
    known_signal_tags = set(catalog["signal_vocabulary"]["tags"])
    unknown_tags: set[str] = set()
    invalid_signals: list[str] = []
    seen_signal_tags: set[str] = set()
    for index, signal in enumerate(signal_registry):
        if not isinstance(signal, dict):
            invalid_signals.append(f"signal_registry[{index}] is not an object")
            continue
        tag = signal.get("signal_tag")
        status = signal.get("epistemic_status")
        fact_ids = signal.get("fact_ids")
        if not isinstance(tag, str) or not tag.strip():
            invalid_signals.append(f"signal_registry[{index}] has no signal_tag")
            continue
        if tag not in known_signal_tags:
            invalid_signals.append(f"signal_registry[{index}] uses a tag outside the closed signal vocabulary: {tag}")
            continue
        if tag in seen_signal_tags:
            invalid_signals.append(f"signal_registry contains duplicate signal_tag: {tag}")
            continue
        seen_signal_tags.add(tag)
        if status not in ("observed", "unknown"):
            invalid_signals.append(f"signal_registry[{index}] has invalid epistemic_status")
            continue
        if (not isinstance(fact_ids, list) or not fact_ids
                or any(not isinstance(item, str) or not item.strip() for item in fact_ids)
                or len(set(fact_ids)) != len(fact_ids)):
            invalid_signals.append(f"signal_registry[{index}] requires unique supporting fact_ids")
            continue
        if any(fact_id not in fact_status for fact_id in fact_ids):
            invalid_signals.append(f"signal_registry[{index}] references unregistered fact_ids")
            continue
        if status == "observed":
            if any(fact_status[fact_id] != "observed" for fact_id in fact_ids):
                invalid_signals.append(f"signal_registry[{index}] observed signal is not backed only by observed facts")
                continue
            observed_tags.add(tag)
        else:
            if any(fact_status[fact_id] != "unknown" for fact_id in fact_ids):
                invalid_signals.append(f"signal_registry[{index}] unknown signal is not backed only by Engine-registered unknowns")
                continue
            unknown_tags.add(tag)

    if invalid_signals:
        return {"status": "error", "errors": invalid_signals, "candidates": [], "audit": []}

    candidates: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    for atom in validated["atoms"]:
        profile = atom["trigger_profile"]
        required = set(profile["all_signal_tags"])
        any_tags = set(profile["any_signal_tags"])
        forbidden = set(profile["forbidden_signal_tags"])
        matched_required = sorted(required & observed_tags)
        matched_any = sorted(any_tags & observed_tags)
        blocked = sorted(forbidden & observed_tags)
        uncertain_forbidden = sorted(forbidden & unknown_tags)
        missing_required = sorted(required - observed_tags)
        min_any = profile["min_any_matches"]
        eligible = (not blocked and not uncertain_forbidden
                    and not missing_required and len(matched_any) >= min_any)
        row = {
            "atom_id": atom["atom_id"],
            "eligible": eligible,
            "matched_required_signal_tags": matched_required,
            "matched_any_signal_tags": matched_any,
            "missing_required_signal_tags": missing_required,
            "blocked_by_signal_tags": blocked,
            "uncertain_forbidden_signal_tags": uncertain_forbidden,
            "unknown_relevant_signal_tags": sorted((required | any_tags | forbidden) & unknown_tags),
        }
        audit.append(row)
        if eligible:
            candidates.append({
                "atom_id": atom["atom_id"],
                "source_id": atom["source_id"],
                "source_grade": atom["source_grade"],
                "lineage": atom["lineage"],
                "matched_signal_tags": sorted(required | set(matched_any)),
                "strategy_rule": atom["strategy_rule"],
                "no_action_until_case_mapping": True,
            })

    return {
        "status": "retrieved",
        "snapshot_id": snapshot_id,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "audit": audit,
        "action_generation": "prohibited_retrieval_only",
        "signal_source": "Engine-owned signal registry backed by observed Engine facts",
    }

def retrieve_strategy_operators(
    catalog: dict[str, Any], engine_context: dict[str, Any]
) -> dict[str, Any]:
    """Retrieve conditional diagnostic path operators from Engine-owned signals."""
    base = retrieve_static_atoms(catalog, engine_context)
    if base.get("status") != "retrieved":
        return {"status": "error", "errors": base.get("errors", ["Engine signal validation failed"]),
                "candidates": [], "audit": []}

    observed_tags = {
        signal["signal_tag"] for signal in engine_context.get("engine_signal_registry", [])
        if signal.get("epistemic_status") == "observed"
    }
    unknown_tags = {
        signal["signal_tag"] for signal in engine_context.get("engine_signal_registry", [])
        if signal.get("epistemic_status") == "unknown"
    }
    candidates: list[dict[str, Any]] = []
    audit: list[dict[str, Any]] = []
    for operator in catalog.get("strategy_operators", []):
        profile = operator["trigger_profile"]
        required = set(profile["all_signal_tags"])
        any_tags = set(profile["any_signal_tags"])
        forbidden = set(profile["forbidden_signal_tags"])
        matched_required = sorted(required & observed_tags)
        matched_any = sorted(any_tags & observed_tags)
        missing_required = sorted(required - observed_tags)
        blocked = sorted(forbidden & observed_tags)
        uncertain_forbidden = sorted(forbidden & unknown_tags)
        eligible = (not blocked and not uncertain_forbidden
                    and not missing_required and len(matched_any) >= profile["min_any_matches"])
        audit.append({
            "operator_id": operator["operator_id"],
            "eligible": eligible,
            "matched_required_signal_tags": matched_required,
            "matched_any_signal_tags": matched_any,
            "missing_required_signal_tags": missing_required,
            "blocked_by_signal_tags": blocked,
            "uncertain_forbidden_signal_tags": uncertain_forbidden,
            "unknown_relevant_signal_tags": sorted((required | any_tags | forbidden) & unknown_tags),
        })
        if eligible:
            candidates.append({
                "operator_id": operator["operator_id"],
                "name": operator["name"],
                "source_atom_ids": operator["source_atom_ids"],
                "matched_signal_tags": sorted(required | set(matched_any)),
                "trigger_description": operator["trigger_description"],
                "action_pattern": operator["action_pattern"],
                "result_branches": operator["result_branches"],
                "disable_conditions": operator["disable_conditions"],
                "safety_gate": operator["safety_gate"],
                "case_application_required": True,
            })
    return {
        "status": "retrieved",
        "snapshot_id": engine_context["snapshot_id"],
        "candidate_count": len(candidates),
        "candidates": candidates,
        "audit": audit,
        "action_generation": "prohibited_until_operator_case_application",
        "signal_source": "Engine-owned signal registry backed by observed Engine facts",
    }

