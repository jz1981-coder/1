from __future__ import annotations

import unittest

from engine_candidate_interaction_review import (
    build_candidate_interaction_review_event,
    validate_candidate_interaction_review,
)


def single(row_id, registration_id):
    return {
        "candidate_row_id": row_id,
        "seat": "main",
        "composition_type": "single_mechanism",
        "member_registrations": [{
            "mechanism_id": "M-" + registration_id,
            "registration_id": registration_id,
        }],
    }


def joint(row_id, members):
    return {
        "candidate_row_id": row_id,
        "seat": "main",
        "composition_type": "jointly_required",
        "member_registrations": [
            {"mechanism_id": "M-" + rid, "registration_id": rid}
            for rid in members
        ],
        "joint_explanation": {"joint_relation": "AND"},
    }


def review(rows, relations=None):
    singles = sorted(row["candidate_row_id"] for row in rows
                     if row.get("seat") == "main"
                     and row.get("composition_type") == "single_mechanism")
    relations = relations or {}
    pairs = []
    for i, left in enumerate(singles):
        for right in singles[i + 1:]:
            pair = [left, right]
            relation = relations.get(tuple(pair), "independent")
            item = {
                "candidate_row_ids": pair,
                "relation": relation,
                "rationale": "explicit synthetic pair assessment",
                "basis_refs": ["SRC-" + left, "SRC-" + right],
            }
            if relation == "jointly_required":
                item["joint_candidate_row_id"] = relations.get((tuple(pair), "joint_id"))
            pairs.append(item)
    return {
        "review_id": "IR-1",
        "scope_candidate_row_ids": singles,
        "pair_reviews": pairs,
        "empty_reason": "fewer than two main single-mechanism candidates" if len(singles) < 2 else None,
    }


class EngineCandidateInteractionReviewTests(unittest.TestCase):
    def test_complete_independent_pair_review_passes(self):
        rows = [single("A", "RA"), single("B", "RB"), single("C", "RC")]
        self.assertEqual([], validate_candidate_interaction_review(rows, review(rows)))

    def test_missing_pair_review_fails_closed(self):
        rows = [single("A", "RA"), single("B", "RB"), single("C", "RC")]
        packet = review(rows)
        packet["pair_reviews"].pop()
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("omits main candidate pairs" in item for item in errors))

    def test_jointly_required_pair_requires_existing_joint_row(self):
        rows = [single("A", "RA"), single("B", "RB")]
        packet = review(rows, {("A", "B"): "jointly_required"})
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("existing joint candidate row" in item for item in errors))

    def test_joint_candidate_requires_exact_member_pair_review(self):
        rows = [single("A", "RA"), single("B", "RB"), joint("AB", ["RA", "RB"])]
        packet = review(rows, {("A", "B"): "jointly_required"})
        packet["pair_reviews"][0]["joint_candidate_row_id"] = "AB"
        self.assertEqual([], validate_candidate_interaction_review(rows, packet))

    def test_three_member_joint_group_requires_all_three_pair_reviews(self):
        rows = [
            single("A", "RA"), single("B", "RB"), single("C", "RC"),
            joint("ABC", ["RA", "RB", "RC"]),
        ]
        relations = {
            ("A", "B"): "jointly_required",
            ("A", "C"): "jointly_required",
            ("B", "C"): "jointly_required",
        }
        packet = review(rows, relations)
        for item in packet["pair_reviews"]:
            item["joint_candidate_row_id"] = "ABC"
        self.assertEqual([], validate_candidate_interaction_review(rows, packet))

    def test_joint_group_with_missing_member_pair_fails(self):
        rows = [
            single("A", "RA"), single("B", "RB"), single("C", "RC"),
            joint("ABC", ["RA", "RB", "RC"]),
        ]
        relations = {
            ("A", "B"): "jointly_required",
            ("A", "C"): "jointly_required",
            ("B", "C"): "independent",
        }
        packet = review(rows, relations)
        for item in packet["pair_reviews"]:
            if item["relation"] == "jointly_required":
                item["joint_candidate_row_id"] = "ABC"
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("every pair in the joint member group" in item for item in errors))

    def test_unreferenced_joint_candidate_fails(self):
        rows = [single("A", "RA"), single("B", "RB"), joint("AB", ["RA", "RB"])]
        packet = review(rows)
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("no supporting pair-review references" in item for item in errors))

    def test_non_joint_relation_cannot_point_to_joint_candidate(self):
        rows = [single("A", "RA"), single("B", "RB"), joint("AB", ["RA", "RB"])]
        packet = review(rows)
        packet["pair_reviews"][0]["joint_candidate_row_id"] = "AB"
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("non-joint relation" in item for item in errors))

    def test_c113_unbalance_and_bearing_seat_resonance_are_explicit_joint_members(self):
        rows = [
            single("C113-M1", "REG-C113-M1"),
            single("C113-M4", "REG-C113-M4"),
            joint("C113-JOINT", ["REG-C113-M1", "REG-C113-M4"]),
        ]
        packet = review(
            rows,
            {("C113-M1", "C113-M4"): "jointly_required"},
        )
        packet["pair_reviews"][0]["joint_candidate_row_id"] = "C113-JOINT"
        self.assertEqual([], validate_candidate_interaction_review(rows, packet))

    def test_cycle_event_builder_binds_review_digest_and_scope(self):
        rows = [single("A", "RA"), single("B", "RB")]
        packet = review(rows)
        event = build_candidate_interaction_review_event(
            cycle_id="CYCLE-1",
            candidate_pool_ref="POOL-1",
            interaction_review_ref="IR-ARTIFACT-1",
            candidate_rows=rows,
            interaction_review=packet,
        )
        payload = event["payload"]
        self.assertEqual("candidate_interaction_reviewed", event["event_type"])
        self.assertEqual("verified", payload["contract_status"])
        self.assertEqual("not_assessed", payload["semantic_status"])
        self.assertEqual(["A", "B"], payload["reviewed_candidate_row_ids"])
        self.assertEqual(1, payload["pair_review_count"])
        self.assertEqual(64, len(payload["interaction_review_digest"]))


if __name__ == "__main__":
    unittest.main()
