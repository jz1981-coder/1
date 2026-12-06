import unittest

from knife_candidate_gap_review import review_candidate_coverage, KnifeCandidateGapError

FACTS = [
    {"fact_id": "S1", "description": "chain stalls at station 3", "source_ref": "SYMPTOM-ROW", "materiality": "critical"},
    {"fact_id": "S2", "description": "overload protection trips", "source_ref": "SYMPTOM-ROW", "materiality": "critical"},
    {"fact_id": "S3", "description": "manual push resistance is high", "source_ref": "SYMPTOM-ROW", "materiality": "critical"},
]

class KnifeCandidateGapReviewTests(unittest.TestCase):
    def test_complete_coverage_returns_sufficient(self):
        assessments = [
            {"fact_id": f["fact_id"], "coverage_status": "covered",
             "candidate_refs": ["ROW-A"], "basis_refs": ["PRED-A"],
             "reason": "candidate prediction covers this symptom fact"}
            for f in FACTS
        ]
        result = review_candidate_coverage(
            candidate_snapshot_ref="CV-1", state_packet_ref="STATE-1",
            candidate_refs=["ROW-A", "ROW-B"], symptom_facts=FACTS,
            assessments=assessments,
        )
        self.assertEqual("candidate_coverage_sufficient", result["review_status"])
        self.assertFalse(result["formal_candidate_created"])

    def test_partial_coverage_returns_engine_review_required(self):
        assessments = [
            {"fact_id": "S1", "coverage_status": "covered", "candidate_refs": ["ROW-A"],
             "basis_refs": ["PRED-A"], "reason": "local jam candidate explains stall"},
            {"fact_id": "S2", "coverage_status": "partial", "candidate_refs": ["ROW-A", "ROW-D"],
             "basis_refs": ["PRED-A", "PRED-D"], "reason": "generic mechanical load only",
             "engine_review_request": "review drive torque transmission integrity and station actuator stroke/position as potentially missing mechanism scopes"},
            {"fact_id": "S3", "coverage_status": "covered", "candidate_refs": ["ROW-A", "ROW-C"],
             "basis_refs": ["PRED-A", "PRED-C"], "reason": "local resistance is represented"},
        ]
        result = review_candidate_coverage(
            candidate_snapshot_ref="CV-1", state_packet_ref="STATE-1",
            candidate_refs=["ROW-A", "ROW-B", "ROW-C", "ROW-D"],
            symptom_facts=FACTS, assessments=assessments,
        )
        self.assertEqual("engine_review_required", result["review_status"])
        self.assertEqual(["S2"], [x["fact_id"] for x in result["coverage_gaps"]])
        self.assertFalse(result["formal_candidate_created"])
        self.assertFalse(result["formal_candidate_state_mutated"])

    def test_omitted_symptom_fact_fails_closed(self):
        with self.assertRaises(KnifeCandidateGapError):
            review_candidate_coverage(
                candidate_snapshot_ref="CV-1", state_packet_ref="STATE-1",
                candidate_refs=["ROW-A"], symptom_facts=FACTS,
                assessments=[{"fact_id": "S1", "coverage_status": "covered",
                              "candidate_refs": ["ROW-A"], "basis_refs": ["P"],
                              "reason": "covered"}],
            )

    def test_unknown_candidate_reference_rejected(self):
        with self.assertRaises(KnifeCandidateGapError):
            review_candidate_coverage(
                candidate_snapshot_ref="CV-1", state_packet_ref="STATE-1",
                candidate_refs=["ROW-A"], symptom_facts=[FACTS[0]],
                assessments=[{"fact_id": "S1", "coverage_status": "covered",
                              "candidate_refs": ["NEW-ROW"], "basis_refs": ["P"],
                              "reason": "invented candidate"}],
            )

    def test_knife_cannot_create_candidate_or_mutate_state(self):
        with self.assertRaises(KnifeCandidateGapError):
            review_candidate_coverage(
                candidate_snapshot_ref="CV-1", state_packet_ref="STATE-1",
                candidate_refs=["ROW-A"], symptom_facts=[FACTS[0]],
                assessments=[{"fact_id": "S1", "coverage_status": "unexplained",
                              "candidate_refs": [], "basis_refs": ["P"],
                              "reason": "gap", "engine_review_request": "Engine review",
                              "new_candidate": {"mechanism_id": "FORBIDDEN"}}],
            )

if __name__ == "__main__":
    unittest.main()
