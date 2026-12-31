"""Fail-closed completeness gate for Engine candidate finalization.

Offline contract validator only: validates submitted artifacts and references; it
cannot prove semantic work occurred or that referenced artifacts are authentic.
"""
from __future__ import annotations
from typing import Any, Iterable

# E0/E1 intake is represented by input_normalization. The remaining stages
# follow the Engine build order in 09 §13.2 / E6-E9. In particular, route
# accounting must not run before mechanism qualification, identity and
# formal registration; candidate-pool generation and state update are
# separate stages.
REQUIRED_BUILD_STEPS = (
    "input_normalization",
    "five_step_model_rebuild",
    "direction_scan_pass_1",
    "direction_scan_pass_2",
    "morphology_scan",
    "sg_scan",
    "structure_coverage",
    "stop_condition_review",
    "mechanism_claim_definition",
    "claim_admissibility",
    "mechanism_evidence_assessment",
    "identity_resolution",
    "formal_registration",
    "candidate_route_accounting",
    "candidate_pool_generation",
    "candidate_pool_state_update",
)
VALID_STATUSES = {"completed", "blocked", "not_triggered", "not_applicable",
                  "not_started", "in_progress", "unverified"}

def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _refs(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(_text(x) for x in value)

def validate_execution_completeness(manifest: Any, *,
        required_steps: Iterable[str] = REQUIRED_BUILD_STEPS) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest must be an object"]
    coverage = manifest.get("execution_coverage")
    if not isinstance(coverage, list):
        return ["execution_coverage must be a list"]
    required_order = tuple(required_steps)
    if len(required_order) != len(set(required_order)):
        errors.append("required_steps contains duplicate stage IDs")
    indexed: dict[str, dict[str, Any]] = {}
    observed_order: list[str] = []
    for i, item in enumerate(coverage):
        where = f"execution_coverage[{i}]"
        if not isinstance(item, dict):
            errors.append(f"{where} must be an object"); continue
        sid = item.get("step_id")
        if not _text(sid):
            errors.append(f"{where}.step_id missing"); continue
        if sid in indexed:
            errors.append(f"duplicate step_id: {sid}"); continue
        indexed[sid] = item
        if sid in required_order:
            observed_order.append(sid)
        status = item.get("status")
        if status not in VALID_STATUSES:
            errors.append(f"{sid}: invalid status"); continue
        if status == "completed":
            for field in ("rule_refs", "input_refs", "evidence_refs"):
                if not _refs(item.get(field)):
                    errors.append(f"{sid}: {field} must be non-empty")
            if not _text(item.get("output_ref")):
                errors.append(f"{sid}: output_ref missing")
        elif status == "not_triggered":
            if not _text(item.get("trigger_evaluation_ref")):
                errors.append(f"{sid}: trigger_evaluation_ref missing")
            if not _text(item.get("rationale")):
                errors.append(f"{sid}: not_triggered rationale missing")
            if not _refs(item.get("evidence_refs")):
                errors.append(f"{sid}: not_triggered evidence_refs missing")
        elif status == "not_applicable":
            if not _text(item.get("rule_ref")) or not _text(item.get("rationale")):
                errors.append(f"{sid}: not_applicable needs rule_ref and rationale")
        elif status == "blocked":
            if not _text(item.get("limitation")):
                errors.append(f"{sid}: blocked limitation missing")
        elif not _text(item.get("limitation")):
            errors.append(f"{sid}: incomplete status needs limitation")
    for step in required_order:
        if step not in indexed:
            errors.append(f"required step missing: {step}")
            continue
        status = indexed[step].get("status")
        allowed = ("completed", "not_triggered") if step in ("sg_scan", "morphology_scan") else ("completed",)
        if status not in allowed:
            errors.append(f"{step}: status {status!r} does not permit finalization")
    expected_present = [step for step in required_order if step in indexed]
    if observed_order != expected_present:
        errors.append(
            "required Engine stages are out of order: "
            + " -> ".join(observed_order)
        )
    first_pass = indexed.get("direction_scan_pass_1", {})
    if first_pass.get("status") == "completed":
        cards = first_pass.get("covered_card_ids")
        if not isinstance(cards, list) or len(cards) != 14 or len(set(cards)) != 14:
            errors.append("direction_scan_pass_1: must identify 14 distinct covered_card_ids")
    second_pass = indexed.get("direction_scan_pass_2", {})
    if second_pass.get("status") == "completed":
        candidates = second_pass.get("candidate_direction_ids")
        if not isinstance(candidates, list) or len(candidates) > 14 or len(candidates) != len(set(candidates)):
            errors.append("direction_scan_pass_2: candidate_direction_ids must be a unique list of at most 14 IDs")
        if not _text(second_pass.get("first_pass_output_ref")):
            errors.append("direction_scan_pass_2: first_pass_output_ref missing")
        if not _text(second_pass.get("scope_rationale")):
            errors.append("direction_scan_pass_2: scope_rationale missing")
    model = indexed.get("five_step_model_rebuild", {})
    if model.get("status") == "completed":
        expected = {"equipment_boundary", "energy_and_material_flow", "control_and_signal",
                    "mechanical_and_process_structure", "symptom_and_timeline"}
        if not isinstance(model.get("completed_substeps"), list) or set(model["completed_substeps"]) != expected:
            errors.append("five_step_model_rebuild: all five named substeps required")
        state_ids=model.get("state_ids")
        transition_ids=model.get("transition_ids")
        if (not isinstance(state_ids,list) or not state_ids
                or any(not _text(x) for x in state_ids)
                or len(state_ids)!=len(set(state_ids))):
            errors.append("five_step_model_rebuild: verified state_ids missing/invalid")
        if (not isinstance(transition_ids,list) or not transition_ids
                or any(not _text(x) for x in transition_ids)
                or len(transition_ids)!=len(set(transition_ids))):
            errors.append("five_step_model_rebuild: verified transition_ids missing/invalid")
        if not _text(model.get("input_fact_output_ref")):
            errors.append("five_step_model_rebuild: host input_fact_output_ref missing")
        digest=model.get("state_transition_model_digest")
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            errors.append("five_step_model_rebuild: state_transition_model_digest must be a host-derived SHA-256")
    structure = indexed.get("structure_coverage", {})
    if structure.get("status") == "completed":
        positions = structure.get("covered_positions")
        if not isinstance(positions, list) or len(positions) != 9 or len(set(positions)) != 9:
            errors.append("structure_coverage: nine distinct covered_positions required")
    claim_stage = indexed.get("mechanism_claim_definition", {})
    if claim_stage.get("status") == "completed":
        claim_ids = claim_stage.get("claim_ids")
        if not isinstance(claim_ids, list) or len(claim_ids) != len(set(claim_ids)) or any(not _text(x) for x in claim_ids):
            errors.append("mechanism_claim_definition: claim_ids must be a unique list of text IDs")
        elif not claim_ids and not _text(claim_stage.get("empty_reason")):
            errors.append("mechanism_claim_definition: empty claim list requires empty_reason")
    evidence_stage = indexed.get("mechanism_evidence_assessment", {})
    if evidence_stage.get("status") == "completed":
        assessed_ids = evidence_stage.get("assessed_claim_ids")
        if not isinstance(assessed_ids, list) or len(assessed_ids) != len(set(assessed_ids)) or any(not _text(x) for x in assessed_ids):
            errors.append("mechanism_evidence_assessment: assessed_claim_ids must be a unique list of text IDs")
        elif not assessed_ids and not _text(evidence_stage.get("empty_reason")):
            errors.append("mechanism_evidence_assessment: empty assessment list requires empty_reason")
        if not _text(evidence_stage.get("claim_definition_output_ref")):
            errors.append("mechanism_evidence_assessment: claim_definition_output_ref missing")
        defined_ids = claim_stage.get("claim_ids")
        if isinstance(defined_ids, list) and isinstance(assessed_ids, list) and set(defined_ids) != set(assessed_ids):
            errors.append("mechanism_evidence_assessment: must assess every and only defined claim")
    routes = manifest.get("candidate_route_accounting")
    if not isinstance(routes, list) or not routes:
        errors.append("candidate_route_accounting must be a non-empty list")
    else:
        seen = set()
        for i, route in enumerate(routes):
            if not isinstance(route, dict) or not _text(route.get("route_id")):
                errors.append(f"candidate_route_accounting[{i}]: route_id missing"); continue
            rid = route["route_id"]
            if rid in seen: errors.append(f"candidate route duplicated: {rid}")
            seen.add(rid)
            outcome = route.get("outcome")
            if outcome not in ("candidate_emitted", "ruled_out", "blocked"):
                errors.append(f"{rid}: invalid route outcome")
            if not _text(route.get("basis_ref")):
                errors.append(f"{rid}: basis_ref missing")
            if outcome == "ruled_out" and not _text(route.get("falsification_or_exclusion_ref")):
                errors.append(f"{rid}: ruled_out requires falsification_or_exclusion_ref")
            if outcome == "blocked":
                if not _text(route.get("limitation")): errors.append(f"{rid}: blocked requires limitation")
                errors.append(f"{rid}: blocked route prevents candidate finalization")
    pipeline = manifest.get("candidate_pipeline")
    if not isinstance(pipeline, dict) or pipeline.get("candidate_generation_status") != "completed":
        errors.append("candidate_generation_status must be completed")
    return errors

def validate_candidate_finalization(manifest: Any, candidate_payload: Any, *,
        required_steps: Iterable[str] = REQUIRED_BUILD_STEPS) -> list[str]:
    errors = validate_execution_completeness(manifest, required_steps=required_steps)
    if not isinstance(candidate_payload, dict):
        return errors + ["candidate_payload must be an object"]
    rows = candidate_payload.get("rows")
    if not isinstance(rows, list):
        return errors + ["candidate_payload.rows must be a list"]
    if not rows and not errors:
        if candidate_payload.get("candidate_count") != 0:
            errors.append("empty candidate set must declare candidate_count=0")
        if candidate_payload.get("sigma") != 0:
            errors.append("empty candidate set must declare sigma=0")
        if candidate_payload.get("empty_result_reason") not in (
            "all_routes_ruled_out", "no_candidate_meets_registration_criteria"):
            errors.append("empty candidate set needs a permitted empty_result_reason")
        if not _text(candidate_payload.get("finalization_evidence_ref")):
            errors.append("empty candidate set needs finalization_evidence_ref")
    return errors
