import unittest

from causal_model_contract import SCHEMA_VERSION, validate_causal_model


def valid_case():
    return {
        "schema_version": SCHEMA_VERSION, "case_id": "CASE-1", "revision_id": "REV-1",
        "facts": [
            {"id": "F1", "kind": "state", "source_type": "instrument_reading", "source_ref": "LOG-1",
             "statement": "Upstream supply remains within verified range", "status": "normal",
             "evidence_role": "boundary_input", "origin": "field_confirmed", "boundary_id": "B-1",
             "condition_ref": "LOAD-HIGH", "time_ref": "T-10"},
            {"id": "F2", "kind": "state", "source_type": "instrument_reading", "source_ref": "LOG-2",
             "statement": "Downstream output falls in the same load window", "status": "abnormal",
             "evidence_role": "boundary_output", "origin": "field_confirmed", "boundary_id": "B-1",
             "condition_ref": "LOAD-HIGH", "time_ref": "T-10"},
            {"id": "F3", "kind": "inspection", "source_type": "field_observation", "source_ref": "WO-7",
             "statement": "Inspection confirms interface failure", "status": "abnormal",
             "evidence_role": "direct_failure_confirmation", "origin": "field_confirmed"},
            {"id": "F4", "kind": "state", "source_type": "model_inference", "source_ref": "MODEL-1",
             "statement": "Possible unobserved upstream disturbance", "status": "unknown",
             "evidence_role": "other", "origin": "inferred"},
        ],
        "relations": [{"id": "R1", "fact_refs": ["F1", "F2"], "relation_type": "same_window_input_output",
                       "derived_constraint": "Input normal while output deviates",
                       "falsifier": "Synchronized repeat shows no output deviation"}],
        "functional_model": {
            "nodes": [
                {"id": "N1", "function": "Provide upstream supply", "origin": "field_confirmed", "source_refs": ["F1"]},
                {"id": "N2", "function": "Transmit through interface", "origin": "inferred", "source_refs": ["F2"]},
                {"id": "N3", "function": "Deliver downstream output", "origin": "field_confirmed", "source_refs": ["F2"]},
            ],
            "edges": [
                {"id": "E1", "from": "N1", "to": "N2", "transfer_type": "energy",
                 "normal_relation": "Supply passes through interface", "origin": "inferred", "source_refs": ["F1"]},
                {"id": "E2", "from": "N2", "to": "N3", "transfer_type": "energy",
                 "normal_relation": "Interface transmits supply", "origin": "inferred", "source_refs": ["F2"]},
            ],
        },
        "mechanisms": [
            {"id": "M1", "interface": "Interface N2", "failure_mode": "Load-dependent restriction",
             "trigger_condition": "High load", "changed_variable": "Downstream flow", "direction": "decreases",
             "causal_explanation": "Restriction increases pressure loss and reduces output",
             "causal_path_edge_refs": ["E1", "E2"], "support_refs": ["F1", "F2", "F3"],
             "contradiction_refs": [], "residuals": [], "hard_residuals": [],
             "falsifier": "Normal differential pressure under repeated high load",
             "predictions": [{"observation": "Differential pressure",
                              "expected_if_true": "Pressure drop rises across interface"}]},
            {"id": "M2", "interface": "Upstream source", "failure_mode": "Supply collapse",
             "trigger_condition": "High load", "changed_variable": "Upstream pressure", "direction": "decreases",
             "causal_explanation": "Source collapse reduces downstream output",
             "causal_path_edge_refs": ["E1"], "support_refs": ["F2"], "contradiction_refs": ["F1"],
             "residuals": ["Would require upstream input to remain normal"], "hard_residuals": [],
             "falsifier": "Upstream pressure remains stable during event",
             "predictions": [{"observation": "Upstream pressure",
                              "expected_if_true": "Pressure falls upstream"}]},
        ],
        "next_observation": {
            "target_boundary": "N2", "trigger_window": "High load",
            "measurement_plan": "Synchronized inlet/outlet pressure",
            "safety_constraints": "Operate only within approved envelope",
            "model_predictions": [
                {"mechanism_id": "M1", "expected_result": "Differential pressure increases"},
                {"mechanism_id": "M2", "expected_result": "Upstream pressure decreases"},
            ],
        },
        "conclusion": {
            "resolution": "A", "mechanism_id": "M1", "root_cause": "Load-dependent restriction at N2",
            "reason": "Same-window boundary evidence and inspection identify interface failure",
            "support_refs": ["F1", "F2", "F3"], "discriminating_refs": ["F1", "F3"],
            "weakened_competitor_refs": ["M2"], "unresolved_hard_residuals": [],
        },
    }


class CausalModelContractTests(unittest.TestCase):
    def test_valid_evidence_backed_case_passes_structure_gate(self):
        self.assertEqual([], validate_causal_model(valid_case()))

    def test_model_inference_cannot_be_relabelled_as_observed_normal(self):
        d = valid_case()
        d["facts"][3]["status"] = "normal"
        self.assertTrue(any("cannot create observed" in e for e in validate_causal_model(d)))

    def test_A_requires_same_condition_boundary_pair_or_direct_confirmation(self):
        d = valid_case()
        d["facts"][2]["evidence_role"] = "other"
        d["facts"][1]["time_ref"] = "T-11"
        self.assertTrue(any("same-condition boundary pair" in e for e in validate_causal_model(d)))

    def test_boundary_pair_must_share_condition_and_time(self):
        d = valid_case()
        d["facts"][1]["time_ref"] = "T-11"
        d["facts"][2]["evidence_role"] = "other"
        self.assertTrue(any("same-condition boundary pair" in e for e in validate_causal_model(d)))

    def test_A_requires_competitor_discrimination(self):
        d = valid_case()
        d["conclusion"]["discriminating_refs"] = []
        self.assertTrue(any("discriminating evidence" in e for e in validate_causal_model(d)))

    def test_A_forbidden_with_unresolved_hard_residuals(self):
        d = valid_case()
        d["conclusion"]["unresolved_hard_residuals"] = ["Unexplained pressure rise"]
        self.assertTrue(any("hard causal residuals" in e for e in validate_causal_model(d)))

    def test_non_discriminating_next_observation_rejected(self):
        d = valid_case()
        d["next_observation"]["model_predictions"][1]["expected_result"] = "Differential pressure increases"
        self.assertTrue(any("do not discriminate" in e for e in validate_causal_model(d)))

    def test_unknown_fact_is_not_silently_converted_to_normal(self):
        d = valid_case()
        d["facts"][3]["status"] = "not_reported"
        self.assertEqual([], validate_causal_model(d))

    def test_B_cannot_claim_settled_root_cause(self):
        d = valid_case()
        d["conclusion"]["resolution"] = "B"
        self.assertTrue(any("cannot claim a settled root_cause" in e for e in validate_causal_model(d)))

    def test_unknown_references_fail_closed(self):
        d = valid_case()
        d["mechanisms"][0]["support_refs"].append("FABRICATED-REF")
        self.assertTrue(any("unknown support_refs reference" in e for e in validate_causal_model(d)))

    def test_broken_causal_path_is_rejected(self):
        d = valid_case()
        d["mechanisms"][0]["causal_path_edge_refs"] = ["E2", "E1"]
        self.assertTrue(any("not contiguous" in e for e in validate_causal_model(d)))

    def test_competitor_reference_must_be_another_mechanism(self):
        d = valid_case()
        d["conclusion"]["weakened_competitor_refs"] = ["F1"]
        self.assertTrue(any("invalid competitor" in e for e in validate_causal_model(d)))


    def test_A_blocked_by_hard_residual_on_selected_mechanism(self):
        d = valid_case()
        d["mechanisms"][0]["hard_residuals"] = ["Unexplained opposite-direction force"]
        self.assertTrue(any("selected mechanism has hard residuals" in e for e in validate_causal_model(d)))

    def test_competitor_rejection_must_link_to_its_counterevidence(self):
        d = valid_case()
        d["conclusion"]["discriminating_refs"] = ["F2", "F3"]
        self.assertTrue(any("no linked counterevidence" in e for e in validate_causal_model(d)))


if __name__ == "__main__":
    unittest.main()
