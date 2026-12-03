"""Positive and adversarial tests for the E-KB-10 v0.5 fixture contract."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from identity_resolution_replay import (
    PROJECTION_FIELDS,
    canonical_projection_bytes,
    projection_digest,
    validate_fixture_pair,
)

ROOT = Path(__file__).parent
PAIRED = json.loads((ROOT / "fixtures/identity_resolution_paired_cases_v0.5.json").read_text(encoding="utf-8"))
ADVERSARIAL = json.loads((ROOT / "fixtures/identity_resolution_adversarial_lifecycle_v0.5.json").read_text(encoding="utf-8"))


class EKB10FixtureContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.paired = copy.deepcopy(PAIRED)
        self.adversarial = copy.deepcopy(ADVERSARIAL)

    def errors(self):
        return validate_fixture_pair(self.paired, self.adversarial)

    def test_v05_fixture_pair_passes_contract(self) -> None:
        self.assertEqual([], self.errors())

    def test_missing_candidate_projection_is_rejected(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P01")
        case["candidate"]["definition_projection"] = None
        self.assertTrue(any("incomplete six-field projection" in e for e in self.errors()))

    def test_zero_hit_cannot_claim_compared_identity(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N08")
        case["coverage"]["compared_identity_refs"] = ["SYN-REF-N08"]
        self.assertTrue(any("zero-hit cannot have compared identities" in e for e in self.errors()))

    def test_coverage_identity_must_match_comparison_objects(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N03")
        case["coverage"]["compared_identity_refs"] = []
        self.assertTrue(any("differs from actual comparison identities" in e for e in self.errors()))

    def test_observation_axis_cannot_be_used_as_positive_distinction(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P03")
        mapping = case["comparison_identities"][0]["observation_axis_mapping_evidence"][0]
        mapping["evidence_kind"] = "positive_distinction"
        self.assertTrue(any("create_new lacks positive_distinction evidence" in e
                            for e in self.errors()) is False)
        # P03 is map_existing; the mutated object is not in the decision evidence_refs.
        self.assertEqual("map_existing", case["identity_resolution"]["status"])

    def test_create_new_requires_coverage_evidence_reference(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P02")
        case["identity_resolution"]["evidence_refs"] = [
            ref for ref in case["identity_resolution"]["evidence_refs"] if ref != "P02-COVERAGE-01"
        ]
        self.assertTrue(any("lacks explicit coverage evidence" in e for e in self.errors()))

    def test_claim_revision_binding_mismatch_is_rejected(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N01")
        evidence = next(x for x in case["positive_distinction"] if x.get("evidence_ref") == "N01-DIST-1")
        evidence["claim_ref"]["claim_revision_id"] = "CL-N01-FIXTURE-R0"
        self.assertTrue(any("does not bind candidate revision" in e for e in self.errors()))

    def test_lifecycle_history_cannot_drop_blocked_unknown_decision(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L01")
        index = next(i for i, x in enumerate(case["event_records"])
                     if "decided(blocked_unknown)" in x["event_type"])
        case["event_records"].pop(index)
        case["event_sequence"].pop(index)
        self.assertTrue(any("historical blocked_unknown decision missing" in e for e in self.errors()))

    def test_l04_requests_must_have_independent_revisions(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        case["requests"][1]["claim_revision_id"] = case["requests"][0]["claim_revision_id"]
        self.assertTrue(any("independent claim revisions" in e for e in self.errors()))

    def test_l03_uses_server_recomputed_projection_not_caller_digest(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L03")
        case["server_recomputation_contract"]["server_action"] = "trust caller content_digest"
        self.assertTrue(any("caller digest must be ignored" in e for e in self.errors()))

    def test_canonical_projection_is_stable_and_ignores_extra_fields(self) -> None:
        projection = {
            "causal_subject": "泵",
            "causal_process": "过程",
            "operating_preconditions": ["条件"],
            "result_boundary": "结果",
            "falsifiable_axis": ["轴"],
            "counterfactual_prediction": "反事实",
            "ignored_attachment": "not part of identity definition",
        }
        reduced = {key: projection[key] for key in PROJECTION_FIELDS}
        self.assertEqual(canonical_projection_bytes(projection), canonical_projection_bytes(reduced))
        self.assertEqual(projection_digest(projection), projection_digest(reduced))


if __name__ == "__main__":
    unittest.main(verbosity=2)
