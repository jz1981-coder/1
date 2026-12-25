"""Knife reasoning kernel: turn diagnostic method into executable strategy operations.

This is a structural decision kernel, not a source of physical facts. The model must
supply a grounded functional path and predicted outcomes; this module rejects plans
that merely quote experience or rank a generic action list.
"""
from __future__ import annotations

from typing import Any

from method_execution_audit import validate_method_execution_trace
from knife_executor_contract import PHYSICAL_BACKTRACE_DIMENSIONS

MENTOR_OPERATORS = {
    "道电份子": "trace_path",
    "布衣说电气": "outside_in",
    "钱佬说实操": "reconstruct_from_field",
}


def _is_obj(value: Any) -> bool:
    return isinstance(value, dict)


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _survivors(branch: dict[str, Any], mechanism_ids: list[str]) -> int:
    effects = {
        item.get("mechanism_id"): item.get("interpretation")
        for item in branch.get("mechanism_effects", [])
        if _is_obj(item)
    }
    # Unresolved is deliberately retained; only Engine-declared conflict separates.
    return sum(effects.get(mid, "unresolved") != "conflicts" for mid in mechanism_ids)


def _effect_signature(branch: dict[str, Any], mechanism_ids: list[str]) -> tuple[str, ...]:
    """Preserve all three Engine interpretations; support is not the same as unresolved."""
    effects = {
        item.get("mechanism_id"): item.get("interpretation")
        for item in branch.get("mechanism_effects", [])
        if _is_obj(item)
    }
    return tuple(effects.get(mid, "unresolved") for mid in mechanism_ids)


def _request_metrics(request: dict[str, Any], mechanism_ids: list[str]) -> tuple[int, int, int, int, int, int]:
    branches = request.get("expected_outcomes", [])
    signatures = [_effect_signature(branch, mechanism_ids) for branch in branches]
    survivors = [sum(effect != "conflicts" for effect in signature) for signature in signatures]
    worst = max(survivors, default=len(mechanism_ids))
    # Distinct tri-state signatures preserve positive support, contradiction and
    # unresolved evidence separately. Collapsing support into "still alive" loses
    # information that can materially change the next diagnostic decision.
    distinct_outcome_signatures = len(set(signatures))
    profiles = {
        mid: tuple(signature[index] for signature in signatures)
        for index, mid in enumerate(mechanism_ids)
    }
    # Two mechanisms are separated when the predicted outcomes affect their
    # compatibility profiles differently, including supports vs unresolved.
    pairwise_separated = sum(
        profiles[left] != profiles[right]
        for index, left in enumerate(mechanism_ids)
        for right in mechanism_ids[index + 1:]
    )
    # A branch is discriminating when it differentiates mechanisms, even if it
    # supports one while leaving others unresolved and eliminates none.
    discriminating_branches = sum(len(set(signature)) > 1 for signature in signatures)
    total_survivors = sum(survivors)
    burden = request.get("burden_level", 3)
    intrusion = request.get("intrusion_level", 3)
    return (worst, -pairwise_separated, -distinct_outcome_signatures,
            -discriminating_branches, total_survivors, burden * 10 + intrusion)


def _method_derived(req: dict[str, Any]) -> bool:
    operator_id = req.get("strategy_operator_id")
    atom_id = req.get("experience_atom_id")
    application = req.get("operator_application")
    return bool(
        _is_text(operator_id) and _is_text(atom_id)
        and _is_obj(application)
        and application.get("operator_id") == operator_id
        and _is_text(application.get("action_realization"))
        and isinstance(application.get("matched_trigger_fact_ids"), list)
        and bool(application.get("matched_trigger_fact_ids"))
    )


def _observation_identity(req: dict[str, Any]) -> tuple[str, ...] | None:
    fields = ("target_unknown", "target_boundary", "measure", "instrument_or_source")
    values = [req.get(field) for field in fields]
    if not all(_is_text(value) for value in values):
        return None
    return tuple(values + [str(req.get("source_type", ""))])


def _validate_conditional_next_paths(requests: list[dict[str, Any]]) -> list[str]:
    """Reject nominally different outcomes that do not change the next diagnostic path."""
    errors = []
    for index, request in enumerate(requests):
        if not _is_obj(request):
            continue
        outcomes = request.get("expected_outcomes")
        if not isinstance(outcomes, list) or len(outcomes) < 2:
            errors.append(f"information_requests[{index}] requires at least two expected outcomes")
            continue
        next_paths = [
            outcome.get("next_path") if _is_obj(outcome) else None
            for outcome in outcomes
        ]
        if any(not _is_text(next_path) for next_path in next_paths):
            errors.append(f"information_requests[{index}] every expected outcome requires a concrete next_path")
        elif len(set(next_paths)) != len(next_paths):
            errors.append(f"information_requests[{index}] expected outcomes must route to distinct next_path values")
    return errors


def _physical_alignment_score(request: dict[str, Any], scan: dict[str, Any]) -> int:
    """Count independent, Engine-grounded physical reasons to inspect this request.

    This is a ranking signal, not a truth claim: only explicit request links in
    the validated physical scan contribute. Unknown assessments never score.
    """
    request_id = request.get("request_id")
    score = 0
    transition = scan.get("state_transition_assessment", {})
    if request_id in transition.get("candidate_request_ids", []):
        score += 1
    dynamic = scan.get("dynamic_dependency_assessment", {})
    if (dynamic.get("dependency_type") not in ("none_indicated", "unknown")
            and request_id in dynamic.get("candidate_request_ids", [])):
        score += 1
    first_boundary = scan.get("first_divergent_boundary_assessment", {})
    if request_id in first_boundary.get("candidate_request_ids", []):
        score += 1
    partition = scan.get("partition_test_assessment", {})
    if partition.get("partition_status") == "available" and request_id in partition.get("candidate_request_ids", []):
        score += 1
    load_path = scan.get("load_path_assessment", {})
    if request_id in load_path.get("candidate_request_ids", []):
        score += 1
    shared = scan.get("shared_resource_assessment", {})
    if (shared.get("status") == "identified"
            and request_id in shared.get("candidate_request_ids", [])):
        score += 1
    for row in scan.get("dimension_assessments", []):
        if (_is_obj(row) and row.get("status") == "relevant"
                and request_id in row.get("candidate_request_ids", [])):
            score += 1
    return score


def _ranking_metrics(request: dict[str, Any], mechanism_ids: list[str],
                     scan: dict[str, Any] | None) -> tuple[int, ...]:
    metrics = _request_metrics(request, mechanism_ids)
    if not _is_obj(scan):
        return metrics
    # Mechanism separation remains primary. Once diagnostic value is equal,
    # prefer the action independently tied to the observed transition, loaded
    # transfer interface and relevant physical dimensions before using burden
    # as the final tie-break.
    return metrics[:5] + (-_physical_alignment_score(request, scan), metrics[5])


def _adaptive_observation_plans(requests: list[dict[str, Any]], mechanism_ids: list[str],
                                scan: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Build conservative two-step plans without inventing joint Engine outcomes.

    The second request is routed only after a first-request branch leaves multiple
    mechanisms compatible. Both requests must preserve the same Engine-declared
    state and trigger window. No combined supports/conflicts are synthesized.
    """
    eligible = [req for req in requests
                if _method_derived(req)
                and req.get("availability") == "confirmed"
                and req.get("access_status") == "pass"
                and req.get("safety_status") == "pass"
                and all(_is_text(req.get(field)) for field in
                        ("state_window", "trigger_window", "work_state"))
                and isinstance(req.get("expected_outcomes"), list)
                and len(req["expected_outcomes"]) >= 2]
    plans = []
    for first in eligible:
        routes = []
        for branch in first["expected_outcomes"]:
            if not _is_obj(branch):
                continue
            effects = {row.get("mechanism_id"): row.get("interpretation")
                       for row in branch.get("mechanism_effects", []) if _is_obj(row)}
            survivors = [mid for mid in mechanism_ids if effects.get(mid, "unresolved") != "conflicts"]
            if len(survivors) <= 1:
                continue
            alternatives = []
            for second in eligible:
                if (second.get("request_id") == first.get("request_id")
                        or (first.get("action_id") and second.get("action_id") == first.get("action_id"))):
                    continue
                first_identity = _observation_identity(first)
                second_identity = _observation_identity(second)
                if first_identity is not None and first_identity == second_identity:
                    continue
                if any(second.get(field) != first.get(field)
                       for field in ("state_window", "trigger_window", "work_state")):
                    continue
                if _request_metrics(second, survivors)[1:4] == (0, 0, 0):
                    continue
                # Replan with the same physical grounding used for the first action.
                # Otherwise a branch-contingent next step could ignore the very
                # boundary/partition/load evidence that made the strategy physical.
                alternatives.append((_ranking_metrics(second, survivors, scan),
                                     str(second.get("request_id")), second))
            if not alternatives:
                continue
            _, _, chosen = min(alternatives, key=lambda row: (row[0], row[1]))
            routes.append({
                "first_outcome": branch.get("outcome"),
                "compatible_mechanism_ids": survivors,
                "next_request_id": chosen.get("request_id"),
                "next_action_id": chosen.get("action_id"),
                "next_method_provenance": chosen.get("method_provenance", []),
                "reason": "First branch leaves multiple mechanisms; second request offers additional separation under the same Engine state and trigger window.",
            })
        if routes:
            plans.append({
                "plan_id": f"ADAPT-{first.get('request_id')}",
                "first_request_id": first.get("request_id"),
                "first_action_id": first.get("action_id"),
                "branch_routes": routes,
                "method_provenance": first.get("method_provenance", []),
                "notice": "Conditional plan only. Each step retains its own Engine-predicted outcomes; no joint outcome or causal effect is inferred.",
            })
    return plans




def evaluate_strategy(packet: dict[str, Any]) -> dict[str, Any]:
    """Fail-closed public selection gate.

    No strategy is ranked or selected unless the caller supplies both the
    method-execution trace and the fact-grounded physical-backtrace scan.
    Legacy packets remain available to internal ranking tests only; they are
    never accepted by this public decision entry point.
    """
    if not _is_obj(packet):
        return {"status": "error", "errors": ["strategy packet must be an object"]}
    if packet.get("strategy_protocol_version") != "method_execution_v2":
        return {"status": "rejected", "errors": [
            "selection blocked: strategy_protocol_version=method_execution_v2 is mandatory; legacy strategy packets cannot enter action selection"
        ]}
    if not _is_obj(packet.get("method_execution_trace")):
        return {"status": "rejected", "errors": [
            "method_execution_trace.schema_version must be method_execution_v2"
        ]}
    if not _is_obj(packet.get("physical_backtrace_scan")):
        return {"status": "rejected", "errors": [
            "physical_backtrace_scan is required for method_execution_v2"
        ]}
    result = _evaluate_strategy_core(packet)
    if result.get("status") == "selected":
        result["selection_gate"] = {
            "status": "passed",
            "method_execution_audited": True,
            "physical_backtrace_audited": True,
            "gate_version": "method_physical_selection_gate_v1",
        }
    return result


def _validate_physical_backtrace_scan(
    scan: dict[str, Any],
    mechanism_ids: list[str],
    fact_registry: list[dict[str, Any]],
    functional_path: dict[str, Any],
    requests: list[dict[str, Any]],
    protocol_required_checks: dict[str, list[dict[str, str]]] | None = None,
    functional_element_roles: list[dict[str, str]] | None = None,
) -> list[str]:
    """Require a fact-grounded physical backtrace and bind it to the proposed first action."""
    errors: list[str] = []
    if not _is_obj(scan):
        return ["physical_backtrace_scan is required for method_execution_v2"]

    assessments = scan.get("dimension_assessments")
    if not isinstance(assessments, list):
        return ["physical_backtrace_scan.dimension_assessments must be a list"]
    by_dimension = {}
    for index, row in enumerate(assessments):
        if not _is_obj(row) or not _is_text(row.get("dimension")):
            errors.append(f"physical_backtrace_scan.dimension_assessments[{index}] requires dimension")
            continue
        dimension = row["dimension"]
        if dimension in by_dimension:
            errors.append(f"duplicate physical backtrace dimension: {dimension}")
        by_dimension[dimension] = row
    expected_dimensions = set(PHYSICAL_BACKTRACE_DIMENSIONS)
    if set(by_dimension) != expected_dimensions:
        missing = sorted(expected_dimensions - set(by_dimension))
        extra = sorted(set(by_dimension) - expected_dimensions)
        if missing:
            errors.append(f"physical_backtrace_scan omitted dimensions: {missing}")
        if extra:
            errors.append(f"physical_backtrace_scan contains unknown dimensions: {extra}")

    fact_status = {
        row.get("fact_id"): row.get("epistemic_status")
        for row in fact_registry if _is_obj(row) and _is_text(row.get("fact_id"))
    }
    request_by_id = {
        row.get("request_id"): row for row in requests
        if _is_obj(row) and _is_text(row.get("request_id"))
    }
    relevant_dimensions = set()
    for dimension, row in by_dimension.items():
        status = row.get("status")
        if status not in ("relevant", "not_relevant", "unknown"):
            errors.append(f"physical backtrace dimension {dimension}: status must be relevant/not_relevant/unknown")
            continue
        if not _is_text(row.get("reason")):
            errors.append(f"physical backtrace dimension {dimension}: case-grounded reason is required")
        if status == "relevant":
            relevant_dimensions.add(dimension)
            basis_ids = row.get("basis_fact_ids")
            if not isinstance(basis_ids, list) or not basis_ids:
                errors.append(f"physical backtrace dimension {dimension}: relevant status requires Engine fact IDs")
            elif any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred") for fid in basis_ids):
                errors.append(f"physical backtrace dimension {dimension}: basis facts must resolve to Engine observed/inferred facts")
            for field in ("physical_relation", "observable", "field_check", "physical_boundary"):
                if not _is_text(row.get(field)):
                    errors.append(f"physical backtrace dimension {dimension}: relevant status requires {field}")
            candidate_request_ids = row.get("candidate_request_ids")
            if not isinstance(candidate_request_ids, list) or not candidate_request_ids:
                errors.append(f"physical backtrace dimension {dimension}: relevant status requires candidate_request_ids")
            else:
                for candidate_request_id in candidate_request_ids:
                    candidate_request = request_by_id.get(candidate_request_id)
                    if not candidate_request:
                        errors.append(f"physical backtrace dimension {dimension}: candidate request {candidate_request_id!r} does not exist")
                    elif candidate_request.get("target_boundary") != row.get("physical_boundary"):
                        errors.append(f"physical backtrace dimension {dimension}: candidate request target_boundary does not match physical_boundary")
            candidates = row.get("candidate_mechanism_ids")
            if not isinstance(candidates, list) or not candidates:
                errors.append(f"physical backtrace dimension {dimension}: relevant status requires candidate_mechanism_ids")
            elif any(mid not in mechanism_ids for mid in candidates):
                errors.append(f"physical backtrace dimension {dimension}: references a mechanism outside the Engine snapshot")
        elif status in ("not_relevant", "unknown"):
            candidates = row.get("candidate_mechanism_ids", [])
            if candidates not in ([], None) and (
                not isinstance(candidates, list) or any(mid not in mechanism_ids for mid in candidates)
            ):
                errors.append(f"physical backtrace dimension {dimension}: invalid candidate_mechanism_ids")

    if not relevant_dimensions:
        errors.append("physical_backtrace_scan must identify at least one relevant physical dimension")

    # A functional chain alone is not enough: require explicit failure phase and
    # force/energy transfer interface so the model cannot skip transition/holding
    # failures or loaded mechanical connections.
    transition = scan.get("state_transition_assessment")
    if not _is_obj(transition):
        errors.append("physical_backtrace_scan.state_transition_assessment is required")
    else:
        if transition.get("failure_phase") not in (
            "fails_to_start", "during_motion", "fails_to_reach_end_position",
            "fails_to_hold_after_motion", "intermittent", "unknown"
        ):
            errors.append("state_transition_assessment.failure_phase is invalid")
        if not _is_text(transition.get("failure_observation")):
            errors.append("state_transition_assessment.failure_observation is required")
        basis = transition.get("basis_fact_ids")
        if not isinstance(basis, list) or not basis or any(
            not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred")
            for fid in basis
        ):
            errors.append("state_transition_assessment.basis_fact_ids must reference Engine observed/inferred facts")
        candidate_ids = transition.get("candidate_request_ids")
        if not isinstance(candidate_ids, list) or not candidate_ids or any(
            request_id not in request_by_id for request_id in candidate_ids
        ):
            errors.append("state_transition_assessment.candidate_request_ids must reference real information requests")

    load_path = scan.get("load_path_assessment")
    if not _is_obj(load_path):
        errors.append("physical_backtrace_scan.load_path_assessment is required")
    else:
        for field in ("energy_or_force_type", "transfer_interface", "load_condition", "why_interface_can_fail"):
            if not _is_text(load_path.get(field)):
                errors.append(f"load_path_assessment.{field} is required")
        candidate_ids = load_path.get("candidate_request_ids")
        if not isinstance(candidate_ids, list) or not candidate_ids:
            errors.append("load_path_assessment.candidate_request_ids is required")
        else:
            for request_id in candidate_ids:
                candidate_request = request_by_id.get(request_id)
                if not candidate_request:
                    errors.append(f"load_path_assessment references unknown request {request_id!r}")
                elif candidate_request.get("target_boundary") != load_path.get("transfer_interface"):
                    errors.append("load_path_assessment candidate request must target the declared transfer_interface")

    energy = scan.get("energy_medium_assessment")
    if not _is_obj(energy):
        errors.append("physical_backtrace_scan.energy_medium_assessment is required")
    else:
        energy_status = energy.get("status")
        if energy_status not in ("known", "unknown"):
            errors.append("energy_medium_assessment.status must be known or unknown")
        if not _is_text(energy.get("reason")):
            errors.append("energy_medium_assessment.reason is required")
        basis = energy.get("basis_fact_ids")
        if (not isinstance(basis, list) or not basis
                or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                       for fid in basis)):
            errors.append("energy_medium_assessment.basis_fact_ids must reference Engine facts")
        allowed_media = {
            "electrical", "electrical_signal", "hydraulic_oil", "lubricant_oil",
            "coolant", "cutting_fluid", "process_water", "process_liquid", "pneumatic_air", "vacuum", "mechanical",
            "gravity", "thermal", "refrigerant", "mixed", "unknown",
        }
        medium = energy.get("medium")
        if medium not in allowed_media:
            errors.append("energy_medium_assessment.medium is invalid")
        if _is_obj(load_path):
            if load_path.get("energy_medium") != medium:
                errors.append("load_path_assessment.energy_medium must match energy_medium_assessment.medium")
        if energy_status == "known":
            if medium in ("unknown", None):
                errors.append("known energy medium cannot be unknown")
            for field in ("source_node", "transfer_path", "target_node"):
                if not _is_text(energy.get(field)):
                    errors.append(f"energy_medium_assessment.{field} is required when medium is known")
            if energy.get("candidate_request_ids", []) not in ([], None):
                errors.append("known energy medium does not need unresolved-medium candidate requests")
        elif energy_status == "unknown":
            if medium != "unknown":
                errors.append("unknown energy-medium assessment must use medium=unknown")
            for field in ("target_unknown", "target_boundary"):
                if not _is_text(energy.get(field)):
                    errors.append(f"unknown energy-medium assessment requires {field}")
            candidate_ids = energy.get("candidate_request_ids")
            if not isinstance(candidate_ids, list) or not candidate_ids:
                errors.append("unknown energy-medium assessment requires candidate_request_ids")
            else:
                for request_id in candidate_ids:
                    request = request_by_id.get(request_id)
                    if (not request or request.get("target_unknown") != energy.get("target_unknown")
                            or request.get("target_boundary") != energy.get("target_boundary")):
                        errors.append("energy-medium mapping request must target the declared unknown and physical boundary")
            mapping = scan.get("selected_action_mapping", {})
            selected_id = mapping.get("request_id") if _is_obj(mapping) else None
            if not isinstance(candidate_ids, list) or selected_id not in candidate_ids:
                errors.append("unknown energy medium must be resolved by the first mapped diagnostic action")

        fluid_media = {
            "hydraulic_oil", "lubricant_oil", "coolant", "cutting_fluid",
            "process_water", "process_liquid", "pneumatic_air", "refrigerant", "mixed",
        }
        if medium in fluid_media:
            condition = energy.get("medium_condition_assessment")
            if not _is_obj(condition):
                errors.append("fluid energy medium requires medium_condition_assessment")
            else:
                condition_status = condition.get("status")
                if condition_status not in ("verified_normal", "suspect", "unknown"):
                    errors.append("medium_condition_assessment.status must be verified_normal/suspect/unknown")
                if not _is_text(condition.get("reason")):
                    errors.append("medium_condition_assessment.reason is required")
                condition_basis = condition.get("basis_fact_ids")
                if (not isinstance(condition_basis, list) or not condition_basis
                        or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                               for fid in condition_basis)):
                    errors.append("medium_condition_assessment.basis_fact_ids must reference Engine facts")
                variables = condition.get("variables_considered")
                allowed_variables = {
                    "identity", "viscosity_or_consistency", "contamination_or_sludge",
                    "water_or_air_ingress", "foaming_or_oil_carryover", "temperature",
                    "filterability", "moisture_or_condensate", "water_quality",
                    "mineral_content", "scale_or_deposit", "water_flow_rate", "fluid_level",
                    "specific_gravity_or_conductivity", "level_sensor_wetting",
                    "refrigerant_charge_and_leakage", "refrigerant_pressure_temperature",
                    "hot_gas_bypass_state", "control_air_source_identity",
                    "process_air_source_identity", "drying_agent_regeneration",
                    "source_takeoff_point",
                }
                if (not isinstance(variables, list) or not variables
                        or any(value not in allowed_variables for value in variables)):
                    errors.append("medium_condition_assessment.variables_considered must list valid fluid-condition variables")
                if condition_status == "verified_normal":
                    if any(fact_status.get(fid) != "observed" for fid in condition_basis):
                        errors.append("verified_normal medium condition requires observed Engine facts")
                    if condition.get("candidate_request_ids", []) not in ([], None):
                        errors.append("verified_normal medium condition cannot claim unresolved condition requests")
                else:
                    for field in ("target_unknown", "target_boundary"):
                        if not _is_text(condition.get(field)):
                            errors.append(f"unverified medium condition requires {field}")
                    condition_requests = condition.get("candidate_request_ids")
                    if not isinstance(condition_requests, list) or not condition_requests:
                        errors.append("unverified medium condition requires candidate_request_ids")
                    else:
                        for request_id in condition_requests:
                            request = request_by_id.get(request_id)
                            if (not request or request.get("target_unknown") != condition.get("target_unknown")
                                    or request.get("target_boundary") != condition.get("target_boundary")):
                                errors.append("medium-condition request must target the declared unknown and physical boundary")

        components = energy.get("medium_components")
        if medium == "mixed" and (not isinstance(components, list) or len(components) < 2):
            errors.append("mixed energy medium requires at least two separately mapped medium_components")
        if components is not None:
            if not isinstance(components, list) or len(components) < 2:
                errors.append("medium_components must contain at least two distinct physical medium/source paths")
            else:
                component_ids = []
                allowed_component_roles = {
                    "process_supply", "control_actuation", "refrigeration_loop",
                    "lubrication", "cooling", "other",
                }
                component_media = {
                    "hydraulic_oil", "lubricant_oil", "coolant", "cutting_fluid",
                    "process_water", "process_liquid", "pneumatic_air", "refrigerant", "electrical", "electrical_signal",
                    "vacuum", "thermal", "mechanical",
                }
                for index, component in enumerate(components):
                    if not _is_obj(component):
                        errors.append(f"medium_components[{index}] must be an object")
                        continue
                    component_id = component.get("component_id")
                    if not _is_text(component_id) or component_id in component_ids:
                        errors.append("medium component IDs must be nonempty and unique")
                    else:
                        component_ids.append(component_id)
                    if component.get("role") not in allowed_component_roles:
                        errors.append(f"medium component {component_id!r} has invalid role")
                    if component.get("medium") not in component_media:
                        errors.append(f"medium component {component_id!r} has invalid medium")
                    for field in ("source_node", "transfer_path", "target_node"):
                        if not _is_text(component.get(field)):
                            errors.append(f"medium component {component_id!r} requires {field}")
                    condition = component.get("condition_assessment")
                    if not _is_obj(condition):
                        errors.append(f"medium component {component_id!r} requires condition_assessment")
                        continue
                    status = condition.get("status")
                    if status not in ("verified_normal", "suspect", "unknown"):
                        errors.append(f"medium component {component_id!r} condition status is invalid")
                    if not _is_text(condition.get("reason")):
                        errors.append(f"medium component {component_id!r} condition reason is required")
                    basis_ids = condition.get("basis_fact_ids")
                    if (not isinstance(basis_ids, list) or not basis_ids
                            or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                                   for fid in basis_ids)):
                        errors.append(f"medium component {component_id!r} condition basis must reference Engine facts")
                    variables = condition.get("variables_considered")
                    if not isinstance(variables, list) or not variables:
                        errors.append(f"medium component {component_id!r} requires variables_considered")
                    if status == "verified_normal":
                        if any(fact_status.get(fid) != "observed" for fid in basis_ids):
                            errors.append(f"medium component {component_id!r} verified_normal requires observed facts")
                        if condition.get("candidate_request_ids", []) not in ([], None):
                            errors.append(f"medium component {component_id!r} verified_normal cannot have unresolved requests")
                    else:
                        for field in ("target_unknown", "target_boundary"):
                            if not _is_text(condition.get(field)):
                                errors.append(f"medium component {component_id!r} unverified condition requires {field}")
                        request_ids = condition.get("candidate_request_ids")
                        if not isinstance(request_ids, list) or not request_ids:
                            errors.append(f"medium component {component_id!r} unverified condition requires candidate_request_ids")
                        elif any(
                            request_id not in request_by_id
                            or request_by_id[request_id].get("target_unknown") != condition.get("target_unknown")
                            or request_by_id[request_id].get("target_boundary") != condition.get("target_boundary")
                            for request_id in request_ids
                        ):
                            errors.append(f"medium component {component_id!r} condition request must target its own declared source/physical boundary")

    co_activated = scan.get("co_activated_branch_assessment")
    if not _is_obj(co_activated):
        errors.append("physical_backtrace_scan.co_activated_branch_assessment is required")
    else:
        co_status = co_activated.get("status")
        if co_status not in ("relevant", "not_indicated", "unknown"):
            errors.append("co_activated_branch_assessment.status must be relevant/not_indicated/unknown")
        if not _is_text(co_activated.get("reason")):
            errors.append("co_activated_branch_assessment.reason is required")
        co_basis = co_activated.get("basis_fact_ids")
        if (not isinstance(co_basis, list) or not co_basis
                or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                       for fid in co_basis)):
            errors.append("co_activated_branch_assessment.basis_fact_ids must reference Engine facts")
        branch_rows = co_activated.get("branch_inventory")
        if not isinstance(branch_rows, list):
            errors.append("co_activated_branch_assessment.branch_inventory must be a list")
            branch_rows = []
        branch_ids = []
        branch_roles = set()
        allowed_roles = {
            "load_or_actuator", "sensor_feedback", "pressure_flow_switch",
            "permissive_or_interlock", "control_output", "common_supply_or_return",
            "other_auxiliary", "command_source", "output_device",
            "physical_actuator", "feedback_sensor", "driven_load",
        }
        for index, row in enumerate(branch_rows):
            if not _is_obj(row):
                errors.append(f"co_activated_branch_assessment.branch_inventory[{index}] must be an object")
                continue
            branch_id = row.get("branch_id")
            role = row.get("branch_role")
            if not _is_text(branch_id) or branch_id in branch_ids:
                errors.append("co-activated branch IDs must be nonempty and unique")
            else:
                branch_ids.append(branch_id)
            if role not in allowed_roles:
                errors.append(f"co-activated branch {branch_id!r} has invalid branch_role")
            else:
                branch_roles.add(role)
            for field in ("activation_relation", "same_event_observable"):
                if not _is_text(row.get(field)):
                    errors.append(f"co-activated branch {branch_id!r} requires {field}")
        co_requests = co_activated.get("candidate_request_ids")
        if co_status == "relevant":
            if not _is_text(co_activated.get("trigger_event")):
                errors.append("relevant co-activated branch assessment requires trigger_event")
            if not branch_roles.intersection({"load_or_actuator", "driven_load"}) or not branch_roles.intersection({
                "sensor_feedback", "feedback_sensor", "pressure_flow_switch", "permissive_or_interlock",
                "control_output", "output_device", "command_source", "physical_actuator",
                "common_supply_or_return", "other_auxiliary",
            }):
                errors.append("relevant co-activated branch assessment must include a load and a distinct signal/auxiliary branch")
            if not isinstance(co_requests, list) or not co_requests:
                errors.append("relevant co-activated branch assessment requires candidate_request_ids")
            elif any(request_id not in request_by_id for request_id in co_requests):
                errors.append("co-activated branch assessment references an unknown request")
        elif co_status == "unknown":
            if not _is_text(co_activated.get("trigger_event")):
                errors.append("unknown co-activated branch assessment requires trigger_event")
            if not isinstance(co_requests, list) or not co_requests:
                errors.append("unknown co-activated branch assessment requires a branch-mapping request")
            elif any(request_id not in request_by_id for request_id in co_requests):
                errors.append("co-activated branch assessment references an unknown request")
        else:
            if branch_rows or co_requests not in ([], None):
                errors.append("not_indicated co-activated branch assessment cannot claim branch requests")

        if co_status in ("relevant", "unknown"):
            chain = co_activated.get("branch_chain_assessment")
            if not _is_obj(chain):
                errors.append("relevant/unknown co-activated branch assessment requires branch_chain_assessment")
            else:
                if not _is_text(chain.get("reason")):
                    errors.append("branch_chain_assessment.reason is required")
                role_map = {
                    "command_source": {"command_source"},
                    "output_device": {"output_device", "control_output"},
                    "physical_actuator": {"physical_actuator", "other_auxiliary"},
                    "feedback_sensor": {"feedback_sensor", "sensor_feedback", "pressure_flow_switch"},
                    "driven_load": {"driven_load", "load_or_actuator"},
                }
                roles = chain.get("roles")
                if not _is_obj(roles) or set(roles) != set(role_map):
                    errors.append("branch_chain_assessment.roles must explicitly cover command_source/output_device/physical_actuator/feedback_sensor/driven_load")
                else:
                    for role_name, allowed_branch_roles in role_map.items():
                        row = roles.get(role_name)
                        if not _is_obj(row):
                            errors.append(f"branch_chain_assessment.{role_name} must be an object")
                            continue
                        role_status = row.get("status")
                        if role_status not in ("present", "absent", "unknown"):
                            errors.append(f"branch_chain_assessment.{role_name}.status is invalid")
                        if not _is_text(row.get("reason")):
                            errors.append(f"branch_chain_assessment.{role_name}.reason is required")
                        branch_id = row.get("branch_id")
                        if role_status == "present":
                            if branch_id not in branch_ids:
                                errors.append(f"branch_chain_assessment.{role_name} must reference a listed branch_id")
                            else:
                                matching = next((item for item in branch_rows if _is_obj(item) and item.get("branch_id") == branch_id), None)
                                if not matching or matching.get("branch_role") not in allowed_branch_roles:
                                    errors.append(f"branch_chain_assessment.{role_name} branch role does not match branch_inventory")
                        elif branch_id not in (None, ""):
                            errors.append(f"branch_chain_assessment.{role_name} cannot claim branch_id when not present")
                        if role_status == "unknown" and (not isinstance(co_requests, list) or not co_requests):
                            errors.append(f"unknown branch_chain_assessment.{role_name} requires a candidate mapping request")

    protocol_review = scan.get("protocol_applicability_assessment")
    required_protocol_ids = {
        "servo_drive_supply_and_load", "servo_commissioning_and_replacement",
        "servo_brake_supply_and_release", "positioning_and_scale_configuration",
        "common_power_distribution", "nc_plc_boot_and_communication",
        "power_up_stuck_input_and_keyboard_matrix",
        "reference_point_recovery_after_parameter_restore",
        "software_version_semantics_compatibility", "airflow_and_exhaust_path",
        "pneumatic_cylinder_and_tool_release", "refrigeration_and_dryer_capacity",
        "door_safety_interlock_and_actuator", "tool_changer_sequence_and_position",
        "fluid_power_actuator", "pneumatic_clutch_brake_energy_to_motion",
        "servo_readiness_chain",
        "concurrent_motor_start_auxiliary_permissives",
        "reduced_voltage_starter_transition",
        "phase_sequence_rotation_and_coupling",
        "brake_and_contactor_release_physics",
        "ac_actuator_phase_shift_circuit",
        "vibration_induced_instrument_signal",
        "position_indexed_mechanical_load",
        "process_solids_ingress_and_startup_fouling",
        "pneumatic_electric_oscillation_actuator",
        "rotational_torque_transfer_and_feedback_direction",
        "dual_drive_independent_branch_and_torque_shaft_retention",
        "hydraulic_actuator_physical_obstruction",
        "cip_dilution_and_utility_interface_valve",
        "high_pressure_homogenizer_flow_and_plunger_integrity",
        "preheat_heat_exchanger_process_performance",
        "textile_periodic_defect_transmission_mapping",
        "twist_plate_travel_and_limit_switch",
        "vfd_keypad_stop_leakage_and_local_remote_control",
        "recurring_fault_environmental_ingress_and_base_seal",
        "hydraulic_press_pressure_decay_filter_and_level",
        "line_synchronization_mode_and_fieldbus_handshake",
        "machine_tool_gib_clearance_and_lubrication_delivery",
        "machine_tool_spindle_coolant_ingress_and_waterproofing",
        "hoisting_wire_rope_integrity_and_load_sharing",
        "multi_vehicle_obstacle_sensor_interference",
        "hydraulic_fluid_identity_viscosity_and_contamination",
        "electrohydraulic_valve_coil_voltage_drop_and_thermal",
        "chain_conveyor_key_and_station_actuator",
        "pneumatic_guide_cylinder_seal_and_pressure_retention",
        "multi_spindle_drill_belt_and_exhaust_flow",
        "cnc_axis_motor_screw_mechanical_isolation",
    }
    if not _is_obj(protocol_review):
        errors.append("physical_backtrace_scan.protocol_applicability_assessment is required")
    else:
        reviews = protocol_review.get("reviews")
        if not isinstance(reviews, list):
            errors.append("protocol_applicability_assessment.reviews must be a list")
        else:
            review_by_id = {}
            for index, row in enumerate(reviews):
                if not _is_obj(row) or row.get("protocol_id") not in required_protocol_ids:
                    errors.append(f"protocol applicability row {index} has an invalid protocol_id")
                    continue
                protocol_id = row["protocol_id"]
                if protocol_id in review_by_id:
                    errors.append(f"duplicate protocol applicability review: {protocol_id}")
                review_by_id[protocol_id] = row
            if set(review_by_id) != required_protocol_ids:
                errors.append("protocol applicability assessment must review every required reusable protocol exactly once")
            mapped_request_ids = set()
            for protocol_id, row in review_by_id.items():
                status = row.get("status")
                if status not in ("relevant", "not_indicated", "unknown"):
                    errors.append(f"protocol {protocol_id} status must be relevant/not_indicated/unknown")
                    continue
                if not _is_text(row.get("reason")):
                    errors.append(f"protocol {protocol_id} requires a case-grounded reason")
                basis_ids = row.get("basis_fact_ids")
                if (not isinstance(basis_ids, list) or not basis_ids
                        or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                               for fid in basis_ids)):
                    errors.append(f"protocol {protocol_id} requires Engine fact IDs")
                candidate_ids = row.get("candidate_request_ids", [])
                if status in ("relevant", "unknown"):
                    target_unknown = row.get("target_unknown")
                    target_boundary = row.get("target_boundary")
                    if not _is_text(target_unknown) or not _is_text(target_boundary):
                        errors.append(f"relevant/unknown protocol {protocol_id} requires target_unknown and target_boundary")
                    if not isinstance(candidate_ids, list) or not candidate_ids:
                        errors.append(f"relevant/unknown protocol {protocol_id} requires candidate_request_ids")
                    else:
                        mapped_request_ids.update(candidate_ids)
                        for request_id in candidate_ids:
                            request = request_by_id.get(request_id)
                            if (not request or request.get("target_unknown") != target_unknown
                                    or request.get("target_boundary") != target_boundary):
                                errors.append(f"protocol {protocol_id} request must target its declared unknown and physical boundary")
                elif candidate_ids not in ([], None):
                    errors.append(f"not_indicated protocol {protocol_id} cannot claim candidate requests")

            if protocol_required_checks is not None:
                if (not isinstance(protocol_required_checks, dict)
                        or set(protocol_required_checks) != required_protocol_ids):
                    errors.append("host protocol_required_checks must cover all required reusable protocol IDs exactly")
                else:
                    coverage_statuses = {
                        "covered_by_request", "deferred_to_later_round",
                        "not_applicable", "unavailable",
                    }
                    for protocol_id, row in review_by_id.items():
                        status = row.get("status")
                        coverage = row.get("required_check_coverage", [])
                        expected_rows = protocol_required_checks.get(protocol_id, [])
                        expected_check_ids = [
                            item.get("check_id") for item in expected_rows if _is_obj(item)
                        ]
                        if status == "not_indicated":
                            if coverage not in ([], None):
                                errors.append(
                                    f"not_indicated protocol {protocol_id} cannot claim required_check_coverage"
                                )
                            continue
                        if not isinstance(coverage, list):
                            errors.append(
                                f"relevant/unknown protocol {protocol_id} requires required_check_coverage list"
                            )
                            continue
                        actual_ids = [
                            item.get("check_id") for item in coverage if _is_obj(item)
                        ]
                        if (len(actual_ids) != len(expected_check_ids)
                                or set(actual_ids) != set(expected_check_ids)
                                or len(actual_ids) != len(set(actual_ids))):
                            errors.append(
                                f"protocol {protocol_id} required_check_coverage must classify every host check exactly once"
                            )
                        candidate_ids = row.get("candidate_request_ids", [])
                        actionable_count = 0
                        for item in coverage:
                            if not _is_obj(item):
                                errors.append(f"protocol {protocol_id} required_check_coverage rows must be objects")
                                continue
                            check_status = item.get("status")
                            if check_status not in coverage_statuses:
                                errors.append(
                                    f"protocol {protocol_id} check {item.get('check_id')} has invalid coverage status"
                                )
                                continue
                            reason = item.get("reason")
                            if not _is_text(reason):
                                errors.append(
                                    f"protocol {protocol_id} check {item.get('check_id')} requires a reason"
                                )
                            request_ids = item.get("request_ids", [])
                            expected_check = next(
                                (row.get("required_check") for row in expected_rows
                                 if _is_obj(row) and row.get("check_id") == item.get("check_id")),
                                None,
                            )
                            if check_status in ("covered_by_request", "deferred_to_later_round"):
                                if not isinstance(request_ids, list) or not request_ids:
                                    errors.append(
                                        f"protocol {protocol_id} check {item.get('check_id')} must cite request_ids"
                                    )
                                else:
                                    actionable_count += 1
                                    evidence = item.get("coverage_evidence")
                                    if not _is_text(evidence) or evidence != expected_check:
                                        errors.append(
                                            f"protocol {protocol_id} check {item.get('check_id')} coverage_evidence must exactly equal the host required_check text"
                                        )
                                    for request_id in request_ids:
                                        if request_id not in request_by_id or request_id not in candidate_ids:
                                            errors.append(
                                                f"protocol {protocol_id} check {item.get('check_id')} cites a request outside its candidate_request_ids"
                                            )
                                            continue
                                        request = request_by_id[request_id]
                                        request_text = " ".join(
                                            str(request.get(key, "")) for key in (
                                                "question", "action", "action_text", "target_unknown", "target_boundary"
                                            )
                                        )
                                        if _is_text(expected_check) and expected_check not in request_text:
                                            errors.append(
                                                f"protocol {protocol_id} check {item.get('check_id')} required_check text is absent from cited request {request_id}"
                                            )
                            else:
                                if request_ids not in ([], None):
                                    errors.append(
                                        f"protocol {protocol_id} check {item.get('check_id')} cannot cite requests when {check_status}"
                                    )
                                if item.get("coverage_evidence") not in ("", None):
                                    errors.append(
                                        f"protocol {protocol_id} check {item.get('check_id')} {check_status} cannot claim coverage_evidence"
                                    )
                                basis = item.get("basis_fact_ids")
                                if (not isinstance(basis, list) or not basis
                                        or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                                               for fid in basis)):
                                    errors.append(
                                        f"protocol {protocol_id} check {item.get('check_id')} {check_status} requires Engine basis_fact_ids"
                                    )
                        if status in ("relevant", "unknown") and expected_check_ids and actionable_count == 0:
                            errors.append(
                                f"relevant/unknown protocol {protocol_id} must cover or defer at least one required check"
                            )

            if mapped_request_ids:
                mapping = scan.get("selected_action_mapping", {})
                selected_id = mapping.get("request_id") if _is_obj(mapping) else None
                if selected_id not in mapped_request_ids:
                    errors.append("selected first action must map to at least one relevant/unknown reusable protocol")

    if protocol_required_checks is not None:
        priority = scan.get("first_action_priority")
        selected_mapping = scan.get("selected_action_mapping")
        if not _is_obj(priority):
            errors.append("first_action_priority object is required when host protocol checks are supplied")
        elif not _is_obj(selected_mapping):
            errors.append("first_action_priority requires selected_action_mapping")
        else:
            selected_request_id = selected_mapping.get("request_id")
            if priority.get("selected_request_id") != selected_request_id:
                errors.append("first_action_priority.selected_request_id must match selected_action_mapping.request_id")
            if selected_request_id not in request_by_id:
                errors.append("first_action_priority must select an existing information request")
            covered_ids = priority.get("covered_check_ids")
            if not isinstance(covered_ids, list) or len(covered_ids) != len(set(covered_ids)):
                errors.append("first_action_priority.covered_check_ids must be a unique list")
                covered_ids = []
            actual_first_checks = []
            for row in review_by_id.values():
                if row.get("status") not in ("relevant", "unknown"):
                    continue
                for coverage in row.get("required_check_coverage", []):
                    if (_is_obj(coverage)
                            and coverage.get("status") == "covered_by_request"
                            and selected_request_id in coverage.get("request_ids", [])):
                        actual_first_checks.append(coverage.get("check_id"))
            if set(covered_ids) != set(actual_first_checks):
                errors.append("first_action_priority.covered_check_ids must exactly match required checks covered by the selected first request")
            if any(row.get("status") in ("relevant", "unknown") for row in review_by_id.values()) and not actual_first_checks:
                errors.append("selected first action must directly cover at least one required check from a relevant/unknown protocol")
            separated = priority.get("separated_mechanism_ids")
            if (not isinstance(separated, list) or len(separated) != len(set(separated))
                    or any(mid not in mechanism_ids for mid in separated)):
                errors.append("first_action_priority.separated_mechanism_ids must be unique Engine mechanism IDs")
            elif len(mechanism_ids) >= 2 and len(separated) < 2:
                errors.append("first_action_priority must name at least two Engine mechanisms separated by the first action")
            if not _is_text(priority.get("priority_reason")):
                errors.append("first_action_priority.priority_reason is required")

    if functional_element_roles is not None:
        host_role_ids = [
            row.get("role_id") for row in functional_element_roles if _is_obj(row)
        ]
        if (len(host_role_ids) != len(functional_element_roles)
                or len(host_role_ids) != len(set(host_role_ids))
                or not host_role_ids):
            errors.append("host functional_element_roles must contain unique role_id values")
        else:
            inventory = scan.get("functional_element_inventory")
            if not isinstance(inventory, list):
                errors.append("physical_backtrace_scan.functional_element_inventory is required")
                inventory = []
            inventory_ids = [
                row.get("role_id") for row in inventory if _is_obj(row)
            ]
            if (len(inventory_ids) != len(host_role_ids)
                    or set(inventory_ids) != set(host_role_ids)
                    or len(inventory_ids) != len(set(inventory_ids))):
                errors.append("functional_element_inventory must classify every host role_id exactly once")
            role_by_id = {
                row.get("role_id"): row for row in inventory if _is_obj(row)
            }
            valid_statuses = {"observed", "unknown", "not_applicable"}
            unknown_roles = []
            for role_id, row in role_by_id.items():
                status = row.get("status")
                if status not in valid_statuses:
                    errors.append(f"functional element role {role_id} has invalid status")
                    continue
                if not _is_text(row.get("component_or_boundary")):
                    errors.append(f"functional element role {role_id} requires component_or_boundary")
                basis = row.get("basis_fact_ids")
                if (not isinstance(basis, list) or not basis
                        or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                               for fid in basis)):
                    errors.append(f"functional element role {role_id} requires valid Engine basis_fact_ids")
                request_ids = row.get("candidate_request_ids", [])
                if status == "observed":
                    if any(fact_status.get(fid) not in ("observed", "inferred") for fid in (basis or [])):
                        errors.append(f"observed functional element role {role_id} must cite observed/inferred facts")
                    if request_ids not in ([], None):
                        errors.append(f"observed functional element role {role_id} cannot claim unresolved candidate_request_ids")
                elif status == "unknown":
                    unknown_roles.append(role_id)
                    if (not _is_text(row.get("target_unknown"))
                            or not _is_text(row.get("target_boundary"))
                            or not isinstance(request_ids, list) or not request_ids):
                        errors.append(f"unknown functional element role {role_id} requires target_unknown, target_boundary and candidate_request_ids")
                    else:
                        for request_id in request_ids:
                            if request_id not in request_by_id:
                                errors.append(f"unknown functional element role {role_id} cites missing request {request_id}")
                                continue
                            request = request_by_id[request_id]
                            if (request.get("target_unknown") != row.get("target_unknown")
                                    or request.get("target_boundary") != row.get("target_boundary")):
                                errors.append(f"unknown functional element role {role_id} request {request_id} does not match its target boundary")
                elif status == "not_applicable":
                    if request_ids not in ([], None):
                        errors.append(f"not_applicable functional element role {role_id} cannot cite candidate requests")
                    if not _is_text(row.get("reason")):
                        errors.append(f"not_applicable functional element role {role_id} requires a case-grounded reason")
            if mechanism_ids and not unknown_roles:
                errors.append("functional_element_inventory must retain at least one unknown physical role while Engine mechanisms remain unresolved")
            mechanism_mapping = scan.get("candidate_mechanism_role_mapping")
            if not isinstance(mechanism_mapping, list):
                errors.append("physical_backtrace_scan.candidate_mechanism_role_mapping is required")
                mechanism_mapping = []
            mapped_mechanism_ids = [
                row.get("mechanism_id") for row in mechanism_mapping if _is_obj(row)
            ]
            if (len(mapped_mechanism_ids) != len(mechanism_ids)
                    or set(mapped_mechanism_ids) != set(mechanism_ids)
                    or len(mapped_mechanism_ids) != len(set(mapped_mechanism_ids))):
                errors.append("candidate_mechanism_role_mapping must map every Engine mechanism exactly once")
            for row in mechanism_mapping:
                if not _is_obj(row):
                    errors.append("candidate_mechanism_role_mapping rows must be objects")
                    continue
                role_ids = row.get("functional_element_role_ids")
                if (not isinstance(role_ids, list) or not role_ids
                        or any(role_id not in role_by_id for role_id in role_ids)):
                    errors.append(f"candidate mechanism {row.get('mechanism_id')} must map to valid functional element role IDs")
                elif any(role_by_id[role_id].get("status") == "not_applicable" for role_id in role_ids):
                    errors.append(f"candidate mechanism {row.get('mechanism_id')} cannot map to a not_applicable functional role")
                if not _is_text(row.get("prediction")) or not _is_text(row.get("contrary_observable")):
                    errors.append(f"candidate mechanism {row.get('mechanism_id')} requires prediction and contrary_observable")
                basis = row.get("basis_fact_ids")
                if (not isinstance(basis, list) or not basis
                        or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                               for fid in basis)):
                    errors.append(f"candidate mechanism {row.get('mechanism_id')} requires valid Engine basis_fact_ids")
            priority = scan.get("first_action_priority")
            selected_id = priority.get("selected_request_id") if _is_obj(priority) else None
            if unknown_roles and not any(
                selected_id in role_by_id[role_id].get("candidate_request_ids", [])
                for role_id in unknown_roles
            ):
                errors.append("first action must target at least one unknown functional element role")

    if len(review_by_id) == len(required_protocol_ids) and review_by_id:
        all_protocols_not_indicated = all(
            row.get("status") == "not_indicated" for row in review_by_id.values()
        )
        if all_protocols_not_indicated and not _is_text(scan.get("no_specialized_protocol_reason")):
            errors.append(
                "when all specialized protocols are not_indicated, no_specialized_protocol_reason is required; "
                "use general physical reasoning without force-fitting"
            )

    concurrent = scan.get("concurrent_fault_assessment")
    if not _is_obj(concurrent):
        errors.append("physical_backtrace_scan.concurrent_fault_assessment is required")
    else:
        if not isinstance(concurrent.get("multiple_faults_possible"), bool):
            errors.append("concurrent_fault_assessment.multiple_faults_possible must be boolean")
        if not _is_text(concurrent.get("independent_fault_policy")):
            errors.append("concurrent_fault_assessment.independent_fault_policy is required")
        if concurrent.get("multiple_faults_possible") is True:
            closures = concurrent.get("separate_closure_requirements")
            if not isinstance(closures, list) or len(closures) < 2 or any(not _is_text(x) for x in closures):
                errors.append("concurrent_fault_assessment requires separate_closure_requirements when multiple faults are possible")
        elif not _is_text(concurrent.get("not_indicated_reason")):
            errors.append("concurrent_fault_assessment.not_indicated_reason is required when multiple faults are not indicated")

    dynamic = scan.get("dynamic_dependency_assessment")
    if not _is_obj(dynamic):
        errors.append("physical_backtrace_scan.dynamic_dependency_assessment is required")
    else:
        dependency_type = dynamic.get("dependency_type")
        allowed_dependencies = (
            "command_state", "position", "motion_phase", "load",
            "temperature", "speed", "elapsed_time", "environment",
            "intermittent", "none_indicated", "unknown"
        )
        if dependency_type not in allowed_dependencies:
            errors.append("dynamic_dependency_assessment.dependency_type is invalid")
        if not _is_text(dynamic.get("dependency_observation")):
            errors.append("dynamic_dependency_assessment.dependency_observation is required")
        if dependency_type in ("none_indicated", "unknown"):
            if not _is_text(dynamic.get("reason")):
                errors.append("dynamic_dependency_assessment.reason is required when no dependency is indicated or known")
            if dynamic.get("candidate_request_ids", []) not in ([], None):
                errors.append("dynamic_dependency_assessment without an identified dependency cannot claim candidate_request_ids")
        elif dependency_type in allowed_dependencies:
            basis = dynamic.get("basis_fact_ids")
            if not isinstance(basis, list) or not basis or any(
                not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred")
                for fid in basis
            ):
                errors.append("dynamic_dependency_assessment.basis_fact_ids must reference Engine observed/inferred facts")
            states = dynamic.get("comparison_states")
            if not isinstance(states, list) or len(states) < 2 or any(not _is_text(state) for state in states) or len(set(states)) < 2:
                errors.append("dynamic_dependency_assessment.comparison_states must contain at least two distinct states")
            candidate_ids = dynamic.get("candidate_request_ids")
            if not isinstance(candidate_ids, list) or not candidate_ids or any(
                request_id not in request_by_id for request_id in candidate_ids
            ):
                errors.append("dynamic_dependency_assessment.candidate_request_ids must reference real information requests")

    # Motion-triggered faults may originate in a different component that moves
    # with the alarmed axis. Require an explicit coupled-motion review so a
    # misleading alarm label cannot silently collapse the physical search space.
    coupled = scan.get("coupled_motion_assessment")
    if not _is_obj(coupled):
        errors.append("physical_backtrace_scan.coupled_motion_assessment is required")
    else:
        coupled_status = coupled.get("status")
        if coupled_status not in ("relevant", "not_indicated", "unknown"):
            errors.append("coupled_motion_assessment.status must be relevant/not_indicated/unknown")
        if not _is_text(coupled.get("reason")):
            errors.append("coupled_motion_assessment.reason is required")
        trigger_type = coupled.get("trigger_event_type")
        if trigger_type not in ("motion_phase", "position", "coordinated_cycle", "none", "unknown"):
            errors.append("coupled_motion_assessment.trigger_event_type is invalid")
        basis = coupled.get("basis_fact_ids")
        if (not isinstance(basis, list) or not basis
                or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                       for fid in basis)):
            errors.append("coupled_motion_assessment.basis_fact_ids must reference Engine facts")
        dependency_type = dynamic.get("dependency_type") if _is_obj(dynamic) else "unknown"
        candidate_ids = coupled.get("candidate_request_ids", [])
        if coupled_status == "not_indicated":
            if trigger_type != "none":
                errors.append("coupled_motion_assessment.not_indicated requires trigger_event_type=none")
            if dependency_type in ("position", "motion_phase"):
                errors.append("position/motion-phase faults cannot dismiss coupled motion as not_indicated")
            if candidate_ids not in ([], None):
                errors.append("not_indicated coupled-motion assessment cannot claim candidate requests")
        elif coupled_status == "unknown":
            if trigger_type not in ("motion_phase", "position", "coordinated_cycle", "unknown"):
                errors.append("unknown coupled-motion assessment requires a motion/position/unknown trigger type")
            if not _is_text(coupled.get("target_unknown")) or not _is_text(coupled.get("target_boundary")):
                errors.append("unknown coupled-motion assessment requires target_unknown and target_boundary")
            if not isinstance(candidate_ids, list) or not candidate_ids:
                errors.append("unknown coupled-motion assessment requires a request to resolve the coupled path")
            else:
                for request_id in candidate_ids:
                    request = request_by_id.get(request_id)
                    if (not request or request.get("target_unknown") != coupled.get("target_unknown")
                            or request.get("target_boundary") != coupled.get("target_boundary")):
                        errors.append("coupled-motion mapping request must target the declared unknown and physical boundary")
            mapping = scan.get("selected_action_mapping", {})
            selected_id = mapping.get("request_id") if _is_obj(mapping) else None
            if not isinstance(candidate_ids, list) or selected_id not in candidate_ids:
                errors.append("unknown coupled-motion topology must be resolved by the first mapped diagnostic action")
        elif coupled_status == "relevant":
            if trigger_type not in ("motion_phase", "position", "coordinated_cycle"):
                errors.append("relevant coupled-motion assessment requires a motion/position/coordinated-cycle trigger")
            moving = coupled.get("moving_entities")
            paths = coupled.get("coupled_paths")
            if not isinstance(moving, list) or len(moving) < 2 or any(not _is_text(x) for x in moving):
                errors.append("relevant coupled-motion assessment requires at least two mapped moving entities")
            if not isinstance(paths, list) or not paths or any(
                not _is_obj(row) or not _is_text(row.get("path_id"))
                or not _is_text(row.get("physical_path"))
                or not _is_text(row.get("target_boundary"))
                for row in paths
            ):
                errors.append("relevant coupled-motion assessment requires mapped flexible/mechanical paths")
            if not isinstance(candidate_ids, list) or not candidate_ids:
                errors.append("relevant coupled-motion assessment requires candidate_request_ids")
            else:
                declared_boundaries = {
                    row.get("target_boundary") for row in paths if _is_obj(row)
                }
                for request_id in candidate_ids:
                    request = request_by_id.get(request_id)
                    if not request or request.get("target_boundary") not in declared_boundaries:
                        errors.append("coupled-motion request must inspect a mapped physical path")
                mapping = scan.get("selected_action_mapping", {})
                selected_id = mapping.get("request_id") if _is_obj(mapping) else None
                if not isinstance(candidate_ids, list) or selected_id not in candidate_ids:
                    errors.append("relevant coupled-motion path must be covered by the first mapped diagnostic action")
            mechanism_ids_for_motion = coupled.get("candidate_mechanism_ids")
            if (not isinstance(mechanism_ids_for_motion, list) or not mechanism_ids_for_motion
                    or any(mid not in mechanism_ids for mid in mechanism_ids_for_motion)):
                errors.append("coupled_motion_assessment.candidate_mechanism_ids must reference current Engine mechanisms")
        if dependency_type in ("position", "motion_phase") and coupled_status not in ("relevant", "unknown"):
            errors.append("position/motion-phase dependency requires a relevant or unresolved coupled-motion assessment")

    # Servo/encoder/position-feedback faults require an explicit signal-integrity
    # review. Alarm labels alone do not distinguish a failed sensor from connector,
    # cable, shielding, grounding, contamination or routing defects.
    feedback = scan.get("feedback_signal_integrity_assessment")
    if not _is_obj(feedback):
        errors.append("physical_backtrace_scan.feedback_signal_integrity_assessment is required")
    else:
        feedback_status = feedback.get("status")
        if feedback_status not in ("relevant", "not_indicated", "unknown"):
            errors.append("feedback_signal_integrity_assessment.status must be relevant/not_indicated/unknown")
        if not _is_text(feedback.get("reason")):
            errors.append("feedback_signal_integrity_assessment.reason is required")
        basis = feedback.get("basis_fact_ids")
        if (not isinstance(basis, list) or not basis
                or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                       for fid in basis)):
            errors.append("feedback_signal_integrity_assessment.basis_fact_ids must reference Engine facts")
        signal_type = feedback.get("signal_type")
        allowed_signal_types = (
            "encoder_feedback", "position_feedback", "servo_ready",
            "control_signal", "communication", "none", "unknown"
        )
        if signal_type not in allowed_signal_types:
            errors.append("feedback_signal_integrity_assessment.signal_type is invalid")
        candidate_ids = feedback.get("candidate_request_ids", [])
        if feedback_status == "not_indicated":
            if signal_type != "none":
                errors.append("not_indicated feedback assessment requires signal_type=none")
            if candidate_ids not in ([], None):
                errors.append("not_indicated feedback assessment cannot claim candidate requests")
        elif feedback_status in ("unknown", "relevant"):
            if signal_type in ("none", None):
                errors.append("unknown/relevant feedback assessment requires a signal type")
            if not _is_text(feedback.get("target_unknown")) or not _is_text(feedback.get("target_boundary")):
                errors.append("unknown/relevant feedback assessment requires target_unknown and target_boundary")
            if not isinstance(candidate_ids, list) or not candidate_ids:
                errors.append("unknown/relevant feedback assessment requires candidate_request_ids")
            else:
                for request_id in candidate_ids:
                    request = request_by_id.get(request_id)
                    if (not request or request.get("target_unknown") != feedback.get("target_unknown")
                            or request.get("target_boundary") != feedback.get("target_boundary")):
                        errors.append("feedback signal request must target the declared unknown and physical boundary")
            mapping = scan.get("selected_action_mapping", {})
            selected_id = mapping.get("request_id") if _is_obj(mapping) else None
            if not isinstance(candidate_ids, list) or selected_id not in candidate_ids:
                errors.append("unknown/relevant feedback path must be addressed by the first mapped diagnostic action")
            dimension_rows = feedback.get("integrity_dimension_assessments")
            expected_integrity_dimensions = {
                "connector_contact", "cable_flex", "moisture_contamination",
                "shielding_termination", "protective_earth_bond",
                "power_feedback_separation", "source_receiver_signal_state",
            }
            if not isinstance(dimension_rows, list):
                errors.append("feedback assessment requires integrity_dimension_assessments")
            else:
                dimension_by_id = {}
                for index, row in enumerate(dimension_rows):
                    if not _is_obj(row) or row.get("dimension") not in expected_integrity_dimensions:
                        errors.append(f"feedback integrity dimension row {index} has an invalid dimension")
                        continue
                    dimension = row["dimension"]
                    if dimension in dimension_by_id:
                        errors.append(f"duplicate feedback integrity dimension: {dimension}")
                    dimension_by_id[dimension] = row
                if set(dimension_by_id) != expected_integrity_dimensions:
                    errors.append("feedback integrity assessment must cover every connector/cable/moisture/shield/earth/routing/source-receiver dimension")
                mapped_request_ids = set()
                for dimension, row in dimension_by_id.items():
                    dimension_status = row.get("status")
                    if dimension_status not in ("relevant", "not_relevant", "unknown"):
                        errors.append(f"feedback integrity dimension {dimension} status is invalid")
                        continue
                    if not _is_text(row.get("reason")):
                        errors.append(f"feedback integrity dimension {dimension} requires a case-grounded reason")
                    basis_ids = row.get("basis_fact_ids")
                    if (not isinstance(basis_ids, list) or not basis_ids
                            or any(not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred", "unknown")
                                   for fid in basis_ids)):
                        errors.append(f"feedback integrity dimension {dimension} requires Engine fact IDs")
                    candidate_ids_for_dimension = row.get("candidate_request_ids", [])
                    if dimension_status in ("relevant", "unknown"):
                        target_boundary = row.get("target_boundary")
                        if not _is_text(target_boundary):
                            errors.append(f"feedback integrity dimension {dimension} requires target_boundary")
                        if not isinstance(candidate_ids_for_dimension, list) or not candidate_ids_for_dimension:
                            errors.append(f"feedback integrity dimension {dimension} requires candidate_request_ids")
                        else:
                            mapped_request_ids.update(candidate_ids_for_dimension)
                            for request_id in candidate_ids_for_dimension:
                                request = request_by_id.get(request_id)
                                if not request or request.get("target_boundary") != target_boundary:
                                    errors.append(f"feedback integrity dimension {dimension} request must target its declared boundary")
                    elif candidate_ids_for_dimension not in ([], None):
                        errors.append(f"not_relevant feedback integrity dimension {dimension} cannot claim candidate requests")
                mapping = scan.get("selected_action_mapping", {})
                selected_id = mapping.get("request_id") if _is_obj(mapping) else None
                if selected_id not in mapped_request_ids:
                    errors.append("selected first action must resolve a relevant or unknown feedback integrity dimension")
        if feedback_status == "not_indicated" and signal_type == "unknown":
            errors.append("unknown signal type cannot be dismissed as not_indicated")

    shared = scan.get("shared_resource_assessment")
    if not _is_obj(shared):
        errors.append("physical_backtrace_scan.shared_resource_assessment is required")
    else:
        shared_status = shared.get("status")
        if shared_status not in ("identified", "not_indicated", "unknown"):
            errors.append("shared_resource_assessment.status must be identified/not_indicated/unknown")
        if shared_status == "identified":
            for field in ("resource_type", "shared_boundary", "coupling_mechanism"):
                if not _is_text(shared.get(field)):
                    errors.append(f"shared_resource_assessment.{field} is required when a shared resource is identified")
            units = shared.get("dependent_units")
            if not isinstance(units, list) or len(units) < 2 or any(not _is_text(x) for x in units):
                errors.append("shared_resource_assessment.dependent_units must identify at least two dependent units")
            basis = shared.get("basis_fact_ids")
            if not isinstance(basis, list) or not basis or any(
                not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred")
                for fid in basis
            ):
                errors.append("shared_resource_assessment.basis_fact_ids must reference Engine observed/inferred facts")
            candidate_ids = shared.get("candidate_request_ids")
            if not isinstance(candidate_ids, list) or not candidate_ids:
                errors.append("shared_resource_assessment.candidate_request_ids is required when a shared resource is identified")
            else:
                for request_id in candidate_ids:
                    candidate_request = request_by_id.get(request_id)
                    if not candidate_request:
                        errors.append(f"shared_resource_assessment references unknown request {request_id!r}")
                    elif candidate_request.get("target_boundary") != shared.get("shared_boundary"):
                        errors.append("shared_resource_assessment candidate request must target shared_boundary")
        else:
            if not _is_text(shared.get("reason")):
                errors.append("shared_resource_assessment.reason is required when no shared resource is identified")
            if shared.get("candidate_request_ids", []) not in ([], None):
                errors.append("shared_resource_assessment without an identified shared resource cannot claim candidate_request_ids")

    partition = scan.get("partition_test_assessment")
    if not _is_obj(partition):
        errors.append("physical_backtrace_scan.partition_test_assessment is required")
    else:
        partition_status = partition.get("partition_status")
        if partition_status not in ("available", "not_safe", "not_applicable", "unknown"):
            errors.append("partition_test_assessment.partition_status is invalid")
        if partition_status == "available":
            for field in ("partition_boundary", "partition_method", "expected_split"):
                if not _is_text(partition.get(field)):
                    errors.append(f"partition_test_assessment.{field} is required when a partition test is available")
            basis = partition.get("basis_fact_ids")
            if not isinstance(basis, list) or not basis or any(
                not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred")
                for fid in basis
            ):
                errors.append("partition_test_assessment.basis_fact_ids must reference Engine observed/inferred facts")
            candidate_ids = partition.get("candidate_request_ids")
            if not isinstance(candidate_ids, list) or not candidate_ids:
                errors.append("partition_test_assessment.candidate_request_ids is required when a partition test is available")
            else:
                for request_id in candidate_ids:
                    candidate_request = request_by_id.get(request_id)
                    if not candidate_request:
                        errors.append(f"partition_test_assessment references unknown request {request_id!r}")
                    elif candidate_request.get("target_boundary") != partition.get("partition_boundary"):
                        errors.append("partition_test_assessment candidate request must target its partition_boundary")
        elif not _is_text(partition.get("reason")):
            errors.append("partition_test_assessment.reason is required when no safe/applicable partition test is identified")

    path_roles = {
        node.get("role") for node in functional_path.get("nodes", [])
        if _is_obj(node) and _is_text(node.get("role"))
    } if _is_obj(functional_path) else set()
    unresolved = set(functional_path.get("unresolved_boundaries", [])) if _is_obj(functional_path) else set()

    boundary = scan.get("failure_boundary")
    if not _is_obj(boundary):
        errors.append("physical_backtrace_scan.failure_boundary is required")
    else:
        from_role, to_role = boundary.get("from_role"), boundary.get("to_role")
        if from_role not in path_roles or to_role not in path_roles or from_role == to_role:
            errors.append("physical_backtrace_scan.failure_boundary must connect two distinct functional-path roles")
        if boundary.get("unresolved_boundary") not in unresolved:
            errors.append("physical_backtrace_scan.failure_boundary must name an Engine functional-path unresolved boundary")
        if not _is_text(boundary.get("physical_transition")):
            errors.append("physical_backtrace_scan.failure_boundary.physical_transition is required")
        if boundary.get("epistemic_status") not in ("observed", "inferred", "unknown"):
            errors.append("physical_backtrace_scan.failure_boundary.epistemic_status is invalid")
        candidate_ids = boundary.get("candidate_mechanism_ids")
        if not isinstance(candidate_ids, list) or not candidate_ids or any(mid not in mechanism_ids for mid in candidate_ids):
            errors.append("physical_backtrace_scan.failure_boundary must reference current Engine mechanisms")

    first_boundary = scan.get("first_divergent_boundary_assessment")
    if not _is_obj(first_boundary):
        errors.append("physical_backtrace_scan.first_divergent_boundary_assessment is required")
    else:
        from_role, to_role = first_boundary.get("from_role"), first_boundary.get("to_role")
        if from_role not in path_roles or to_role not in path_roles or from_role == to_role:
            errors.append("first_divergent_boundary_assessment must connect two distinct functional-path roles")
        path_boundary = first_boundary.get("path_boundary")
        physical_boundary = first_boundary.get("physical_boundary")
        if path_boundary not in unresolved:
            errors.append("first_divergent_boundary_assessment.path_boundary must be an Engine unresolved boundary")
        if not _is_text(physical_boundary):
            errors.append("first_divergent_boundary_assessment.physical_boundary is required")
        if _is_obj(boundary) and (
            boundary.get("unresolved_boundary") != path_boundary
            or boundary.get("from_role") != from_role
            or boundary.get("to_role") != to_role
        ):
            errors.append("first_divergent_boundary_assessment must match the Engine failure_boundary")
        if first_boundary.get("upstream_state") not in ("present", "absent", "unknown"):
            errors.append("first_divergent_boundary_assessment.upstream_state is invalid")
        if first_boundary.get("downstream_state") not in ("present", "absent", "unknown"):
            errors.append("first_divergent_boundary_assessment.downstream_state is invalid")
        for field in ("comparison_window", "priority_reason"):
            if not _is_text(first_boundary.get(field)):
                errors.append(f"first_divergent_boundary_assessment.{field} is required")
        basis = first_boundary.get("basis_fact_ids")
        if not isinstance(basis, list) or not basis or any(
            not _is_text(fid) or fact_status.get(fid) not in ("observed", "inferred")
            for fid in basis
        ):
            errors.append("first_divergent_boundary_assessment.basis_fact_ids must reference Engine observed/inferred facts")
        candidate_ids = first_boundary.get("candidate_request_ids")
        if not isinstance(candidate_ids, list) or not candidate_ids:
            errors.append("first_divergent_boundary_assessment.candidate_request_ids is required")
        else:
            for request_id in candidate_ids:
                candidate_request = request_by_id.get(request_id)
                if not candidate_request:
                    errors.append(f"first_divergent_boundary_assessment references unknown request {request_id!r}")
                elif candidate_request.get("target_boundary") != physical_boundary:
                    errors.append("first_divergent_boundary_assessment candidate request must target its physical_boundary")

    mapping = scan.get("selected_action_mapping")
    if not _is_obj(mapping):
        errors.append("physical_backtrace_scan.selected_action_mapping is required")
    else:
        request_id = mapping.get("request_id")
        request = request_by_id.get(request_id)
        if not request:
            errors.append("physical_backtrace_scan.selected_action_mapping.request_id must reference a real information request")
        dimension = mapping.get("dimension")
        if dimension not in relevant_dimensions:
            errors.append("physical_backtrace_scan.selected_action_mapping.dimension must be marked relevant")
        selected_dimension = by_dimension.get(dimension, {})
        if request_id not in selected_dimension.get("candidate_request_ids", []):
            errors.append("physical_backtrace_scan.selected_action_mapping.request_id must be one of the dimension's candidate_request_ids")
        if mapping.get("physical_boundary") != selected_dimension.get("physical_boundary"):
            errors.append("physical_backtrace_scan.selected_action_mapping.physical_boundary must match its dimension assessment")
        if _is_obj(first_boundary):
            if request_id not in first_boundary.get("candidate_request_ids", []):
                errors.append("selected_action_mapping.request_id must test the first divergent physical boundary")
            if mapping.get("path_boundary") != first_boundary.get("path_boundary"):
                errors.append("selected_action_mapping.path_boundary must match the first divergent Engine path boundary")
            if mapping.get("physical_boundary") != first_boundary.get("physical_boundary"):
                errors.append("selected_action_mapping.physical_boundary must match the first divergent physical boundary")
        for field in ("path_boundary", "physical_boundary", "physical_variable", "operating_window",
                      "field_feasibility_basis", "why_first"):
            if not _is_text(mapping.get(field)):
                errors.append(f"physical_backtrace_scan.selected_action_mapping.{field} is required")
        if _is_obj(boundary) and mapping.get("path_boundary") != boundary.get("unresolved_boundary"):
            errors.append("physical backtrace action mapping must link its path_boundary to the Engine failure_boundary")
        if _is_obj(request):
            if request.get("target_boundary") != mapping.get("physical_boundary"):
                errors.append("physical backtrace action mapping must match the selected request target_boundary")
            if not _is_text(request.get("target_boundary")):
                errors.append("method_execution_v2 requests require a physical target_boundary")
    return errors

def _evaluate_strategy_core(packet: dict[str, Any]) -> dict[str, Any]:
    """Validate strategy execution and select the best currently executable request.

    Engine candidate state remains read-only. No physical truth is inferred here.
    """
    errors: list[str] = []
    if not _is_obj(packet):
        return {"status": "error", "errors": ["strategy packet must be an object"]}

    mechanism_ids = packet.get("engine_mechanism_ids")
    if not isinstance(mechanism_ids, list) or not mechanism_ids or len(mechanism_ids) > 5:
        return {"status": "error", "errors": ["1..5 Engine mechanism IDs are required"]}
    if any(not _is_text(mid) for mid in mechanism_ids) or len(set(mechanism_ids)) != len(mechanism_ids):
        return {"status": "error", "errors": ["Engine mechanism IDs must be unique non-empty strings"]}

    path = packet.get("functional_path")
    if not _is_obj(path):
        errors.append("functional_path is required")
    else:
        nodes = path.get("nodes")
        if not isinstance(nodes, list) or len(nodes) < 2:
            errors.append("functional_path.nodes must contain at least input and output")
        else:
            roles = set()
            for i, node in enumerate(nodes):
                if not _is_obj(node):
                    errors.append(f"functional_path.nodes[{i}] must be an object")
                    continue
                for field in ("role", "description", "epistemic_status"):
                    if not _is_text(node.get(field)):
                        errors.append(f"functional_path.nodes[{i}].{field} is required")
                if node.get("epistemic_status") not in ("observed", "inferred", "unknown"):
                    errors.append(f"functional_path.nodes[{i}].epistemic_status is invalid")
                roles.add(node.get("role"))
            if not {"input", "output"}.issubset(roles):
                errors.append("functional path must explicitly represent input and output roles")
        if not _is_text(path.get("coverage_limit")):
            errors.append("functional_path.coverage_limit must state what is not reconstructed")
        if not isinstance(path.get("unresolved_boundaries"), list):
            errors.append("functional_path.unresolved_boundaries must be a list")

    method_v2 = packet.get("strategy_protocol_version") == "method_execution_v2"
    if method_v2:
        # The full method library is represented by retrieved atoms/operators,
        # not by one forced generic operation per mentor lineage.
        applications = []
        by_mentor = {}
    else:
        applications = packet.get("mentor_operations")
        if not isinstance(applications, list):
            errors.append("mentor_operations must list all three method operators")
            applications = []
        by_mentor = {x.get("mentor"): x for x in applications if _is_obj(x)}
        if set(by_mentor) != set(MENTOR_OPERATORS):
            errors.append("all three mentor operations must be explicitly accounted for exactly once")
        for mentor, operation in MENTOR_OPERATORS.items():
            item = by_mentor.get(mentor)
            if not _is_obj(item):
                continue
            if item.get("operation") != operation:
                errors.append(f"{mentor}: wrong strategy operator; expected {operation}")
            if item.get("status") not in ("applied", "not_applicable"):
                errors.append(f"{mentor}: status must be applied or not_applicable")
            if not _is_text(item.get("grounding")):
                errors.append(f"{mentor}: grounding in current case facts is required")
            if item.get("status") == "applied":
                for field in ("target_boundary", "changed_unknown", "strategy_effect",
                              "causal_invariant", "target_analogue", "nontransferable_boundary",
                              "counterfactual_without_method", "decision_delta"):
                    if not _is_text(item.get(field)):
                        errors.append(f"{mentor}: applied operation requires {field}")
                if item.get("would_change_request_set") is not True:
                    errors.append(f"{mentor}: applied method must demonstrate a decision/request-set delta")
                if item.get("generated_request_ids") is None or not isinstance(item.get("generated_request_ids"), list):
                    errors.append(f"{mentor}: generated_request_ids must be a list")
            elif not _is_text(item.get("not_applicable_reason")):
                errors.append(f"{mentor}: not_applicable requires a case-grounded reason")

    requests = packet.get("information_requests")
    if not isinstance(requests, list) or not requests:
        errors.append("at least one candidate information request is required")
        requests = []
    if method_v2:
        errors.extend(_validate_conditional_next_paths(requests))
        errors.extend(_validate_physical_backtrace_scan(
            packet.get("physical_backtrace_scan"),
            mechanism_ids,
            packet.get("engine_fact_registry", []),
            path if _is_obj(path) else {},
            requests,
            packet.get("protocol_required_checks"),
            packet.get("functional_element_roles"),
        ))
        errors.extend(validate_method_execution_trace(
            packet.get("method_execution_trace"),
            requests,
            packet.get("engine_fact_registry", []),
            path if _is_obj(path) else {},
            packet.get("experience_atom_operator_retrieval", []),
            packet.get("experience_atom_operator_retrieval_audit"),
        ))

    operator_rows = packet.get("experience_atom_operator_retrieval", [])
    if operator_rows is None:
        operator_rows = []
    if not isinstance(operator_rows, list):
        errors.append("experience_atom_operator_retrieval must be a list when supplied")
        operator_rows = []
    operator_by_id = {
        row.get("operator_id"): row for row in operator_rows
        if _is_obj(row) and _is_text(row.get("operator_id"))
    }
    experience_requests = [
        req for req in requests if _is_obj(req)
        and (req.get("experience_atom_id") is not None or req.get("strategy_operator_id") is not None)
    ]
    if experience_requests:
        if not operator_by_id:
            errors.append("experience action requires retrieved strategy operators from Stage 1")
        engine_snapshot_id = packet.get("engine_snapshot_id")
        experience_snapshot_id = packet.get("experience_atom_snapshot_id")
        if not _is_text(engine_snapshot_id) or not _is_text(experience_snapshot_id):
            errors.append("experience action requires Engine and experience snapshot IDs")
        elif engine_snapshot_id != experience_snapshot_id:
            errors.append("experience operator retrieval snapshot is stale relative to Engine snapshot")
        for req in experience_requests:
            atom_id = req.get("experience_atom_id")
            operator_id = req.get("strategy_operator_id")
            if not _is_text(atom_id) or not _is_text(operator_id):
                errors.append("experience action must carry both experience_atom_id and strategy_operator_id")
                continue
            operator = operator_by_id.get(operator_id)
            if not operator:
                errors.append(f"experience action references operator not retrieved for this case: {operator_id}")
                continue
            if atom_id not in operator.get("source_atom_ids", []):
                errors.append(f"experience atom {atom_id} is not linked to retrieved operator {operator_id}")
            operator_app = req.get("operator_application")
            if not _is_obj(operator_app) or operator_app.get("operator_id") != operator_id:
                errors.append("experience action requires a case-specific operator_application bound to its strategy_operator_id")
                continue
            if not _is_text(operator_app.get("action_realization")):
                errors.append("experience operator_application requires action_realization")
            matched_facts = operator_app.get("matched_trigger_fact_ids")
            if not isinstance(matched_facts, list) or not matched_facts or any(not _is_text(fid) for fid in matched_facts):
                errors.append("experience operator_application requires matched Engine trigger fact IDs")
            disable_checks = operator_app.get("disable_condition_checks")
            if not isinstance(disable_checks, list) or len(disable_checks) != len(operator.get("disable_conditions", [])):
                errors.append("experience operator_application must assess every retrieved operator disable condition")
            elif any(not _is_obj(row) or row.get("status") not in ("not_triggered", "mitigated") for row in disable_checks):
                errors.append("experience operator_application contains unknown/unresolved disable conditions")
            branches = operator_app.get("branch_mapping")
            expected_branch_ids = {
                row.get("branch_id") for row in operator.get("result_branches", [])
                if _is_obj(row) and _is_text(row.get("branch_id"))
            }
            if not isinstance(branches, list) or len(branches) != len(expected_branch_ids):
                errors.append("experience operator_application must map every operator result branch")
            else:
                mapped_ids = [row.get("operator_branch_id") for row in branches if _is_obj(row)]
                case_ids = [row.get("case_outcome_id") for row in branches if _is_obj(row)]
                case_outcomes = {
                    outcome.get("outcome_id", outcome.get("outcome")): outcome
                    for outcome in req.get("expected_outcomes", [])
                    if (_is_obj(outcome)
                        and (_is_text(outcome.get("outcome_id")) or _is_text(outcome.get("outcome"))))
                }
                case_outcome_ids = set(case_outcomes)
                branch_binding_errors = []
                for row in branches:
                    if not _is_obj(row):
                        continue
                    case_outcome = case_outcomes.get(row.get("case_outcome_id"))
                    if (not _is_obj(case_outcome)
                            or case_outcome.get("operator_branch_id") != row.get("operator_branch_id")):
                        branch_binding_errors.append(row.get("operator_branch_id"))
                if (len(mapped_ids) != len(branches) or len(case_ids) != len(branches)
                        or any(not _is_text(value) for value in mapped_ids + case_ids)
                        or set(mapped_ids) != expected_branch_ids
                        or len(set(case_ids)) != len(case_ids)
                        or set(case_ids) != case_outcome_ids
                        or branch_binding_errors):
                    errors.append(
                        "experience operator_application branch mapping must bind each operator branch "
                        "to the case outcome explicitly carrying the same operator_branch_id"
                    )

    request_ids = set()
    for i, req in enumerate(requests):
        if not _is_obj(req):
            errors.append(f"information_requests[{i}] must be an object")
            continue
        rid = req.get("request_id")
        if not _is_text(rid) or rid in request_ids:
            errors.append(f"information_requests[{i}].request_id must be unique non-empty text")
        request_ids.add(rid)
        for field in ("target_unknown", "question", "action_id", "source_type", "availability",
                      "access_status", "safety_status", "burden_level", "intrusion_level"):
            if req.get(field) is None:
                errors.append(f"request {rid}: {field} is required")
        if req.get("availability") not in ("confirmed", "unknown", "unavailable"):
            errors.append(f"request {rid}: invalid availability")
        if req.get("access_status") not in ("pass", "unknown", "blocked"):
            errors.append(f"request {rid}: invalid access_status")
        if req.get("safety_status") not in ("pass", "unknown", "blocked"):
            errors.append(f"request {rid}: invalid safety_status")
        for field in ("burden_level", "intrusion_level"):
            value = req.get(field)
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 5:
                errors.append(f"request {rid}: {field} must be integer 0..5")
        branches = req.get("expected_outcomes")
        if not isinstance(branches, list) or len(branches) < 2:
            errors.append(f"request {rid}: at least two predicted outcomes are required")
            continue
        labels, paths = set(), set()
        for j, branch in enumerate(branches):
            if not _is_obj(branch):
                errors.append(f"request {rid}: outcome[{j}] must be an object")
                continue
            labels.add(branch.get("outcome"))
            paths.add(branch.get("next_path"))
            effects = branch.get("mechanism_effects")
            if not _is_text(branch.get("outcome")) or not _is_text(branch.get("next_path")):
                errors.append(f"request {rid}: each outcome needs label and next_path")
            if not isinstance(effects, list):
                errors.append(f"request {rid}: outcome mechanism_effects must be a list")
                continue
            effect_ids = {x.get("mechanism_id") for x in effects if _is_obj(x)}
            if effect_ids != set(mechanism_ids):
                errors.append(f"request {rid}: every Engine mechanism must be interpreted exactly")
            if any(not _is_obj(x) or x.get("interpretation") not in ("supports", "conflicts", "unresolved") for x in effects):
                errors.append(f"request {rid}: effects must be supports/conflicts/unresolved")
        if len(labels) < 2 or len(paths) < 2:
            errors.append(f"request {rid}: outcomes must change the next diagnostic path")

    # The three methods are executable operators, not citations. Each applied
    # operator must alter a real request at the boundary it identified.
    request_by_id = {req.get("request_id"): req for req in requests if _is_obj(req)}
    path_nodes = path.get("nodes", []) if _is_obj(path) else []
    path_unresolved = set(path.get("unresolved_boundaries", [])) if _is_obj(path) else set()
    path_roles = {node.get("role") for node in path_nodes if _is_obj(node)}
    if not method_v2:
        for mentor, item in by_mentor.items():
            if item.get("status") != "applied":
                continue
            linked_ids = item.get("generated_request_ids", [])
            linked = [request_by_id[rid] for rid in linked_ids if rid in request_by_id]
            if not linked or len(linked) != len(set(linked_ids)):
                errors.append(f"{mentor}: applied method must generate/reshape an existing request")
                continue
            boundary = item.get("target_boundary")
            if boundary not in path_unresolved and boundary not in path_roles:
                errors.append(f"{mentor}: target_boundary must exist in the minimum functional path model")
            if not any(req.get("target_unknown") == item.get("changed_unknown") for req in linked):
                errors.append(f"{mentor}: changed_unknown must match a linked information request")
            if mentor == "道电份子":
                if not any(req.get("target_boundary") == boundary for req in linked):
                    errors.append("道电份子: request must interrogate the traced input/output boundary")
            elif mentor == "布衣说电气":
                peripheral = [req for req in linked
                              if req.get("source_type") in ("operator_question", "external_visual", "existing_record", "photo")]
                if not peripheral or min(req.get("burden_level", 99) for req in peripheral) > 2:
                    errors.append("布衣说电气: outside-in operation must create a low-burden external/peripheral check")
            elif mentor == "钱佬说实操":
                field_sources = [req for req in linked
                                 if req.get("source_type") in ("operator_question", "external_visual", "existing_record", "photo", "approved_measurement")]
                if not field_sources:
                    errors.append("钱佬说实操: field reconstruction must yield a field-accessible request, not only a drawing request")

    if errors:
        return {"status": "rejected", "errors": errors}

    # A request is selectable only when its access and safety are confirmed.
    admissible = [
        req for req in requests
        if req.get("availability") == "confirmed"
        and req.get("access_status") == "pass"
        and req.get("safety_status") == "pass"
    ]
    if not admissible:
        return {
            "status": "no_action",
            "reason": "No information request is currently confirmed accessible and safe.",
            "best_unverified_requests": [
                req["request_id"] for req in sorted(
                    requests, key=lambda x: (_request_metrics(x, mechanism_ids), x["request_id"])
                )[:2]
            ],
        }

    physical_scan = packet.get("physical_backtrace_scan") if method_v2 else None
    ranked = sorted(
        admissible,
        key=lambda req: (_ranking_metrics(req, mechanism_ids, physical_scan), req["request_id"]),
    )
    winner = ranked[0]
    if method_v2:
        physical_mapping = packet.get("physical_backtrace_scan", {}).get("selected_action_mapping", {})
        if physical_mapping.get("request_id") != winner.get("request_id"):
            return {"status": "rejected", "errors": [
                "physical_backtrace_scan selected_action_mapping must match the kernel-ranked first action"
            ]}
    return {
        "status": "selected",
        "selected_request_id": winner["request_id"],
        "selected_strategy_operator_id": winner.get("strategy_operator_id"),
        "selected_experience_atom_id": winner.get("experience_atom_id"),
        "ranked_request_ids": [req["request_id"] for req in ranked],
        "ranked_action_ids": [req["action_id"] for req in ranked],
        "selection_basis": {
            "worst_case_compatible_mechanisms": _request_metrics(winner, mechanism_ids)[0],
            "negative_pairwise_separable_mechanism_pairs": _request_metrics(winner, mechanism_ids)[1],
            "negative_distinct_outcome_signature_count": _request_metrics(winner, mechanism_ids)[2],
            "negative_discriminating_branch_count": _request_metrics(winner, mechanism_ids)[3],
            "total_compatible_mechanism_branches": _request_metrics(winner, mechanism_ids)[4],
            "physical_alignment_score": _physical_alignment_score(
                winner, physical_scan
            ) if _is_obj(physical_scan) else 0,
            "partition_test_alignment": (
                physical_scan.get("partition_test_assessment", {}).get("partition_status") == "available"
                and winner.get("request_id") in physical_scan.get("partition_test_assessment", {}).get("candidate_request_ids", [])
            ) if _is_obj(physical_scan) else False,
            "dynamic_dependency_alignment": (
                physical_scan.get("dynamic_dependency_assessment", {}).get("dependency_type")
                if _is_obj(physical_scan) else None
            ),
            "shared_resource_alignment": (
                _is_obj(physical_scan)
                and physical_scan.get("shared_resource_assessment", {}).get("status") == "identified"
                and winner.get("request_id") in physical_scan.get("shared_resource_assessment", {}).get("candidate_request_ids", [])
            ),
            "burden_intrusion_tiebreak": _request_metrics(winner, mechanism_ids)[5],
            "other_admissible_requests": [req["request_id"] for req in ranked[1:]],
        },
        "adaptive_observation_plans": _adaptive_observation_plans(
            admissible, mechanism_ids, physical_scan
        ),
        "engine_authority_notice": "Selection is an information-gathering proposal only; Engine alone owns candidate/evidence state.",
    }
