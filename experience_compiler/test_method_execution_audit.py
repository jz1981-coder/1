import unittest

from method_execution_audit import validate_method_execution_trace, compare_method_runs
from knife_reasoning_kernel import evaluate_strategy, _evaluate_strategy_core, _adaptive_observation_plans, _validate_physical_backtrace_scan, _validate_conditional_next_paths
from knife_executor_contract import PHYSICAL_BACKTRACE_DIMENSIONS




def mentor_method_accounting(status="not_applicable"):
    operations = {
        "道电份子": "trace_path",
        "布衣说电气": "outside_in",
        "钱佬说实操": "reconstruct_from_field",
    }
    return [
        {
            "mentor": mentor, "operation": operation, "status": status,
            "grounding": "The Engine case snapshot and its unresolved transfer boundary were reviewed.",
            "not_applicable_reason": "This isolated kernel test does not provide a complete case-specific method transformation.",
        }
        for mentor, operation in operations.items()
    ]


def physical_scan(request_id, boundary):
    dimensions = []
    for index, dimension in enumerate(PHYSICAL_BACKTRACE_DIMENSIONS):
        if index == 1:
            dimensions.append({
                "dimension": dimension, "status": "relevant",
                "reason": "The case contains a reported signal transition across this boundary.",
                "basis_fact_ids": ["F1"],
                "physical_relation": "The signal must cross this interface before the downstream state can occur.",
                "observable": "signal state at the same interface during the fault",
                "field_check": "compare the two sides of the same boundary",
                "physical_boundary": boundary, "candidate_request_ids": [request_id],
                "candidate_mechanism_ids": ["M1", "M2"],
            })
        else:
            dimensions.append({
                "dimension": dimension,
                "status": "unknown" if index in (0, 2, 3, 6, 7, 8) else "not_relevant",
                "reason": "No case fact currently supports a more specific assessment.",
                "candidate_mechanism_ids": [],
            })
    return {
        "dimension_assessments": dimensions,
        "failure_boundary": {
            "from_role": "input", "to_role": "transfer", "unresolved_boundary": "transfer",
            "physical_transition": "signal transition from input into the transfer path",
            "epistemic_status": "inferred", "candidate_mechanism_ids": ["M1", "M2"],
        },
        "first_divergent_boundary_assessment": {
            "from_role": "input", "to_role": "transfer",
            "path_boundary": "transfer",
            "physical_boundary": boundary,
            "upstream_state": "present", "downstream_state": "unknown",
            "comparison_window": "fault window",
            "basis_fact_ids": ["F1"],
            "candidate_request_ids": [request_id],
            "priority_reason": "The input-to-transfer state is the earliest unresolved boundary in the current functional path.",
        },
        "selected_action_mapping": {
            "request_id": request_id, "dimension": PHYSICAL_BACKTRACE_DIMENSIONS[1],
            "path_boundary": boundary, "physical_boundary": boundary, "physical_variable": "signal transition state",
            "operating_window": "fault window", "field_feasibility_basis": "existing status/measurement",
            "why_first": "it tests the first unresolved transition with low field burden",
        },
        "first_action_priority": {
            "selected_request_id": request_id,
            "covered_check_ids": [],
            "separated_mechanism_ids": ["M1", "M2"],
            "priority_reason": "The selected request tests the first unresolved transfer boundary and separates the two Engine mechanisms.",
        },
        "state_transition_assessment": {
            "failure_phase": "during_motion",
            "failure_observation": "Signal transition is not completed across the unresolved boundary.",
            "basis_fact_ids": ["F1"],
            "candidate_request_ids": [request_id],
        },
        "dynamic_dependency_assessment": {
            "dependency_type": "command_state",
            "dependency_observation": "The signal transition is evaluated during the active fault state versus normal state.",
            "basis_fact_ids": ["F1"],
            "comparison_states": ["fault_active", "normal_state"],
            "candidate_request_ids": [request_id],
        },
        "coupled_motion_assessment": {
            "status": "not_indicated",
            "reason": "This synthetic signal-transfer case contains no motion, position or coordinated-cycle trigger.",
            "basis_fact_ids": ["F1"],
            "trigger_event_type": "none",
            "candidate_request_ids": [],
        },
        "feedback_signal_integrity_assessment": {
            "status": "not_indicated",
            "reason": "This synthetic signal-transfer case contains no servo, encoder or position-feedback symptom.",
            "basis_fact_ids": ["F1"],
            "signal_type": "none",
            "candidate_request_ids": [],
        },
        "load_path_assessment": {
            "energy_or_force_type": "signal/energy transfer",
            "energy_medium": "electrical_signal",
            "transfer_interface": boundary,
            "load_condition": "fault window",
            "why_interface_can_fail": "The signal may be lost across this interface.",
            "candidate_request_ids": [request_id],
        },
        "energy_medium_assessment": {
            "status": "known",
            "medium": "electrical_signal",
            "reason": "The synthetic fixture describes an electrical signal transfer.",
            "basis_fact_ids": ["F1"],
            "source_node": "observed input signal",
            "transfer_path": "controller signal interface",
            "target_node": "expected output signal",
            "candidate_request_ids": [],
        },
        "no_specialized_protocol_reason": "No specialized protocol trigger is established by this synthetic signal-transfer fixture; the unresolved signal boundary is addressed by general physical backtrace.",
        "protocol_applicability_assessment": {
            "reviews": [
                {
                    "protocol_id": protocol_id,
                    "status": "not_indicated",
                    "reason": "No facts in this synthetic signal-transfer fixture trigger this specialized protocol.",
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
            "reason": "The synthetic signal-transfer fixture contains no pump/motor start or event-linked auxiliary branch.",
            "basis_fact_ids": ["F1"],
            "trigger_event": "No co-activation transition is established.",
            "branch_inventory": [],
            "candidate_request_ids": [],
        },
        "concurrent_fault_assessment": {
            "multiple_faults_possible": False,
            "independent_fault_policy": "Retain independent faults if later evidence supports them.",
            "not_indicated_reason": "No evidence of separate abnormalities in this fixture.",
        },
        "shared_resource_assessment": {
            "status": "not_indicated",
            "reason": "The fixture contains no evidence of a shared resource coupling multiple units.",
        },
        "partition_test_assessment": {
            "partition_status": "available",
            "partition_boundary": boundary,
            "partition_method": "Use a safe functional partition at the unresolved transfer boundary.",
            "expected_split": "Fault follows the downstream side or remains upstream.",
            "basis_fact_ids": ["F1"],
            "candidate_request_ids": [request_id],
        },
    }

class SharedResourceAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.requests = [{"request_id": "R1", "target_boundary": "transfer"}]
        self.scan = physical_scan("R1", "transfer")

    def errors(self, scan=None, requests=None):
        return _validate_physical_backtrace_scan(
            scan or self.scan, ["M1", "M2"],
            [{"fact_id": "F1", "epistemic_status": "observed"}],
            {"nodes": [{"role": "input"}, {"role": "transfer"}],
             "coverage_limit": "internal details unresolved",
             "unresolved_boundaries": ["transfer"]},
            requests or self.requests,
        )

    def test_missing_shared_resource_assessment_is_rejected(self):
        scan = dict(self.scan)
        scan.pop("shared_resource_assessment")
        self.assertTrue(any("shared_resource_assessment is required" in e for e in self.errors(scan)))

    def test_identified_shared_resource_requires_grounded_units_and_request(self):
        scan = dict(self.scan)
        scan["shared_resource_assessment"] = {
            "status": "identified", "resource_type": "dual-axis servo module",
            "shared_boundary": "transfer",
            "coupling_mechanism": "A fault on one axis can surface through the shared drive module.",
            "dependent_units": ["Z axis", "tool magazine T axis"],
            "basis_fact_ids": ["F1"], "candidate_request_ids": ["R1"],
        }
        self.assertEqual(self.errors(scan), [])

    def test_shared_resource_request_must_target_declared_boundary(self):
        scan = dict(self.scan)
        scan["shared_resource_assessment"] = {
            "status": "identified", "resource_type": "dual-axis servo module",
            "shared_boundary": "shared-drive",
            "coupling_mechanism": "A fault on one axis can surface through the shared drive module.",
            "dependent_units": ["Z axis", "tool magazine T axis"],
            "basis_fact_ids": ["F1"], "candidate_request_ids": ["R1"],
        }
        errors = self.errors(scan, [{"request_id": "R1", "target_boundary": "motor"}])
        self.assertTrue(any("must target shared_boundary" in e for e in errors))

    def test_not_indicated_shared_resource_requires_reason_and_no_candidates(self):
        scan = dict(self.scan)
        scan["shared_resource_assessment"] = {
            "status": "unknown", "reason": "No evidence yet.",
            "candidate_request_ids": [],
        }
        self.assertEqual(self.errors(scan), [])


class AdaptiveReplanRankingTests(unittest.TestCase):
    def test_conditional_next_action_reuses_physical_boundary_alignment(self):
        def req(rid, burden):
            return {
                "request_id": rid, "action_id": "A-" + rid,
                "strategy_operator_id": "Q04", "experience_atom_id": "ATOM-Q",
                "operator_application": {
                    "operator_id": "Q04", "action_realization": "compare boundary",
                    "matched_trigger_fact_ids": ["F1"],
                },
                "availability": "confirmed", "access_status": "pass",
                "safety_status": "pass", "state_window": "fault window",
                "trigger_window": "during loaded motion", "work_state": "loaded",
                "target_unknown": "U1-" + rid, "target_boundary": "transfer-" + rid,
                "measure": "signal state", "instrument_or_source": "approved status",
                "burden_level": burden, "intrusion_level": 1,
                "expected_outcomes": [
                    {"outcome": "A", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "supports"},
                        {"mechanism_id": "M2", "interpretation": "unresolved"}]},
                    {"outcome": "B", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "unresolved"},
                        {"mechanism_id": "M2", "interpretation": "supports"}]},
                ],
            }
        first, unaligned, aligned = req("R1", 1), req("R2", 1), req("R3", 3)
        scan = {
            "state_transition_assessment": {"candidate_request_ids": ["R3"]},
            "dynamic_dependency_assessment": {"dependency_type": "motion_phase", "candidate_request_ids": ["R3"]},
            "first_divergent_boundary_assessment": {"candidate_request_ids": ["R3"]},
            "partition_test_assessment": {"partition_status": "available", "candidate_request_ids": ["R3"]},
            "load_path_assessment": {"candidate_request_ids": ["R3"]},
            "dimension_assessments": [],
        }
        plans = _adaptive_observation_plans([first, unaligned, aligned], ["M1", "M2"], scan)
        self.assertTrue(plans)
        self.assertEqual(plans[0]["branch_routes"][0]["next_request_id"], "R3")


class ConditionalNextPathTests(unittest.TestCase):
    def test_distinct_result_branches_must_change_next_path(self):
        requests = [{
            "request_id": "R1",
            "expected_outcomes": [
                {"outcome": "signal present", "next_path": "inspect downstream transfer"},
                {"outcome": "signal absent", "next_path": "inspect upstream source"},
            ],
        }]
        self.assertEqual(_validate_conditional_next_paths(requests), [])

    def test_same_next_path_for_different_outcomes_is_rejected(self):
        requests = [{
            "request_id": "R1",
            "expected_outcomes": [
                {"outcome": "signal present", "next_path": "continue generic inspection"},
                {"outcome": "signal absent", "next_path": "continue generic inspection"},
            ],
        }]
        self.assertTrue(any("distinct next_path" in e for e in _validate_conditional_next_paths(requests)))

    def test_missing_next_path_is_rejected(self):
        requests = [{
            "request_id": "R1",
            "expected_outcomes": [
                {"outcome": "signal present", "next_path": "inspect downstream"},
                {"outcome": "signal absent"},
            ],
        }]
        self.assertTrue(any("requires a concrete next_path" in e for e in _validate_conditional_next_paths(requests)))


class MethodExecutionAuditTests(unittest.TestCase):
    def setUp(self):
        self.requests = [{
            "request_id": "R1",
            "method_provenance": [{
                "application_id": "APP1", "operator_id": "Q04", "source_atom_id": "Q2",
                "trigger_fact_ids": ["F1"]
            }],
            "expected_outcomes": [
                {"outcome": "A", "operator_branch_id": "A", "next_path": "path A"},
                {"outcome": "B", "operator_branch_id": "B", "next_path": "path B"}
            ]
        }]
        self.facts = [
            {"fact_id": "F1", "epistemic_status": "observed"},
            {"fact_id": "U1", "epistemic_status": "unknown"},
        ]
        self.path = {"nodes": [{"role": "input", "description": "input boundary", "epistemic_status": "observed"}, {"role": "transfer", "description": "transfer boundary", "epistemic_status": "unknown"}, {"role": "output", "description": "output boundary", "epistemic_status": "observed"}], "coverage_limit": "internal details unresolved", "unresolved_boundaries": ["transfer"]}
        self.trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [{"operator_id": "Q04", "source_atom_ids": ["Q2"], "matched_signal_tags": ["signal_transition_unknown"], "disable_conditions": ["unsafe access"], "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}]}],
            "evaluated_operator_ids": ["Q04"],
            "applications": [{
                "application_id": "APP1", "operator_id": "Q04", "source_atom_id": "Q2",
                "matched_signal_tags": ["signal_transition_unknown"], "status": "applied", "trigger_fact_ids": ["F1"], "target_unknown_fact_ids": ["U1"],
                "transferable_invariant": "compare equivalent signal boundary",
                "nontransferable_boundary": "do not copy source device pin numbers",
                "target_mapping": {"source_role": "signal output", "target_role": "transfer"},
                "disable_condition_checks": [{"condition": "unsafe access", "status": "not_triggered", "basis_fact_ids": ["F1"]}],
                "generated_request_ids": ["R1"],
            }]
        }

    def test_method_v2_cannot_bypass_three_mentor_lineages(self):
        result = _evaluate_strategy_core({
            "strategy_protocol_version": "method_execution_v2",
            "engine_mechanism_ids": ["M1"],
        })
        self.assertTrue(
            any("all three mentor operations must be explicitly accounted for exactly once" in error
                for error in result.get("errors", [])),
            result,
        )

    def test_valid_application_is_bound_to_real_request_and_engine_facts(self):
        self.assertEqual(validate_method_execution_trace(
            self.trace, self.requests, self.facts, self.path), [])

    def test_disable_condition_without_observed_engine_evidence_is_rejected(self):
        trace = {**self.trace, "applications": [{**self.trace["applications"][0], "disable_condition_checks": [{"condition": "unsafe access", "status": "not_triggered", "basis_fact_ids": []}]}]}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("unsupported disable condition" in e for e in errors))

    def test_fake_generated_request_id_is_rejected(self):
        trace = {**self.trace, "applications": [
            {**self.trace["applications"][0], "generated_request_ids": ["GHOST"]}
        ]}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("claims missing request GHOST" in e for e in errors))

    def test_unobserved_trigger_fact_is_rejected(self):
        trace = {**self.trace, "applications": [
            {**self.trace["applications"][0], "trigger_fact_ids": ["U1"]}
        ]}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("not an Engine-registered observed fact" in e for e in errors))

    def test_unretrieved_operator_and_orphan_provenance_are_rejected(self):
        trace = {**self.trace, "evaluated_operator_ids": []}
        errors = validate_method_execution_trace(trace, self.requests, self.facts, self.path)
        self.assertTrue(any("evaluated exactly once" in e for e in errors))

    def test_retrieved_operators_can_all_be_not_applicable_without_forcing_a_method_action(self):
        candidate = {
            "operator_id": "K04",
            "source_atom_ids": ["D4"],
            "matched_signal_tags": ["path_boundary_unknown"],
            "disable_conditions": ["target boundary not safely accessible"],
            "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}],
        }
        trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [candidate],
            "evaluated_operator_ids": ["K04"],
            "applications": [{
                "application_id": "APP-K04",
                "operator_id": "K04",
                "source_atom_id": "D4",
                "matched_signal_tags": ["path_boundary_unknown"],
                "status": "not_applicable",
                "reason": "The only mapped target boundary is not safely accessible in the current work state.",
                "generated_request_ids": [],
            }],
            "no_applicable_operator_reason": "K04 is trigger-eligible but disabled by the current access/safety boundary; use only the independent physical path.",
        }
        self.assertEqual(
            validate_method_execution_trace(trace, [], self.facts, self.path, [candidate]),
            [],
        )

    def test_no_applicable_operator_is_allowed_with_complete_negative_audit(self):
        audit = [
            {"operator_id": f"K{index:02d}", "eligible": False}
            for index in range(1, 20)
        ]
        trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [],
            "evaluated_operator_ids": [],
            "applications": [],
            "no_applicable_operator_reason": "No K operator trigger is established by the Engine-observed facts in this snapshot.",
        }
        self.assertEqual(
            validate_method_execution_trace(trace, [], self.facts, self.path, [], audit),
            [],
        )

    def test_model_trace_cannot_claim_different_retrieved_operator_set(self):
        audit = [
            {"operator_id": f"K{index:02d}", "eligible": False}
            for index in range(1, 20)
        ]
        trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [{"operator_id": "K04", "source_atom_ids": ["D4"]}],
            "evaluated_operator_ids": [],
            "applications": [],
            "no_applicable_operator_reason": "No K operator trigger is established.",
        }
        errors = validate_method_execution_trace(trace, [], self.facts, self.path, [], audit)
        self.assertTrue(any("must exactly match host Engine retrieval" in error for error in errors))

    def test_no_applicable_operator_requires_complete_audit(self):
        audit = [
            {"operator_id": f"K{index:02d}", "eligible": False}
            for index in range(1, 19)
        ]
        trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [],
            "evaluated_operator_ids": [],
            "applications": [],
            "no_applicable_operator_reason": "No eligible operator.",
        }
        errors = validate_method_execution_trace(trace, [], self.facts, self.path, [], audit)
        self.assertTrue(any("cover K01-K19 exactly once" in error for error in errors))

    def test_no_applicable_operator_rejects_hidden_eligible_operator(self):
        audit = [
            {"operator_id": f"K{index:02d}", "eligible": index == 4}
            for index in range(1, 20)
        ]
        trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [],
            "evaluated_operator_ids": [],
            "applications": [],
            "no_applicable_operator_reason": "No eligible operator.",
        }
        errors = validate_method_execution_trace(trace, [], self.facts, self.path, [], audit)
        self.assertTrue(any("must exactly match the eligible IDs" in error for error in errors))

    def test_no_applicable_operator_requires_case_grounded_reason(self):
        audit = [
            {"operator_id": f"K{index:02d}", "eligible": False}
            for index in range(1, 20)
        ]
        trace = {
            "schema_version": "method_execution_v2",
            "retrieved_operators": [],
            "evaluated_operator_ids": [],
            "applications": [],
        }
        errors = validate_method_execution_trace(trace, [], self.facts, self.path, [], audit)
        self.assertTrue(any("case-grounded no_applicable_operator_reason" in error for error in errors))

    def test_method_delta_is_computed_from_actual_paired_outputs(self):
        baseline = [{"request_id": "B1", "target_unknown": "U1", "question": "observe input",
                     "source_type": "approved_measurement", "expected_outcomes": []}]
        experienced = baseline + [{"request_id": "E1", "target_unknown": "U1",
                                   "question": "compare signal before and after boundary",
                                   "source_type": "external_visual", "expected_outcomes": []}]
        result = compare_method_runs(baseline, experienced)
        self.assertTrue(result["request_set_changed"])
        self.assertEqual(result["quality_judgment"], "incomparable")


    def test_branch_specific_next_paths_improve_diagnostic_quality(self):
        def request(rid, paths):
            return {
                "request_id": rid, "target_unknown": "U1",
                "question": "compare the same physical boundary",
                "source_type": "approved_measurement", "burden_level": 1, "intrusion_level": 1,
                "expected_outcomes": [
                    {"outcome": "A", "next_path": paths[0], "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "supports"},
                        {"mechanism_id": "M2", "interpretation": "unresolved"}]},
                    {"outcome": "B", "next_path": paths[1], "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "unresolved"},
                        {"mechanism_id": "M2", "interpretation": "supports"}]},
                ],
            }
        baseline = [request("B1", ["generic follow-up", "generic follow-up"])]
        method_on = [request("M1", ["inspect downstream transfer", "inspect upstream source"])]
        result = compare_method_runs(baseline, method_on, ["M1", "M2"])
        self.assertEqual(result["quality_judgment"], "improved")

    def test_method_run_is_only_credited_when_discrimination_improves(self):
        def request(rid, profiles):
            return {
                'request_id': rid, 'target_unknown': 'U1', 'question': 'compare boundary',
                'source_type': 'approved_measurement', 'burden_level': 1, 'intrusion_level': 1,
                'expected_outcomes': [
                    {'outcome': f'O{index}', 'next_path': f'P{index}', 'mechanism_effects': [
                        {'mechanism_id': 'M1', 'interpretation': pair[0]},
                        {'mechanism_id': 'M2', 'interpretation': pair[1]},
                    ]} for index, pair in enumerate(profiles)
                ]
            }
        baseline = [request('B1', [('unresolved', 'unresolved'), ('unresolved', 'unresolved')])]
        method_on = [request('M1', [('supports', 'conflicts'), ('conflicts', 'supports')])]
        result = compare_method_runs(baseline, method_on, ['M1', 'M2'])
        self.assertTrue(result['request_set_changed'])
        self.assertEqual(result['quality_judgment'], 'improved')
        self.assertLess(result['experience_best_quality'], result['baseline_best_quality'])

    def test_method_run_that_changes_requests_but_worsens_discrimination_is_not_credited(self):
        def request(rid, profiles):
            return {
                'request_id': rid, 'target_unknown': 'U1', 'question': 'compare boundary',
                'source_type': 'approved_measurement', 'burden_level': 1, 'intrusion_level': 1,
                'expected_outcomes': [
                    {'outcome': f'O{index}', 'next_path': f'P{index}', 'mechanism_effects': [
                        {'mechanism_id': 'M1', 'interpretation': pair[0]},
                        {'mechanism_id': 'M2', 'interpretation': pair[1]},
                    ]} for index, pair in enumerate(profiles)
                ]
            }
        baseline = [request('B1', [('supports', 'conflicts'), ('conflicts', 'supports')])]
        method_on = [request('M1', [('unresolved', 'unresolved'), ('unresolved', 'unresolved')])]
        result = compare_method_runs(baseline, method_on, ['M1', 'M2'])
        self.assertTrue(result['request_set_changed'])
        self.assertEqual(result['quality_judgment'], 'degraded')

    def test_method_run_quality_is_incomparable_when_mechanism_coverage_differs(self):
        baseline = [{'request_id': 'B1', 'expected_outcomes': [{'mechanism_effects': [
            {'mechanism_id': 'M1', 'interpretation': 'supports'}]}]}]
        method_on = [{'request_id': 'M1', 'expected_outcomes': [{'mechanism_effects': [
            {'mechanism_id': 'M1', 'interpretation': 'supports'},
            {'mechanism_id': 'M2', 'interpretation': 'conflicts'}]}]}]
        result = compare_method_runs(baseline, method_on, ['M1', 'M2'])
        self.assertEqual(result['quality_judgment'], 'incomparable')

    def test_kernel_uses_dynamic_method_execution_protocol(self):
        request = {
            "request_id": "R1", "action_id": "A1", "target_unknown": "U1",
            "question": "Compare the signal at the transfer boundary during the fault",
            "target_boundary": "transfer",
            "source_type": "external_visual", "availability": "confirmed",
            "access_status": "pass", "safety_status": "pass",
            "burden_level": 1, "intrusion_level": 1,
            "method_provenance": [{
                "application_id": "APP1", "operator_id": "Q04", "source_atom_id": "Q2",
                "trigger_fact_ids": ["F1"]
            }],
            "expected_outcomes": [
                {"outcome": "signal present before boundary, absent after", "operator_branch_id": "A", "next_path": "inspect transfer element",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                       {"mechanism_id": "M2", "interpretation": "conflicts"}]},
                {"outcome": "signal absent before boundary", "operator_branch_id": "B", "next_path": "inspect upstream source",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                       {"mechanism_id": "M2", "interpretation": "supports"}]}
            ]
        }
        packet = {
            "strategy_protocol_version": "method_execution_v2",
            "mentor_operations": mentor_method_accounting(),
            "engine_mechanism_ids": ["M1", "M2"],
            "functional_path": self.path,
            "engine_fact_registry": self.facts,
            "experience_atom_operator_retrieval": [
                {"operator_id": "Q04", "source_atom_ids": ["Q2"], "matched_signal_tags": ["signal_transition_unknown"], "disable_conditions": ["unsafe access"], "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}]}
            ],
            "method_execution_trace": {
                "schema_version": "method_execution_v2",
                "retrieved_operators": [
                    {"operator_id": "Q04", "source_atom_ids": ["Q2"], "matched_signal_tags": ["signal_transition_unknown"], "disable_conditions": ["unsafe access"], "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}]}
                ],
                "evaluated_operator_ids": ["Q04"],
                "applications": [self.trace["applications"][0]],
            },
            "physical_backtrace_scan": physical_scan("R1", "transfer"),
            "information_requests": [request],
        }
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "selected", result)
        self.assertEqual(result["selected_request_id"], "R1")

    def test_kernel_rejects_method_claim_not_linked_to_real_request(self):
        packet = {
            "strategy_protocol_version": "method_execution_v2",
            "mentor_operations": mentor_method_accounting(),
            "engine_mechanism_ids": ["M1", "M2"],
            "functional_path": self.path,
            "engine_fact_registry": self.facts,
            "experience_atom_operator_retrieval": [
                {"operator_id": "Q04", "source_atom_ids": ["Q2"]}
            ],
            "method_execution_trace": {
                "schema_version": "method_execution_v2",
                "retrieved_operators": [
                    {"operator_id": "Q04", "source_atom_ids": ["Q2"], "matched_signal_tags": ["signal_transition_unknown"], "disable_conditions": ["unsafe access"], "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}]}
                ],
                "evaluated_operator_ids": ["Q04"],
                "applications": [{
                    **self.trace["applications"][0],
                    "generated_request_ids": ["GHOST"]
                }],
            },
            "physical_backtrace_scan": physical_scan("R1", "transfer"),
            "information_requests": [{
                "request_id": "R1", "action_id": "A1", "target_unknown": "U1",
                "question": "check", "source_type": "external_visual",
                "availability": "confirmed", "access_status": "pass", "safety_status": "pass",
                "burden_level": 1, "intrusion_level": 1,
                "expected_outcomes": [
                    {"outcome": "A", "operator_branch_id": "A", "next_path": "path A", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "supports"},
                        {"mechanism_id": "M2", "interpretation": "conflicts"}]},
                    {"outcome": "B", "operator_branch_id": "B", "next_path": "path B", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "conflicts"},
                        {"mechanism_id": "M2", "interpretation": "supports"}]}
                ]
            }]
        }
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("claims missing request GHOST" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
