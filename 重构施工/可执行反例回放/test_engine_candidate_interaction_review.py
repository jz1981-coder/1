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
    roles = []
    for index, rid in enumerate(members):
        roles.append({
            "mechanism_id": "M-" + rid, "registration_id": rid,
            "causal_role": "member role " + str(index + 1),
            "causal_role_type": "excitation_source" if index == 0 else "response_amplifier",
            "role_basis_ref": "ROLE-" + rid,
            "role_status": "hypothesis",
            "necessity_basis_ref": "NEC-" + rid,
            "falsification_axis_ref": "AXIS-" + rid,
        })
    insufficiency = {rid: "Member " + rid + " alone cannot explain the complete joint outcome"
                     for rid in members}
    causal_links = []
    for index in range(len(members) - 1):
        causal_links.append({
            "from_mechanism_id": "M-" + members[index],
            "to_mechanism_id": "M-" + members[index + 1],
            "link_type": "amplifies",
            "causal_link_statement": "Member " + members[index] + " contributes to member " + members[index + 1],
            "causal_basis_ref": "CAUSE-" + row_id + "-" + str(index + 1),
            "evidence_status": "hypothesis",
        })
    return {
        "candidate_row_id": row_id,
        "seat": "main",
        "composition_type": "jointly_required",
        "member_registrations": roles,
        "joint_explanation": {
            "joint_relation": "AND",
            "full_symptom_coverage": True, "every_member_necessary": True,
            "independently_falsifiable": True, "alternatives_separated": True,
            "not_multisite_same_mechanism": True,
            "causal_links": causal_links,
            "interaction_sequence": ["First member produces an input", "Second member changes the resulting response"],
            "joint_expected_outcome_signature": {"pattern": "combined-member-signature"},
            "joint_falsifying_conditions": ["A valid observation fails to show either member's predicted contribution"],
            "single_member_insufficiency": insufficiency,
            "evidence_boundary": {
                "direct_support_refs": ["SRC-" + row_id],
                "counterevidence_refs": [],
                "unknowns": ["Original measurements and operating conditions remain unavailable"],
                "not_established": ["The physical root cause is not established by this structural fixture"],
            },
        },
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
        c113_joint = rows[2]
        c113_joint["member_registrations"][0].update({
            "causal_role": "rotor mass-distribution error supplies the dominant 1x excitation",
            "causal_role_type": "excitation_source",
            "role_basis_ref": "C113-ROLE-UNBALANCE",
            "role_status": "hypothesis",
            "necessity_basis_ref": "C113-NECESSITY-UNBALANCE",
            "falsification_axis_ref": "C113-AXIS-UNBALANCE",
        })
        c113_joint["member_registrations"][1].update({
            "causal_role": "bearing-seat structural response amplifies the excitation near a critical speed",
            "causal_role_type": "response_amplifier",
            "role_basis_ref": "C113-ROLE-BEARING-SEAT",
            "role_status": "hypothesis",
            "necessity_basis_ref": "C113-NECESSITY-RESONANCE",
            "falsification_axis_ref": "C113-AXIS-RESONANCE",
        })
        explanation = c113_joint["joint_explanation"]
        explanation["causal_links"][0].update({
            "causal_link_statement": "Rotor unbalance supplies 1x forcing that is amplified by bearing-seat resonance",
            "causal_basis_ref": "C113-CAUSAL-INTERACTION",
        })
        explanation["interaction_sequence"] = [
            "Rotor unbalance supplies speed-synchronous forcing",
            "Bearing-seat structural response amplifies vibration near its response peak",
        ]
        explanation["joint_expected_outcome_signature"] = {
            "pattern": "1x-dominant-vibration-with-speed-dependent-amplitude-peak"
        }
        explanation["evidence_boundary"]["direct_support_refs"] = ["C113-R1-ONE-X", "C113-R2-SPEED-PEAK"]
        explanation["evidence_boundary"]["unknowns"] = [
            "Exact peak speed, phase, sensor location, and original response curve are unavailable"
        ]
        explanation["evidence_boundary"]["not_established"] = [
            "Bearing-seat component localization and independent modal verification remain unestablished"
        ]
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
        rows[2]["member_registrations"][0].update({
            "causal_role": "rotor mass-distribution error supplies the dominant 1x excitation",
            "causal_role_type": "excitation_source",
            "role_basis_ref": "C113-ROLE-UNBALANCE",
            "role_status": "hypothesis",
            "necessity_basis_ref": "C113-NECESSITY-UNBALANCE",
            "falsification_axis_ref": "C113-AXIS-UNBALANCE",
        })
        rows[2]["member_registrations"][1].update({
            "causal_role": "bearing-seat response amplifies the 1x vibration near a critical speed",
            "causal_role_type": "response_amplifier",
            "role_basis_ref": "C113-ROLE-BEARING-SEAT",
            "role_status": "hypothesis",
            "necessity_basis_ref": "C113-NECESSITY-RESONANCE",
            "falsification_axis_ref": "C113-AXIS-RESONANCE",
        })
        explanation = rows[2]["joint_explanation"]
        explanation["causal_links"][0].update({
            "causal_link_statement": "Unbalance forcing excites and is amplified by the bearing-seat structural response",
            "causal_basis_ref": "C113-CAUSAL-INTERACTION",
        })
        explanation["interaction_sequence"] = [
            "Rotor unbalance supplies speed-synchronous forcing",
            "Bearing-seat response amplifies vibration near its response peak",
        ]
        explanation["joint_expected_outcome_signature"] = {
            "pattern": "1x-dominant-vibration-with-speed-dependent-amplitude-peak"
        }
        explanation["evidence_boundary"]["direct_support_refs"] = ["C113-R1-ONE-X", "C113-R2-SPEED-PEAK"]
        explanation["evidence_boundary"]["unknowns"] = [
            "Exact peak speed, phase, sensor location and original response curve remain unavailable"
        ]
        explanation["evidence_boundary"]["not_established"] = [
            "Bearing-seat topology mapping and modal verification are not established"
        ]
        packet = review(
            rows,
            {("C113-M1", "C113-M4"): "jointly_required"},
        )
        packet["pair_reviews"][0]["joint_candidate_row_id"] = "C113-JOINT"
        self.assertEqual([], validate_candidate_interaction_review(rows, packet))


    def test_joint_member_role_is_required(self):
        rows = [single("A", "RA"), single("B", "RB"), joint("AB", ["RA", "RB"])]
        rows[2]["member_registrations"][0].pop("causal_role_type")
        packet = review(rows, {("A", "B"): "jointly_required"})
        packet["pair_reviews"][0]["joint_candidate_row_id"] = "AB"
        self.assertTrue(any("causal_role_type" in error
                            for error in validate_candidate_interaction_review(rows, packet)))

    def test_joint_interaction_sequence_and_evidence_boundary_are_required(self):
        rows = [single("A", "RA"), single("B", "RB"), joint("AB", ["RA", "RB"])]
        rows[2]["joint_explanation"].pop("interaction_sequence")
        rows[2]["joint_explanation"]["evidence_boundary"]["unknowns"] = []
        packet = review(rows, {("A", "B"): "jointly_required"})
        packet["pair_reviews"][0]["joint_candidate_row_id"] = "AB"
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("interaction_sequence" in error for error in errors))
        self.assertTrue(any("unknowns" in error for error in errors))

    def test_joint_causal_links_must_connect_all_members(self):
        rows = [single("A", "RA"), single("B", "RB"), single("C", "RC"),
                joint("ABC", ["RA", "RB", "RC"])]
        explanation = rows[3]["joint_explanation"]
        explanation["causal_links"] = explanation["causal_links"][:1]
        relations = {
            ("A", "B"): "jointly_required",
            ("A", "C"): "jointly_required",
            ("B", "C"): "jointly_required",
        }
        packet = review(rows, relations)
        for item in packet["pair_reviews"]:
            item["joint_candidate_row_id"] = "ABC"
        errors = validate_candidate_interaction_review(rows, packet)
        self.assertTrue(any("connect all members" in error for error in errors))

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
