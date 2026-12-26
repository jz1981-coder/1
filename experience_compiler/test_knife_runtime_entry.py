import unittest
import copy
import json
from pathlib import Path

from test_experience_atom_library import app as static_atom_app, context as static_atom_context

from knife_runtime_entry import assemble_action_pool, _validate_candidate_views
from prediction_identity import prediction_identity_digest
from select_next_action import select_next_action
from experience_atom_retrieval import retrieve_strategy_operators
from knife_executor_contract import PHYSICAL_BACKTRACE_DIMENSIONS, build_functional_element_role_catalog
from knife_reasoning_kernel import _validate_physical_backtrace_scan


def base_action(action_id, origin, mechanisms, predictions):
    effects = [{"mechanism_id": mid, "interpretation": "unresolved", "prediction_id": pid} for mid, pid in zip(mechanisms, predictions)]
    return {
        "action_id": action_id, "origin": origin, "safety_status": "unknown",
        "purpose": "discriminating", "goal": "test a prediction",
        "target_boundary": "control supply terminal", "state_window": "fault active", "trigger_window": "fault active",
        "work_state": "machine enabled", "measure": "control supply voltage",
        "prediction_alignment": [
            {"prediction_id": pid, "observable_id": "OBS-" + pid,
             "physical_variable": "control supply voltage",
             "trigger_window": "fault active", "work_state": "machine enabled"}
            for pid in predictions
        ],
        "instrument_or_source": "appropriate instrument/source",
        "feasibility": "requires target-site verification", "cost": "low",
        "blind_spots": "known limits", "recovery": "restore recorded initial state",
        "decision_basis": "candidate action for comparison", "atomic": True,
        "relevant_mechanism_ids": mechanisms, "covered_prediction_ids": predictions,
        "prediction_matrix": [
            {"outcome": "outcome A", "next_path": "path A", "mechanism_effects": effects},
            {"outcome": "outcome B", "next_path": "path B", "mechanism_effects": effects},
        ],
    }



def add_method_v2_artifacts(packet_value, application, atom_context, request_id):
    catalog = packet_value["experience_atom_catalog"]
    retrieval = retrieve_strategy_operators(catalog, atom_context)
    if retrieval.get("status") != "retrieved":
        raise AssertionError(retrieval)
    operators = retrieval["candidates"]
    atom = next(row for row in catalog["atoms"] if row["atom_id"] == application["atom_id"])
    operator_id = application["strategy_operator_id"]
    operator_application = application["operator_application"]
    trigger_fact_ids = operator_application["matched_trigger_fact_ids"]
    unknown_fact_ids = application["trigger"]["required_unknown_ids"]
    application_id = f"APP-{operator_id}-{application['atom_id']}"

    trace_applications = []
    provenance = []
    for operator in operators:
        if operator["operator_id"] == operator_id:
            disable_checks = []
            for index, condition in enumerate(operator["disable_conditions"]):
                check = operator_application["disable_condition_checks"][index]
                disable_checks.append({
                    "condition": condition,
                    "status": check["status"],
                    "basis_fact_ids": check["basis_fact_ids"],
                })
            trace_applications.append({
                "application_id": application_id,
                "operator_id": operator_id,
                "source_atom_id": application["atom_id"],
                "matched_signal_tags": operator["matched_signal_tags"],
                "status": "applied",
                "trigger_fact_ids": trigger_fact_ids,
                "target_unknown_fact_ids": unknown_fact_ids,
                "transferable_invariant": atom["transferable_part"],
                "nontransferable_boundary": atom["nontransferable_part"],
                "target_mapping": {"source_role": "input", "target_role": "transfer"},
                "disable_condition_checks": disable_checks,
                "generated_request_ids": [request_id],
            })
            provenance.append({
                "application_id": application_id,
                "operator_id": operator_id,
                "source_atom_id": application["atom_id"],
                "trigger_fact_ids": trigger_fact_ids,
            })
        else:
            trace_applications.append({
                "application_id": f"NA-{operator['operator_id']}",
                "operator_id": operator["operator_id"],
                "source_atom_id": operator["source_atom_ids"][0],
                "matched_signal_tags": operator["matched_signal_tags"],
                "status": "not_applicable",
                "reason": "No case-bound source-to-target application was supplied for this operator in this test fixture.",
                "generated_request_ids": [],
            })

    request = next(row for row in packet_value["strategy_reasoning"]["information_requests"]
                   if row["request_id"] == request_id)
    request["method_provenance"] = provenance
    packet_value["engine_fact_registry"] = copy.deepcopy(atom_context["engine_fact_registry"])
    packet_value["strategy_reasoning"]["strategy_protocol_version"] = "method_execution_v2"
    packet_value["strategy_reasoning"]["method_execution_trace"] = {
        "schema_version": "method_execution_v2",
        "retrieved_operators": copy.deepcopy(operators),
        "applications": trace_applications,
        "evaluated_operator_ids": [row["operator_id"] for row in operators],
    }
    functional_path = packet_value["strategy_reasoning"].get("functional_path", {})
    path_roles = {
        node.get("role") for node in functional_path.get("nodes", [])
        if isinstance(node, dict)
    } if isinstance(functional_path, dict) else set()
    path_boundaries = set(functional_path.get("unresolved_boundaries", [])) if isinstance(functional_path, dict) else set()
    boundary_grounded = request.get("target_boundary") in path_roles | path_boundaries
    mentor_specs = (
        ("道电份子", "trace_path", boundary_grounded),
        ("布衣说电气", "outside_in", boundary_grounded
         and request.get("source_type") in ("operator_question", "external_visual", "existing_record", "photo")
         and request.get("burden_level", 99) <= 2),
        ("钱佬说实操", "reconstruct_from_field", boundary_grounded
         and request.get("source_type") in ("operator_question", "external_visual", "existing_record", "photo", "approved_measurement")),
    )
    mentor_operations = []
    for mentor, operation, applicable in mentor_specs:
        if applicable:
            mentor_operations.append({
                "mentor": mentor, "operation": operation, "status": "applied",
                "grounding": "Engine fact registry and the current unresolved input-to-transfer boundary.",
                "target_boundary": request["target_boundary"],
                "changed_unknown": request["target_unknown"],
                "strategy_effect": "Convert a generic symptom check into a same-state, same-boundary branch-separating field observation.",
                "causal_invariant": "A required input must cross the named functional boundary before the downstream output can occur.",
                "target_analogue": "The current Engine input-to-transfer path, without assuming identical source-case components.",
                "nontransferable_boundary": "Do not copy source-case pinouts, thresholds, component names or topology.",
                "counterfactual_without_method": "Without this operation the request would remain a broad symptom check and would not isolate the first divergent boundary.",
                "decision_delta": "The request now tests the specific Engine unresolved boundary and routes each result to a different next path.",
                "would_change_request_set": True,
                "generated_request_ids": [request_id],
            })
        else:
            mentor_operations.append({
                "mentor": mentor, "operation": operation, "status": "not_applicable",
                "grounding": "The current case request does not meet this operator's field-access conditions.",
                "not_applicable_reason": "No eligible low-burden external/peripheral or field-accessible source is available in this fixture.",
            })
    packet_value["strategy_reasoning"]["mentor_operations"] = mentor_operations

    dimension_assessments = []
    for index, dimension in enumerate(PHYSICAL_BACKTRACE_DIMENSIONS):
        if index == 1:
            dimension_assessments.append({
                "dimension": dimension, "status": "relevant",
                "reason": "The Engine facts establish an input/output transition uncertainty at this transfer boundary.",
                "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
                "physical_relation": "Input must pass through the transfer boundary before the expected output can occur.",
                "observable": "same-boundary input and output state during the fault window",
                "field_check": "compare the same boundary on both sides during the original fault window",
                "physical_boundary": request["target_boundary"], "candidate_request_ids": [request_id],
                "candidate_mechanism_ids": list(packet_value["engine_mechanism_ids"]),
            })
        else:
            dimension_assessments.append({
                "dimension": dimension,
                "status": "unknown" if index in (0, 2, 3, 6, 7, 8) else "not_relevant",
                "reason": "No additional Engine fact currently supports a more specific assessment.",
                "candidate_mechanism_ids": [],
            })
    mapping = application["target_mapping"]
    packet_value["strategy_reasoning"]["physical_backtrace_scan"] = {
        "dimension_assessments": dimension_assessments,
        "failure_boundary": {
            "from_role": "input", "to_role": "transfer", "unresolved_boundary": "transfer",
            "physical_transition": "Input-to-transfer transition where the output may first be lost or transformed.",
            "epistemic_status": "inferred",
            "candidate_mechanism_ids": list(packet_value["engine_mechanism_ids"]),
        },
        "first_divergent_boundary_assessment": {
            "from_role": "input", "to_role": "transfer",
            "path_boundary": "transfer",
            "physical_boundary": request["target_boundary"],
            "upstream_state": "present", "downstream_state": "unknown",
            "comparison_window": mapping["state_window"],
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "candidate_request_ids": [request_id],
            "priority_reason": "The input is observed while the downstream output is absent; inspect the first unresolved transfer boundary.",
        },
        "selected_action_mapping": {
            "request_id": request_id, "dimension": PHYSICAL_BACKTRACE_DIMENSIONS[1],
            "path_boundary": "transfer", "physical_boundary": request["target_boundary"],
            "physical_variable": mapping["target_measure"],
            "operating_window": mapping["state_window"],
            "field_feasibility_basis": mapping["instrument_or_source"],
            "why_first": mapping["goal"],
        },
        "first_action_priority": {
            "selected_request_id": request_id,
            "covered_check_ids": [],
            "separated_mechanism_ids": list(packet_value["engine_mechanism_ids"]),
            "priority_reason": "The selected request tests the first unresolved physical transfer boundary and separates the Engine candidate mechanisms.",
        },
        "state_transition_assessment": {
            "failure_phase": "during_motion",
            "failure_observation": "The Engine reports the output state absent after the transfer transition.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "candidate_request_ids": [request_id],
        },
        "dynamic_dependency_assessment": {
            "dependency_type": "none_indicated",
            "dependency_observation": "The current Engine snapshot does not indicate a motion- or position-dependent trigger.",
            "reason": "The synthetic input/output transfer fixture contains no motion, position or coordinated-cycle fact.",
            "candidate_request_ids": [],
        },
        "load_path_assessment": {
            "energy_or_force_type": "signal/energy transfer",
            "energy_medium": "electrical_signal",
            "transfer_interface": request["target_boundary"],
            "load_condition": mapping["state_window"],
            "why_interface_can_fail": "The input may be present while the output is lost across this interface.",
            "candidate_request_ids": [request_id],
        },
        "co_activated_branch_assessment": {
            "status": "not_indicated",
            "reason": "The synthetic input/output transfer fixture contains no event-linked pump/motor start or auxiliary signal branch.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "trigger_event": "No co-activation transition is established in this fixture.",
            "branch_inventory": [],
            "candidate_request_ids": [],
        },
        "energy_medium_assessment": {
            "status": "known",
            "medium": "electrical_signal",
            "reason": "The synthetic fixture describes an electrical input-to-output signal transfer.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "source_node": "Engine-observed input signal",
            "transfer_path": "controller signal interface",
            "target_node": "expected output signal",
            "candidate_request_ids": [],
        },
        "no_specialized_protocol_reason": "No specialized protocol trigger is established by this synthetic input/output transfer fixture; the unresolved transfer boundary is addressed by general physical backtrace.",
        "protocol_applicability_assessment": {
            "reviews": [
                {
                    "protocol_id": protocol_id,
                    "status": "not_indicated",
                    "reason": "No facts in this synthetic input/output transfer fixture trigger this specialized protocol.",
                    "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
                    "candidate_request_ids": [],
                }
                for protocol_id in (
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
            )
            ],
        },
        "concurrent_fault_assessment": {
            "multiple_faults_possible": False,
            "independent_fault_policy": "Do not force a single cause if separate abnormal boundaries appear in later evidence.",
            "not_indicated_reason": "Current synthetic fixture represents one unresolved transfer failure.",
        },
        "shared_resource_assessment": {
            "status": "not_indicated",
            "reason": "The fixture contains no evidence that multiple units share a fault-coupled resource.",
        },
        "coupled_motion_assessment": {
            "status": "not_indicated",
            "reason": "No motion, position or coordinated-cycle trigger is present in this synthetic transfer fixture.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "trigger_event_type": "none",
            "candidate_request_ids": [],
        },
        "feedback_signal_integrity_assessment": {
            "status": "not_indicated",
            "reason": "The synthetic transfer fixture contains no servo, encoder or position-feedback symptom.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "signal_type": "none",
            "candidate_request_ids": [],
        },
        "functional_element_inventory": [
            {
                "role_id": role["role_id"],
                "status": "unknown",
                "component_or_boundary": role["name"],
                "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
                "target_unknown": request["target_unknown"],
                "target_boundary": request["target_boundary"],
                "candidate_request_ids": [request_id],
                "reason": "This physical role is not yet directly measured in the synthetic runtime fixture.",
            }
            for role in build_functional_element_role_catalog()
        ],
        "candidate_mechanism_role_mapping": [
            {
                "mechanism_id": mechanism_id,
                "functional_element_role_ids": (
                    ["source_prime_mover", "control_element", "distribution_transfer_path"]
                    if index == 0 else
                    ["actuator_load", "mechanical_force_torque_transmission", "feedback_sensor"]
                ),
                "prediction": f"{mechanism_id} produces the observed loss at its mapped physical element.",
                "contrary_observable": f"{mechanism_id} is contradicted if its mapped physical element remains normal during the fault.",
                "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            }
            for index, mechanism_id in enumerate(packet_value["engine_mechanism_ids"])
        ],
        "partition_test_assessment": {
            "partition_status": "available",
            "partition_boundary": request["target_boundary"],
            "partition_method": "Use an approved safe isolation/partition at the selected transfer boundary.",
            "expected_split": "Fault follows one side of the isolated boundary versus remains on the other side.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "candidate_request_ids": [request_id],
        },
    }

def candidate_row(view_row_id, row_no, mechanism_id, registration_id, revision_id, score=0.4):
    return {
        "view_row_id": view_row_id, "row_no": row_no, "row_status": "active",
        "explanation_claim": f"Mechanism {mechanism_id} explains the current symptom pattern",
        "composition_type": "single_mechanism",
        "member_registrations": [{
            "mechanism_id": mechanism_id, "registration_id": registration_id, "revision_id": revision_id
        }],
        "confidence_value": score, "score_owner": "candidate_hypothesis",
        "score_basis_refs": ["FACT-1"], "score_inherited": False,
    }


def packet():
    return {
        "owner": "Engine",
        "case_id": "RT-01",
        "run_id": "RUN-01",
        "state_version": 1,
        "state_sequence": 1,
        "engine_mechanism_ids": ["M1", "M2"],
        "candidate_ids": ["CAND-1", "CAND-2"],
        "candidate_views": {
            "snapshot_id": "SNAP-1", "candidate_count": 2, "sigma": 0.8,
            "rows": [
                candidate_row("CAND-1", 1, "M1", "REG-1", "REV-1", 0.4),
                candidate_row("CAND-2", 2, "M2", "REG-2", "REV-2", 0.4),
            ],
        },
        "mechanism_identity_snapshots": [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
        ],
        "mechanism_predictions": [
            {"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1", "prediction_axis_id": "AXIS-M1", "mechanism_preconditions": "spindle uses a spring-loaded drawbar; exact design unverified", "physical_variable": "control supply voltage", "trigger_window": "fault active", "work_state": "machine enabled", "survival_prediction": "voltage remains within the stated M1 range", "death_prediction": "voltage falls outside the stated M1 range", "observables": [{"observable_id": "OBS-P1", "prediction_axis_id": "AXIS-M1", "measurand": "control supply voltage", "unit": "V", "target_boundary": "control supply terminal", "operating_window": "fault active", "collection_mode": "instrumented_measurement", "safe_constraints": "no bypass or disconnection; site approval required", "measurement_sources": ["approved rated meter at the terminal"], "blind_spots": "single-point sample may miss a transient", "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1}]},
            {"prediction_id": "P2", "mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2", "prediction_axis_id": "AXIS-M2", "mechanism_preconditions": "spindle uses a gripper-segment tool retention assembly; exact design unverified", "physical_variable": "control supply voltage", "trigger_window": "fault active", "work_state": "machine enabled", "survival_prediction": "voltage remains within the stated M2 range", "death_prediction": "voltage falls outside the stated M2 range", "observables": [{"observable_id": "OBS-P2", "prediction_axis_id": "AXIS-M2", "measurand": "control supply voltage", "unit": "V", "target_boundary": "control supply terminal", "operating_window": "fault active", "collection_mode": "instrumented_measurement", "safe_constraints": "no bypass or disconnection; site approval required", "measurement_sources": ["approved rated meter at the terminal"], "blind_spots": "single-point sample may miss a transient", "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1}]},
        ],
        "experiences": [{
            "experience_id": "E1",
            "trigger_match": "match",
            "mapping_status": "pass",
            "target_mapping": [{
                "mapping_id": "MAP1",
                "source_role": "source boundary",
                "target_role": "target boundary",
                "evidence": "same causal boundary relation",
                "target_object": "coupling boundary",
                "target_measure": "relative movement",
                "state_window": "fault window",
                "goal": "distinguish M1 from M2",
                "instrument_or_source": "existing drawing and safe observation",
                "cost": "low",
                "blind_spots": "drawing may be stale",
                "recovery": "no state change",
                "atomic": True,
                "mechanism_ids": ["M1", "M2"],
                "covered_prediction_ids": ["P1", "P2"],
                "coverage_flags": {
                    "covers_cross_path_coupling": False,
                    "covers_peer_comparison": False,
                    "covers_thermal_dynamic": False,
                    "covers_state_dependent_path": False,
                    "covers_fracture_material": False,
                },
                "outcomes": [
                    {"outcome": "result A", "next_path": "path A", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "supports", "prediction_id": "P1"},
                        {"mechanism_id": "M2", "interpretation": "conflicts", "prediction_id": "P2"},
                    ]},
                    {"outcome": "result B", "next_path": "path B", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "conflicts", "prediction_id": "P1"},
                        {"mechanism_id": "M2", "interpretation": "supports", "prediction_id": "P2"},
                    ]},
                ],
            }],
        }],
        "actions": [
            base_action("PHY-1", "physical_model", ["M1"], ["P1"]),
            base_action("EVD-1", "existing_evidence", ["M2"], ["P2"]),
        ],
        "strategy_reasoning": {
            "functional_path": {
                "nodes": [
                    {"role": "input", "description": "control/input boundary", "epistemic_status": "observed"},
                    {"role": "transfer", "description": "transmission boundary", "epistemic_status": "unknown"},
                    {"role": "constraint", "description": "external constraint", "epistemic_status": "unknown"},
                    {"role": "output", "description": "expected output", "epistemic_status": "observed"}
                ],
                "coverage_limit": "internal topology remains unknown",
                "unresolved_boundaries": ["transfer", "constraint"]
            },
            "mentor_operations": [
                {"mentor": "道电份子", "operation": "trace_path", "status": "applied", "grounding": "input/output discrepancy", "causal_invariant": "preserve causal boundary relation", "target_analogue": "corresponding target-system boundary", "nontransferable_boundary": "source-specific parts and values are not transferred", "counterfactual_without_method": "the associated request would be absent or broader", "decision_delta": "narrows one unresolved boundary into a testable request", "would_change_request_set": True, "target_boundary": "transfer", "changed_unknown": "transfer continuity", "strategy_effect": "trace boundary", "generated_request_ids": ["R1"]},
                {"mentor": "布衣说电气", "operation": "outside_in", "status": "applied", "grounding": "external conditions may block output", "causal_invariant": "preserve causal boundary relation", "target_analogue": "corresponding target-system boundary", "nontransferable_boundary": "source-specific parts and values are not transferred", "counterfactual_without_method": "the associated request would be absent or broader", "decision_delta": "narrows one unresolved boundary into a testable request", "would_change_request_set": True, "target_boundary": "constraint", "changed_unknown": "external constraint", "strategy_effect": "check external condition first", "generated_request_ids": ["R2"]},
                {"mentor": "钱佬说实操", "operation": "reconstruct_from_field", "status": "applied", "grounding": "drawings may not be available", "causal_invariant": "preserve causal boundary relation", "target_analogue": "corresponding target-system boundary", "nontransferable_boundary": "source-specific parts and values are not transferred", "counterfactual_without_method": "the associated request would be absent or broader", "decision_delta": "narrows one unresolved boundary into a testable request", "would_change_request_set": True, "target_boundary": "transfer", "changed_unknown": "transfer continuity", "strategy_effect": "use field-accessible evidence", "generated_request_ids": ["R1"]}
            ],
            "information_requests": [
                {"request_id": "R1", "action_id": "PHY-1", "target_unknown": "transfer continuity", "target_boundary": "transfer", "question": "Where does the input cease to produce the expected output?", "source_type": "approved_measurement", "availability": "confirmed", "access_status": "pass", "safety_status": "pass", "burden_level": 2, "intrusion_level": 1,
                 "expected_outcomes": [
                    {"outcome": "input present output absent", "next_path": "inspect transfer", "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports", "prediction_id": "P1"}, {"mechanism_id": "M2", "interpretation": "conflicts", "prediction_id": "P2"}]},
                    {"outcome": "input and output absent", "next_path": "inspect source", "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts", "prediction_id": "P1"}, {"mechanism_id": "M2", "interpretation": "supports", "prediction_id": "P2"}]}
                 ]},
                {"request_id": "R2", "action_id": "EVD-1", "target_unknown": "external constraint", "target_boundary": "constraint", "question": "Can the external enable state be confirmed from an existing status indicator?", "source_type": "operator_question", "availability": "confirmed", "access_status": "pass", "safety_status": "pass", "burden_level": 1, "intrusion_level": 0,
                 "expected_outcomes": [
                    {"outcome": "constraint active", "next_path": "resolve external constraint", "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts", "prediction_id": "P1"}, {"mechanism_id": "M2", "interpretation": "supports", "prediction_id": "P2"}]},
                    {"outcome": "constraint inactive", "next_path": "inspect internal transfer", "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports", "prediction_id": "P1"}, {"mechanism_id": "M2", "interpretation": "conflicts", "prediction_id": "P2"}]}
                 ]}
            ]
        }
    }


def shared_discriminator_packet():
    p = packet()
    p["mechanism_predictions"][1]["observables"][0]["observable_id"] = "OBS-P1"
    p["mechanism_predictions"][1]["observables"][0]["expected_range"] = {"lower": 10, "upper": 12}
    p["actions"][1]["prediction_alignment"][0]["observable_id"] = "OBS-P1"
    action = p["actions"][0]
    action["relevant_mechanism_ids"] = ["M1", "M2"]
    action["covered_prediction_ids"] = ["P1", "P2"]
    action["prediction_alignment"] = [
        {"prediction_id": "P1", "observable_id": "OBS-P1",
         "physical_variable": "control supply voltage", "trigger_window": "fault active",
         "work_state": "machine enabled"},
        {"prediction_id": "P2", "observable_id": "OBS-P1",
         "physical_variable": "control supply voltage", "trigger_window": "fault active",
         "work_state": "machine enabled"},
    ]
    action["prediction_matrix"] = [
        {"outcome": "reading_in_M1_expected_range", "next_path": "review M1 range",
         "mechanism_effects": [
             {"mechanism_id": "M1", "interpretation": "supports", "prediction_id": "P1"},
             {"mechanism_id": "M2", "interpretation": "conflicts", "prediction_id": "P2"},
         ]},
        {"outcome": "reading_in_M2_expected_range", "next_path": "review M2 range",
         "mechanism_effects": [
             {"mechanism_id": "M1", "interpretation": "conflicts", "prediction_id": "P1"},
             {"mechanism_id": "M2", "interpretation": "supports", "prediction_id": "P2"},
         ]},
        {"outcome": "reading_outside_all_predicted_ranges", "next_path": "return to Engine",
         "mechanism_effects": [
             {"mechanism_id": "M1", "interpretation": "unresolved"},
             {"mechanism_id": "M2", "interpretation": "unresolved"},
         ]},
    ]
    return p


class KnifeRuntimeEntryTests(unittest.TestCase):
    def test_accepts_cross_mechanism_matrix_derived_from_disjoint_engine_observable_ranges(self):
        result = assemble_action_pool(shared_discriminator_packet())
        self.assertEqual(result["status"], "assembled", result)

    def test_rejects_cross_mechanism_matrix_with_invented_effect_profile(self):
        p = shared_discriminator_packet()
        p["actions"][0]["prediction_matrix"][0]["mechanism_effects"][0]["interpretation"] = "conflicts"
        p["actions"][0]["prediction_matrix"][0]["mechanism_effects"][1]["interpretation"] = "supports"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("not supported by the Engine observable signature" in e for e in result["errors"]))

    def test_rejects_cross_mechanism_claim_when_engine_observable_ranges_overlap(self):
        p = shared_discriminator_packet()
        p["mechanism_predictions"][1]["observables"][0]["expected_range"] = {"lower": 22, "upper": 24}
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("without a non-overlapping Engine observable discriminator" in e for e in result["errors"]))

    def test_rejects_action_target_boundary_different_from_engine_observable(self):
        p = packet()
        p["actions"][0]["target_boundary"] = "unrelated terminal"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("target_boundary does not match the shared Engine observable" in e for e in result["errors"]))

    def test_rejects_action_observable_reference_not_owned_by_prediction(self):
        p = packet()
        p["actions"][0]["prediction_alignment"][0]["observable_id"] = "OBS-FROM-OTHER-PREDICTION"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("must cite an observable owned by that Engine prediction" in e for e in result["errors"]))

    def test_rejects_action_observation_window_different_from_engine_observable(self):
        p = packet()
        p["actions"][0]["state_window"] = "wrong time window"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("state_window does not match the shared Engine observable" in e for e in result["errors"]))

    def test_rejects_action_measurement_not_aligned_to_engine_physical_variable(self):
        p = packet()
        p["mechanism_predictions"][0]["physical_variable"] = "motor phase current"
        p["mechanism_predictions"][0]["observables"][0]["measurand"] = "motor phase current"
        p["actions"][0]["prediction_alignment"][0]["physical_variable"] = "motor phase current"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("measure does not match the shared Engine observable" in e for e in result["errors"]))

    def test_rejects_action_window_not_aligned_to_engine_trigger_window(self):
        p = packet()
        p["mechanism_predictions"][0]["trigger_window"] = "startup transient"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("does not match Engine trigger_window" in e for e in result["errors"]))

    def test_rejects_action_work_state_not_aligned_to_engine_work_state(self):
        p = packet()
        p["mechanism_predictions"][0]["work_state"] = "machine stopped"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("does not match Engine work_state" in e for e in result["errors"]))

    def test_rejects_action_matrix_effect_without_engine_prediction_reference(self):
        p = packet()
        effect = p["actions"][0]["prediction_matrix"][0]["mechanism_effects"][0]
        effect["interpretation"] = "supports"
        effect.pop("prediction_id")
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("requires an Engine prediction_id" in e for e in result["errors"]))

    def test_rejects_action_matrix_effect_citing_foreign_prediction(self):
        p = packet()
        effect = p["actions"][0]["prediction_matrix"][0]["mechanism_effects"][0]
        effect["interpretation"] = "conflicts"
        effect["prediction_id"] = "P2"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("invalid, foreign, or uncovered Engine prediction" in e for e in result["errors"]))

    def test_rejects_action_matrix_effect_citing_uncovered_prediction(self):
        p = packet()
        action = p["actions"][0]
        action["relevant_mechanism_ids"] = ["M1", "M2"]
        action["covered_prediction_ids"] = ["P2"]
        action["prediction_alignment"] = [{
            "prediction_id": "P2", "observable_id": "OBS-P2", "physical_variable": "control supply voltage",
            "trigger_window": "fault active", "work_state": "machine enabled"
        }]
        for branch in action["prediction_matrix"]:
            branch["mechanism_effects"][0] = {"mechanism_id": "M1", "interpretation": "supports", "prediction_id": "P1"}
            branch["mechanism_effects"].append({
                "mechanism_id": "M2", "interpretation": "unresolved", "prediction_id": "P2"
            })
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("uncovered Engine prediction" in e for e in result["errors"]))

    def test_rejects_strategy_effect_without_engine_prediction_reference(self):
        p = packet()
        del p["strategy_reasoning"]["information_requests"][0]["expected_outcomes"][0]["mechanism_effects"][0]["prediction_id"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "strategy_rejected")
        self.assertTrue(any("requires an exact Engine prediction_id" in e for e in result["errors"]))

    def test_rejects_strategy_effect_citing_prediction_owned_by_another_mechanism(self):
        p = packet()
        effect = p["strategy_reasoning"]["information_requests"][0]["expected_outcomes"][0]["mechanism_effects"][0]
        effect["prediction_id"] = "P2"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "strategy_rejected")
        self.assertTrue(any("belongs to M2, not M1" in e for e in result["errors"]))

    def test_rejects_strategy_effect_citing_unknown_prediction(self):
        p = packet()
        effect = p["strategy_reasoning"]["information_requests"][0]["expected_outcomes"][0]["mechanism_effects"][0]
        effect["prediction_id"] = "P-NOT-IN-ENGINE"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "strategy_rejected")
        self.assertTrue(any("requires an exact Engine prediction_id" in e for e in result["errors"]))

    def test_unresolved_strategy_effect_does_not_require_prediction_reference(self):
        p = packet()
        effect = p["strategy_reasoning"]["information_requests"][0]["expected_outcomes"][0]["mechanism_effects"][0]
        effect["interpretation"] = "unresolved"
        effect.pop("prediction_id")
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled", result)

    def test_compiles_experience_before_selection_and_keeps_all_origins(self):
        result = assemble_action_pool(packet())
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(result["selection_state"], "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT")
        self.assertEqual(result["action_count"], 3)
        self.assertEqual(result["action_origin_counts"], {
            "physical_model": 1, "existing_evidence": 1, "experience": 1
        })
        self.assertIsNone(result["plan"].get("selected_action_id"))
        self.assertEqual(result["plan"]["engine_state_version"], 1)
        self.assertEqual(result["plan"]["engine_state_sequence"], 1)
        self.assertEqual(result["plan"]["actions"][0]["mechanism_refs"], [{"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}])
        self.assertEqual(result["plan"]["actions"][0]["prediction_refs"], [{"prediction_id": "P1", "mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}])

    def test_synthesizes_diagnostic_action_from_shared_engine_predictions(self):
        p = packet()
        def test_spec():
            return {
                "test_key": "SHARED-24V",
                "purpose": "distinguish two candidate mechanisms",
                "goal": "measure shared 24V supply during active fault",
                "target_boundary": "shared 24V supply and return",
                "state_window": "fault active before reset",
                "measure": "24V DC at approved terminal",
                "instrument_or_source": "calibrated multimeter",
                "method": "non-invasive voltage measurement",
                "feasibility": "approved test point; site review required",
                "cost": "low",
                "blind_spots": "single-point measurement",
                "recovery": "remove probes and restore covers",
                "decision_basis": "Engine predicts different voltage signatures",
                "outcomes": [
                    {"outcome": "low", "next_path": "Engine reviews low raw value", "interpretation": "supports"},
                    {"outcome": "normal", "next_path": "Engine reviews normal raw value", "interpretation": "conflicts"},
                ],
            }
        p["mechanism_predictions"][0]["diagnostic_tests"] = [test_spec()]
        p["mechanism_predictions"][1]["diagnostic_tests"] = [test_spec()]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(result["engine_synthesized_action_ids"], ["ENG-SHARED-24V"])
        self.assertEqual(result["action_origin_counts"]["engine_prediction"], 1)
        self.assertEqual(result["action_count"], 4)
        synthesized = [a for a in result["plan"]["actions"] if a["origin"] == "engine_prediction"][0]
        self.assertEqual(synthesized["covered_prediction_ids"], ["P1", "P2"])
        self.assertEqual(synthesized["safety_status"], "unknown")

    def test_selector_chooses_synthesized_action_when_it_best_separates_engine_mechanisms(self):
        p = packet()
        def test_spec():
            return {
                "test_key": "DISCRIMINATING-24V",
                "purpose": "distinguish two candidate mechanisms",
                "goal": "measure shared 24V supply during active fault",
                "target_boundary": "shared 24V supply and return",
                "state_window": "fault active before reset",
                "measure": "24V DC at approved terminal",
                "instrument_or_source": "calibrated multimeter",
                "method": "non-invasive voltage measurement",
                "feasibility": "approved test point; site review required",
                "cost": "low",
                "blind_spots": "single-point measurement",
                "recovery": "remove probes and restore covers",
                "decision_basis": "Engine predicts different voltage signatures",
                "outcomes": [
                    {"outcome": "low", "next_path": "Engine reviews low raw value", "interpretation": "supports"},
                    {"outcome": "normal", "next_path": "Engine reviews normal raw value", "interpretation": "conflicts"},
                ],
            }
        p["mechanism_predictions"][0]["diagnostic_tests"] = [test_spec()]
        second_spec = test_spec()
        second_spec["outcomes"][0]["interpretation"] = "conflicts"
        second_spec["outcomes"][1]["interpretation"] = "supports"
        p["mechanism_predictions"][1]["diagnostic_tests"] = [second_spec]
        p["strategy_reasoning"]["information_requests"][0]["action_id"] = "ENG-DISCRIMINATING-24V"
        pool_result = assemble_action_pool(p)
        reviews = {}
        for action in pool_result["plan"]["actions"]:
            reviews[action["action_id"]] = {
                "safety_status": "pass",
                "feasibility_status": "pass",
                "measurement_validity": "pass",
                "reversible": True,
                "fault_window_preserved": True,
                "measurement_reliability": 0.95,
                "estimated_minutes": 5 if action["origin"] == "engine_prediction" else 8,
                "intrusion_level": 0,
            }
        selected = select_next_action(
            pool_result, global_safety_status="pass", site_reviews=reviews
        )
        self.assertEqual(selected["status"], "no_action")
        self.assertEqual(selected["selection_state"], "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT")

    def test_rejects_missing_engine_state_version(self):
        p = packet()
        del p["state_version"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")

    def test_rejects_non_engine_owner(self):
        p = packet()
        p["owner"] = "Knife"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")

    def test_rejects_preselected_plan(self):
        p = packet()
        p["selected_action_id"] = "PHY-1"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("selection must occur after" in e for e in result["errors"]))

    def test_rejects_uncovered_engine_prediction(self):
        p = packet()
        p["experiences"] = []
        p["mechanism_predictions"].append({"prediction_id": "P3", "mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2", "prediction_axis_id": "AXIS-M2-2", "mechanism_preconditions": "control current is available at an approved measurement boundary", "physical_variable": "control current", "trigger_window": "fault active", "work_state": "machine enabled", "survival_prediction": "current remains within the stated range", "death_prediction": "current exceeds the stated limit"})
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "coverage_error")

    def test_mechanism_table_may_exceed_five_while_candidate_set_remains_capped(self):
        p = packet()
        extra = ["M3", "M4", "M5", "M6", "M7", "M8"]
        p["engine_mechanism_ids"].extend(extra)
        p["mechanism_identity_snapshots"].extend([
            {"mechanism_id": mid, "registration_id": "REG-" + mid, "revision_id": "REV-" + mid}
            for mid in extra
        ])
        p["mechanism_predictions"].extend([
            {"prediction_id": "P-" + mid, "mechanism_id": mid,
             "registration_id": "REG-" + mid, "revision_id": "REV-" + mid,
             "prediction_axis_id": "AXIS-" + mid, "mechanism_preconditions": "mechanism-specific physical architecture exists as stated; requires confirmation", "physical_variable": "control supply voltage",
             "trigger_window": "fault active", "work_state": "machine enabled",
             "survival_prediction": "variable remains in mechanism-specific range",
             "death_prediction": "variable falls outside mechanism-specific range",
             "observables": [{"observable_id": "OBS-P-" + mid, "prediction_axis_id": "AXIS-" + mid,
                 "measurand": "control supply voltage", "unit": "V", "target_boundary": "control supply terminal",
                 "operating_window": "fault active", "collection_mode": "instrumented_measurement", "safe_constraints": "no bypass or disconnection; site approval required", "measurement_sources": ["approved rated meter at the terminal"], "blind_spots": "single-point sample may miss a transient", "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1}]}
            for mid in extra
        ])
        p["actions"].append(base_action("PHY-EXTRA", "physical_model", extra, ["P-" + mid for mid in extra]))
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(len(result["plan"]["engine_mechanism_identity_snapshots"]), 8)
        self.assertEqual(result["plan"]["candidate_ids"], ["CAND-1", "CAND-2"])

    def test_rejects_candidate_set_over_five(self):
        p = packet()
        p["engine_mechanism_ids"].extend(["M3", "M4", "M5", "M6"])
        p["mechanism_identity_snapshots"].extend([
            {"mechanism_id": mid, "registration_id": "REG-" + mid, "revision_id": "REV-" + mid}
            for mid in ["M3", "M4", "M5", "M6"]
        ])
        p["candidate_ids"] = ["C1", "C2", "C3", "C4", "C5", "C6"]
        p["candidate_views"]["rows"] = [
            candidate_row("C" + str(i), i, mid, "REG-" + mid, "REV-" + mid, 0.1)
            for i, mid in enumerate(["M1", "M2", "M3", "M4", "M5", "M6"], 1)
        ]
        p["candidate_views"]["candidate_count"] = 6
        p["candidate_views"]["sigma"] = 0.6
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("five rows" in e or "candidate_views" in e for e in result["errors"]))

    def test_rejects_prediction_bound_to_stale_registration_or_revision(self):
        p = packet()
        p["mechanism_predictions"][0]["revision_id"] = "REV-OLD"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("identity snapshot does not match" in e for e in result["errors"]))

    def test_requires_identity_snapshot_for_every_engine_mechanism(self):
        p = packet()
        p["mechanism_identity_snapshots"].pop()
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("cover every Engine mechanism" in e for e in result["errors"]))

    def test_rejects_unrecognized_action_origin(self):
        p = packet()
        p["actions"][0]["origin"] = "engine_candidate"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("origin" in e for e in result["errors"]))

    def test_rejects_invalid_experience_mapping(self):
        p = packet()
        p["experiences"][0]["target_mapping"][0]["outcomes"] = []
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")

    def test_rejects_base_action_without_prediction_matrix(self):
        p = packet()
        del p["actions"][0]["prediction_matrix"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("comparable-action fields" in e for e in result["errors"]))

    def test_rejects_prediction_not_bound_to_engine_mechanism(self):
        p = packet()
        p["mechanism_predictions"][0]["mechanism_id"] = "M-FOREIGN"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("Engine-owned mechanism_id" in e for e in result["errors"]))

    def test_rejects_action_covering_prediction_of_unlisted_mechanism(self):
        p = packet()
        p["actions"][0]["covered_prediction_ids"] = ["P2"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("absent from relevant_mechanism_ids" in e for e in result["errors"]))



    def test_runtime_derives_action_from_engine_observables_without_diagnostic_test_spec(self):
        p = packet()
        p["mechanism_predictions"][0]["prediction_axis_id"] = "AXIS-SHARED-24V"
        p["mechanism_predictions"][1]["prediction_axis_id"] = "AXIS-SHARED-24V"
        p["mechanism_predictions"][0]["observables"] = [{
            "observable_id": "RUNTIME-24V", "prediction_axis_id": "AXIS-SHARED-24V", "measurand": "control voltage", "unit": "V",
            "target_boundary": "approved terminal X1", "operating_window": "fault active",
            "collection_mode": "instrumented_measurement",
            "expected_range": {"lower": 22, "upper": 24}, "uncertainty": 1,
            "measurement_sources": ["existing rated meter at approved point"],
            "safe_constraints": "no disconnection or bypass",
            "blind_spots": "single point may miss intermittent fault"
        }]
        p["mechanism_predictions"][1]["observables"] = [{
            "observable_id": "RUNTIME-24V", "prediction_axis_id": "AXIS-SHARED-24V", "measurand": "control voltage", "unit": "V",
            "target_boundary": "approved terminal X1", "operating_window": "fault active",
            "collection_mode": "instrumented_measurement",
            "expected_range": {"lower": 10, "upper": 12}, "uncertainty": 1,
            "measurement_sources": ["existing rated meter at approved point"],
            "safe_constraints": "no disconnection or bypass",
            "blind_spots": "single point may miss intermittent fault"
        }]
        for prediction in p["mechanism_predictions"]:
            prediction["physical_variable"] = "control voltage"
        for action in p["actions"]:
            action["measure"] = "control voltage"
            action["target_boundary"] = "approved terminal X1"
            action["state_window"] = "fault active"
            action["prediction_alignment"] = [
                {"prediction_id": pid, "observable_id": "RUNTIME-24V",
                 "physical_variable": "control voltage", "trigger_window": "fault active",
                 "work_state": "machine enabled"}
                for pid in action["covered_prediction_ids"]
            ]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(result["engine_observable_action_ids"], ["OBS-RUNTIME-24V"])
        generated = [a for a in result["plan"]["actions"] if a["origin"] == "engine_observable"]
        self.assertEqual(len(generated), 1)
        self.assertEqual(generated[0]["covered_prediction_ids"], ["P1", "P2"])


    def test_candidate_ids_are_independent_of_mechanism_ids(self):
        p = packet()
        p["candidate_ids"] = ["DIRECTION-A", "DIRECTION-B"]
        p["candidate_views"]["rows"][0]["view_row_id"] = "DIRECTION-A"
        p["candidate_views"]["rows"][1]["view_row_id"] = "DIRECTION-B"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled", result)
        self.assertEqual(result["plan"]["candidate_ids"], ["DIRECTION-A", "DIRECTION-B"])

    def test_rejects_duplicate_or_malformed_candidate_ids(self):
        p = packet()
        p["candidate_ids"] = ["C1", "C1"]
        self.assertEqual(assemble_action_pool(p)["status"], "error")
        p = packet()
        p["candidate_ids"] = [{}]
        self.assertEqual(assemble_action_pool(p)["status"], "error")

    def test_rejects_duplicate_engine_mechanism_ids(self):
        p = packet()
        p["engine_mechanism_ids"] = ["M1", "M1"]
        self.assertEqual(assemble_action_pool(p)["status"], "error")


    def test_rejects_mechanism_table_entry_without_its_own_prediction(self):
        p = packet()
        p["engine_mechanism_ids"].append("M3")
        p["mechanism_identity_snapshots"].append(
            {"mechanism_id": "M3", "registration_id": "REG-3", "revision_id": "REV-3"}
        )
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "coverage_error")
        self.assertTrue(any("lack their own falsifiable prediction" in e for e in result["errors"]))


    def test_rejects_engine_mechanism_prediction_without_survival_and_death_statements(self):
        p = packet()
        del p["mechanism_predictions"][0]["death_prediction"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("survival/death predictions" in e for e in result["errors"]))

    def test_rejects_observable_not_bound_to_its_prediction_axis(self):
        p = packet()
        p["mechanism_predictions"][0]["observables"] = [{
            "observable_id": "MISMATCH", "prediction_axis_id": "OTHER-AXIS",
        }]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("prediction_axis_id" in e for e in result["errors"]))


    def test_runtime_derives_categorical_observation_action_without_numeric_thresholds(self):
        p = packet()
        for prediction, signatures in (
            (p["mechanism_predictions"][0], ["retention_knob_intact", "retention_knob_worn"]),
            (p["mechanism_predictions"][1], ["retention_knob_fractured", "retention_knob_worn"]),
        ):
            prediction["prediction_axis_id"] = "AXIS-TOOL-RETENTION"
            prediction["mechanism_preconditions"] = "tool retention interface and pull-stud/gripper geometry exist; exact spindle design remains unverified"
            prediction["physical_variable"] = "tool retention interface condition"
            prediction["survival_prediction"] = "observed interface condition remains within this mechanism's allowed signatures"
            prediction["death_prediction"] = "observed interface condition matches a signature excluded by this mechanism"
            prediction["observables"] = [{
                "observable_id": "TOOL-RETENTION",
                "prediction_axis_id": "AXIS-TOOL-RETENTION",
                "measurand": "tool retention interface condition",
                "unit": "categorical",
                "target_boundary": "retention knob and toolholder interface",
                "operating_window": "historical reconstruction only; no machine operation or fault reproduction",
                "collection_mode": "retrospective_records",
                "outcome_dimension": "retention_interface_condition",
                "outcome_partition_basis": "At the inspection boundary each retention-knob condition is classified into one mutually exclusive morphology class; uncertain morphology remains unresolved.",
                "outcome_space": ["retention_knob_intact", "retention_knob_fractured", "retention_knob_worn"],
                "expected_signatures": signatures,
                "signature_effects": {
                    "retention_knob_intact": ("consistent" if "retention_knob_intact" in signatures else "unresolved"),
                    "retention_knob_fractured": ("consistent" if "retention_knob_fractured" in signatures else "unresolved"),
                    "retention_knob_worn": ("consistent" if "retention_knob_worn" in signatures else "unresolved"),
                },
                "measurement_sources": ["preserved dropped tool and retention knob; approved visual inspection"],
                "safe_constraints": "inspect only after isolation and secure tool; no spindle access while energized",
                "blind_spots": "external morphology may not reveal internal gripper condition",
            }]
        for action in p["actions"]:
            action["measure"] = "tool retention interface condition"
            action["target_boundary"] = "retention knob and toolholder interface"
            action["state_window"] = "historical reconstruction only; no machine operation or fault reproduction"
            action["prediction_alignment"] = [
                {"prediction_id": pid, "observable_id": "TOOL-RETENTION",
                 "physical_variable": "tool retention interface condition",
                 "trigger_window": "fault active", "work_state": "machine enabled"}
                for pid in action["covered_prediction_ids"]
            ]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(result["engine_observable_action_ids"], ["OBS-TOOL-RETENTION"])
        generated = [a for a in result["plan"]["actions"] if a["origin"] == "engine_observable"]
        self.assertEqual(len(generated), 1)
        self.assertIn("outcome partition", generated[0]["decision_basis"])


    def test_rejects_mechanism_prediction_without_explicit_design_preconditions(self):
        p = packet()
        del p["mechanism_predictions"][0]["mechanism_preconditions"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("mechanism_preconditions" in e for e in result["errors"]))


    def test_accepts_engine_owned_jointly_required_candidate_hypothesis(self):
        p = packet()
        row = p["candidate_views"]["rows"][0]
        row["view_row_id"] = "CAND-JOINT"
        row["explanation_claim"] = "M1 and M2 are jointly necessary in one complete causal explanation"
        row["composition_type"] = "jointly_required"
        row["member_registrations"] = [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1",
             "causal_role": "initiating physical failure", "necessity_basis_ref": "NECESSITY-1",
             "falsification_axis_ref": "AXIS-M1"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2",
             "causal_role": "sequence confirmation failure", "necessity_basis_ref": "NECESSITY-2",
             "falsification_axis_ref": "AXIS-M2"},
        ]
        row["joint_explanation"] = {
            "joint_relation": "AND", "full_symptom_coverage": True,
            "every_member_necessary": True, "independently_falsifiable": True,
            "alternatives_separated": True, "not_multisite_same_mechanism": True,
            "causal_links": [{
                "from_mechanism_id": "M1", "to_mechanism_id": "M2",
                "causal_basis_ref": "CAUSAL-LINK-1"
            }]
        }
        p["candidate_views"]["rows"] = [row]
        p["candidate_views"]["candidate_count"] = 1
        p["candidate_views"]["sigma"] = 0.4
        p["candidate_ids"] = ["CAND-JOINT"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(result["plan"]["candidate_views"]["rows"][0]["composition_type"], "jointly_required")

    def test_rejects_joint_candidate_without_member_necessity(self):
        p = packet()
        row = p["candidate_views"]["rows"][0]
        row["composition_type"] = "jointly_required"
        row["member_registrations"] = [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1",
             "causal_role": "role 1", "necessity_basis_ref": "N1", "falsification_axis_ref": "A1"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2",
             "causal_role": "role 2", "necessity_basis_ref": "N2", "falsification_axis_ref": "A2"},
        ]
        row["joint_explanation"] = {
            "joint_relation": "AND", "full_symptom_coverage": True,
            "every_member_necessary": False, "independently_falsifiable": True,
            "alternatives_separated": True, "not_multisite_same_mechanism": True,
            "causal_links": [{"from_mechanism_id": "M1", "to_mechanism_id": "M2", "causal_basis_ref": "LINK"}]
        }
        p["candidate_views"]["rows"] = [row]
        p["candidate_views"]["candidate_count"] = 1
        p["candidate_views"]["sigma"] = 0.4
        p["candidate_ids"] = ["CAND-1"]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("D1 qualification flags" in e for e in result["errors"]))

    def test_candidate_view_sigma_must_equal_candidate_row_scores(self):
        p = packet()
        p["candidate_views"]["sigma"] = 0.9
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("sigma" in e for e in result["errors"]))


    def test_jointly_required_candidate_can_be_separated_by_synchronized_multi_channel_action(self):
        p = packet()
        p["engine_mechanism_ids"].append("M3")
        p["mechanism_identity_snapshots"].append(
            {"mechanism_id": "M3", "registration_id": "REG-3", "revision_id": "REV-3"}
        )
        p["mechanism_predictions"].append({
            "prediction_id": "P3", "mechanism_id": "M3", "registration_id": "REG-3", "revision_id": "REV-3",
            "prediction_axis_id": "AXIS-SEQ", "mechanism_preconditions": "a third independent feedback mechanism exists; requires confirmation",
            "physical_variable": "synchronized sequence state", "trigger_window": "tool-change sequence",
            "work_state": "controlled diagnostic window", "survival_prediction": "sequence follows the M3-specific pattern",
            "death_prediction": "sequence contradicts the M3-specific pattern"
        })
        shared_channels = [
            {"channel_id": "physical_state", "measurand": "actual actuator state", "unit": "state", "source": "safe physical observation"},
            {"channel_id": "plc_feedback", "measurand": "PLC feedback input", "unit": "boolean", "source": "PLC I/O monitor"},
            {"channel_id": "release_output", "measurand": "release output", "unit": "boolean", "source": "PLC output trace"},
        ]
        pattern_a = {"physical_state": "not_at_position", "plc_feedback": "high", "release_output": "on"}
        pattern_b = {"physical_state": "at_position", "plc_feedback": "high", "release_output": "off"}
        for prediction, supported, contradicted in (
            (p["mechanism_predictions"][0], [pattern_a], [pattern_b]),
            (p["mechanism_predictions"][1], [pattern_a], [pattern_b]),
            (p["mechanism_predictions"][2], [pattern_b], [pattern_a]),
        ):
            prediction["prediction_axis_id"] = "AXIS-SEQ"
            prediction["physical_variable"] = "synchronized sequence state"
            prediction["trigger_window"] = "tool-change sequence"
            prediction["work_state"] = "controlled diagnostic window"
            prediction["observables"] = [{
                "observable_id": "SYNC-SEQUENCE", "prediction_axis_id": "AXIS-SEQ",
                "measurand": "synchronized sequence state", "unit": "channel vector",
                "target_boundary": "physical actuator state, PLC feedback and release output",
                "operating_window": "controlled diagnostic window; no fault reproduction",
                "collection_mode": "instrumented_measurement",
                "measurement_sources": ["time-synchronized PLC I/O and safe physical observation"],
                "safe_constraints": "no interlock bypass; site authorization required",
                "blind_spots": "channel synchronization and visibility may be incomplete",
                "channels": shared_channels,
                "expected_patterns": (
                    [{"channel_signatures": pattern, "interpretation": "consistent"} for pattern in supported]
                    + [{"channel_signatures": pattern, "interpretation": "inconsistent"} for pattern in contradicted]
                ),
            }]
        for action in p["actions"]:
            action["measure"] = "synchronized sequence state"
            action["target_boundary"] = "physical actuator state, PLC feedback and release output"
            action["state_window"] = "controlled diagnostic window; no fault reproduction"
            action["trigger_window"] = "tool-change sequence"
            action["work_state"] = "controlled diagnostic window"
            action["prediction_alignment"] = [
                {"prediction_id": pid, "observable_id": "SYNC-SEQUENCE",
                 "physical_variable": "synchronized sequence state",
                 "trigger_window": "tool-change sequence",
                 "work_state": "controlled diagnostic window"}
                for pid in action["covered_prediction_ids"]
            ]
        joint = p["candidate_views"]["rows"][0]
        joint["view_row_id"] = "CAND-JOINT"
        joint["composition_type"] = "jointly_required"
        joint["explanation_claim"] = "M1 and M2 are jointly necessary for the complete sequence explanation"
        joint["member_registrations"] = [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1",
             "causal_role": "first required causal stage", "necessity_basis_ref": "NEC-1", "falsification_axis_ref": "AXIS-SEQ"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2",
             "causal_role": "second required causal stage", "necessity_basis_ref": "NEC-2", "falsification_axis_ref": "AXIS-SEQ"},
        ]
        joint["joint_explanation"] = {
            "joint_relation": "AND", "full_symptom_coverage": True, "every_member_necessary": True,
            "independently_falsifiable": True, "alternatives_separated": True,
            "not_multisite_same_mechanism": True,
            "causal_links": [{"from_mechanism_id": "M1", "to_mechanism_id": "M2", "causal_basis_ref": "LINK-1"}],
        }
        alternative = candidate_row("CAND-ALT", 2, "M3", "REG-3", "REV-3", 0.4)
        p["candidate_views"]["rows"] = [joint, alternative]
        p["candidate_views"]["candidate_count"] = 2
        p["candidate_views"]["sigma"] = 0.8
        p["candidate_ids"] = ["CAND-JOINT", "CAND-ALT"]
        p["strategy_reasoning"]["information_requests"][0]["action_id"] = "OBS-SYNC-SEQUENCE"
        pool_result = assemble_action_pool(p)
        self.assertEqual(pool_result["status"], "assembled", pool_result.get("errors"))
        reviews = {
            action["action_id"]: {
                "safety_status": "pass", "feasibility_status": "pass", "measurement_validity": "pass",
                "reversible": True, "fault_window_preserved": True,
                "measurement_reliability": 0.99 if action["action_id"] == "OBS-SYNC-SEQUENCE" else 0.8,
                "estimated_minutes": 8 if action["action_id"] == "OBS-SYNC-SEQUENCE" else 10,
                "intrusion_level": 1,
            }
            for action in pool_result["plan"]["actions"]
        }
        selected = select_next_action(pool_result, global_safety_status="pass", site_reviews=reviews)
        self.assertEqual(selected["status"], "no_action")
        self.assertEqual(selected["selection_state"], "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT")
        self.assertNotIn("selected_action_id", selected)


    def test_jointly_required_candidate_causal_links_must_connect_every_member(self):
        row = candidate_row("C-JOINT", 1, "M1", "REG-1", "REV-1", 0.4)
        row["composition_type"] = "jointly_required"
        row["member_registrations"] = [
            {"mechanism_id": mid, "registration_id": "REG-" + mid, "revision_id": "REV-" + mid,
             "causal_role": "role " + mid, "necessity_basis_ref": "NEC-" + mid,
             "falsification_axis_ref": "AXIS-" + mid}
            for mid in ["M1", "M2", "M3"]
        ]
        row["joint_explanation"] = {
            "joint_relation": "AND", "full_symptom_coverage": True,
            "every_member_necessary": True, "independently_falsifiable": True,
            "alternatives_separated": True, "not_multisite_same_mechanism": True,
            "causal_links": [{"from_mechanism_id": "M1", "to_mechanism_id": "M2", "causal_basis_ref": "LINK-1"}],
        }
        identities = {
            mid: {"registration_id": "REG-" + mid, "revision_id": "REV-" + mid}
            for mid in ["M1", "M2", "M3"]
        }
        views, errors = _validate_candidate_views(
            {"candidate_views": {"snapshot_id": "SNAP", "candidate_count": 1, "sigma": 0.4, "rows": [row]}},
            ["M1", "M2", "M3"], identities,
        )
        self.assertIsNone(views)
        self.assertTrue(any("do not connect every" in error for error in errors))


    def test_runtime_preserves_unresolved_categorical_predictions(self):
        p = packet()
        for item, signatures in zip(
            p["mechanism_predictions"],
            [["during_tool_change", "during_spindle_run"], ["during_spindle_run"]],
        ):
            item["prediction_axis_id"] = "AXIS-DROP-EVENT"
            item["physical_variable"] = "tool-drop event phase"
            outcome_space = ["during_tool_change", "during_spindle_run"]
            effects = {
                outcome: ("consistent" if outcome in signatures else "unresolved")
                for outcome in outcome_space
            }
            item["observables"] = [{
                "observable_id": "DROP-EVENT",
                "prediction_axis_id": "AXIS-DROP-EVENT",
                "measurand": "tool-drop event phase",
                "unit": "categorical event signature",
                "target_boundary": "CNC event sequence and tool retention boundary",
                "operating_window": "next naturally occurring drop; no forced reproduction",
                "collection_mode": "retrospective_records",
                "outcome_dimension": "drop_phase",
                "outcome_partition_basis": "The exact release instant is assigned to one mutually exclusive phase interval; phase boundaries and record resolution require site review.",
                "outcome_space": outcome_space,
                "expected_signatures": signatures,
                "signature_effects": effects,
                "measurement_sources": ["existing CNC history and operator record"],
                "safe_constraints": "no machine operation or fault reproduction",
                "blind_spots": "event timing may be incomplete",
            }]
        for action in p["actions"]:
            action["measure"] = "tool-drop event phase"
            action["target_boundary"] = "CNC event sequence and tool retention boundary"
            action["state_window"] = "next naturally occurring drop; no forced reproduction"
            action["prediction_alignment"] = [
                {"prediction_id": pid, "observable_id": "DROP-EVENT",
                 "physical_variable": "tool-drop event phase",
                 "trigger_window": "fault active", "work_state": "machine enabled"}
                for pid in action["covered_prediction_ids"]
            ]
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        action = next(a for a in result["plan"]["actions"] if a["origin"] == "engine_observable")
        branch = next(b for b in action["prediction_matrix"] if b["outcome"] == "during_tool_change")
        self.assertEqual(branch["mechanism_effects"][0]["interpretation"], "consistent")
        self.assertEqual(branch["mechanism_effects"][1]["interpretation"], "unresolved")


    def test_runtime_integrates_structurally_triggered_experience_atom(self):
        p = packet()
        p["experience_atoms"] = [{
            "atom_id": "B4-OUTSIDE-IN-01", "source_id": "B4", "source_grade": "B",
            "lineage": "布衣说电气", "source_domain": "electrical", "source_observation": "output absent after automatic command",
            "source_intervention": "not provided", "source_result": "not provided", "source_resolution": "not closed loop",
            "causal_invariant": "an external permissive can interrupt output without internal output-stage failure",
            "trigger_signature": "automatic command with missing output and unresolved permissive",
            "required_structure": ["command_to_permissive_edge", "permissive_to_output_edge"],
            "predicted_observables": ["permissive status differs between competing paths"],
            "contrary_observables": ["permissive remains stable and output still absent"],
            "transferable_part": "check an accessible external permissive",
            "nontransferable_part": "source relay identity and wiring",
            "misuse_boundary": "do not infer a permissive device exists",
            "transferable_invariant": "check an accessible external permissive before invasive internal inspection",
            "nontransferable_constraints": "do not assume the target machine has the source device's relay or wiring",
            "trigger": {"required_fact_ids": ["F_OUTPUT_MISSING"], "required_unknown_ids": ["U_EXTERNAL_PERMISSIVE"],
                "any_fact_ids": ["F_AUTO_MODE"], "forbidden_fact_ids": [],
                "required_path_roles": ["command", "permissive", "output"], "required_failure_classes": ["control_path_failure"]},
            "target_mapping": {"mapping_id": "MAP-OUT", "source_role": "external permissive boundary",
                "target_role": "target external enable boundary", "mapping_evidence_fact_ids": ["F_OUTPUT_MISSING"],
                "target_object": "existing external enable status", "target_measure": "read existing status without changing machine state",
                "state_window": "fault active", "goal": "separate external permissive from downstream output failure",
                "instrument_or_source": "existing operator display or status record", "cost": "low",
                "blind_spots": "display does not prove physical output", "recovery": "no state change", "atomic": True,
                "mechanism_ids": ["M1", "M2"], "covered_prediction_ids": ["P1", "P2"],
                "outcomes": [
                    {"outcome": "permissive absent", "next_path": "Engine reviews upstream enable chain",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"}, {"mechanism_id": "M2", "interpretation": "unresolved"}]},
                    {"outcome": "permissive present", "next_path": "Engine reviews downstream output path",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "supports"}]}
                ]}
        }]
        p["experience_case_context"] = {"owner": "Engine", "snapshot_id": "SNAP-1",
            "engine_fact_registry": [
                {"fact_id": "F_OUTPUT_MISSING", "epistemic_status": "observed", "source_ref": "FACT-1"},
                {"fact_id": "F_AUTO_MODE", "epistemic_status": "observed", "source_ref": "FACT-2"},
                {"fact_id": "U_EXTERNAL_PERMISSIVE", "epistemic_status": "unknown", "source_ref": "UNKNOWN-1"}
            ],
            "observed_fact_ids": ["F_OUTPUT_MISSING", "F_AUTO_MODE"],
            "unknown_ids": ["U_EXTERNAL_PERMISSIVE"], "path_roles": ["command", "permissive", "output"],
            "failure_classes": ["control_path_failure"], "structure_relations": ["command_to_permissive_edge", "permissive_to_output_edge"]}
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        atom_actions = [a for a in result["plan"]["actions"] if a.get("experience_atom_id") == "B4-OUTSIDE-IN-01"]
        self.assertEqual(len(atom_actions), 1)
        self.assertEqual(atom_actions[0]["safety_status"], "unknown")
        self.assertEqual(result["plan"]["experience_atom_audit"][0]["status"], "compiled")

    def test_runtime_rejects_atom_without_required_structural_role(self):
        p = packet()
        p["experience_atoms"] = [{
            "atom_id": "D4-ATOM", "source_id": "D4", "source_grade": "B", "lineage": "道电份子",
            "source_domain": "electrical", "source_observation": "input/output discrepancy", "source_intervention": "not provided",
            "source_result": "not provided", "source_resolution": "not closed loop", "causal_invariant": "trace the transfer boundary",
            "trigger_signature": "input present and output absent", "required_structure": ["input_to_transfer_edge"],
            "predicted_observables": ["input present and output absent"], "contrary_observables": ["input and output present"],
            "transferable_part": "trace the boundary", "nontransferable_part": "source topology",
            "misuse_boundary": "requires matching structure", "transferable_invariant": "trace the transfer boundary",
            "nontransferable_constraints": "do not assume source topology",
            "trigger": {"required_fact_ids": [], "required_unknown_ids": ["U-X"], "any_fact_ids": [],
                "forbidden_fact_ids": [], "required_path_roles": ["input", "transfer", "output"],
                "required_failure_classes": ["transfer_failure"]}, "target_mapping": {}
        }]
        p["experience_case_context"] = {"owner": "Engine", "snapshot_id": "SNAP-1",
            "engine_fact_registry": [{"fact_id": "U-X", "epistemic_status": "unknown", "source_ref": "UNKNOWN-X"}],
            "observed_fact_ids": [], "unknown_ids": ["U-X"],
            "path_roles": ["input", "output"], "failure_classes": ["transfer_failure"], "structure_relations": ["input_to_transfer_edge"]}
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled")
        self.assertEqual(result["plan"]["experience_atom_audit"][0]["status"], "rejected")
        self.assertFalse(any(a.get("experience_atom_id") == "D4-ATOM" for a in result["plan"]["actions"]))


    def test_runtime_rejects_atom_context_from_stale_engine_snapshot(self):
        p = packet()
        p["experience_atoms"] = [{"atom_id": "D4-STALE"}]
        p["experience_case_context"] = {"owner": "Engine", "snapshot_id": "SNAP-OLD"}
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "experience_atom_error")
        self.assertTrue(any("exact current Engine candidate snapshot" in e for e in result["errors"]))


    def test_runtime_stage_one_returns_operators_before_any_case_application(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        p["experience_case_context"] = atom_context
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "experience_atom_candidates_ready", result)
        self.assertEqual(result["action_generation"], "none_stage_1_retrieval_only")
        self.assertEqual(result["experience_atom_candidates"]["candidate_atoms"][0]["atom_id"], "D4")
        self.assertEqual(result["experience_atom_candidates"]["candidate_operators"][0]["operator_id"], "K04")
        self.assertNotIn("actions", result)

    def test_runtime_accepts_separate_static_catalog_and_case_application(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        p["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        p["experience_case_context"] = atom_context
        frozen_catalog = copy.deepcopy(p["experience_atom_catalog"])
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled", result)
        atom_actions = [a for a in result["plan"]["actions"] if a.get("experience_atom_id") == "D4"]
        self.assertEqual(len(atom_actions), 1)
        self.assertEqual(atom_actions[0]["action_policy_check"]["status"], "accepted_for_planning_only")
        self.assertTrue(atom_actions[0]["action_policy_check"]["checked_before_strategy_ranking"])
        self.assertEqual(p["experience_atom_catalog"], frozen_catalog)
        self.assertEqual(result["plan"]["experience_atom_audit"][0]["status"], "compiled")

    def test_runtime_checks_operator_tagged_base_actions_not_only_experience_actions(self):
        p = packet()
        p["actions"][0]["strategy_operator_id"] = "K01"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "action_policy_rejected", result)

    def test_runtime_rejects_operator_action_without_structured_policy_contract(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        application["operator_application"].pop("action_policy_contract")
        p["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        p["experience_case_context"] = atom_context
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "action_policy_rejected", result)

    def test_runtime_rejects_model_asserted_g0_without_engine_owned_pass(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        p["experience_atom_applications"] = [static_atom_app("SNAP-1")]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        atom_context["safety_assessment"]["G0_status"] = "unknown"
        p["experience_case_context"] = atom_context
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "action_policy_rejected", result)
        self.assertTrue(any("G0_not_passed" in str(error) for error in result["errors"]))

    def test_compiled_experience_action_enters_strategy_ranking(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        p["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        p["experience_case_context"] = atom_context

        # Existing requests remain present to satisfy the three-method audit,
        # but are not currently executable. The case-bound experience request
        # must be evaluated and ranked using the operator retrieved for SNAP-1.
        for request in p["strategy_reasoning"]["information_requests"]:
            request["availability"] = "unavailable"
            request["access_status"] = "blocked"
            request["safety_status"] = "blocked"

        mapping = application["target_mapping"]
        expected_outcomes = [
            {
                "outcome_id": row["outcome_id"],
                "operator_branch_id": row["operator_branch_id"],
                "outcome": row["outcome"],
                "next_path": row["next_path"],
                "mechanism_effects": copy.deepcopy(row["mechanism_effects"]),
            }
            for row in mapping["outcomes"]
        ]
        action_id = f"EXPATOM-{application['atom_id']}-{mapping['mapping_id']}"
        p["strategy_reasoning"]["information_requests"].append({
            "request_id": "R-EXP",
            "action_id": action_id,
            "target_unknown": "transfer boundary",
            "target_boundary": mapping["target_role"],
            "question": mapping["target_measure"],
            "source_type": "approved_measurement",
            "availability": "confirmed",
            "access_status": "pass",
            "safety_status": "pass",
            "burden_level": 1,
            "intrusion_level": 0,
            "experience_atom_id": application["atom_id"],
            "strategy_operator_id": application["strategy_operator_id"],
            "operator_application": copy.deepcopy(application["operator_application"]),
            "expected_outcomes": expected_outcomes,
        })
        add_method_v2_artifacts(p, application, atom_context, "R-EXP")

        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled", result)
        strategy = result["plan"]["strategy_evaluation"]
        self.assertEqual(strategy["status"], "selected", strategy)
        self.assertEqual(strategy["selected_request_id"], "R-EXP", strategy)
        self.assertEqual(strategy["selected_experience_atom_id"], "D4")
        self.assertEqual(strategy["selected_strategy_operator_id"], "K04")
        self.assertIn(action_id, strategy["ranked_action_ids"])
        self.assertIn(action_id, [a["action_id"] for a in result["plan"]["actions"]])

    def test_engine_to_knife_runtime_uses_physical_alignment_to_rank_first_action(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        p["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        p["experience_case_context"] = atom_context

        mapping = application["target_mapping"]
        expected_outcomes = [
            {
                "outcome_id": row["outcome_id"],
                "operator_branch_id": row["operator_branch_id"],
                "outcome": row["outcome"],
                "next_path": row["next_path"],
                "mechanism_effects": copy.deepcopy(row["mechanism_effects"]),
            }
            for row in mapping["outcomes"]
        ]
        # Give all three requests the same predicted information value. R2 is
        # cheaper than the experience request, but only R-EXP is linked to the
        # transition, loaded interface and relevant physical dimension.
        comparable_outcomes = copy.deepcopy(expected_outcomes)
        prediction_by_mechanism = {"M1": "P1", "M2": "P2"}
        for branch in comparable_outcomes:
            for effect in branch["mechanism_effects"]:
                effect["prediction_id"] = prediction_by_mechanism[effect["mechanism_id"]]
        for request in p["strategy_reasoning"]["information_requests"]:
            request["expected_outcomes"] = copy.deepcopy(comparable_outcomes)
        action_id = f"EXPATOM-{application['atom_id']}-{mapping['mapping_id']}"
        p["strategy_reasoning"]["information_requests"].append({
            "request_id": "R-EXP",
            "action_id": action_id,
            "target_unknown": "transfer boundary",
            "target_boundary": mapping["target_role"],
            "question": mapping["target_measure"],
            "source_type": "approved_measurement",
            "availability": "confirmed",
            "access_status": "pass",
            "safety_status": "pass",
            "burden_level": 1,
            "intrusion_level": 0,
            "experience_atom_id": application["atom_id"],
            "strategy_operator_id": application["strategy_operator_id"],
            "operator_application": copy.deepcopy(application["operator_application"]),
            "expected_outcomes": expected_outcomes,
        })
        add_method_v2_artifacts(p, application, atom_context, "R-EXP")

        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled", result)
        strategy = result["plan"]["strategy_evaluation"]
        self.assertEqual(strategy["status"], "selected", strategy)
        self.assertEqual(strategy["ranked_request_ids"][0], "R-EXP", strategy)
        self.assertEqual(strategy["selection_basis"]["physical_alignment_score"], 5)
        self.assertEqual(result["plan"].get("selected_action_id"), None)

    def _motion_backtrace_fixture(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        add_method_v2_artifacts(p, application, atom_context, "R1")
        scan = p["strategy_reasoning"]["physical_backtrace_scan"]
        request = next(row for row in p["strategy_reasoning"]["information_requests"]
                       if row["request_id"] == "R1")
        target_unknown = "coupled-motion topology"
        target_boundary = "Z-carried cable and hose path"
        request["target_unknown"] = target_unknown
        request["target_boundary"] = target_boundary
        relevant = next(row for row in scan["dimension_assessments"] if row["status"] == "relevant")
        relevant["physical_boundary"] = target_boundary
        relevant["field_check"] = "Map every cable, hose and linkage that moves with Z during the original event."
        relevant["candidate_request_ids"] = ["R1"]
        scan["first_divergent_boundary_assessment"]["physical_boundary"] = target_boundary
        scan["first_divergent_boundary_assessment"]["candidate_request_ids"] = ["R1"]
        scan["load_path_assessment"]["transfer_interface"] = target_boundary
        scan["load_path_assessment"]["candidate_request_ids"] = ["R1"]
        scan["partition_test_assessment"]["partition_boundary"] = target_boundary
        scan["partition_test_assessment"]["candidate_request_ids"] = ["R1"]
        scan["selected_action_mapping"]["request_id"] = "R1"
        scan["selected_action_mapping"]["physical_boundary"] = target_boundary
        scan["selected_action_mapping"]["field_feasibility_basis"] = "Non-invasive visual tracing of the moving cable/hose path by a qualified technician."
        scan["selected_action_mapping"]["why_first"] = "The actual moving components and their shared flexible paths are not yet mapped."
        scan["dynamic_dependency_assessment"] = {
            "dependency_type": "motion_phase",
            "dependency_observation": "The fault is reported during Z-axis downward travel.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "comparison_states": ["Z stationary", "Z descending"],
            "candidate_request_ids": ["R1"],
        }
        scan["coupled_motion_assessment"] = {
            "status": "unknown",
            "reason": "Z-axis motion is observed, but the physical cables, hoses and linkages carried by Z are not yet mapped.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "trigger_event_type": "motion_phase",
            "target_unknown": target_unknown,
            "target_boundary": target_boundary,
            "candidate_request_ids": ["R1"],
        }
        return p, scan

    def test_coupled_motion_review_is_mandatory(self):
        p, scan = self._motion_backtrace_fixture()
        scan.pop("coupled_motion_assessment")
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("coupled_motion_assessment is required" in error for error in errors))

    def test_position_dependent_fault_cannot_dismiss_coupled_motion(self):
        p, scan = self._motion_backtrace_fixture()
        scan["coupled_motion_assessment"] = {
            "status": "not_indicated",
            "reason": "No coupled motion was considered.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "trigger_event_type": "none",
            "candidate_request_ids": [],
        }
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("position/motion-phase faults cannot dismiss" in error for error in errors))

    def test_unknown_coupled_motion_must_be_the_first_mapped_action(self):
        p, scan = self._motion_backtrace_fixture()
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertEqual(errors, [], errors)
        scan["selected_action_mapping"]["request_id"] = "R2"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("must be resolved by the first mapped diagnostic action" in error for error in errors))

    def test_unknown_feedback_path_must_be_resolved_by_first_action(self):
        p, scan = self._motion_backtrace_fixture()
        dimensions = [
            "connector_contact", "cable_flex", "moisture_contamination",
            "shielding_termination", "protective_earth_bond",
            "power_feedback_separation", "source_receiver_signal_state",
        ]
        scan["feedback_signal_integrity_assessment"] = {
            "status": "unknown",
            "reason": "The alarm path includes encoder feedback, but connector, shield and cable topology are not yet known.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "signal_type": "encoder_feedback",
            "target_unknown": "coupled-motion topology",
            "target_boundary": "Z-carried cable and hose path",
            "candidate_request_ids": ["R1"],
            "integrity_dimension_assessments": [
                {
                    "dimension": dimension,
                    "status": "unknown" if dimension == "cable_flex" else "not_relevant",
                    "reason": "The moving feedback path is not yet mapped." if dimension == "cable_flex"
                             else "No current Engine fact indicates this failure mode in the synthetic fixture.",
                    "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
                    **({"target_boundary": "Z-carried cable and hose path", "candidate_request_ids": ["R1"]}
                       if dimension == "cable_flex" else {"candidate_request_ids": []}),
                }
                for dimension in dimensions
            ],
        }
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertEqual(errors, [], errors)
        scan["selected_action_mapping"]["request_id"] = "R2"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("feedback path must be addressed by the first mapped diagnostic action" in error
                            for error in errors))

    def test_relevant_feedback_review_requires_grounded_integrity_dimensions(self):
        p, scan = self._motion_backtrace_fixture()
        dimensions = [
            "connector_contact", "cable_flex", "moisture_contamination",
            "shielding_termination", "protective_earth_bond",
            "power_feedback_separation", "source_receiver_signal_state",
        ]
        scan["feedback_signal_integrity_assessment"] = {
            "status": "relevant",
            "reason": "The current servo feedback symptom and moving cable path make signal integrity a live explanation.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "signal_type": "position_feedback",
            "target_unknown": "coupled-motion topology",
            "target_boundary": "Z-carried cable and hose path",
            "candidate_request_ids": ["R1"],
            "integrity_dimension_assessments": [
                {
                    "dimension": dimension,
                    "status": "relevant",
                    "reason": "This is a possible physical failure boundary in the feedback signal path.",
                    "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
                    "target_boundary": "Z-carried cable and hose path",
                    "candidate_request_ids": ["R1"],
                }
                for dimension in dimensions
            ],
        }
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertEqual(errors, [], errors)
        scan["feedback_signal_integrity_assessment"]["integrity_dimension_assessments"][0]["dimension"] = "random_pin_scan"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("invalid dimension" in error or "must cover every connector/cable" in error for error in errors))

    def test_unknown_energy_medium_must_be_identified_by_first_action(self):
        p, scan = self._motion_backtrace_fixture()
        scan["energy_medium_assessment"] = {
            "status": "unknown",
            "medium": "unknown",
            "reason": "The physical source/medium of the moving path is not established by current Engine facts.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "target_unknown": "coupled-motion topology",
            "target_boundary": "Z-carried cable and hose path",
            "candidate_request_ids": ["R1"],
        }
        scan["load_path_assessment"]["energy_medium"] = "unknown"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertEqual(errors, [], errors)
        scan["selected_action_mapping"]["request_id"] = "R2"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("unknown energy medium must be resolved" in error for error in errors))

    def test_malformed_unknown_energy_medium_candidate_list_fails_closed_without_exception(self):
        p, scan = self._motion_backtrace_fixture()
        scan["energy_medium_assessment"] = {
            "status": "unknown",
            "medium": "unknown",
            "reason": "Source medium is not established.",
            "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "target_unknown": "energy medium and source path",
            "target_boundary": "Z-carried cable and hose path",
            "candidate_request_ids": None,
        }
        scan["load_path_assessment"]["energy_medium"] = "unknown"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("requires candidate_request_ids" in error for error in errors))

    def test_load_path_energy_medium_must_match_structured_assessment(self):
        p, scan = self._motion_backtrace_fixture()
        scan["load_path_assessment"]["energy_medium"] = "hydraulic_oil"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("must match energy_medium_assessment.medium" in error for error in errors))

    def test_relevant_specialized_protocol_must_map_to_the_first_action(self):
        p, scan = self._motion_backtrace_fixture()
        row = next(
            item for item in scan["protocol_applicability_assessment"]["reviews"]
            if item["protocol_id"] == "servo_drive_supply_and_load"
        )
        row.update({
            "status": "relevant",
            "reason": "Servo feedback is intermittent during coupled motion, so the drive/feedback supply path must be assessed.",
            "target_unknown": "coupled-motion topology",
            "target_boundary": "Z-carried cable and hose path",
            "candidate_request_ids": ["R1"],
        })
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertEqual(errors, [], errors)
        scan["selected_action_mapping"]["request_id"] = "R2"
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("must map to at least one relevant/unknown reusable protocol" in error for error in errors))

    def test_protocol_applicability_review_requires_every_protocol_exactly_once(self):
        p, scan = self._motion_backtrace_fixture()
        scan["protocol_applicability_assessment"]["reviews"].pop()
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("must review every required reusable protocol exactly once" in error for error in errors))

    def test_not_indicated_protocol_cannot_claim_a_candidate_action(self):
        p, scan = self._motion_backtrace_fixture()
        row = scan["protocol_applicability_assessment"]["reviews"][0]
        row["candidate_request_ids"] = ["R1"]
        errors = _validate_physical_backtrace_scan(
            scan, p["engine_mechanism_ids"], p["engine_fact_registry"],
            p["strategy_reasoning"]["functional_path"],
            p["strategy_reasoning"]["information_requests"],
        )
        self.assertTrue(any("not_indicated protocol" in error for error in errors))

    def test_runtime_rejects_case_bound_experience_that_omits_method_v2_protocol(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        p["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        p["experience_case_context"] = atom_context
        for request in p["strategy_reasoning"]["information_requests"]:
            request["availability"] = "unavailable"
            request["access_status"] = "blocked"
            request["safety_status"] = "blocked"
        mapping = application["target_mapping"]
        p["strategy_reasoning"]["information_requests"].append({
            "request_id": "R-EXP", "action_id": f"EXPATOM-{application['atom_id']}-{mapping['mapping_id']}",
            "target_unknown": "transfer boundary", "target_boundary": mapping["target_role"],
            "question": mapping["target_measure"], "source_type": "approved_measurement",
            "availability": "confirmed", "access_status": "pass", "safety_status": "pass",
            "burden_level": 1, "intrusion_level": 0,
            "experience_atom_id": application["atom_id"],
            "strategy_operator_id": application["strategy_operator_id"],
            "operator_application": copy.deepcopy(application["operator_application"]),
            "expected_outcomes": [
                {"outcome_id": row["outcome_id"], "operator_branch_id": row["operator_branch_id"],
                 "outcome": row["outcome"], "next_path": row["next_path"],
                 "mechanism_effects": copy.deepcopy(row["mechanism_effects"])}
                for row in mapping["outcomes"]
            ],
        })
        add_method_v2_artifacts(p, application, atom_context, "R-EXP")
        p["strategy_reasoning"].pop("strategy_protocol_version")
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "strategy_rejected", result)
        self.assertTrue(any("require strategy_protocol_version=method_execution_v2" in e for e in result["errors"]))

    def test_experience_changes_action_choice_against_same_case_without_experience(self):
        # Paired comparison: same Engine snapshot, candidate set, base actions and
        # mentor requests. Only the case-bound D4/K04 experience application differs.
        baseline_packet = packet()
        for request in baseline_packet["strategy_reasoning"]["information_requests"]:
            for branch in request["expected_outcomes"]:
                for effect in branch["mechanism_effects"]:
                    effect["interpretation"] = "unresolved"
        baseline = assemble_action_pool(baseline_packet)
        self.assertEqual(baseline["status"], "assembled", baseline)
        self.assertEqual(baseline["plan"]["strategy_evaluation"]["status"], "blocked")
        self.assertNotIn("selected_request_id", baseline["plan"]["strategy_evaluation"])

        experienced_packet = packet()
        for request in experienced_packet["strategy_reasoning"]["information_requests"]:
            for branch in request["expected_outcomes"]:
                for effect in branch["mechanism_effects"]:
                    effect["interpretation"] = "unresolved"
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        experienced_packet["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        experienced_packet["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        experienced_packet["experience_case_context"] = atom_context
        mapping = application["target_mapping"]
        experienced_packet["strategy_reasoning"]["information_requests"].append({
            "request_id": "R-EXP",
            "action_id": f"EXPATOM-{application['atom_id']}-{mapping['mapping_id']}",
            "target_unknown": "transfer boundary",
            "target_boundary": mapping["target_role"],
            "question": mapping["target_measure"],
            "source_type": "approved_measurement",
            "availability": "confirmed",
            "access_status": "pass",
            "safety_status": "pass",
            "burden_level": 0,
            "intrusion_level": 0,
            "experience_atom_id": application["atom_id"],
            "strategy_operator_id": application["strategy_operator_id"],
            "operator_application": copy.deepcopy(application["operator_application"]),
            "expected_outcomes": [
                {
                    "outcome_id": row["outcome_id"],
                    "operator_branch_id": row["operator_branch_id"],
                    "outcome": row["outcome"],
                    "next_path": row["next_path"],
                    "mechanism_effects": copy.deepcopy(row["mechanism_effects"]),
                }
                for row in mapping["outcomes"]
            ],
        })
        add_method_v2_artifacts(experienced_packet, application, atom_context, "R-EXP")
        experienced = assemble_action_pool(experienced_packet)
        self.assertEqual(experienced["status"], "assembled", experienced)
        strategy = experienced["plan"]["strategy_evaluation"]
        self.assertEqual(strategy["status"], "selected", strategy)
        self.assertEqual(strategy["selected_request_id"], "R-EXP")
        self.assertEqual(strategy["selected_experience_atom_id"], "D4")
        self.assertEqual(strategy["selected_strategy_operator_id"], "K04")
        self.assertEqual(strategy["ranked_request_ids"][0], "R-EXP")
        self.assertEqual(strategy["selection_gate"]["status"], "passed")
        self.assertTrue(strategy["selection_gate"]["method_execution_audited"])
        self.assertTrue(strategy["selection_gate"]["physical_backtrace_audited"])

    def test_no_eligible_operator_preserves_negative_audit_and_allows_physical_reasoning(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"

        # Build a valid physical-backtrace packet first, then remove the K04 trigger.
        add_method_v2_artifacts(p, application, atom_context, "R1")
        for request in p["strategy_reasoning"]["information_requests"]:
            request.pop("method_provenance", None)
        atom_context["engine_signal_registry"] = []
        p["experience_case_context"] = atom_context
        p["experience_atom_applications"] = []
        p["strategy_reasoning"]["method_execution_trace"] = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [],
            "applications": [],
            "evaluated_operator_ids": [],
            "no_applicable_operator_reason": (
                "No K01-K19 trigger is established by the Engine-observed signals in this snapshot."
            ),
        }

        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "assembled", result)
        strategy = result["plan"]["strategy_evaluation"]
        self.assertNotEqual(strategy["status"], "rejected", strategy)
        self.assertTrue(strategy.get("selection_gate", {}).get("method_execution_audited", False), strategy)

    def test_similar_but_untriggered_experience_cannot_change_strategy(self):
        p = packet()
        catalog_path = Path(__file__).with_name("experience_atom_catalog_v1.json")
        p["experience_atom_catalog"] = json.loads(catalog_path.read_text(encoding="utf-8"))
        application = static_atom_app("SNAP-1")
        p["experience_atom_applications"] = [application]
        atom_context = static_atom_context()
        atom_context["snapshot_id"] = "SNAP-1"
        # Remove the Engine-observed structural trigger. The similar source
        # experience must not be treated as applicable merely because a mapping
        # and operator application were supplied.
        atom_context["engine_signal_registry"] = [
            row for row in atom_context["engine_signal_registry"]
            if row["signal_tag"] != "path_boundary_unknown"
        ]
        p["experience_case_context"] = atom_context
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "experience_atom_error", result)
        self.assertTrue(any("not structurally triggered by observed Engine signals" in error
                            or "not triggered by observed Engine signals" in error
                            for error in result.get("errors", [])), result)
        self.assertNotIn("plan", result)


    def test_runtime_rejects_method_request_without_compiled_experience_action(self):
        p = packet()
        request = p["strategy_reasoning"]["information_requests"][0]
        request["method_provenance"] = [{
            "application_id": "APP-FAKE", "operator_id": "K04",
            "source_atom_id": "D4", "trigger_fact_ids": ["FACT-1"]
        }]
        p["strategy_reasoning"]["strategy_protocol_version"] = "method_execution_v2"
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "strategy_rejected", result)
        self.assertTrue(any("not a compiled case-bound experience action" in e
                            for e in result.get("errors", [])), result)

    def test_runtime_rejects_mixed_legacy_and_separated_atom_inputs(self):
        p = packet()
        p["experience_atoms"] = [{"atom_id": "legacy"}]
        p["experience_atom_catalog"] = {"schema_version": "1.0.0"}
        p["experience_atom_applications"] = []
        p["experience_case_context"] = {"owner": "Engine", "snapshot_id": "SNAP-1"}
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "experience_atom_error")
        self.assertTrue(any("not both" in e for e in result["errors"]))

    def test_runtime_binds_only_engine_issued_receipt_for_exact_snapshot(self):
        p = packet()
        p["action_plan_receipts"] = [{
            "owner": "Engine",
            "action_plan_receipt_id": "ENGINE-PLAN-RT-01",
            "case_id": p["case_id"],
            "run_id": p["run_id"],
            "state_version": p["state_version"],
            "state_sequence": p["state_sequence"],
            "candidate_view_snapshot_id": p["candidate_views"]["snapshot_id"],
            "prediction_identity_digest": prediction_identity_digest([
                {field: row[field] for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id")}
                for row in p["mechanism_predictions"]
            ]),
        }]
        assembled = assemble_action_pool(p)
        self.assertEqual(assembled["status"], "assembled", assembled)
        self.assertEqual(assembled["plan"]["action_plan_receipt_id"], "ENGINE-PLAN-RT-01")

    def test_runtime_rejects_receipt_with_wrong_prediction_digest(self):
        p = packet()
        digest = prediction_identity_digest([
            {field: row[field] for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id")}
            for row in p["mechanism_predictions"]
        ])
        p["action_plan_receipts"] = [{
            "owner": "Engine", "action_plan_receipt_id": "ENGINE-PLAN-REV-01",
            "case_id": p["case_id"], "run_id": p["run_id"],
            "state_version": p["state_version"], "state_sequence": p["state_sequence"],
            "candidate_view_snapshot_id": p["candidate_views"]["snapshot_id"],
            "prediction_identity_digest": digest,
        }]
        p["action_plan_receipts"][0]["prediction_identity_digest"] = "0" * 64
        result = assemble_action_pool(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("prediction identity revision set" in error for error in result["errors"]))

    def test_runtime_rejects_ambiguous_engine_receipts_for_same_snapshot(self):
        p = packet()
        receipt = {
            "owner": "Engine",
            "action_plan_receipt_id": "ENGINE-PLAN-RT-01",
            "case_id": p["case_id"],
            "run_id": p["run_id"],
            "state_version": p["state_version"],
            "state_sequence": p["state_sequence"],
            "candidate_view_snapshot_id": p["candidate_views"]["snapshot_id"],
            "prediction_identity_digest": prediction_identity_digest([
                {field: row[field] for field in ("prediction_id", "mechanism_id", "registration_id", "revision_id")}
                for row in p["mechanism_predictions"]
            ]),
        }
        p["action_plan_receipts"] = [receipt, {**receipt, "action_plan_receipt_id": "ENGINE-PLAN-RT-02"}]
        assembled = assemble_action_pool(p)
        self.assertEqual(assembled["status"], "error")
        self.assertTrue(any("ambiguous" in error for error in assembled["errors"]))

if __name__ == "__main__":
    unittest.main()
