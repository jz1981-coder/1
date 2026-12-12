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

    def test_comparison_event_transplanted_from_another_identity_rejected(self):
        def mutate(d):
            d["cases"][1]["comparison_event"] = copy.deepcopy(d["cases"][0]["comparison_event"])
        self.assertTrue(any("comparison event binding mismatch" in e for e in self.mutated(mutate)))

    def test_owner_identity_changed_without_new_comparison_event_rejected(self):
        def mutate(d):
            d["cases"][0]["compared_mechanism"]["mechanism_id"] = "SYN-OTHER-IDENTITY"
        self.assertTrue(any("comparison event binding mismatch for owner_identity_id" in e for e in self.mutated(mutate)))

    def test_candidate_revision_changed_but_old_event_reused_rejected(self):
        def mutate(d):
            d["cases"][0]["candidate"]["claim_revision_id"] = "S01-CR2"
        self.assertTrue(any("comparison event binding mismatch for candidate_claim_revision_id" in e for e in self.mutated(mutate)))

    def test_candidate_projection_changed_but_old_snapshot_and_digest_reused_rejected(self):
        def mutate(d):
            d["cases"][0]["candidate"]["definition_projection"]["causal_process"] = "unrelated hydraulic actuator process"
        self.assertTrue(any("comparison event binding mismatch for candidate_projection_snapshot" in e for e in self.mutated(mutate)))

    def test_compared_projection_changed_but_old_event_reused_rejected(self):
        def mutate(d):
            d["cases"][0]["compared_mechanism"]["definition_projection"]["causal_process"] = "unrelated hydraulic actuator process"
        self.assertTrue(any("comparison event binding mismatch for compared_projection_snapshot" in e for e in self.mutated(mutate)))

    def test_event_digest_changed_without_projection_revision_event_rejected(self):
        def mutate(d):
            d["cases"][0]["comparison_event"]["candidate_projection_digest"] = "f" * 64
        self.assertTrue(any("comparison event binding mismatch for candidate_projection_digest" in e for e in self.mutated(mutate)))


    def test_projection_digest_is_recomputed_from_canonical_json(self):
        def mutate(d): d["cases"][0]["candidate"]["definition_projection"]["causal_process"] += " changed"
        self.assertTrue(any("projection_digest does not match canonical projection SHA-256" in e for e in self.mutated(mutate)))

    def test_projection_change_with_new_digest_but_stale_event_snapshot_rejected(self):
        from validate_v0_2 import sha256_hex
        def mutate(d):
            c=d["cases"][0]; c["candidate"]["definition_projection"]["causal_process"] += " changed"
            c["candidate"]["projection_digest"]=sha256_hex(c["candidate"]["definition_projection"])
        self.assertTrue(any("comparison event binding mismatch for candidate_projection_snapshot" in e for e in self.mutated(mutate)))

    def test_projection_and_event_snapshot_rewrite_without_event_hash_rejected(self):
        from validate_v0_2 import sha256_hex
        def mutate(d):
            c=d["cases"][0]; c["candidate"]["definition_projection"]["causal_process"] += " changed"
            c["candidate"]["projection_digest"]=sha256_hex(c["candidate"]["definition_projection"])
            e=c["comparison_event"]; e["candidate_projection_snapshot"]=copy.deepcopy(c["candidate"]["definition_projection"]); e["candidate_projection_digest"]=c["candidate"]["projection_digest"]
        self.assertTrue(any("event_hash does not match" in e for e in self.mutated(mutate)))

    def test_event_payload_tampering_rejected(self):
        def mutate(d): d["cases"][0]["comparison_event"]["owner_identity_id"]="SYN-FORGED"
        self.assertTrue(any("comparison event binding mismatch" in e or "event_hash does not match" in e for e in self.mutated(mutate)))

    def test_previous_event_hash_tampering_breaks_chain(self):
        def mutate(d): d["cases"][1]["comparison_event"]["previous_event_hash"]="f"*64
        self.assertTrue(any("previous_event_hash does not link" in e or "event_hash does not match" in e for e in self.mutated(mutate)))

    def test_event_reordering_breaks_sequence_and_chain(self):
        def mutate(d): d["cases"][0],d["cases"][1]=d["cases"][1],d["cases"][0]
        errors=self.mutated(mutate)
        self.assertTrue(any("sequence mismatch" in e or "previous_event_hash" in e for e in errors))

    def test_event_chain_head_tampering_rejected(self):
        def mutate(d): d["event_chain_head"]="f"*64
        self.assertTrue(any("event_chain_head" in e for e in self.mutated(mutate)))

    def test_full_fixture_rewrite_can_recompute_unanchored_chain_known_limit(self):
        """A local hash chain detects partial edits, not a full rewrite by its author."""
        from validate_v0_2 import sha256_hex
        d = copy.deepcopy(self.original)
        previous = "0" * 64
        for index, case in enumerate(d["cases"], start=1):
            case["candidate"]["definition_projection"]["causal_process"] += " fully rewritten"
            case["candidate"]["projection_digest"] = sha256_hex(case["candidate"]["definition_projection"])
            event = case["comparison_event"]
            event["candidate_projection_digest"] = case["candidate"]["projection_digest"]
            event["candidate_projection_snapshot"] = copy.deepcopy(case["candidate"]["definition_projection"])
            event["sequence"] = index
            event["previous_event_hash"] = previous
            event.pop("event_hash", None)
            event["event_hash"] = sha256_hex(event)
            previous = event["event_hash"]
        d["event_chain_head"] = previous
        # This is intentionally an acceptance test documenting the absence of an
        # external trust anchor; a self-contained chain cannot prove its own history.
        self.assertEqual([], validate_fixture(d))

    def test_canonicalization_rejects_floats(self):
        from validate_v0_2 import canonical_json_bytes
        with self.assertRaises(ValueError): canonical_json_bytes({"float":1.25})

    def test_duplicate_comparison_identity_rejected(self):
        def mutate(d):
            d["cases"][1]["comparison_id"] = d["cases"][0]["comparison_id"]
        self.assertTrue(any("duplicate comparison_id" in e for e in self.mutated(mutate)))


if __name__ == "__main__":
    unittest.main()
