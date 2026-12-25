import unittest

from knife_executor_contract import (
    CONTRACT_VERSION,
    build_executor_contract,
)


class KnifeExecutorContractTests(unittest.TestCase):
    def setUp(self):
        self.context = {
            "owner": "Engine",
            "snapshot_id": "SNAP-1",
            "engine_fact_registry": [
                {"fact_id": "F1", "epistemic_status": "observed", "source_ref": "case:F1"},
                {"fact_id": "U1", "epistemic_status": "unknown", "source_ref": "case:U1"},
            ],
        }

    def test_contract_is_snapshot_bound_and_preserves_fact_status(self):
        result = build_executor_contract(self.context, [], [])
        self.assertEqual(result["contract_version"], CONTRACT_VERSION)
        self.assertEqual(result["snapshot_id"], "SNAP-1")
        self.assertEqual(result["fact_boundary"]["observed_fact_ids"], ["F1"])
        self.assertEqual(result["fact_boundary"]["unknown_fact_ids"], ["U1"])

    def test_all_three_lineages_are_reasoning_operations_not_forced_steps(self):
        result = build_executor_contract(self.context, [], [])
        lineages = result["mentor_lineage_operations"]
        self.assertEqual(set(lineages), {"道电份子", "布衣说电气", "钱佬说实操"})
        self.assertIn("可拒绝不适用项", result["required_reasoning_sequence"][3]["instruction"])
        self.assertTrue(result["method_application_contract"]["evaluate_every_retrieved_operator_exactly_once"])

    def test_physical_backtrace_is_independent_of_experience_retrieval(self):
        result = build_executor_contract(self.context, [], [])
        dimensions = result["physical_backtrace_scan"]["dimensions"]
        self.assertGreaterEqual(len(dimensions), 8)
        self.assertIn("污染物、碎片、腐蚀介质及其进入/传播路径", dimensions)
        self.assertIn("近期维修、换件、改线、参数调整、清洗和复位", dimensions)

    def test_retrieved_methods_are_bound_without_mutating_inputs(self):
        atom = {"atom_id": "D4"}
        operator = {"operator_id": "K04"}
        atoms = [atom]
        operators = [operator]
        result = build_executor_contract(self.context, atoms, operators)
        result["retrieved_atoms"][0]["atom_id"] = "MUTATED"
        self.assertEqual(atom["atom_id"], "D4")
        self.assertEqual(result["retrieved_operators"], operators)

    def test_pre_action_evidence_gate_blocks_fact_loss_repetition_and_case_contamination(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["pre_action_evidence_gate"]
        self.assertIn("prior_action_coverage_matrix", result["required_intermediate_artifacts"])
        self.assertIn("同一对象、同一测点、同一工况", gate["no_repeat_rule"])
        self.assertIn("当前Engine快照和当前题面", gate["case_isolation_rule"])
        self.assertIn("未知资源", gate["field_feasibility_rule"])
        self.assertIn("至少两个可观察", gate["selection_gate"][2])
        self.assertIn("一把主刀", gate["selection_gate"][4])

    def test_alarm_is_not_root_cause_and_shared_dependencies_are_conditionally_checked(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["alarm_and_shared_dependency_gate"]
        self.assertIn("不自动等于根因", gate["alarm_semantics"])
        self.assertIn("多个轴、多个设备", gate["shared_dependency_review"][0])
        self.assertIn("不得为了套用共因规则强行合并", gate["shared_dependency_review"][1])
        self.assertIn("电源纹波", gate["shared_dependency_review"][3])
        self.assertIn("真实共享边界", gate["selection_rule"])

    def test_fluid_actuator_chain_separates_supply_valve_chambers_load_and_feedback(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["fluid_power_actuator_protocol"]
        self.assertIn("actuator chamber supply pressure", protocol["functional_chain"][4])
        self.assertIn("opposite-chamber return/exhaust", protocol["functional_chain"][4])
        self.assertIn("internal seal bypass", protocol["movement_failure_branches"][3])
        self.assertIn("pump gauge does not prove", protocol["same_event_rule"])
        self.assertIn("depressurize and verify", protocol["safety_boundary"])

    def test_coupled_motion_scan_does_not_assume_alarm_axis_is_fault_origin(self):
        result = build_executor_contract(self.context, [], [])
        scan = result["coupled_motion_scan"]
        self.assertIn("Map each commanded axis", scan["required_mapping"][0])
        self.assertIn("alarm/displayed axis", scan["required_mapping"][1])
        self.assertIn("physically coupled axis", scan["required_mapping"][2])
        self.assertIn("stationary", scan["discriminating_action_rule"])

    def test_primary_action_is_restricted_to_one_boundary_one_window_one_measure(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["single_boundary_action_gate"]
        self.assertIn("一个当前未闭合的因果边界", gate["atomicity_rules"][0])
        self.assertIn("一个天然触发窗口和一个核心物理变量", gate["atomicity_rules"][1])
        self.assertIn("两个以上不相邻因果边界", gate["reject_conditions"][0])
        self.assertIn("两个可观察结果", gate["required_action_card"][3])
        self.assertIn("同一接口的输入/输出对", gate["scoring_rule"])
        self.assertIn("single_boundary_action_audit", result["required_intermediate_artifacts"])

    def test_method_operators_require_real_retrieval_trigger_disable_checks_and_action_trace(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["operator_selection_and_execution_gate"]
        self.assertIn("K01-K19", gate["operator_scope"])
        self.assertIn("禁用条件是否命中", gate["eligibility_matrix"][0])
        self.assertIn("D1-D8、B1-B9、Q1-Q11", gate["method_to_action_trace"][1])
        self.assertIn("仅提到方法名", gate["method_to_action_trace"][2])
        self.assertIn("独立比较", gate["counterfactual_comparison"])
        self.assertIn("no_force_fit_rule", gate)
        self.assertIn("operator_eligibility_matrix", result["required_intermediate_artifacts"])

    def test_source_genre_is_separate_from_case_validity_and_embedded_incidents_are_retained(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["source_case_validity_gate"]
        self.assertIn("technical_article", gate["source_genres"])
        self.assertIn("incident_partial", gate["case_types"][1])
        self.assertIn("source_genre与case_type", gate["classification_rules"][0])
        self.assertTrue(any("不得仅因标题" in x for x in gate["classification_rules"]))
        self.assertIn("incident_cluster_id", gate["required_case_card"][3])
        self.assertIn("关联行", gate["reject_conditions"][3])
        self.assertIn("incident_partial可评估已证实机制", gate["acceptance_rule"])

    def test_source_case_validity_gate_rejects_generic_articles_as_root_cause_cases(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["source_case_validity_gate"]
        self.assertIn("generic_troubleshooting", gate["case_types"][2])
        self.assertTrue(any("单独出现一个故障症状" in x for x in gate["classification_rules"]))
        self.assertTrue(any("未确认的起因不得算exact root cause" in x for x in gate["classification_rules"]))
        self.assertIn("generic条目不得伪装成盲测根因题", gate["acceptance_rule"])
        self.assertIn("source_case_validity_assessment", result["required_intermediate_artifacts"])
        self.assertIn("source_case_validity_gate", result["required_reasoning_sequence"][0]["instruction"])

    def test_question_value_gate_rejects_redundant_and_low_discrimination_questions(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["question_value_gate"]
        self.assertIn("不得重复确认已知事实", gate["selection_rules"][0])
        self.assertIn("至少两个候选追问", gate["selection_rules"][1])
        self.assertIn("多个支路或变量异常", gate["selection_rules"][4])
        self.assertIn("不同答案不会改变", gate["reject_conditions"][1])
        self.assertIn("question_value_comparison", result["required_intermediate_artifacts"])

    def test_serial_multi_factor_gate_preserves_upstream_dependencies(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["serial_multi_factor_chain_gate"]
        self.assertIn("主供电→控制电源→检测/许可", gate["required_review"][0])
        self.assertIn("单点故障与多因素并存", gate["required_review"][2])
        self.assertIn("最上游且尚未闭合", gate["required_review"][3])
        self.assertIn("serial_multi_factor_chain_review", result["required_intermediate_artifacts"])
        self.assertIn("serial_multi_factor_chain_gate", result["required_reasoning_sequence"][1]["instruction"])

    def test_interface_localization_requires_same_event_boundary_comparison(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["interface_localization_protocol"]
        self.assertIn("source-side", protocol["same_event_comparison"])
        self.assertIn("receiver-side", protocol["same_event_comparison"])
        self.assertIn("approved motor-to-load separation", protocol["motion_isolation"])
        self.assertIn("naturally occurring trigger conditions", protocol["intermittent_event_protocol"])
        self.assertIn("segment at approved connectors", protocol["shared_supply_protocol"])
        self.assertIn("first divergent boundary", protocol["action_selection_rule"])

    def test_servo_commissioning_protocol_checks_phase_sequence_motor_id_and_feedback_supply(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["servo_commissioning_and_replacement_protocol"]
        self.assertIn("phase sequence", protocol["required_checks"][0])
        self.assertIn("motor identity/type", protocol["required_checks"][1])
        self.assertIn("feedback supply pins", protocol["required_checks"][2])
        self.assertIn("opposite to the commanded direction", protocol["decision_branches"][1])
        self.assertIn("No forced contactor closure", result["servo_readiness_chain_protocol"]["safety_boundary"])

    def test_positioning_and_scale_protocol_checks_units_scaling_and_spindle_steps(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["positioning_and_scale_configuration_protocol"]
        self.assertIn("metric/imperial", protocol["required_checks"][2])
        self.assertIn("steps-per-revolution", protocol["required_checks"][3])
        self.assertIn("stable scale factor", protocol["decision_branches"][0])
        self.assertTrue(any("machine-specific backup" in item for item in protocol["anti_patterns"]))

    def test_common_power_protocol_checks_shared_bus_before_display_or_module_replacement(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["common_power_distribution_protocol"]
        self.assertIn("shared upstream supply/bus", protocol["required_checks"][1])
        self.assertIn("several drive modules are dark", protocol["decision_branches"][0])
        self.assertIn("factory-installed bridge links", protocol["required_checks"][3])
        self.assertIn("shared module bridge/jumper", protocol["decision_branches"][2])
        self.assertIn("Replacing the LCD or NCU", protocol["anti_patterns"][0])
        self.assertIn("No live module swapping", protocol["safety_boundary"])

    def test_energy_medium_contract_rejects_pressure_word_assumptions(self):
        result = build_executor_contract(self.context, [], [])
        contract = result["energy_medium_assessment_output_contract"]
        self.assertIn("hydraulic_oil", contract["allowed_media"])
        self.assertIn("pneumatic_air", contract["allowed_media"])
        self.assertIn("Do not infer hydraulic oil", contract["unknown_rule"])
        self.assertIn("actual source and path", contract["unknown_rule"])
        self.assertIn("energy_medium_assessment", result["required_intermediate_artifacts"])
        self.assertIn("refrigeration_and_dryer_capacity_review", result["required_intermediate_artifacts"])
        self.assertIn("nc_plc_boot_and_communication_review", result["required_intermediate_artifacts"])
        self.assertIn("power_up_stuck_input_and_keyboard_matrix_review", result["required_intermediate_artifacts"])

    def test_airflow_protocol_segments_filter_duct_fan_and_backflow(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["airflow_and_exhaust_path_protocol"]
        self.assertIn("filter/separator and its differential pressure", protocol["functional_chain"][2])
        self.assertIn("largest pressure loss", protocol["required_checks"][1])
        self.assertIn("non-return valve", protocol["required_checks"][4])
        self.assertIn("reverse flow", protocol["decision_branches"][3])

    def test_pneumatic_protocol_traces_air_quality_exhaust_and_final_tool_release(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["pneumatic_cylinder_and_tool_release_protocol"]
        self.assertIn("dry/clean side of dryer", protocol["functional_chain"][0])
        self.assertIn("silencer/muffler", protocol["functional_chain"][4])
        self.assertIn("drawbar", protocol["functional_chain"][6])
        self.assertIn("cylinder travel alone does not prove unclamping", protocol["decision_branches"][3])

    def test_refrigeration_protocol_checks_leaks_bypass_and_independent_dewpoint(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["refrigeration_and_dryer_capacity_protocol"]
        self.assertIn("calibrated independent instrument", protocol["required_checks"][0])
        self.assertIn("hot-gas bypass", protocol["functional_chain"][5])
        self.assertIn("pressure-test", protocol["required_checks"][4])
        self.assertIn("Do not vent refrigerant", protocol["safety_boundary"])

    def test_nc_plc_boot_protocol_checks_power_storage_and_physical_bus(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["nc_plc_boot_and_communication_protocol"]
        self.assertIn("PLC CPU state", protocol["required_checks"][0])
        self.assertIn("ripple/instability", protocol["required_checks"][1])
        self.assertIn("storage/boot media", protocol["required_checks"][2])
        self.assertIn("RS232/RS485/PROFIBUS/PROFINET", protocol["required_checks"][3])
        self.assertIn("Reloading PLC/NC data", protocol["anti_patterns"][1])

    def test_stuck_input_protocol_precedes_memory_clear_and_fuse_replacement(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["power_up_stuck_input_and_keyboard_matrix_protocol"]
        self.assertIn("before clearing memory", protocol["required_checks"][0])
        self.assertIn("continuously asserted", protocol["required_checks"][1])
        self.assertIn("shorted panel/keyboard branch", protocol["anti_patterns"][1])
        self.assertIn("Do not test a stuck command", protocol["safety_boundary"])

    def test_reference_recovery_protocol_forbids_blind_soft_limit_expansion(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["reference_point_recovery_after_parameter_restore_protocol"]
        self.assertIn("current physical position as the reference", protocol["required_checks"][1])
        self.assertIn("do not blindly enlarge soft limits", protocol["required_checks"][3])
        self.assertIn("maximum values", protocol["anti_patterns"][0])
        self.assertIn("Never bypass hard limits", protocol["safety_boundary"])

    def test_software_version_protocol_checks_semantic_unit_and_bit_changes(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["software_version_semantics_compatibility_protocol"]
        self.assertIn("identical numeric values do not guarantee identical semantics", protocol["required_checks"][1])
        self.assertIn("T-code/BCD", protocol["required_checks"][2])
        self.assertIn("parameter unit or scaling", protocol["required_checks"][3])
        self.assertIn("version-independent", protocol["anti_patterns"][0])

    def test_servo_supply_and_load_protocol_separates_bus_voltage_and_bearing_faults(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["servo_drive_supply_and_load_protocol"]
        self.assertIn("AC input voltage", protocol["required_checks"][1])
        self.assertIn("bus/PHY/connector fault", protocol["required_checks"][2])
        self.assertIn("bearing condition", protocol["required_checks"][3])
        self.assertIn("outside its specified range", protocol["decision_branches"][0])
        self.assertIn("Assuming a PROFIBUS/drive-node alarm", protocol["anti_patterns"][0])
        self.assertIn("No live connector manipulation", protocol["safety_boundary"])
        self.assertIn("servo_drive_supply_and_load_review", result["required_intermediate_artifacts"])

    def test_brake_supply_protocol_checks_rectifier_and_coil_voltage(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["servo_brake_supply_and_release_protocol"]
        self.assertIn("brake-coil voltage", protocol["required_checks"][0])
        self.assertIn("rectifier bridge", protocol["required_checks"][1])
        self.assertIn("Bypassing the brake", protocol["anti_patterns"][2])
        self.assertIn("Never bypass", protocol["safety_boundary"])

    def test_door_interlock_protocol_traces_plc_relay_coil_and_input(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["door_safety_interlock_and_actuator_protocol"]
        self.assertIn("intermediate relay contact", protocol["functional_chain"][2])
        self.assertIn("PLC output present", protocol["decision_branches"][1])
        self.assertIn("Bridging the door interlock", protocol["anti_patterns"][0])

    def test_tool_changer_protocol_checks_sensor_contamination_and_final_mechanical_state(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["tool_changer_sequence_and_position_protocol"]
        self.assertIn("first state that failed", protocol["required_checks"][0])
        self.assertIn("chips, oil, coolant, rust", protocol["required_checks"][2])
        self.assertIn("final mechanical state", protocol["required_checks"][4])
        self.assertIn("Never force the ATC", protocol["safety_boundary"])

    def test_protocol_applicability_contract_requires_complete_review(self):
        result = build_executor_contract(self.context, [], [])
        review = result["protocol_applicability_review_contract"]
        self.assertEqual(len(review["required_protocol_ids"]), 48)
        self.assertIn("not_indicated", review["status_values"])
        self.assertIn("selected first action must map", review["review_rule"])

    def test_concurrent_motor_start_protocol_checks_auxiliary_load_and_multiple_faults(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["concurrent_motor_start_auxiliary_permissives_protocol"]
        self.assertIn("jacking/lift oil", protocol["required_checks"][1])
        self.assertIn("all required lubrication", protocol["decision_branches"][1])
        self.assertIn("concurrent faults", protocol["decision_branches"][3])

    def test_reduced_voltage_starter_protocol_freezes_transition_timing(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["reduced_voltage_starter_transition_protocol"]
        self.assertIn("timer/transition setting", protocol["required_checks"][0])
        self.assertIn("universal timer value", protocol["required_checks"][1])
        self.assertIn("trial and error", protocol["anti_patterns"][0])

    def test_phase_sequence_protocol_checks_actual_rotation_before_coupling(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["phase_sequence_rotation_and_coupling_protocol"]
        self.assertIn("actual rotation direction", protocol["required_checks"][0])
        self.assertIn("phase sequence", protocol["required_checks"][1])
        self.assertIn("rotation is reversed", protocol["decision_branches"][0])

    def test_brake_and_contactor_protocol_distinguishes_residual_magnetism(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["brake_and_contactor_release_physics_protocol"]
        self.assertIn("residual magnetism", protocol["required_checks"][1])
        self.assertIn("armature releases slowly", protocol["decision_branches"][2])
        self.assertIn("Secure suspended loads", protocol["safety_boundary"])

    def test_ac_actuator_protocol_checks_phase_shifting_capacitor(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["ac_actuator_phase_shift_circuit_protocol"]
        self.assertIn("phase-shifting capacitor", protocol["required_checks"][0])
        self.assertIn("capacitor branch is open", protocol["decision_branches"][1])
        self.assertIn("discharge capacitors", protocol["safety_boundary"])

    def test_vibration_instrument_protocol_inspects_junction_box_mounting(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["vibration_induced_instrument_signal_protocol"]
        self.assertIn("junction box", protocol["required_checks"][1])
        self.assertIn("natural vibration/load changes", protocol["required_checks"][2])
        self.assertIn("terminal loosening", protocol["anti_patterns"][0])

    def test_position_indexed_load_protocol_requires_full_travel_profile(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["position_indexed_mechanical_load_protocol"]
        self.assertIn("complete accessible travel", protocol["required_checks"][0])
        self.assertIn("position-indexed", protocol["anti_patterns"][0])
        self.assertIn("position-dependent mechanical resistance", protocol["anti_patterns"][1])

    def test_process_fouling_protocol_checks_shutdown_settling_and_filter_integrity(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["process_solids_ingress_and_startup_fouling_protocol"]
        self.assertIn("shutdown duration", protocol["required_checks"][0])
        self.assertIn("tank-bottom sediment", protocol["required_checks"][1])
        self.assertIn("failed filter", protocol["anti_patterns"][0])

    def test_pneumatic_electric_oscillation_protocol_traces_full_actuation_chain(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["pneumatic_electric_oscillation_actuator_protocol"]
        self.assertIn("solenoid coil", protocol["required_checks"][0])
        self.assertIn("actual motion", protocol["required_checks"][1])
        self.assertIn("solenoid energization", protocol["anti_patterns"][1])

    def test_rotational_torque_transfer_protocol_compares_motor_and_driven_member(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["rotational_torque_transfer_and_feedback_direction_protocol"]
        self.assertIn("actual driven shaft/roll/agitator/impeller direction", protocol["required_checks"][0])
        self.assertIn("key/keyway, pin, spline", protocol["required_checks"][1])
        self.assertIn("negative speed", protocol["required_checks"][2])
        self.assertIn("zero energy", protocol["safety_boundary"])

    def test_dual_drive_protocol_preserves_independent_faults_and_torque_path(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["dual_drive_independent_branch_and_torque_shaft_retention_protocol"]
        self.assertIn("separate command, supply, drive", protocol["required_checks"][0])
        self.assertIn("axial retention, limit blocks/stops", protocol["required_checks"][2])
        self.assertIn("two independent faults", protocol["decision_branches"][0])

    def test_hydraulic_actuator_protocol_preserves_foreign_object_branch(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["hydraulic_actuator_physical_obstruction_protocol"]
        self.assertIn("mechanical obstruction/foreign-material branch", protocol["required_checks"][1])
        self.assertIn("mechanical obstruction, foreign material", protocol["decision_branches"][0])
        self.assertIn("Never force the actuator", protocol["safety_boundary"])

    def test_dual_drive_protocol_checks_each_side_and_mechanical_retention(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["dual_drive_independent_branch_and_torque_shaft_retention_protocol"]
        self.assertIn("separate command, supply, drive", protocol["required_checks"][0])
        self.assertIn("axial retention, limit blocks/stops", protocol["required_checks"][2])
        self.assertIn("two independent faults", protocol["decision_branches"][0])

    def test_hydraulic_actuator_protocol_includes_foreign_object_obstruction(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["hydraulic_actuator_physical_obstruction_protocol"]
        self.assertIn("mechanical obstruction/foreign-material branch", protocol["required_checks"][1])
        self.assertIn("mechanical obstruction, foreign material", protocol["decision_branches"][0])
        self.assertIn("Never force the actuator", protocol["safety_boundary"])

    def test_cip_dilution_protocol_checks_utility_valve_physical_state(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["cip_dilution_and_utility_interface_valve_protocol"]
        self.assertIn("actual valve/actuator position", protocol["required_checks"][1])
        self.assertIn("water continues entering", protocol["required_checks"][3])
        self.assertIn("Increasing acid/alkali dosing", protocol["anti_patterns"][0])

    def test_homogenizer_protocol_checks_interaction_chamber_and_seal_fragments(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["high_pressure_homogenizer_flow_and_plunger_integrity_protocol"]
        self.assertIn("interaction chamber/orifice for blockage", protocol["required_checks"][2])
        self.assertIn("seal fragments/debris", protocol["required_checks"][2])
        self.assertIn("force flow through a suspected blocked", protocol["anti_patterns"][1])

    def test_preheat_exchanger_protocol_maps_thermal_performance_to_quality(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["preheat_heat_exchanger_process_performance_protocol"]
        self.assertIn("inlet/outlet temperature", protocol["required_checks"][0])
        self.assertIn("first boundary", protocol["required_checks"][1])
        self.assertIn("sterilization/steam recipe", protocol["anti_patterns"][0])

    def test_textile_periodic_defect_protocol_maps_wavelength_to_transmission(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["textile_periodic_defect_transmission_mapping_protocol"]
        self.assertIn("defect wavelength/frequency", protocol["required_checks"][0])
        self.assertIn("toothed belts", protocol["required_checks"][1])
        self.assertIn("toothed-belt tooth engagement", protocol["required_checks"][3])

    def test_twist_plate_protocol_checks_bearing_travel_and_switch_contact(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["twist_plate_travel_and_limit_switch_protocol"]
        self.assertIn("actual plate travel", protocol["required_checks"][0])
        self.assertIn("plate-bearing freedom", protocol["required_checks"][1])
        self.assertIn("seized or worn plate bearing", protocol["anti_patterns"][0])

    def test_vfd_keypad_protocol_preserves_stop_safety_and_control_voltage(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["vfd_keypad_stop_leakage_and_local_remote_control_protocol"]
        self.assertIn("keypad STOP state", protocol["required_checks"][0])
        self.assertIn("control-board supply", protocol["required_checks"][3])
        self.assertIn("emergency-stop/safety-stop", protocol["anti_patterns"][0])

    def test_recurring_fault_protocol_checks_environment_and_base_sealing(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["recurring_fault_environmental_ingress_and_base_seal_protocol"]
        self.assertIn("base perimeter sealing", protocol["required_checks"][1])
        self.assertIn("Moisture or contamination", protocol["decision_branches"][0])
        self.assertIn("repeatedly without checking", protocol["anti_patterns"][0])

    def test_hydraulic_press_protocol_includes_filter_and_platen_level(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["hydraulic_press_pressure_decay_filter_and_level_protocol"]
        self.assertIn("filter differential/condition", protocol["required_checks"][1])
        self.assertIn("platen/mold/table level", protocol["required_checks"][2])
        self.assertIn("unsupported press platen", protocol["safety_boundary"])

    def test_line_handshake_protocol_checks_mode_and_fieldbus(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["line_synchronization_mode_and_fieldbus_handshake_protocol"]
        self.assertIn("single/manual versus linked/automatic", protocol["required_checks"][0])
        self.assertIn("fieldbus/serial connectors", protocol["required_checks"][2])
        self.assertIn("bypassing sequence interlocks", protocol["anti_patterns"][2])

    def test_machine_tool_gib_protocol_checks_clearance_and_oil_delivery(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["machine_tool_gib_clearance_and_lubrication_delivery_protocol"]
        self.assertIn("gib/pressure-plate clearance", protocol["required_checks"][1])
        self.assertIn("actual oil arrival", protocol["required_checks"][2])
        self.assertIn("lubrication pump", protocol["anti_patterns"][1])

    def test_spindle_coolant_ingress_protocol_checks_waterproofing_history(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["machine_tool_spindle_coolant_ingress_and_waterproofing_protocol"]
        self.assertIn("coolant exposure", protocol["required_checks"][0])
        self.assertIn("physical route", protocol["required_checks"][1])
        self.assertIn("Replacing spindle bearings repeatedly", protocol["anti_patterns"][0])

    def test_hoisting_rope_protocol_checks_rope_integrity_before_drive(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["hoisting_wire_rope_integrity_and_load_sharing_protocol"]
        self.assertIn("broken strands", protocol["required_checks"][0])
        self.assertIn("rope tension/length sharing", protocol["required_checks"][1])
        self.assertIn("load-bearing ropes", protocol["anti_patterns"][0])

    def test_multi_vehicle_sensor_protocol_checks_cross_talk_without_bypass(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["multi_vehicle_obstacle_sensor_interference_protocol"]
        self.assertIn("photoelectric beam", protocol["required_checks"][1])
        self.assertIn("raw sensor detection", protocol["required_checks"][2])
        self.assertIn("bypassing safety scanners", protocol["anti_patterns"][1])

    def test_hydraulic_fluid_protocol_verifies_identity_and_viscosity(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["hydraulic_fluid_identity_viscosity_and_contamination_protocol"]
        self.assertIn("actual fluid identity", protocol["required_checks"][0])
        self.assertIn("viscosity", protocol["required_checks"][1])
        self.assertIn("incorrect or contaminated hydraulic fluid", protocol["anti_patterns"][0])

    def test_electrohydraulic_coil_protocol_measures_voltage_at_hot_coil(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["electrohydraulic_valve_coil_voltage_drop_and_thermal_protocol"]
        self.assertIn("each valve/solenoid coil", protocol["required_checks"][0])
        self.assertIn("contactor or relay contact", protocol["required_checks"][1])
        self.assertIn("hot/load conditions", protocol["anti_patterns"][1])

    def test_chain_conveyor_protocol_checks_key_and_station_cylinder(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["chain_conveyor_key_and_station_actuator_protocol"]
        self.assertIn("key/keyway", protocol["required_checks"][0])
        self.assertIn("cylinder stroke", protocol["required_checks"][1])
        self.assertIn("drive key", protocol["anti_patterns"][0])

    def test_pneumatic_guide_cylinder_protocol_checks_pressure_retention(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["pneumatic_guide_cylinder_seal_and_pressure_retention_protocol"]
        self.assertIn("pressure decay", protocol["required_checks"][0])
        self.assertIn("cylinder seals", protocol["required_checks"][1])
        self.assertIn("guide cylinder is sound", protocol["anti_patterns"][1])

    def test_multi_spindle_drill_protocol_checks_belt_and_exhaust(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["multi_spindle_drill_belt_and_exhaust_flow_protocol"]
        self.assertIn("belt tension", protocol["required_checks"][0])
        self.assertIn("exhaust flow", protocol["required_checks"][1])
        self.assertIn("wood-dust contamination", protocol["anti_patterns"][2])

    def test_cnc_axis_isolation_protocol_checks_motor_vs_screw(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["cnc_axis_motor_screw_mechanical_isolation_protocol"]
        self.assertIn("motor-only behavior", protocol["required_checks"][2])
        self.assertIn("ball-screw end bearing", protocol["required_checks"][1])
        self.assertIn("approved axis support", protocol["safety_boundary"])

    def test_engine_authority_and_single_action_boundary_are_explicit(self):
        result = build_executor_contract(self.context, [], [])
        self.assertIn("唯一拥有机理身份", result["authority"]["Engine"])
        self.assertIn("只输出一把", result["required_reasoning_sequence"][-1]["instruction"])

    def test_solenoid_coil_energization_is_not_treated_as_valve_shift(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["solenoid_valve_transition_protocol"]
        self.assertIn("coil energization as proof", protocol["objective"])
        self.assertIn("actual solenoid armature/spool transition", protocol["required_chain"][2])
        self.assertIn("pressure does not respond", protocol["decision_rules"][2])
        self.assertIn("not sufficient to close the valve branch", protocol["action_rule"])
        self.assertIn("pressurized fittings", protocol["feasibility_and_safety"])

    def test_servo_readiness_chain_includes_parameters_contactor_and_brake(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["servo_readiness_chain_protocol"]
        self.assertIn("axis/machine configuration and drive parameters", protocol["functional_chain"][0])
        self.assertIn("24V/control supply", protocol["functional_chain"][1])
        self.assertIn("actual contactor auxiliary/main-contact state", protocol["functional_chain"][3])
        self.assertIn("actual brake release", protocol["functional_chain"][4])
        self.assertIn("Parameters may alter", protocol["parameter_review"][2])
        self.assertIn("No forced contactor closure", protocol["safety_boundary"])
        self.assertIn("servo_readiness_chain_review", result["required_intermediate_artifacts"])

    def test_unresolved_diagnostic_case_is_distinct_from_generic_guidance(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["source_case_validity_gate"]
        self.assertTrue(any(x.startswith("diagnostic_case_unresolved:") for x in gate["case_types"]))
        self.assertTrue(any("诊断计划和机制覆盖" in x for x in gate["classification_rules"]))
        self.assertIn("diagnostic_case_unresolved可评估诊断计划", gate["acceptance_rule"])

    def test_pneumatic_clutch_brake_chain_separates_pressure_stroke_and_torque(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["pneumatic_clutch_brake_energy_to_motion_protocol"]
        self.assertIn("clutch piston actual travel", protocol["functional_chain"][5])
        self.assertIn("silencer restriction", protocol["decision_rules"][1])
        self.assertIn("torque transfer", protocol["decision_rules"][5])
        self.assertIn("No production cycling", protocol["safety_boundary"])
        self.assertIn("pneumatic_clutch_brake_energy_chain_review", result["required_intermediate_artifacts"])

    def test_coupled_actuator_protocol_checks_architecture_capacity_before_parts(self):
        result = build_executor_contract(self.context, [], [])
        protocol = result["coupled_actuator_architecture_adequacy_protocol"]
        self.assertIn("simultaneous actuator demand", protocol["architecture_review"][1])
        self.assertIn("avoidable synchronization degrees", protocol["architecture_review"][4])
        self.assertIn("system-level architecture/capacity mismatch", protocol["decision_rules"][3])
        self.assertIn("mark capacity unknown", protocol["action_rule"])
        self.assertIn("coupled_actuator_architecture_adequacy_review", result["required_intermediate_artifacts"])

    def test_incomplete_symptom_row_requires_source_context_retrieval(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["source_case_validity_gate"]
        self.assertTrue(any("必须先尝试检索并读取该来源正文" in x for x in gate["classification_rules"]))
        self.assertTrue(any("source_retrieval_status" in x for x in gate["classification_rules"]))

    def test_damage_origin_gate_separates_initiator_propagation_and_terminal_damage(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["damage_origin_and_propagation_gate"]
        self.assertIn("initiating defect", gate["required_chain"][0])
        self.assertIn("propagation medium", gate["required_chain"][1])
        self.assertIn("exposure interface", gate["required_chain"][3])
        self.assertIn("末端损坏", gate["evidence_rules"][2])
        self.assertIn("最早、可达且尚未闭合", gate["action_selection_rule"])
        self.assertIn("damage_origin_and_propagation_review", result["required_intermediate_artifacts"])

    def test_repair_causal_closure_distinguishes_machine_recovery_from_root_cause_closure(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["repair_causal_closure_gate"]
        self.assertIn("始发故障条件是否被直接修复", gate["required_closure_checks"][0])
        self.assertIn("symptom_restored_cause_unverified", gate["closure_states"][1])
        self.assertIn("一次空载启动", gate["anti_patterns"][1])
        self.assertIn("根因闭环状态", gate["acceptance_rule"])
        self.assertIn("repair_causal_closure_assessment", result["required_intermediate_artifacts"])

    def test_load_bearing_retention_gate_includes_axial_load_and_hot_state(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["load_bearing_retention_gate"]
        self.assertIn("axial", gate["load_path"][0])
        self.assertIn("热膨胀", gate["required_review"][0])
        self.assertIn("热态逐渐窜位", gate["decision_rules"][2])
        self.assertIn("planned shutdown", gate["safety_boundary"])
        self.assertIn("load_bearing_retention_load_path_review", result["required_intermediate_artifacts"])


    def test_intervention_causality_separates_direct_disturbance_from_latent_fault_unmasking(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["intervention_causality_gate"]
        self.assertIn("latent_condition_unmasked", gate["intervention_roles"][2])
        self.assertIn("trigger_association_not_proven_cause", gate["required_timeline_review"][4])
        self.assertIn("绝对编码器/位置参考", gate["required_timeline_review"][3])
        self.assertIn("时间相邻", gate["acceptance_rule"])
        self.assertIn("intervention_causality_assessment", result["required_intermediate_artifacts"])

    def test_failed_prior_repair_must_reshape_next_action_and_forbid_redundant_question(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["failed_repair_transition_gate"]
        self.assertIn("代表性的工况下未改变症状", gate["required_repair_ledger"][2])
        self.assertIn("不得把“是否在更换后出现”", gate["required_repair_ledger"][4])
        self.assertIn("相邻因果环节", gate["next_action_rule"])
        self.assertIn("重复询问题面已明确", gate["reject_conditions"][0])
        self.assertIn("failed_repair_transition_review", result["required_intermediate_artifacts"])

    def test_mode_specific_cleaning_and_colour_change_paths_are_separate(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["mode_specific_process_chain_gate"]
        self.assertIn("短清洗", gate["required_mode_comparison"][0])
        self.assertIn("控制气源/软管", gate["required_mode_comparison"][2])
        self.assertIn("外部换色阀关闭不严", gate["required_mode_comparison"][3])
        self.assertIn("正常生产中验证过的阀/流体路径", gate["required_mode_comparison"][1])
        self.assertIn("mode_specific_process_chain_review", result["required_intermediate_artifacts"])


    def test_dynamic_shared_resource_capacity_gate_checks_load_dependent_source_and_receiver_conditions(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["dynamic_shared_resource_capacity_gate"]
        self.assertIn("正常负载与故障触发负载", gate["required_review"][1])
        self.assertIn("测试条件被共享资源扰动", gate["required_review"][2])
        self.assertIn("同一自然触发窗口", gate["same_event_comparison"][0])
        self.assertIn("源端与接收端同时下降", gate["same_event_comparison"][1])
        self.assertIn("源端稳定而接收端下降", gate["same_event_comparison"][2])
        self.assertIn("dynamic_shared_resource_capacity_review", result["required_intermediate_artifacts"])
        self.assertIn("dynamic_shared_resource_capacity_gate", result["required_reasoning_sequence"][1]["instruction"])

    def test_dynamic_shared_resource_gate_does_not_assume_shared_topology_or_unsafe_testing(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["dynamic_shared_resource_capacity_gate"]
        self.assertIn("Verify the actual shared topology", gate["activation_condition"])
        self.assertIn("没有核实实际共用拓扑", gate["anti_patterns"][3])
        self.assertIn("不得带压拆接", gate["safety_and_feasibility"][1])
        self.assertIn("不得打开带电危险区", gate["safety_and_feasibility"][0])
        self.assertIn("不假定存在历史波形", gate["selection_rule"])

    def test_dynamic_shared_resource_gate_separates_supply_and_return_reference_paths(self):
        result = build_executor_contract(self.context, [], [])
        gate = result["dynamic_shared_resource_capacity_gate"]
        self.assertIn("供给导体与回流/参考导体视为两条独立物理路径", gate["required_review"][3])
        self.assertIn("不得默认所有系统都有N线", gate["required_review"][3])
        self.assertIn("N/0V/回流端子连接的负载压降", gate["same_event_comparison"][2])
        self.assertIn("只测相线或只看电源输出正常", gate["anti_patterns"][5])

if __name__ == "__main__":
    unittest.main()
