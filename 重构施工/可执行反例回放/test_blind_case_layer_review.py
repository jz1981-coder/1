from __future__ import annotations

import copy
import json
from pathlib import Path
import unittest

from blind_case_layer_review import validate_layer_review


class BlindCaseLayerReviewTests(unittest.TestCase):
    def fixture(self):
        path=Path(__file__).parent/"fixtures"/"C1422_layer_review_v0.1.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_c1422_direction_and_fault_chain_hit_but_origin_factor_miss_is_partial(self):
        errors,result=validate_layer_review(self.fixture())
        self.assertEqual([],errors)
        self.assertEqual("partial_hit",result["overall_result"])
        self.assertFalse(result["root_cause_full_hit"])
        self.assertEqual("miss",result["layer_statuses"]["origin_factor"])

    def test_full_root_cause_hit_requires_all_three_layers(self):
        review=self.fixture()
        layer=review["layers"]["origin_factor"]
        layer.update({
            "status":"hit",
            "seal_support_refs":["seal://origin-factor"],
            "answer_target_refs":["answer://origin-factor"],
            "reason":"fixture mutation only: all three layers are explicitly represented",
        })
        layer.pop("unassessed_reason",None)
        errors,result=validate_layer_review(review)
        self.assertEqual([],errors)
        self.assertEqual("root_cause_full_hit",result["overall_result"])
        self.assertTrue(result["root_cause_full_hit"])

    def test_unassessed_layer_never_yields_full_hit(self):
        review=self.fixture()
        layer=review["layers"]["origin_factor"]
        layer.update({"status":"unassessed","unassessed_reason":"answer source is unavailable"})
        layer.pop("answer_target_refs",None)
        errors,result=validate_layer_review(review)
        self.assertEqual([],errors)
        self.assertEqual("review_incomplete",result["overall_result"])
        self.assertFalse(result["root_cause_full_hit"])

    def test_hit_without_sealed_support_ref_is_rejected(self):
        review=self.fixture()
        review["layers"]["fault_chain"]["seal_support_refs"]=[]
        errors,result=validate_layer_review(review)
        self.assertTrue(any("hit requires explicit sealed-text support refs" in x for x in errors))
        self.assertIsNone(result)

    def test_miss_with_sealed_support_is_rejected_instead_of_overclaimed(self):
        review=self.fixture()
        review["layers"]["origin_factor"]["seal_support_refs"]=["seal://invented-support"]
        errors,result=validate_layer_review(review)
        self.assertTrue(any("miss cannot claim sealed-text support refs" in x for x in errors))
        self.assertIsNone(result)

    def test_caller_cannot_force_overall_result(self):
        review=self.fixture()
        review["overall_result"]="root_cause_full_hit"
        errors,result=validate_layer_review(review)
        self.assertEqual([],errors)
        self.assertEqual("partial_hit",result["overall_result"])

    def test_answer_must_be_disclosed_after_seal(self):
        review=self.fixture()
        review["answer_disclosed_after_seal"]=False
        errors,result=validate_layer_review(review)
        self.assertTrue(any("answer_disclosed_after_seal must be true" in x for x in errors))
        self.assertIsNone(result)


if __name__=="__main__":
    unittest.main()
