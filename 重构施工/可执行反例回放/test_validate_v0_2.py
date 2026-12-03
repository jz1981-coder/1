"""Mutation tests for the independent E-KB-10 v0.2 structural validator."""
import copy
import json
import unittest
from pathlib import Path

from validate_v0_2 import validate_fixture

FIXTURE = Path(__file__).with_name("fixtures") / "e_kb_10_dimensional_comparison_v0.2.json"


class V02MutationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def mutated(self, fn):
        data = copy.deepcopy(self.original)
        fn(data)
        return validate_fixture(data)

    def test_baseline_synthetic_fixture_is_structurally_valid(self):
        self.assertEqual([], validate_fixture(copy.deepcopy(self.original)))

    def test_duplicate_dimension_and_omitted_dimension_rejected(self):
        def mutate(d):
            c = d["cases"][0]
            c["dimension_assessments"][-1]["dimension"] = "causal_subject"
        self.assertTrue(any("each of six dimensions exactly once" in e for e in self.mutated(mutate)))

    def test_stale_candidate_revision_rejected(self):
        def mutate(d):
            d["cases"][0]["candidate"]["claim_revision_id"] = "S01-CR2"
        self.assertTrue(any("candidate revision is stale" in e for e in self.mutated(mutate)))

    def test_stale_mechanism_revision_rejected(self):
        def mutate(d):
            d["cases"][0]["compared_mechanism"]["definition_revision_id"] = "S01-MR2"
        self.assertTrue(any("mechanism revision is stale" in e for e in self.mutated(mutate)))

    def test_invalid_digest_shape_rejected(self):
        def mutate(d):
            d["cases"][0]["candidate"]["projection_digest"] = "old-digest"
        self.assertTrue(any("projection_digest" in e for e in self.mutated(mutate)))

    def test_coverage_comparison_id_mismatch_rejected(self):
        def mutate(d):
            d["cases"][0]["coverage"]["comparison_ids"] = ["S99-CMP1"]
        self.assertTrue(any("coverage comparison_ids" in e for e in self.mutated(mutate)))

    def test_coverage_mechanism_id_mismatch_rejected(self):
        def mutate(d):
            d["cases"][0]["coverage"]["compared_mechanism_ids"] = ["SYN-OTHER"]
        self.assertTrue(any("coverage compared_mechanism_ids" in e for e in self.mutated(mutate)))

    def test_related_or_composable_cannot_be_declared_equivalent(self):
        def mutate(d):
            c = d["cases"][3]
            c["comparison_outcome"] = "equivalent_for_identity"
            c["causal_relation_assessment"]["relation_type"] = "upstream_downstream"
        errors = self.mutated(mutate)
        self.assertTrue(any("related causal identities" in e or "equivalent outcome requires" in e for e in errors))

    def test_unresolved_subject_cannot_be_promoted_to_equivalent(self):
        def mutate(d):
            c = d["cases"][2]
            c["comparison_outcome"] = "equivalent_for_identity"
            c["causal_relation_assessment"]["relation_type"] = "same_causal_identity"
        self.assertTrue(any("unresolved subject relation" in e or "unresolved/materially distinct" in e for e in self.mutated(mutate)))

    def test_identical_candidate_and_compared_projection_cannot_remain_distinct(self):
        def mutate(d):
            c = d["cases"][1]
            c["compared_mechanism"]["definition_projection"] = copy.deepcopy(c["candidate"]["definition_projection"])
        self.assertTrue(any("identical structured definition projections" in e for e in self.mutated(mutate)))

    def test_necessary_condition_added_cannot_be_equivalent(self):
        def mutate(d):
            c = d["cases"][0]
            dim = c["dimension_assessments"][1]
            dim["relation"] = "refinement"
            dim["refinement_type"] = "necessary_condition_added"
        self.assertTrue(any("necessary condition addition/conflict" in e for e in self.mutated(mutate)))

    def test_missing_refinement_type_rejected(self):
        def mutate(d):
            dim = d["cases"][0]["dimension_assessments"][0]
            dim["relation"] = "refinement"
            dim.pop("refinement_type", None)
        self.assertTrue(any("refinement requires refinement_type" in e for e in self.mutated(mutate)))

    def test_explicit_entailment_requires_path_and_evidence(self):
        def mutate(d):
            dim = d["cases"][0]["dimension_assessments"][0]
            dim["relation"] = "refinement"
            dim["refinement_type"] = "explicit_entailment"
            dim["entailment_path"] = []
            dim["entailment_evidence_refs"] = []
        self.assertTrue(any("explicit_entailment requires path and evidence refs" in e for e in self.mutated(mutate)))

    def test_cross_case_evidence_reference_rejected(self):
        def mutate(d):
            d["cases"][0]["dimension_assessments"][0]["supporting_evidence_refs"] = ["S02-E1"]
        self.assertTrue(any("not local to S01" in e for e in self.mutated(mutate)))

    def test_duplicate_comparison_identity_rejected(self):
        def mutate(d):
            d["cases"][1]["comparison_id"] = d["cases"][0]["comparison_id"]
        self.assertTrue(any("duplicate comparison_id" in e for e in self.mutated(mutate)))


if __name__ == "__main__":
    unittest.main()
