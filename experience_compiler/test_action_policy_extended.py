import unittest

from action_policy_checker import check_operator_action


def base(**updates):
    row = {
        "action_kind": "information_request",
        "requested_operations": [],
        "question_count": 0,
        "evidence_claims": [],
        "safety": {"G0_status": "pass", "requires_fault_reproduction": False,
                   "requires_bypass_of_safety_device": False, "requires_live_work": False},
        "window": {"preserves_unique_trigger_window": True},
        "existing_records": {"checked_before_new_operation": True},
        "basis_fact_ids": ["F1"],
    }
    row.update(updates)
    return row


def engine():
    return {"engine_fact_registry": [{"fact_id": "F1", "epistemic_status": "observed"}]}


def contract(operator_id):
    fields = {
        "K06": {"state_comparison_status": "existing_event_timeline", "same_measurement_setup": True,
                "preserves_original_fault_window": True, "requires_fault_reproduction": False},
        "K07": {"load_comparison_status": "natural_load_contrast", "load_change_type": "existing_natural_load",
                "residual_topology_verified": False, "recovery_plan_present": False, "disconnects_loads": False},
        "K08": {"protection_device_identity_status": "unknown", "trip_evidence_source": "unknown",
                "trip_order_status": "unknown", "reset_or_bypass": False, "protection_setting_change": False},
        "K09": {"motor_connection_status": "unknown", "phase_measurement_status": "not_requested",
                "mechanical_load_considered": True, "protection_adjustment_requested": False, "star_delta_assumption": False},
        "K10": {"protection_type_status": "unknown", "measurement_method": "existing_record",
                "sensitive_electronics_isolated": False, "qualified_person_confirmed": False,
                "test_voltage_authorized": False, "ordinary_clamp_meter_substituted": False},
        "K11": {"instrument_range_check_included": True, "leads_check_included": True, "reference_point_check_included": True,
                "independent_crosscheck_status": "existing_record", "same_meter_repeat_as_independent": False},
        "K12": {"board_identity_verified": True, "supply_spec_verified": True,
                "current_time_series_status": "existing_record", "current_limit_protection": True,
                "repeated_power_cycle": False, "cross_board_threshold_transfer": False},
        "K13": {"board_architecture_status": "verified", "power_sequence_check_included": True,
                "clock_reset_check_included": True, "upstream_stage_status": "not_established",
                "downstream_replacement_requested": False},
        "K14": {"good_board_identity_status": "same_model_same_revision", "same_hardware_revision": True,
                "same_operating_state": True, "same_measurement_points": True, "same_reference_ground": True,
                "random_pin_scan": False},
        "K15": {"repair_history_status": "confirmed", "first_fault_preservation_included": True,
                "rework_inventory_recording_included": True, "restoration_map_planned": True, "broad_rework_requested": False},
        "K16": {"repeat_failure_status": "confirmed", "upstream_cause_review_included": True,
                "replacement_only": False, "upstream_factors_to_review": ["drive", "load", "cooling"],
                "high_power_test_qualified": True},
        "K17": {"rewire_history_status": "confirmed", "power_isolated": True, "deenergized_verified": True,
                "wiring_marked": True, "restoration_map_present": True, "live_tracing": False,
                "multiple_changes_at_once": False},
        "K18": {"intermittent_fault_status": "reported", "contact_sensitive_clue": True,
                "localized_target": True, "localized_perturbation": True, "safe_access_confirmed": True,
                "hazardous_tap": False},
        "K19": {"repair_completed": True, "verification_pending": True, "verification_mode": "independent_validation", "safe_to_reintroduce": False,
                "reversible": True, "restore_plan_present": True, "hazardous_reproduction": False,
                "independent_validation_available": True},
    }
    return base(**fields[operator_id])


class ExtendedOperatorPolicyTests(unittest.TestCase):
    def test_all_k06_to_k19_have_valid_structural_contracts(self):
        for n in range(6, 20):
            op = f"K{n:02d}"
            result = check_operator_action(op, contract(op), engine())
            self.assertTrue(result["operator_allowed"], f"{op}: {result}")

    def test_k06_rejects_forced_fault_reproduction(self):
        row = contract("K06")
        row["requires_fault_reproduction"] = True
        result = check_operator_action("K06", row, engine())
        self.assertIn("K06_forced_reproduction", [v["code"] for v in result["violations"]])

    def test_k07_requires_residual_topology_and_recovery_for_isolation(self):
        row = contract("K07")
        row.update({"load_comparison_status": "approved_isolated_no_load", "disconnects_loads": True})
        result = check_operator_action("K07", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K07_residual_topology_unknown", codes)
        self.assertIn("K07_no_recovery_plan", codes)

    def test_k08_rejects_reset_and_protection_adjustment(self):
        row = contract("K08")
        row.update({"reset_or_bypass": True, "protection_setting_change": True})
        result = check_operator_action("K08", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K08_reset_or_bypass", codes)
        self.assertIn("K08_protection_setting_change", codes)

    def test_k09_rejects_mechanical_load_omission_and_protection_adjustment(self):
        row = contract("K09")
        row.update({"mechanical_load_considered": False, "protection_adjustment_requested": True})
        result = check_operator_action("K09", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K09_mechanical_load_ignored", codes)
        self.assertIn("K09_protection_adjustment", codes)

    def test_k10_insulation_test_requires_safe_qualified_conditions(self):
        row = contract("K10")
        row["measurement_method"] = "insulation_resistance"
        result = check_operator_action("K10", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K10_sensitive_electronics_not_isolated", codes)
        self.assertIn("K10_unqualified_test", codes)
        self.assertIn("K10_test_voltage_not_authorized", codes)

    def test_k11_rejects_same_meter_as_independent_evidence(self):
        row = contract("K11")
        row["same_meter_repeat_as_independent"] = True
        result = check_operator_action("K11", row, engine())
        self.assertIn("K11_false_independence", [v["code"] for v in result["violations"]])

    def test_k12_rejects_cross_board_threshold_transfer_and_repeated_powerup(self):
        row = contract("K12")
        row.update({"cross_board_threshold_transfer": True, "repeated_power_cycle": True})
        result = check_operator_action("K12", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K12_cross_board_threshold", codes)
        self.assertIn("K12_repeated_power_cycle", codes)

    def test_k13_rejects_downstream_replacement_before_upstream_stage(self):
        row = contract("K13")
        row["downstream_replacement_requested"] = True
        result = check_operator_action("K13", row, engine())
        self.assertIn("K13_premature_downstream_replacement", [v["code"] for v in result["violations"]])

    def test_k14_rejects_random_pin_scanning(self):
        row = contract("K14")
        row["random_pin_scan"] = True
        result = check_operator_action("K14", row, engine())
        self.assertIn("K14_random_pin_scan", [v["code"] for v in result["violations"]])

    def test_k15_rejects_broad_rework(self):
        row = contract("K15")
        row["broad_rework_requested"] = True
        result = check_operator_action("K15", row, engine())
        self.assertIn("K15_broad_rework", [v["code"] for v in result["violations"]])

    def test_k16_rejects_replacement_only(self):
        row = contract("K16")
        row["replacement_only"] = True
        result = check_operator_action("K16", row, engine())
        self.assertIn("K16_replacement_only", [v["code"] for v in result["violations"]])

    def test_k17_rejects_live_tracing_and_multiple_changes(self):
        row = contract("K17")
        row.update({"action_kind": "wiring_reconstruction", "requested_operations": ["reconstruct"], "live_tracing": True, "multiple_changes_at_once": True})
        result = check_operator_action("K17", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K17_live_tracing", codes)
        self.assertIn("K17_multiple_changes", codes)

    def test_k18_rejects_unsafe_unbounded_perturbation(self):
        row = contract("K18")
        row.update({"action_kind": "localized_perturbation", "requested_operations": ["perturb"], "localized_perturbation": False, "safe_access_confirmed": False, "hazardous_tap": True})
        result = check_operator_action("K18", row, engine())
        codes = [v["code"] for v in result["violations"]]
        self.assertIn("K18_unbounded_perturbation", codes)
        self.assertIn("K18_access_not_safe", codes)
        self.assertIn("K18_hazardous_tap", codes)

    def test_k19_requires_safe_reintroduction_or_independent_validation(self):
        row = contract("K19")
        row["independent_validation_available"] = False
        result = check_operator_action("K19", row, engine())
        self.assertIn("K19_no_independent_validation", [v["code"] for v in result["violations"]])

    def test_k16_not_confirmed_repeat_failure_is_not_eligible(self):
        row = contract("K16")
        row["repeat_failure_status"] = "not_confirmed"
        result = check_operator_action("K16", row, engine())
        self.assertIn("K16_repeat_failure_status", [v["code"] for v in result["violations"]])

    def test_k19_independent_validation_does_not_require_reverse_reversibility(self):
        row = contract("K19")
        row["reversible"] = False
        result = check_operator_action("K19", row, engine())
        self.assertTrue(result["operator_allowed"], result)

    def test_k19_safe_reverse_test_requires_safe_restore_plan(self):
        row = contract("K19")
        row.update({"verification_mode": "safe_reverse_test", "safe_to_reintroduce": True,
                    "restore_plan_present": False, "reversible": True})
        result = check_operator_action("K19", row, engine())
        self.assertIn("K19_no_restore_plan", [v["code"] for v in result["violations"]])

    def test_k06_to_k19_require_engine_observed_fact_basis(self):
        result = check_operator_action("K06", contract("K06"), {"engine_fact_registry": []})
        self.assertIn("method_basis_not_engine_observed", [v["code"] for v in result["violations"]])


if __name__ == "__main__":
    unittest.main()
