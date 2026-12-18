import unittest

from experience_atom_runtime import compile_experience_atoms


def atom():
    return {
        "atom_id": "D4-PATH-TRACE-01",
        "source_id": "D4",
        "source_grade": "B",
        "lineage": "道电份子",
        "source_domain": "electrical",
        "source_observation": "input present while output absent",
        "source_intervention": "not provided",
        "source_result": "not provided",
        "source_resolution": "not closed loop",
        "causal_invariant": "the first failed transfer boundary localizes the interrupted path",
        "trigger_signature": "input present with missing output in an active fault window",
        "required_structure": ["input_to_transfer_edge", "transfer_to_output_edge"],
        "predicted_observables": ["input present and output absent at the failing boundary"],
        "contrary_observables": ["input and output both present in the same fault window"],
        "transferable_part": "compare adjacent functional boundaries",
        "nontransferable_part": "source terminal numbers and device topology",
        "misuse_boundary": "do not apply when target path roles are unconfirmed",
        "transferable_invariant": "locate the first boundary where expected transfer fails",
        "nontransferable_constraints": "do not transfer source-device terminal numbers or topology",
        "trigger": {
            "required_fact_ids": ["F_INPUT_PRESENT"],
            "required_unknown_ids": ["U_TRANSFER_BOUNDARY"],
            "any_fact_ids": ["F_OUTPUT_ABSENT", "F_OUTPUT_INTERMITTENT"],
            "forbidden_fact_ids": ["F_NO_FAILURE"],
            "required_path_roles": ["input", "transfer", "output"],
            "required_failure_classes": ["transfer_failure"],
        },
        "target_mapping": {
            "mapping_id": "TM1",
            "source_role": "source input/output boundary",
            "target_role": "target transfer boundary",
            "mapping_evidence_fact_ids": ["F_INPUT_PRESENT", "F_OUTPUT_ABSENT"],
            "target_object": "the unresolved transfer boundary",
            "target_measure": "compare input and output in the same fault window",
            "state_window": "active fault window",
            "goal": "locate first failed transfer boundary",
            "instrument_or_source": "approved existing observation or measurement",
            "cost": "low",
            "blind_spots": "does not identify hidden internal construction",
            "recovery": "no state change",
            "atomic": True,
            "mechanism_ids": ["M1", "M2"],
            "covered_prediction_ids": ["P1", "P2"],
            "outcomes": [
                {"outcome": "input present, output absent", "next_path": "inspect transfer segment",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"}, {"mechanism_id": "M2", "interpretation": "unresolved"}]},
                {"outcome": "input and output present", "next_path": "inspect downstream load or timing",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"}, {"mechanism_id": "M2", "interpretation": "supports"}]},
            ],
        },
    }


def context():
    return {"owner": "Engine", "snapshot_id": "SNAP-ATOM",
            "engine_fact_registry": [
                {"fact_id": "F_INPUT_PRESENT", "epistemic_status": "observed", "source_ref": "FACT-01"},
                {"fact_id": "F_OUTPUT_ABSENT", "epistemic_status": "observed", "source_ref": "FACT-02"},
                {"fact_id": "U_TRANSFER_BOUNDARY", "epistemic_status": "unknown", "source_ref": "UNKNOWN-01"}
            ],
            "observed_fact_ids": ["F_INPUT_PRESENT", "F_OUTPUT_ABSENT"],
            "unknown_ids": ["U_TRANSFER_BOUNDARY"],
            "path_roles": ["input", "transfer", "output"],
            "failure_classes": ["transfer_failure"], "structure_relations": ["input_to_transfer_edge", "transfer_to_output_edge"]}


class ExperienceAtomRuntimeTests(unittest.TestCase):
    def test_structural_trigger_compiles_atom(self):
        result = compile_experience_atoms([atom()], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "compiled")
        self.assertEqual(len(result["actions"]), 1)
        self.assertEqual(result["actions"][0]["origin"], "experience")
        self.assertEqual(result["actions"][0]["safety_status"], "unknown")
        self.assertEqual(result["audit"][0]["status"], "compiled")

    def test_keyword_similarity_without_structural_trigger_is_rejected(self):
        ctx = context()
        ctx["path_roles"] = ["input", "output"]
        result = compile_experience_atoms([atom()], ctx, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "compiled")
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["audit"][0]["status"], "rejected")

    def test_forbidden_fact_blocks_transfer(self):
        ctx = context()
        ctx["observed_fact_ids"].append("F_NO_FAILURE")
        ctx["engine_fact_registry"].append({"fact_id": "F_NO_FAILURE", "epistemic_status": "observed", "source_ref": "FACT-03"})
        result = compile_experience_atoms([atom()], ctx, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["audit"][0]["status"], "rejected")

    def test_missing_mapping_evidence_rejected(self):
        a = atom()
        a["target_mapping"]["mapping_evidence_fact_ids"] = ["NOT_IN_CASE"]
        result = compile_experience_atoms([a], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["actions"], [])

    def test_non_engine_mechanism_rejected(self):
        a = atom()
        a["target_mapping"]["mechanism_ids"] = ["M1", "INVENTED"]
        result = compile_experience_atoms([a], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")

    def test_non_engine_prediction_rejected(self):
        a = atom()
        a["target_mapping"]["covered_prediction_ids"] = ["P1", "P_UNKNOWN"]
        result = compile_experience_atoms([a], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")

    def test_missing_nontransferable_boundary_rejected(self):
        a = atom()
        a["nontransferable_constraints"] = ""
        result = compile_experience_atoms([a], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")

    def test_each_outcome_must_cover_all_mapped_mechanisms(self):
        a = atom()
        a["target_mapping"]["outcomes"][0]["mechanism_effects"] = [{"mechanism_id": "M1", "interpretation": "supports"}]
        result = compile_experience_atoms([a], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")

    def test_atom_identity_must_be_unique(self):
        result = compile_experience_atoms([atom(), atom()], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")

    def test_absent_any_of_trigger_does_not_compile(self):
        ctx = context()
        ctx["observed_fact_ids"] = ["F_INPUT_PRESENT"]
        result = compile_experience_atoms([atom()], ctx, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["actions"], [])
        self.assertEqual(result["audit"][0]["status"], "rejected")



    def test_identical_outcome_paths_and_predictions_are_rejected(self):
        a = atom()
        a["target_mapping"]["outcomes"][1]["next_path"] = a["target_mapping"]["outcomes"][0]["next_path"]
        a["target_mapping"]["outcomes"][1]["mechanism_effects"] = list(a["target_mapping"]["outcomes"][0]["mechanism_effects"])
        result = compile_experience_atoms([a], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("different next paths" in e for e in result["errors"]))

if __name__ == "__main__":
    unittest.main()
