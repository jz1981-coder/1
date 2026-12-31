"""Stdlib structural tests for the isolated E-KB-10 v0.2 synthetic contract."""
from __future__ import annotations
import json
import unittest
from jsonschema import Draft202012Validator
from pathlib import Path

ROOT = Path(__file__).parent
SCHEMA = json.loads((ROOT / "schemas/e_kb_10_dimensional_comparison_v0.2.schema.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "fixtures/e_kb_10_dimensional_comparison_v0.2.json").read_text(encoding="utf-8"))
DIMENSIONS = {"causal_subject", "causal_process", "operating_preconditions", "result_boundary", "falsifiable_axis", "counterfactual_prediction"}

class DimensionalComparisonV02Tests(unittest.TestCase):
    def test_fixture_validates_against_draft_2020_12_schema(self):
        errors = sorted(Draft202012Validator(SCHEMA).iter_errors(FIXTURE), key=lambda e: list(e.path))
        self.assertEqual([], [e.message for e in errors])

    def test_schema_mutations_reject_missing_dimension_and_refinement_path(self):
        import copy
        broken = copy.deepcopy(FIXTURE)
        broken["cases"][0]["dimension_assessments"].pop()
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(broken)))
        broken = copy.deepcopy(FIXTURE)
        item = broken["cases"][0]["dimension_assessments"][1]
        item["relation"] = "refinement"
        item.pop("refinement_type", None)
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(broken)))

    def test_schema_mutation_rejects_equivalence_without_same_causal_identity_relation(self):
        import copy
        broken = copy.deepcopy(FIXTURE)
        broken["cases"][0]["causal_relation_assessment"]["relation_type"] = "coexisting"
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(broken)))

    def test_schema_mutations_reject_unresolved_promotion_and_composable_create(self):
        import copy
        broken = copy.deepcopy(FIXTURE)
        broken["cases"][2]["comparison_outcome"] = "equivalent_for_identity"
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(broken)))
        broken = copy.deepcopy(FIXTURE)
        broken["cases"][3]["comparison_outcome"] = "distinct_mechanism_candidate"
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(broken)))

    def test_schema_and_fixture_are_versioned_and_synthetic(self):
        self.assertEqual("e-kb-10-dimensional-comparison-v0.2", FIXTURE["contract_version"])
        self.assertEqual("synthetic_design_fixture", FIXTURE["fixture_status"])
        self.assertEqual("sha256_canonical_json_v1", FIXTURE["digest_mode"])
        self.assertEqual("sha256_event_chain_v1", FIXTURE["event_chain_version"])
        self.assertEqual(FIXTURE["cases"][-1]["comparison_event"]["event_hash"], FIXTURE["event_chain_head"])
        self.assertEqual(5, len(FIXTURE["cases"]))

    def test_five_required_scenario_classes_are_present(self):
        expected = {"genuine_equivalence", "necessary_causal_process_difference", "different_subject_role_same_chain_unresolved", "upstream_downstream_or_composable", "insufficient_definition_evidence"}
        self.assertEqual(expected, {case["scenario_class"] for case in FIXTURE["cases"]})

    def test_each_comparison_has_six_unique_dimensions_and_revision_bindings(self):
        for case in FIXTURE["cases"]:
            candidate = case["candidate"]
            compared = case["compared_mechanism"]
            self.assertEqual(64, len(candidate["projection_digest"]))
            self.assertEqual(64, len(compared["projection_digest"]))
            self.assertEqual(DIMENSIONS, {d["dimension"] for d in case["dimension_assessments"]})
            self.assertEqual(6, len(case["dimension_assessments"]))
            cf = case["counterfactual_prediction_assessment"]
            for prediction_key in ("candidate_prediction", "compared_mechanism_prediction"):
                prediction = cf[prediction_key]
                self.assertTrue(prediction["intervention_target"])
                self.assertTrue(prediction["intervention"])
                self.assertIn("predicted_change", prediction)
                self.assertIn("causal_link_targeted", prediction)
                self.assertTrue(prediction["supporting_evidence_refs"])
            for item in case["dimension_assessments"]:
                self.assertEqual(candidate["claim_revision_id"], item["reviewed_candidate_revision_id"])
                self.assertEqual(compared["definition_revision_id"], item["reviewed_mechanism_definition_revision_id"])
                self.assertTrue(item["supporting_evidence_refs"])
            subject = case["subject_assessment"]
            self.assertEqual(candidate["claim_revision_id"], subject["reviewed_candidate_revision_id"])
            self.assertEqual(compared["definition_revision_id"], subject["reviewed_mechanism_definition_revision_id"])

    def test_coverage_is_closed_over_exact_comparison_and_identity(self):
        for case in FIXTURE["cases"]:
            self.assertEqual([case["comparison_id"]], case["coverage"]["comparison_ids"])
            self.assertEqual([case["compared_mechanism"]["mechanism_id"]], case["coverage"]["compared_mechanism_ids"])

    def test_related_and_unresolved_are_not_silently_promoted(self):
        for case in FIXTURE["cases"]:
            if case["causal_relation_assessment"]["relation_type"] == "unresolved":
                self.assertEqual("unresolved", case["comparison_outcome"])
            if case["comparison_outcome"] == "related_or_composable":
                self.assertIn(case["causal_relation_assessment"]["relation_type"], {"upstream_downstream", "part_whole", "composable", "coexisting"})

    def test_schema_mutation_rejects_explicit_entailment_without_path(self):
        import copy
        broken = copy.deepcopy(FIXTURE)
        item = next(d for d in broken["cases"][4]["dimension_assessments"] if d["dimension"] == "operating_preconditions")
        item["relation"] = "refinement"
        item["refinement_type"] = "explicit_entailment"
        self.assertTrue(list(Draft202012Validator(SCHEMA).iter_errors(broken)))

    def test_p08_like_precondition_gap_remains_unresolved_without_entailment_path(self):
        case = next(c for c in FIXTURE["cases"] if c["case_id"] == "S05")
        precondition = next(d for d in case["dimension_assessments"] if d["dimension"] == "operating_preconditions")
        self.assertEqual("unresolved", precondition["relation"])
        self.assertNotIn("entailment_path", precondition)
        self.assertEqual("unresolved", case["comparison_outcome"])

    def test_no_fixture_claims_production_or_physical_validation(self):
        for case in FIXTURE["cases"]:
            self.assertIn("Synthetic design fixture only", case["synthetic_notice"])
            self.assertNotIn("field_validated", case)
            self.assertNotIn("physical_truth_verified", case)

    def test_schema_declares_semantic_validation_boundary(self):
        self.assertIn("does not validate natural-language entailment", SCHEMA["description"].lower())
        dim_array = SCHEMA["$defs"]["comparisonCase"]["properties"]["dimension_assessments"]
        self.assertEqual(6, dim_array["minItems"])
        self.assertEqual(6, dim_array["maxItems"])
        self.assertEqual(6, len(dim_array["items"]["properties"]["dimension"]["enum"]))

if __name__ == "__main__":
    unittest.main()
