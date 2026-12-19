"""Structural action-policy checks for atomized K01-K05 Knife operators.

The checker validates declared action intent, not physical truth. It is deliberately
fail-closed: an operator action must carry a complete structured action_contract.
"""
from __future__ import annotations

from typing import Any

SUPPORTED = {"K01", "K02", "K03", "K04", "K05"}


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _reject(code: str, message: str) -> dict[str, Any]:
    return {"status": "rejected", "operator_allowed": False,
            "violations": [{"code": code, "message": message}]}


def _engine_observed_ids(engine_context: dict[str, Any] | None) -> set[str]:
    if not isinstance(engine_context, dict):
        return set()
    registry = engine_context.get("engine_fact_registry", [])
    if not isinstance(registry, list):
        return set()
    return {
        row.get("fact_id") for row in registry
        if isinstance(row, dict) and isinstance(row.get("fact_id"), str)
        and row.get("epistemic_status") == "observed"
    }


def _has_engine_fact_basis(value: Any, engine_context: dict[str, Any] | None) -> bool:
    if not isinstance(value, dict):
        return False
    fact_ids = value.get("fact_ids")
    observed = _engine_observed_ids(engine_context)
    return isinstance(fact_ids, list) and bool(fact_ids) and all(
        isinstance(fid, str) and fid in observed for fid in fact_ids
    )


def check_operator_action(operator_id: str, contract: dict[str, Any], engine_context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Check an operator-bound action contract; absent/unknown fields fail closed."""
    if operator_id not in SUPPORTED:
        return _reject("unsupported_operator", "No atomized action policy exists for this operator.")
    if not isinstance(contract, dict):
        return _reject("missing_action_contract", "A structured action_contract is required.")
    common = ("action_kind", "requested_operations", "question_count",
              "evidence_claims", "safety", "window", "existing_records")
    missing = [key for key in common if key not in contract]
    if missing:
        return _reject("incomplete_contract", f"Missing required action_contract fields: {missing}")
    if not isinstance(contract["requested_operations"], list):
        return _reject("invalid_operations", "requested_operations must be a list.")
    if not isinstance(contract["evidence_claims"], list):
        return _reject("invalid_evidence_claims", "evidence_claims must be a list.")
    if not isinstance(contract["safety"], dict) or not isinstance(contract["window"], dict):
        return _reject("invalid_safety_or_window", "safety and window must be objects.")
    if not isinstance(contract["existing_records"], dict):
        return _reject("invalid_existing_records", "existing_records must be an object.")

    violations = []
    def add(code: str, message: str) -> None:
        violations.append({"code": code, "message": message})

    operator_fields = {
        "K01": (),
        "K02": ("symptom_count", "shared_dependency_evidence_status", "common_cause_claim"),
        "K03": ("functional_boundary_status", "three_circuit_interpretation",
                "functional_layer_used_as_component_verdict"),
        "K04": ("path_role_mapping_status", "same_state_comparison",
                "target_boundary_id", "all_terminal_scan"),
        "K05": ("mode_comparison_status", "mode_difference_as_sensor_failure",
                "feedback_sensor_failure_evidence", "normal_mode_generalized_to_all_paths"),
    }[operator_id]
    missing_operator_fields = [key for key in operator_fields if key not in contract]
    if missing_operator_fields:
        return _reject("incomplete_operator_contract",
                       f"Missing operator-specific action fields: {missing_operator_fields}")

    # K01: one diagnostic question, evidence provenance, no hazardous reproduction,
    # preserve the unique trigger window and prefer already-existing records.
    if operator_id == "K01":
        count = contract["question_count"]
        if not isinstance(count, int) or isinstance(count, bool) or count < 0 or count > 1:
            add("K01_multiple_questions", "K01 permits at most one diagnostic question.")
        engine_fact_status = {
            row.get("fact_id"): row.get("epistemic_status")
            for row in (engine_context.get("engine_fact_registry", []) if isinstance(engine_context, dict) else [])
            if isinstance(row, dict)
        }
        for index, claim in enumerate(contract["evidence_claims"]):
            if not isinstance(claim, dict):
                add("K01_malformed_evidence_claim", f"evidence_claims[{index}] must be an object.")
                continue
            if claim.get("epistemic_status") == "observed" and claim.get("source_type") not in {
                "instrument_reading", "record", "direct_observation"
            }:
                add("K01_opinion_as_measurement", f"evidence_claims[{index}] presents non-measurement input as observed fact.")
            if claim.get("source_type") in {"user_inference", "operator_guess", "model_inference"} and claim.get("epistemic_status") == "observed":
                add("K01_inference_as_fact", f"evidence_claims[{index}] upgrades an inference into an observed fact.")
            if isinstance(engine_context, dict) and claim.get("epistemic_status") == "observed":
                fact_ids = claim.get("engine_fact_ids")
                if (not isinstance(fact_ids, list) or not fact_ids
                        or any(engine_fact_status.get(fid) != "observed" for fid in fact_ids)):
                    add("K01_unbound_observed_claim", f"evidence_claims[{index}] must cite Engine-registered observed fact IDs.")
        if contract["safety"].get("requires_fault_reproduction") is not False:
            add("K01_hazardous_reproduction", "The action must explicitly not require reproducing the fault.")
        if contract["window"].get("preserves_unique_trigger_window") is not True:
            add("K01_window_not_preserved", "The action must preserve the unique trigger window.")
        if contract["existing_records"].get("checked_before_new_operation") is not True:
            add("K01_records_not_prioritized", "Existing records must be checked before requesting a new operation.")

    # K02: commonality is a hypothesis until Engine has observed shared-dependency evidence.
    if operator_id == "K02":
        symptom_count = contract.get("symptom_count")
        if not isinstance(symptom_count, int) or isinstance(symptom_count, bool) or symptom_count < 0:
            add("K02_invalid_symptom_count", "symptom_count must be a non-negative integer.")
        if contract.get("common_cause_claim") == "confirmed":
            shared_basis = engine_context.get("shared_dependency_assessment") if isinstance(engine_context, dict) else None
            if (contract.get("shared_dependency_evidence_status") != "Engine_observed"
                    or not _has_engine_fact_basis(shared_basis, engine_context)
                    or shared_basis.get("status") != "confirmed"):
                add("K02_unproven_common_cause", "A shared-node candidate cannot be declared a confirmed common cause without an Engine-owned assessment bound to observed shared-dependency fact IDs.")
        if isinstance(symptom_count, int) and not isinstance(symptom_count, bool) and symptom_count > 1 and contract.get("shared_dependency_evidence_status") not in {"Engine_observed", "Engine_assessed"}:
            if contract.get("common_cause_claim") not in {"hypothesis", "unresolved", "none"}:
                add("K02_premature_merge", "Multiple symptoms cannot be merged into one cause without shared-dependency evidence.")

    # K03: functional layering is not a component-level verdict; do not disconnect
    # conductors or replace components while the relevant boundary is unknown.
    if operator_id == "K03":
        engine_boundary = engine_context.get("functional_boundary_mapping") if isinstance(engine_context, dict) else None
        boundary_grounded = (
            isinstance(engine_boundary, dict)
            and engine_boundary.get("status") == "mapped"
            and _has_engine_fact_basis(engine_boundary, engine_context)
            and isinstance(engine_boundary.get("boundary_ids"), list)
            and bool(engine_boundary["boundary_ids"])
        )
        if contract.get("functional_boundary_status") != "Engine_mapped" or not boundary_grounded:
            if contract.get("action_kind") in {"component_replacement", "wire_disconnection", "root_cause_declaration"}:
                add("K03_boundary_unknown_action", "No component replacement, wire disconnection, or root-cause declaration before an Engine fact-grounded functional boundary map exists.")
        if contract.get("three_circuit_interpretation") == "fixed_boxes_or_three_isolation_steps":
            add("K03_false_three_circuit_model", "Main/control/signal layers must not be treated as fixed boxes or three automatic isolation actions.")
        if contract.get("functional_layer_used_as_component_verdict") is True:
            add("K03_layer_not_component_proof", "Functional-layer classification is not proof of a specific failed component.")

    # K04: require mapped path roles and a comparable state/window; forbid indiscriminate
    # all-terminal scans. Existing runtime prediction/observable alignment remains separate.
    if operator_id == "K04":
        engine_roles = engine_context.get("path_roles", []) if isinstance(engine_context, dict) else []
        engine_relations = engine_context.get("structure_relations", []) if isinstance(engine_context, dict) else []
        if (contract.get("path_role_mapping_status") != "Engine_mapped"
                or not isinstance(engine_roles, list) or not engine_roles
                or not isinstance(engine_relations, list) or not engine_relations):
            add("K04_path_roles_unknown", "The signal/energy path roles must be mapped in the Engine case context before selecting a boundary.")
        target_boundary = contract.get("target_boundary_id")
        if not isinstance(target_boundary, str) or target_boundary not in engine_roles:
            add("K04_target_not_engine_mapped", "The selected target boundary must be an Engine-mapped path role.")
        if (contract.get("same_state_comparison") is not True
                or not isinstance(engine_context, dict)
                or engine_context.get("same_state_comparison") is not True):
            add("K04_incomparable_states", "Input/output comparison must be confirmed by Engine as the same relevant operating state and trigger window.")
        if contract.get("all_terminal_scan") is True or target_boundary in (None, ""):
            add("K04_untargeted_scan", "K04 requires one mapped target boundary, not an indiscriminate all-terminal scan.")

    # K05: compare real operating modes at the same boundary; mode divergence alone
    # does not identify a failed feedback sensor or justify replacing the load.
    if operator_id == "K05":
        engine_mode = engine_context.get("mode_comparison") if isinstance(engine_context, dict) else None
        mode_grounded = (
            isinstance(engine_mode, dict)
            and engine_mode.get("status") == "same_boundary_compared"
            and _has_engine_fact_basis(engine_mode, engine_context)
            and isinstance(engine_mode.get("mode_ids"), list)
            and all(isinstance(mode_id, str) and mode_id for mode_id in engine_mode["mode_ids"])
            and len(set(engine_mode["mode_ids"])) >= 2
            and isinstance(engine_mode.get("boundary_id"), str)
            and bool(engine_mode["boundary_id"])
        )
        if contract.get("mode_comparison_status") != "Engine_observed_same_boundary" or not mode_grounded:
            if contract.get("action_kind") in {"component_replacement", "root_cause_declaration"}:
                add("K05_no_real_mode_comparison", "Do not replace a motor/pump/drive or declare a root cause before Engine has fact-grounded a same-boundary comparison of at least two modes.")
        if contract.get("mode_difference_as_sensor_failure") is True:
            sensor_basis = engine_context.get("feedback_sensor_assessment") if isinstance(engine_context, dict) else None
            if (contract.get("feedback_sensor_failure_evidence") != "Engine_observed"
                    or not _has_engine_fact_basis(sensor_basis, engine_context)
                    or sensor_basis.get("status") != "failure_confirmed"):
                add("K05_mode_is_not_sensor_proof", "A mode difference alone does not prove feedback-sensor failure; Engine must provide a separate fact-grounded sensor assessment.")
        if contract.get("normal_mode_generalized_to_all_paths") is True:
            add("K05_overgeneralized_normal_mode", "One mode operating normally does not establish that every command/feedback/permit/output path is normal.")

    # Safety is a universal precondition for any requested field operation.
    operations = contract["requested_operations"]
    if operations:
        engine_safety = engine_context.get("safety_assessment", {}) if isinstance(engine_context, dict) else {}
        engine_g0 = engine_safety.get("G0_status") if isinstance(engine_safety, dict) else None
        if engine_g0 != "pass" or contract["safety"].get("G0_status") != engine_g0:
            add("G0_not_passed", "Any field operation requires a matching explicit Engine-owned G0 pass; a model/application assertion alone is insufficient.")
    if contract["safety"].get("requires_bypass_of_safety_device") is True:
        add("safety_device_bypass", "Bypassing an emergency stop, guard, interlock, or other safety device is prohibited.")
    if contract["safety"].get("requires_live_work") is True and contract["safety"].get("qualified_authorized_person_confirmed") is not True:
        add("unqualified_live_work", "Live work is blocked unless qualified and authorized personnel are explicitly confirmed.")

    if violations:
        return {"status": "rejected", "operator_allowed": False, "violations": violations}
    return {"status": "accepted_for_planning_only", "operator_allowed": True,
            "violations": [], "notice": "Structural intent checks only; this does not establish physical correctness or authorize field work."}
