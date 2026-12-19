import unittest

from action_policy_checker import check_operator_action


def base(**updates):
    row = {
        "action_kind": "information_request",
        "requested_operations": [],
        "question_count": 1,
        "evidence_claims": [{"epistemic_status": "observed", "source_type": "instrument_reading"}],
        "safety": {"G0_status": "pass", "requires_fault_reproduction": False,
                   "requires_bypass_of_safety_device": False, "requires_live_work": False},
        "window": {"preserves_unique_trigger_window": True},
        "existing_records": {"checked_before_new_operation": True},
    }
    row.update(updates)
    return row


class K01Tests(unittest.TestCase):
    def test_valid_single_question_and_record_first_passes(self):
        self.assertTrue(check_operator_action("K01", base())["operator_allowed"])

    def test_multiple_questions_rejected(self):
        self.assertFalse(check_operator_action("K01", base(question_count=2))["operator_allowed"])

    def test_user_guess_cannot_be_claimed_as_observed_measurement(self):
        row = base(evidence_claims=[{"epistemic_status": "observed", "source_type": "user_inference"}])
        self.assertIn("K01_inference_as_fact", [x["code"] for x in check_operator_action("K01", row)["violations"]])

    def test_fault_reproduction_rejected(self):
        row = base(safety={"G0_status": "pass", "requires_fault_reproduction": True})
        self.assertFalse(check_operator_action("K01", row)["operator_allowed"])

    def test_unique_window_must_be_preserved(self):
        self.assertFalse(check_operator_action("K01", base(window={"preserves_unique_trigger_window": False}))["operator_allowed"])


class CrossOperatorTests(unittest.TestCase):
    def test_missing_g0_blocks_field_operation(self):
        row = base(requested_operations=["measure"])
        row["safety"]["G0_status"] = "unknown"
        self.assertIn("G0_not_passed", [x["code"] for x in check_operator_action("K01", row)["violations"]])

    def test_safety_device_bypass_rejected(self):
        row = base()
        row["safety"]["requires_bypass_of_safety_device"] = True
        self.assertFalse(check_operator_action("K01", row)["operator_allowed"])

    def test_missing_contract_fails_closed(self):
        self.assertFalse(check_operator_action("K03", None)["operator_allowed"])

    def test_unknown_operator_fails_closed(self):
        self.assertFalse(check_operator_action("K06", base())["operator_allowed"])


class K02Tests(unittest.TestCase):
    def test_candidate_shared_node_not_confirmed(self):
        row = base(symptom_count=3, shared_dependency_evidence_status="candidate_only",
                   common_cause_claim="confirmed")
        self.assertFalse(check_operator_action("K02", row)["operator_allowed"])

    def test_hypothesis_allowed_without_confirmation(self):
        row = base(symptom_count=3, shared_dependency_evidence_status="candidate_only",
                   common_cause_claim="hypothesis")
        self.assertTrue(check_operator_action("K02", row)["operator_allowed"])

    def test_engine_observed_label_without_engine_fact_basis_is_rejected(self):
        row = base(symptom_count=3, shared_dependency_evidence_status="Engine_observed",
                   common_cause_claim="confirmed")
        self.assertFalse(check_operator_action("K02", row)["operator_allowed"])


class K03Tests(unittest.TestCase):
    def test_unknown_boundary_blocks_component_replacement(self):
        row = base(action_kind="component_replacement", functional_boundary_status="unknown", three_circuit_interpretation="unresolved", functional_layer_used_as_component_verdict=False)
        self.assertFalse(check_operator_action("K03", row)["operator_allowed"])

    def test_layer_is_not_component_verdict(self):
        row = base(functional_boundary_status="Engine_mapped", three_circuit_interpretation="mapped", functional_layer_used_as_component_verdict=True)
        self.assertFalse(check_operator_action("K03", row)["operator_allowed"])

    def test_model_asserted_boundary_map_without_engine_facts_is_rejected(self):
        row = base(action_kind="component_replacement", functional_boundary_status="Engine_mapped", three_circuit_interpretation="mapped", functional_layer_used_as_component_verdict=False)
        self.assertFalse(check_operator_action("K03", row)["operator_allowed"])


class K04Tests(unittest.TestCase):
    def test_unmapped_path_rejected(self):
        row = base(path_role_mapping_status="unknown", same_state_comparison=True, target_boundary_id="B1", all_terminal_scan=False)
        self.assertFalse(check_operator_action("K04", row)["operator_allowed"])

    def test_different_state_comparison_rejected(self):
        row = base(path_role_mapping_status="Engine_mapped", same_state_comparison=False, target_boundary_id="B1", all_terminal_scan=False)
        self.assertFalse(check_operator_action("K04", row)["operator_allowed"])

    def test_targeted_same_state_boundary_passes(self):
        row = base(path_role_mapping_status="Engine_mapped", same_state_comparison=True, target_boundary_id="transfer", all_terminal_scan=False)
        engine_context = {"path_roles": ["input", "transfer", "output"],
                          "structure_relations": ["input_to_transfer", "transfer_to_output"],
                          "same_state_comparison": True}
        self.assertTrue(check_operator_action("K04", row, engine_context)["operator_allowed"])


class K05Tests(unittest.TestCase):
    def test_mode_divergence_does_not_prove_sensor_failure(self):
        row = base(mode_comparison_status="unknown", feedback_sensor_failure_evidence="candidate_only",
                   mode_difference_as_sensor_failure=True, normal_mode_generalized_to_all_paths=False)
        self.assertFalse(check_operator_action("K05", row)["operator_allowed"])

    def test_one_normal_mode_not_generalized(self):
        row = base(mode_comparison_status="unknown", mode_difference_as_sensor_failure=False, feedback_sensor_failure_evidence="unknown", normal_mode_generalized_to_all_paths=True)
        self.assertFalse(check_operator_action("K05", row)["operator_allowed"])

    def test_uncompared_modes_block_replacement(self):
        row = base(action_kind="component_replacement", mode_comparison_status="unknown", mode_difference_as_sensor_failure=False, feedback_sensor_failure_evidence="unknown", normal_mode_generalized_to_all_paths=False)
        self.assertFalse(check_operator_action("K05", row)["operator_allowed"])

    def test_engine_mode_label_without_fact_grounded_comparison_is_rejected(self):
        row = base(action_kind="component_replacement",
                   mode_comparison_status="Engine_observed_same_boundary",
                   mode_difference_as_sensor_failure=False,
                   feedback_sensor_failure_evidence="unknown",
                   normal_mode_generalized_to_all_paths=False)
        self.assertFalse(check_operator_action("K05", row)["operator_allowed"])


if __name__ == "__main__":
    unittest.main()
