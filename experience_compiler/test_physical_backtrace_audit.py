import copy
import json
import unittest
from pathlib import Path

from knife_reasoning_kernel import evaluate_strategy, _physical_alignment_score, _validate_physical_backtrace_scan
from knife_executor_contract import build_protocol_required_check_catalog, build_functional_element_role_catalog
from knife_executor_contract import PHYSICAL_BACKTRACE_DIMENSIONS


def base_packet():
    requests = [
        {
            "request_id": "R1", "action_id": "A1", "target_unknown": "transfer boundary",
            "target_boundary": "transfer-to-output boundary",
            "question": "Compare input and output at the same boundary.",
            "source_type": "approved_measurement", "availability": "confirmed",
            "access_status": "pass", "safety_status": "pass", "burden_level": 2,
            "intrusion_level": 1, "state_window": "fault_active", "trigger_window": "fault_active",
            "work_state": "normal production",
            "expected_outcomes": [
                {"outcome": "input present output absent", "next_path": "inspect transfer",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                       {"mechanism_id": "M2", "interpretation": "conflicts"}]},
                {"outcome": "input and output absent", "next_path": "inspect upstream",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                       {"mechanism_id": "M2", "interpretation": "supports"}]},
            ],
        },
        {
            "request_id": "R2", "action_id": "A2", "target_unknown": "external constraint",
            "target_boundary": "external constraint boundary",
            "question": "Confirm external enable/load state from existing status.",
            "method_provenance": [{
                "application_id": "APP-K04", "operator_id": "K04",
                "source_atom_id": "D4", "trigger_fact_ids": ["F3"],
            }],
            "source_type": "operator_question", "availability": "confirmed",
            "access_status": "pass", "safety_status": "pass", "burden_level": 1,
            "intrusion_level": 0, "state_window": "fault_active", "trigger_window": "fault_active",
            "work_state": "normal production",
            "expected_outcomes": [
                {"outcome": "constraint active", "operator_branch_id": "A", "next_path": "resolve constraint",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                       {"mechanism_id": "M2", "interpretation": "supports"}]},
                {"outcome": "constraint inactive", "operator_branch_id": "B", "next_path": "trace internal path",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                       {"mechanism_id": "M2", "interpretation": "conflicts"}]},
            ],
        },
    ]
    scan = {
        "dimension_assessments": [
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[0], "status": "unknown",
             "reason": "No source-side supply measurement is present.", "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[1], "status": "relevant",
             "reason": "Input/output discrepancy is reported.", "basis_fact_ids": ["F1"],
             "physical_relation": "The input must cross the transfer boundary before output can occur.",
             "observable": "input/output state at one accessible boundary",
             "field_check": "compare the same boundary during the fault window",
             "physical_boundary": "transfer-to-output boundary", "candidate_request_ids": ["R1"],
             "candidate_mechanism_ids": ["M1", "M2"]},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[2], "status": "unknown",
             "reason": "No command/feedback status is supplied in the current facts.",
             "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[3], "status": "relevant",
             "reason": "An external constraint may block the expected output.",
             "basis_fact_ids": ["F2"], "physical_relation": "external constraint can prevent output despite upstream input",
             "observable": "external enable/load state", "field_check": "confirm from existing status or operator record",
             "physical_boundary": "external constraint boundary", "candidate_request_ids": ["R2"],
             "candidate_mechanism_ids": ["M1", "M2"]},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[4], "status": "not_relevant",
             "reason": "No lubrication, cooling, sealing or return-path symptom is present.",
             "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[5], "status": "unknown",
             "reason": "No contamination or debris evidence is available.", "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[6], "status": "unknown",
             "reason": "No temperature, pressure, flow or vibration measurements are supplied.", "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[7], "status": "unknown",
             "reason": "Installation and clearance state are not described.", "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[8], "status": "unknown",
             "reason": "Recent maintenance and adjustment history are not yet known.", "candidate_mechanism_ids": []},
            {"dimension": PHYSICAL_BACKTRACE_DIMENSIONS[9], "status": "not_relevant",
             "reason": "The selected first action uses existing status, not a new instrument reading.",
             "candidate_mechanism_ids": []},
        ],
        "failure_boundary": {
            "from_role": "transfer", "to_role": "output",
            "unresolved_boundary": "transfer-to-output boundary",
            "physical_transition": "The expected output may be lost between the transfer role and the output role.",
            "epistemic_status": "inferred", "candidate_mechanism_ids": ["M1", "M2"],
        },
        "first_divergent_boundary_assessment": {
            "from_role": "transfer", "to_role": "output",
            "path_boundary": "transfer-to-output boundary",
            "physical_boundary": "transfer-to-output boundary",
            "upstream_state": "present", "downstream_state": "absent",
            "comparison_window": "fault_active",
            "basis_fact_ids": ["F1"],
            "candidate_request_ids": ["R1"],
            "priority_reason": "The input/transfer state is reported while the expected output is absent; this is the earliest unresolved transition supported by the current facts.",
        },
        "selected_action_mapping": {
            "request_id": "R1", "dimension": PHYSICAL_BACKTRACE_DIMENSIONS[1],
            "path_boundary": "transfer-to-output boundary", "physical_boundary": "transfer-to-output boundary",
            "physical_variable": "input/output state at the transfer interface",
            "operating_window": "fault_active",
            "field_feasibility_basis": "same-boundary comparison during the active fault",
            "why_first": "directly checks the transition and loaded transfer interface already linked to the Engine facts",
        },
        "first_action_priority": {
            "selected_request_id": "R1",
            "covered_check_ids": [],
            "separated_mechanism_ids": ["M1", "M2"],
            "priority_reason": "R1 directly tests the first unresolved transfer boundary and separates the two Engine candidate mechanisms.",
        },
        "state_transition_assessment": {
            "failure_phase": "fails_to_reach_end_position",
            "failure_observation": "Expected output does not occur after input and transfer are observed.",
            "basis_fact_ids": ["F1"],
            "candidate_request_ids": ["R1"],
        },
        "dynamic_dependency_assessment": {
            "dependency_type": "command_state",
            "dependency_observation": "The input/output transition is evaluated in the active fault window versus normal operation.",
            "basis_fact_ids": ["F1"],
            "comparison_states": ["fault_active", "normal_operation"],
            "candidate_request_ids": ["R1"],
        },
        "load_path_assessment": {
            "energy_or_force_type": "mechanical/electrical transfer",
            "energy_medium": "electrical_signal",
            "transfer_interface": "transfer-to-output boundary",
            "load_condition": "fault_active under normal production state",
            "why_interface_can_fail": "Input may be present while the transfer interface fails to deliver output.",
            "candidate_request_ids": ["R1"],
        },
        "energy_medium_assessment": {
            "status": "known",
            "medium": "electrical_signal",
            "reason": "The synthetic fixture describes an electrical transfer path.",
            "basis_fact_ids": ["F1"],
            "source_node": "observed input",
            "transfer_path": "transfer interface",
            "target_node": "expected output",
            "candidate_request_ids": [],
        },
        "no_specialized_protocol_reason": "No specialized protocol trigger is established by this synthetic transfer case; the earliest unresolved physical boundary remains the transfer-to-output interface and can be tested by general physical backtrace.",
        "protocol_applicability_assessment": {
            "reviews": [
                {
                    "protocol_id": protocol_id,
                    "status": "not_indicated",
                    "reason": "No facts in this synthetic physical-transfer fixture trigger this specialized protocol.",
                    "basis_fact_ids": ["F1"],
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
        "co_activated_branch_assessment": {
            "status": "not_indicated",
            "reason": "The synthetic transfer fixture has no pump/motor start or event-linked auxiliary signal branch.",
            "basis_fact_ids": ["F1"],
            "trigger_event": "No co-activation event is established in the supplied facts.",
            "branch_inventory": [],
            "candidate_request_ids": [],
        },
        "concurrent_fault_assessment": {
            "multiple_faults_possible": False,
            "independent_fault_policy": "Keep multiple faults open if later evidence shows more than one abnormal boundary.",
            "not_indicated_reason": "Current symptom set reports one output failure without evidence of independent abnormalities.",
        },
        "shared_resource_assessment": {
            "status": "not_indicated",
            "reason": "The fixture contains no evidence that multiple units share a fault-coupled resource.",
        },
        "coupled_motion_assessment": {
            "status": "not_indicated",
            "reason": "The fixture reports an input/output transfer discrepancy without a motion, position or coordinated-cycle trigger.",
            "basis_fact_ids": ["F1"],
            "trigger_event_type": "none",
            "candidate_request_ids": [],
        },
        "feedback_signal_integrity_assessment": {
            "status": "not_indicated",
            "reason": "The fixture contains no servo, encoder or position-feedback symptom.",
            "basis_fact_ids": ["F1"],
            "signal_type": "none",
            "candidate_request_ids": [],
        },
        "partition_test_assessment": {
            "partition_status": "available",
            "partition_boundary": "transfer-to-output boundary",
            "partition_method": "Under approved safe state, compare the transfer input/output and isolate the downstream branch if the output collapses.",
            "expected_split": "Fault follows the downstream branch versus remains at the source/transfer side.",
            "basis_fact_ids": ["F1"],
            "candidate_request_ids": ["R1"],
        },
    }
    return {
        "strategy_protocol_version": "method_execution_v2",
        "mentor_operations": [
            {"mentor": "道电份子", "operation": "trace_path", "status": "not_applicable",
             "grounding": "This fixture tests the physical backtrace gate independently of mentor transformation.",
             "not_applicable_reason": "No mentor-derived request transformation is part of this isolated audit fixture."},
            {"mentor": "布衣说电气", "operation": "outside_in", "status": "not_applicable",
             "grounding": "This fixture tests the physical backtrace gate independently of mentor transformation.",
             "not_applicable_reason": "No mentor-derived request transformation is part of this isolated audit fixture."},
            {"mentor": "钱佬说实操", "operation": "reconstruct_from_field", "status": "not_applicable",
             "grounding": "This fixture tests the physical backtrace gate independently of mentor transformation.",
             "not_applicable_reason": "No mentor-derived request transformation is part of this isolated audit fixture."},
        ],
        "engine_mechanism_ids": ["M1", "M2"],
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": "observed"},
            {"fact_id": "F2", "epistemic_status": "inferred"},
            {"fact_id": "F3", "epistemic_status": "observed"},
            {"fact_id": "U1", "epistemic_status": "unknown"},
        ],
        "functional_path": {
            "nodes": [
                {"role": "input", "description": "input boundary", "epistemic_status": "observed"},
                {"role": "transfer", "description": "transfer boundary", "epistemic_status": "unknown"},
                {"role": "constraint", "description": "external constraint", "epistemic_status": "unknown"},
                {"role": "output", "description": "expected output", "epistemic_status": "observed"},
            ],
            "coverage_limit": "internal construction is unknown",
            "unresolved_boundaries": ["transfer-to-output boundary", "external constraint boundary"],
        },
        "method_execution_trace": {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [{
                "operator_id": "K04", "source_atom_ids": ["D4"],
                "matched_signal_tags": [], "disable_conditions": [],
                "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}],
            }],
            "applications": [{
                "application_id": "APP-K04", "operator_id": "K04",
                "source_atom_id": "D4", "matched_signal_tags": [],
                "status": "applied", "trigger_fact_ids": ["F3"],
                "target_unknown_fact_ids": ["U1"],
                "transferable_invariant": "Check an unresolved external constraint before invasive internal inspection.",
                "nontransferable_boundary": "Do not assume a source-case component exists in the target equipment.",
                "target_mapping": {"source_role": "input", "target_role": "constraint"},
                "disable_condition_checks": [],
                "generated_request_ids": ["R2"],
            }],
            "evaluated_operator_ids": ["K04"],
        },
        "experience_atom_operator_retrieval": [{
            "operator_id": "K04", "source_atom_ids": ["D4"],
            "matched_signal_tags": [], "disable_conditions": [],
            "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}],
        }],
        "experience_atom_operator_retrieval_audit": [
            {"operator_id": f"K{index:02d}", "eligible": index == 4}
            for index in range(1, 20)
        ],
        "physical_backtrace_scan": scan,
        "information_requests": requests,
    }


class PhysicalBacktraceAuditTests(unittest.TestCase):
    def test_mixed_medium_requires_separate_source_and_condition_components(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        energy = scan["energy_medium_assessment"]
        energy["medium"] = "mixed"
        scan["load_path_assessment"]["energy_medium"] = "mixed"
        def add_request(request_id, action_id, target_unknown, target_boundary):
            request = copy.deepcopy(packet["information_requests"][1])
            request["request_id"] = request_id
            request["action_id"] = action_id
            request["target_unknown"] = target_unknown
            request["target_boundary"] = target_boundary
            request.pop("method_provenance", None)
            packet["information_requests"].append(request)
        add_request("R3", "A3", "refrigerant and process-air condition", "dryer refrigerant loop and compressed-air inlet/outlet")
        add_request("R4", "A4", "process-air moisture", "dryer air inlet/outlet")
        add_request("R5", "A5", "refrigerant circuit condition", "refrigerant loop")
        energy["medium_condition_assessment"] = {
            "status": "unknown",
            "reason": "The dryer contains separate process-air and refrigeration media whose condition is not verified.",
            "basis_fact_ids": ["F1"],
            "variables_considered": ["moisture_or_condensate", "refrigerant_charge_and_leakage", "refrigerant_pressure_temperature"],
            "target_unknown": "refrigerant and process-air condition",
            "target_boundary": "dryer refrigerant loop and compressed-air inlet/outlet",
            "candidate_request_ids": ["R3"],
        }
        energy["medium_components"] = [
            {
                "component_id": "AIR-PROCESS", "role": "process_supply", "medium": "pneumatic_air",
                "source_node": "wet compressed-air inlet", "transfer_path": "dryer air path",
                "target_node": "dry-air outlet",
                "condition_assessment": {
                    "status": "unknown", "reason": "Air dew point is not verified.",
                    "basis_fact_ids": ["F1"], "variables_considered": ["moisture_or_condensate", "temperature"],
                    "target_unknown": "process-air moisture", "target_boundary": "dryer air inlet/outlet",
                    "candidate_request_ids": ["R4"],
                },
            },
            {
                "component_id": "REFRIG", "role": "refrigeration_loop", "medium": "refrigerant",
                "source_node": "refrigerant circuit", "transfer_path": "compressor/capillary/evaporator/bypass",
                "target_node": "evaporator heat-exchange surface",
                "condition_assessment": {
                    "status": "unknown", "reason": "Refrigerant charge/leak condition is not verified.",
                    "basis_fact_ids": ["F1"], "variables_considered": ["refrigerant_charge_and_leakage", "refrigerant_pressure_temperature", "hot_gas_bypass_state"],
                    "target_unknown": "refrigerant circuit condition", "target_boundary": "refrigerant loop",
                    "candidate_request_ids": ["R5"],
                },
            },
        ]
        result = evaluate_strategy(packet)
        self.assertNotEqual(result["status"], "rejected", result)
        self.assertFalse(any("medium_components" in error for error in result.get("errors", [])))

    def test_mixed_medium_without_separate_components_is_rejected(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["energy_medium_assessment"]["medium"] = "mixed"
        packet["physical_backtrace_scan"]["load_path_assessment"]["energy_medium"] = "mixed"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("requires at least two separately mapped medium_components" in error for error in result["errors"]))

    def test_process_water_requires_condition_assessment_and_candidate_request(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        energy = scan["energy_medium_assessment"]
        energy["medium"] = "process_water"
        scan["load_path_assessment"]["energy_medium"] = "process_water"
        request = copy.deepcopy(packet["information_requests"][0])
        request["request_id"] = "R3"
        request["action_id"] = "A3"
        request["target_unknown"] = "process-water quality and scaling condition"
        request["target_boundary"] = "water source, filter/pump inlet and heater path"
        packet["information_requests"].append(request)
        energy["medium_condition_assessment"] = {
            "status": "unknown",
            "reason": "Water quality, mineral scaling and flow condition have not been measured.",
            "basis_fact_ids": ["F1"],
            "variables_considered": ["water_quality", "mineral_content", "scale_or_deposit", "water_flow_rate", "temperature"],
            "target_unknown": "process-water quality and scaling condition",
            "target_boundary": "water source, filter/pump inlet and heater path",
            "candidate_request_ids": ["R3"],
        }
        errors = _validate_physical_backtrace_scan(
            scan, packet["engine_mechanism_ids"], packet["engine_fact_registry"],
            packet["functional_path"], packet["information_requests"],
        )
        self.assertFalse(any("process_water" in error for error in errors), errors)

    def test_process_liquid_requires_condition_assessment_and_candidate_request(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        energy = scan["energy_medium_assessment"]
        energy["medium"] = "process_liquid"
        scan["load_path_assessment"]["energy_medium"] = "process_liquid"
        request = copy.deepcopy(packet["information_requests"][0])
        request["request_id"] = "R4"
        request["action_id"] = "A4"
        request["target_unknown"] = "hardening-liquid condition and level-sensor interaction"
        request["target_boundary"] = "hardening-liquid tank/level sensor to PLC input"
        packet["information_requests"].append(request)
        energy["medium_condition_assessment"] = {
            "status": "unknown",
            "reason": "Liquid level, specific gravity/conductivity and sensor wetting have not been independently verified.",
            "basis_fact_ids": ["F1"],
            "variables_considered": ["fluid_level", "specific_gravity_or_conductivity", "level_sensor_wetting", "temperature", "contamination_or_sludge"],
            "target_unknown": "hardening-liquid condition and level-sensor interaction",
            "target_boundary": "hardening-liquid tank/level sensor to PLC input",
            "candidate_request_ids": ["R4"],
        }
        errors = _validate_physical_backtrace_scan(
            scan, packet["engine_mechanism_ids"], packet["engine_fact_registry"],
            packet["functional_path"], packet["information_requests"],
        )
        self.assertFalse(any("process_liquid" in error for error in errors), errors)

    def test_process_liquid_without_condition_assessment_is_rejected(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["energy_medium_assessment"]["medium"] = "process_liquid"
        packet["physical_backtrace_scan"]["load_path_assessment"]["energy_medium"] = "process_liquid"
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"], packet["information_requests"],
        )
        self.assertTrue(any("fluid energy medium requires medium_condition_assessment" in error for error in errors))

    def test_process_water_without_condition_assessment_is_rejected(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["energy_medium_assessment"]["medium"] = "process_water"
        packet["physical_backtrace_scan"]["load_path_assessment"]["energy_medium"] = "process_water"
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"], packet["information_requests"],
        )
        self.assertTrue(any("fluid energy medium requires medium_condition_assessment" in error for error in errors))

    def test_fluid_medium_requires_condition_assessment_and_candidate_request(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        energy = scan["energy_medium_assessment"]
        energy["medium"] = "lubricant_oil"
        scan["load_path_assessment"]["energy_medium"] = "lubricant_oil"
        request = copy.deepcopy(packet["information_requests"][1])
        request["request_id"] = "R3"
        request["action_id"] = "A3"
        request["target_unknown"] = "lubricant condition"
        request["target_boundary"] = "reservoir sample and pump inlet filter"
        request.pop("method_provenance", None)
        packet["information_requests"].append(request)
        energy["medium_condition_assessment"] = {
            "status": "unknown",
            "reason": "Oil is present but its usable condition has not been verified.",
            "basis_fact_ids": ["F1"],
            "variables_considered": ["identity", "viscosity_or_consistency", "contamination_or_sludge", "temperature", "filterability"],
            "target_unknown": "lubricant condition",
            "target_boundary": "reservoir sample and pump inlet filter",
            "candidate_request_ids": ["R3"],
        }
        result = evaluate_strategy(packet)
        self.assertNotEqual(result["status"], "rejected", result)
        errors = result.get("errors", [])
        self.assertFalse(any("medium_condition_assessment" in error for error in errors), errors)

    def test_fluid_medium_without_condition_assessment_is_rejected(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["energy_medium_assessment"]["medium"] = "lubricant_oil"
        packet["physical_backtrace_scan"]["load_path_assessment"]["energy_medium"] = "lubricant_oil"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("requires medium_condition_assessment" in error for error in result["errors"]))

    def test_relevant_coactivated_branch_requires_load_and_signal_branch(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["co_activated_branch_assessment"] = {
            "status": "relevant",
            "reason": "Pump start coincides with the alarm; both power and signal branches may be affected.",
            "basis_fact_ids": ["F1", "F2"],
            "trigger_event": "lubrication pump start",
            "branch_inventory": [
                {"branch_id": "PUMP", "branch_role": "driven_load", "activation_relation": "pump motor energizes", "same_event_observable": "motor current and pump pressure"},
                {"branch_id": "CMD", "branch_role": "command_source", "activation_relation": "PLC issues pump-start command", "same_event_observable": "start request state"},
                {"branch_id": "REL", "branch_role": "output_device", "activation_relation": "intermediate relay energizes", "same_event_observable": "relay coil/contact state"},
                {"branch_id": "ACT", "branch_role": "physical_actuator", "activation_relation": "pump/brake actuator changes physical state", "same_event_observable": "pressure and physical release"},
                {"branch_id": "PRSW", "branch_role": "feedback_sensor", "activation_relation": "pressure switch is pressurized/vibrated during pump operation", "same_event_observable": "switch output and reference-to-ground state"},
            ],
            "branch_chain_assessment": {
                "reason": "The pump start activates a command, relay, actuator, pressure feedback and driven motor load.",
                "roles": {
                    "command_source": {"status": "present", "branch_id": "CMD", "reason": "PLC start request is observed."},
                    "output_device": {"status": "present", "branch_id": "REL", "reason": "Intermediate relay is in the output path."},
                    "physical_actuator": {"status": "present", "branch_id": "ACT", "reason": "Pump/brake physical state changes."},
                    "feedback_sensor": {"status": "present", "branch_id": "PRSW", "reason": "Pressure switch reports the physical state."},
                    "driven_load": {"status": "present", "branch_id": "PUMP", "reason": "Motor/pump is the driven load."},
                },
            },
            "candidate_request_ids": ["R1"],
        }
        result = evaluate_strategy(packet)
        self.assertNotEqual(result["status"], "rejected", result)
        self.assertFalse(any("co-activated branch" in error for error in result.get("errors", [])))

    def test_relevant_coactivated_branch_requires_complete_role_chain(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["co_activated_branch_assessment"] = {
            "status": "relevant",
            "reason": "Pump start and alarm coincide.",
            "basis_fact_ids": ["F1"],
            "trigger_event": "pump start",
            "branch_inventory": [
                {"branch_id": "PUMP", "branch_role": "driven_load", "activation_relation": "motor starts", "same_event_observable": "motor current"},
                {"branch_id": "SW", "branch_role": "pressure_flow_switch", "activation_relation": "switch is pressurized", "same_event_observable": "switch output"},
            ],
            "candidate_request_ids": ["R1"],
        }
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("requires branch_chain_assessment" in error for error in result["errors"]))

    def test_relevant_coactivated_branch_rejects_missing_signal_branch(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["co_activated_branch_assessment"] = {
            "status": "relevant",
            "reason": "Pump start coincides with the alarm.",
            "basis_fact_ids": ["F1"],
            "trigger_event": "pump start",
            "branch_inventory": [
                {"branch_id": "PUMP", "branch_role": "load_or_actuator", "activation_relation": "motor energizes", "same_event_observable": "motor current"},
            ],
            "candidate_request_ids": ["R1"],
        }
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("must include a load and a distinct signal/auxiliary branch" in error for error in result["errors"]))

    def _protocol_coverage_packet(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        required = build_protocol_required_check_catalog()
        protocol_id = "nc_plc_boot_and_communication"
        review = next(row for row in scan["protocol_applicability_assessment"]["reviews"]
                      if row["protocol_id"] == protocol_id)
        request = packet["information_requests"][0]
        request["question"] += " " + " ".join(item["required_check"] for item in required[protocol_id])
        review.update({
            "status": "relevant",
            "reason": "Startup communication is the first unresolved boundary.",
            "basis_fact_ids": ["F1"],
            "target_unknown": request["target_unknown"],
            "target_boundary": request["target_boundary"],
            "candidate_request_ids": [request["request_id"]],
            "required_check_coverage": [
                {
                    "check_id": item["check_id"],
                    "status": "covered_by_request" if index == 0 else "deferred_to_later_round",
                    "request_ids": [request["request_id"]],
                    "reason": "This required boot/communication check is explicitly mapped to the ranked diagnostic plan.",
                    "coverage_evidence": item["required_check"],
                    "basis_fact_ids": ["F1"],
                }
                for index, item in enumerate(required[protocol_id])
            ],
        })
        scan["first_action_priority"]["covered_check_ids"] = [required[protocol_id][0]["check_id"]]
        return packet, required, review

    def test_relevant_protocol_requires_complete_required_check_coverage(self):
        packet, required, _ = self._protocol_coverage_packet()
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertFalse(any("required_check_coverage" in error for error in errors), errors)

    def test_required_check_coverage_rejects_evidence_absent_from_request_text(self):
        packet, required, _ = self._protocol_coverage_packet()
        packet["information_requests"][0]["question"] = "Compare the general system state only."
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertTrue(any("required_check text is absent from cited request" in error for error in errors))

    def test_required_check_coverage_rejects_nonverbatim_evidence(self):
        packet, required, review = self._protocol_coverage_packet()
        review["required_check_coverage"][0]["coverage_evidence"] = "a paraphrase of the check"
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertTrue(any("coverage_evidence must exactly equal" in error for error in errors))

    def test_first_action_priority_must_match_selected_action_mapping(self):
        packet, required, _ = self._protocol_coverage_packet()
        packet["physical_backtrace_scan"]["first_action_priority"]["selected_request_id"] = "R2"
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertTrue(any("must match selected_action_mapping.request_id" in error for error in errors))

    def test_relevant_protocol_rejects_omitted_required_check(self):
        packet, required, review = self._protocol_coverage_packet()
        review["required_check_coverage"].pop()
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertTrue(any("must classify every host check exactly once" in error for error in errors))

    def test_not_applicable_protocol_check_requires_reason_and_basis(self):
        packet, required, review = self._protocol_coverage_packet()
        check = review["required_check_coverage"][0]
        check.update({"status": "not_applicable", "request_ids": [], "reason": "", "basis_fact_ids": [], "coverage_evidence": ""})
        remaining = review["required_check_coverage"][1]
        remaining["status"] = "covered_by_request"
        packet["physical_backtrace_scan"]["first_action_priority"]["covered_check_ids"] = [remaining["check_id"]]
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertTrue(any("requires a reason" in error for error in errors))
        self.assertTrue(any("requires Engine basis_fact_ids" in error for error in errors))

    def test_not_indicated_protocol_cannot_claim_required_check_coverage(self):
        packet = base_packet()
        required = build_protocol_required_check_catalog()
        review = packet["physical_backtrace_scan"]["protocol_applicability_assessment"]["reviews"][0]
        review["required_check_coverage"] = [{
            "check_id": required[review["protocol_id"]][0]["check_id"],
            "status": "covered_by_request",
            "request_ids": ["R1"],
            "reason": "test",
            "basis_fact_ids": ["F1"],
        }]
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], required,
        )
        self.assertTrue(any("cannot claim required_check_coverage" in error for error in errors))

    def test_phase94_frozen_outputs_pass_host_protocol_coverage_gate(self):
        output_path = Path(__file__).resolve().parents[1] / "blind_tests" / "PHASE94_EVIDENCE_BACKED_7_CASE_GPT6_RUN1_FROZEN_2026-12-25.json"
        frozen = json.loads(output_path.read_text(encoding="utf-8"))
        required = build_protocol_required_check_catalog()
        fact_id_map = {"F01": "F1", "F02": "F2", "F03": "F3", "F04": "F4"}
        for case in frozen["cases"]:
            packet = base_packet()
            scan = packet["physical_backtrace_scan"]
            template = copy.deepcopy(packet["information_requests"][0])
            requests = []
            for row in case["requests"]:
                request = copy.deepcopy(template)
                request.update({
                    "request_id": row["request_id"],
                    "action_id": f"A-{case['case_id']}-{row['request_id']}",
                    "question": row["question"],
                    "target_unknown": row["target_unknown"],
                    "target_boundary": row["target_boundary"],
                })
                requests.append(request)
            reviews = []
            for original in case["protocol_reviews"]:
                review = copy.deepcopy(original)
                review["basis_fact_ids"] = [
                    fact_id_map.get(fid, fid) for fid in review.get("basis_fact_ids", [])
                ]
                for coverage in review.get("required_check_coverage", []):
                    coverage["basis_fact_ids"] = [
                        fact_id_map.get(fid, fid) for fid in coverage.get("basis_fact_ids", [])
                    ]
                reviews.append(review)
            scan["protocol_applicability_assessment"]["required_protocol_ids"] = list(required)
            scan["protocol_applicability_assessment"]["reviews"] = reviews
            target_unknown = case["selected_action_mapping"]["target_unknown"]
            target_boundary = case["selected_action_mapping"]["target_boundary"]
            for dimension in scan.get("dimension_assessments", []):
                dimension["physical_boundary"] = target_boundary
            scan["load_path_assessment"]["transfer_interface"] = target_boundary
            scan["partition_test_assessment"]["partition_boundary"] = target_boundary
            scan["first_divergent_boundary_assessment"]["physical_boundary"] = target_boundary
            scan["selected_action_mapping"].update({
                "request_id": case["selected_action_mapping"]["request_id"],
                "target_unknown": target_unknown,
                "target_boundary": target_boundary,
                "physical_boundary": target_boundary,
                "why_first": case["first_action_priority"]["priority_reason"],
            })
            scan["first_action_priority"] = copy.deepcopy(case["first_action_priority"])
            scan["first_action_priority"]["separated_mechanism_ids"] = ["M1", "M2"]
            scan["no_specialized_protocol_reason"] = case.get("no_specialized_protocol_reason")
            facts = [
                {"fact_id": "F1", "epistemic_status": "observed", "source_ref": "phase94-test", "fact": "Observed symptom fact one."},
                {"fact_id": "F2", "epistemic_status": "observed", "source_ref": "phase94-test", "fact": "Observed symptom fact two."},
                {"fact_id": "F3", "epistemic_status": "unknown", "source_ref": "phase94-test", "fact": "Unmeasured physical boundary."},
                {"fact_id": "F4", "epistemic_status": "unknown", "source_ref": "phase94-test", "fact": "Unmeasured secondary boundary."},
            ]
            errors = _validate_physical_backtrace_scan(
                scan, ["M1", "M2"], facts, packet["functional_path"], requests, required
            )
            self.assertEqual(errors, [], f"{case['case_id']}: {errors}")

    def _functional_element_packet(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        roles = build_functional_element_role_catalog()
        request = packet["information_requests"][0]
        scan["functional_element_inventory"] = [
            {
                "role_id": role["role_id"],
                "status": "unknown",
                "component_or_boundary": role["name"],
                "basis_fact_ids": ["F1"],
                "target_unknown": request["target_unknown"],
                "target_boundary": request["target_boundary"],
                "candidate_request_ids": ["R1"],
                "reason": "The physical role has not yet been directly measured in this case.",
            }
            for role in roles
        ]
        scan["candidate_mechanism_role_mapping"] = [
            {
                "mechanism_id": mechanism_id,
                "functional_element_role_ids": ["source_prime_mover", "mechanical_force_torque_transmission"],
                "prediction": f"{mechanism_id} predicts a measurable failure at its mapped physical element.",
                "contrary_observable": f"{mechanism_id} is contradicted if the mapped element remains normal during the fault.",
                "basis_fact_ids": ["F1"],
            }
            for mechanism_id in packet["engine_mechanism_ids"]
        ]
        return packet, roles

    def test_functional_element_inventory_passes_complete_host_role_mapping(self):
        packet, roles = self._functional_element_packet()
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], None, roles,
        )
        self.assertEqual(errors, [])

    def test_functional_element_inventory_rejects_missing_mechanical_transmission_role(self):
        packet, roles = self._functional_element_packet()
        packet["physical_backtrace_scan"]["functional_element_inventory"] = [
            row for row in packet["physical_backtrace_scan"]["functional_element_inventory"]
            if row["role_id"] != "mechanical_force_torque_transmission"
        ]
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], None, roles,
        )
        self.assertTrue(any("must classify every host role_id exactly once" in error for error in errors))

    def test_candidate_mechanism_role_mapping_must_cover_every_engine_mechanism(self):
        packet, roles = self._functional_element_packet()
        packet["physical_backtrace_scan"]["candidate_mechanism_role_mapping"].pop()
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], None, roles,
        )
        self.assertTrue(any("must map every Engine mechanism exactly once" in error for error in errors))

    def test_unknown_functional_element_role_requires_matching_existing_request(self):
        packet, roles = self._functional_element_packet()
        packet["physical_backtrace_scan"]["functional_element_inventory"][0]["candidate_request_ids"] = ["R999"]
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], None, roles,
        )
        self.assertTrue(any("cites missing request R999" in error for error in errors))

    def test_candidate_mechanism_cannot_map_to_not_applicable_role(self):
        packet, roles = self._functional_element_packet()
        row = packet["physical_backtrace_scan"]["functional_element_inventory"][0]
        row.update({"status": "not_applicable", "candidate_request_ids": [], "reason": "No such element exists in this machine path."})
        packet["physical_backtrace_scan"]["candidate_mechanism_role_mapping"][0]["functional_element_role_ids"] = [row["role_id"]]
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"], packet["engine_mechanism_ids"],
            packet["engine_fact_registry"], packet["functional_path"],
            packet["information_requests"], None, roles,
        )
        self.assertTrue(any("cannot map to a not_applicable functional role" in error for error in errors))

    def test_all_specialized_protocols_not_indicated_requires_general_reason(self):
        packet = base_packet()
        packet["physical_backtrace_scan"].pop("no_specialized_protocol_reason", None)
        errors = _validate_physical_backtrace_scan(
            packet["physical_backtrace_scan"],
            packet["engine_mechanism_ids"],
            packet["engine_fact_registry"],
            packet["functional_path"],
            packet["information_requests"],
        )
        self.assertTrue(any("no_specialized_protocol_reason is required" in error for error in errors))

    def test_valid_scan_is_required_and_maps_to_ranked_action(self):
        result = evaluate_strategy(base_packet())
        self.assertEqual(result["status"], "selected", result)
        self.assertEqual(result["selected_request_id"], "R1")

    def test_partition_test_is_mandatory(self):
        packet = base_packet()
        packet["physical_backtrace_scan"].pop("partition_test_assessment")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("partition_test_assessment is required" in e for e in result["errors"]))

    def test_available_partition_test_must_be_engine_grounded_and_target_real_request(self):
        packet = base_packet()
        partition = packet["physical_backtrace_scan"]["partition_test_assessment"]
        partition["basis_fact_ids"] = ["U1"]
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("basis_fact_ids must reference Engine observed/inferred facts" in e for e in result["errors"]))

        packet = base_packet()
        partition = packet["physical_backtrace_scan"]["partition_test_assessment"]
        partition["candidate_request_ids"] = ["R2"]
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("candidate request must target its partition_boundary" in e for e in result["errors"]))

    def test_unavailable_partition_test_requires_reason(self):
        packet = base_packet()
        partition = packet["physical_backtrace_scan"]["partition_test_assessment"]
        partition["partition_status"] = "not_safe"
        partition.pop("partition_method")
        partition.pop("expected_split")
        partition.pop("partition_boundary")
        partition.pop("basis_fact_ids")
        partition.pop("candidate_request_ids")
        partition.pop("reason", None)
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("reason is required" in e for e in result["errors"]))

    def test_partition_alignment_changes_physical_tiebreak_score(self):
        packet = base_packet()
        result_with_partition = evaluate_strategy(packet)
        self.assertEqual(result_with_partition["status"], "selected", result_with_partition)
        self.assertEqual(result_with_partition["selection_basis"]["physical_alignment_score"], 6)
        self.assertTrue(result_with_partition["selection_basis"]["partition_test_alignment"])

        packet["physical_backtrace_scan"]["partition_test_assessment"]["candidate_request_ids"] = ["R2"]
        packet["physical_backtrace_scan"]["partition_test_assessment"]["partition_boundary"] = "external constraint boundary"
        result_without_partition = evaluate_strategy(packet)
        self.assertEqual(result_without_partition["status"], "selected", result_without_partition)
        self.assertEqual(result_without_partition["selection_basis"]["physical_alignment_score"], 5)
        self.assertFalse(result_without_partition["selection_basis"]["partition_test_alignment"])

    def test_shared_resource_alignment_adds_to_physical_ranking(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        request = packet["information_requests"][0]
        before = _physical_alignment_score(request, scan)
        scan["shared_resource_assessment"] = {
            "status": "identified", "resource_type": "shared dual-axis servo module",
            "shared_boundary": "transfer-to-output boundary",
            "coupling_mechanism": "One axis fault can surface through the shared module status.",
            "dependent_units": ["Z axis", "tool magazine axis"],
            "basis_fact_ids": ["F1"], "candidate_request_ids": ["R1"],
        }
        after = _physical_alignment_score(request, scan)
        self.assertEqual(after, before + 1)

    def test_physical_alignment_breaks_equal_information_value_tie_before_burden(self):
        packet = base_packet()
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "selected", result)
        # R2 is cheaper, but R1 is explicitly linked to the observed failure
        # transition, loaded transfer interface and relevant physical dimension.
        self.assertEqual(result["ranked_request_ids"], ["R1", "R2"])
        self.assertEqual(result["selection_basis"]["physical_alignment_score"], 6)

    def test_legacy_packet_is_blocked_before_selection(self):
        packet = base_packet()
        packet.pop("strategy_protocol_version")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("method_execution_v2 is mandatory" in e for e in result["errors"]))

    def test_selected_result_records_both_gate_audits(self):
        result = evaluate_strategy(base_packet())
        self.assertEqual(result["status"], "selected", result)
        self.assertEqual(result["selection_gate"]["status"], "passed")
        self.assertTrue(result["selection_gate"]["method_execution_audited"])
        self.assertTrue(result["selection_gate"]["physical_backtrace_audited"])

    def test_no_eligible_operator_can_use_independent_physical_action(self):
        packet = base_packet()
        packet["experience_atom_operator_retrieval"] = []
        packet["experience_atom_operator_retrieval_audit"] = [
            {"operator_id": f"K{index:02d}", "eligible": False}
            for index in range(1, 20)
        ]
        packet["method_execution_trace"]["retrieved_operators"] = []
        packet["method_execution_trace"]["applications"] = []
        packet["method_execution_trace"]["evaluated_operator_ids"] = []
        packet["method_execution_trace"]["no_applicable_operator_reason"] = (
            "No K01-K19 trigger is established by the Engine-observed facts; retain the independent physical-boundary action."
        )
        packet["information_requests"][1].pop("method_provenance", None)
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "selected", result)
        self.assertEqual(result["selected_request_id"], "R1")

    def test_empty_operator_retrieval_without_complete_negative_audit_is_rejected(self):
        packet = base_packet()
        packet["experience_atom_operator_retrieval"] = []
        packet.pop("experience_atom_operator_retrieval_audit", None)
        packet["method_execution_trace"]["retrieved_operators"] = []
        packet["method_execution_trace"]["applications"] = []
        packet["method_execution_trace"]["evaluated_operator_ids"] = []
        packet["method_execution_trace"]["no_applicable_operator_reason"] = "No K operator applies."
        packet["information_requests"][1].pop("method_provenance", None)
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("complete K01-K19 negative retrieval audit" in e for e in result["errors"]))

    def test_dynamic_dependency_assessment_is_mandatory(self):
        packet = base_packet()
        packet["physical_backtrace_scan"].pop("dynamic_dependency_assessment")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("dynamic_dependency_assessment is required" in e for e in result["errors"]))

    def test_dynamic_dependency_requires_engine_facts_and_real_candidate_request(self):
        packet = base_packet()
        dynamic = packet["physical_backtrace_scan"]["dynamic_dependency_assessment"]
        dynamic["basis_fact_ids"] = ["U1"]
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("basis_fact_ids must reference Engine observed/inferred facts" in e for e in result["errors"]))

    def test_state_transition_assessment_is_mandatory(self):
        packet = base_packet()
        packet["physical_backtrace_scan"].pop("state_transition_assessment")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("state_transition_assessment is required" in e for e in result["errors"]))

    def test_load_path_must_target_a_real_transfer_interface(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["load_path_assessment"]["transfer_interface"] = "invented interface"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("must target the declared transfer_interface" in e for e in result["errors"]))

    def test_concurrent_faults_require_separate_closure(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["concurrent_fault_assessment"]["multiple_faults_possible"] = True
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("separate_closure_requirements" in e for e in result["errors"]))

    def test_missing_scan_fails_closed(self):
        packet = base_packet()
        packet.pop("physical_backtrace_scan")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("physical_backtrace_scan is required" in e for e in result["errors"]))

    def test_missing_dimension_is_rejected(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["dimension_assessments"].pop()
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("omitted dimensions" in e for e in result["errors"]))

    def test_relevant_dimension_requires_engine_observed_or_inferred_basis(self):
        packet = base_packet()
        row = packet["physical_backtrace_scan"]["dimension_assessments"][1]
        row["basis_fact_ids"] = ["U1"]
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("basis facts must resolve" in e for e in result["errors"]))

    def test_not_relevant_requires_a_reason(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["dimension_assessments"][4].pop("reason")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("case-grounded reason is required" in e for e in result["errors"]))

    def test_failure_boundary_must_be_in_engine_functional_path(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["failure_boundary"]["unresolved_boundary"] = "invented boundary"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("Engine functional-path unresolved boundary" in e for e in result["errors"]))

    def test_action_mapping_must_match_request_physical_boundary(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["selected_action_mapping"]["physical_boundary"] = "invented boundary"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("must match the selected request target_boundary" in e for e in result["errors"]))

    def test_action_mapping_must_link_to_engine_failure_boundary(self):
        packet = base_packet()
        packet["physical_backtrace_scan"]["selected_action_mapping"]["path_boundary"] = "invented path"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("link its path_boundary to the Engine failure_boundary" in e for e in result["errors"]))

    def test_action_mapping_must_match_kernel_ranked_first_action(self):
        packet = base_packet()
        scan = packet["physical_backtrace_scan"]
        scan["failure_boundary"].update({
            "from_role": "transfer", "to_role": "constraint",
            "unresolved_boundary": "external constraint boundary",
            "physical_transition": "The external constraint may block output.",
        })
        scan["first_divergent_boundary_assessment"].update({
            "from_role": "transfer", "to_role": "constraint",
            "path_boundary": "external constraint boundary",
            "physical_boundary": "external constraint boundary",
            "candidate_request_ids": ["R2"],
            "priority_reason": "This fixture deliberately maps the audit to the external constraint boundary.",
        })
        scan["selected_action_mapping"].update({
            "request_id": "R2", "dimension": PHYSICAL_BACKTRACE_DIMENSIONS[3],
            "path_boundary": "external constraint boundary",
            "physical_boundary": "external constraint boundary",
        })
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("must match the kernel-ranked first action" in e for e in result["errors"]))

    def test_method_trace_is_mandatory_in_v2(self):
        packet = base_packet()
        packet.pop("method_execution_trace")
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("method_execution_trace.schema_version" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
