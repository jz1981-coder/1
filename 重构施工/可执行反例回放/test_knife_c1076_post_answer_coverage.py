"""Post-answer regression: candidate discrimination is not candidate-set coverage.

This is explicitly not a blind prediction test. It records the C1076 lesson
after the answer was disclosed: overload symptoms require Engine review when
the current candidate set only explains generic local resistance.
"""
import unittest

from knife_candidate_gap_review import review_candidate_coverage
from test_knife_c1076_blind_replay import make_handoff, make_predictions

class C1076PostAnswerCoverageTests(unittest.TestCase):
    def test_overload_fact_cannot_be_counted_as_covered_by_generic_jam_predictions(self):
        h = make_handoff()
        predictions = make_predictions()
        candidate_refs = [row["view_row_id"] for row in h["candidate_snapshot"]["rows"]]
        prediction_refs = {
            ref: [p["knife_prediction_id"] for p in predictions if p["candidate_ref"] == ref]
            for ref in candidate_refs
        }
        assessments = [
            {
                "fact_id": "S1", "coverage_status": "covered",
                "candidate_refs": ["ROW-A", "ROW-B"],
                "basis_refs": ["KP-C1076-1", "KP-C1076-2"],
                "reason": "generic local chain obstruction predictions address the station-local stall only",
            },
            {
                "fact_id": "S2", "coverage_status": "partial",
                "candidate_refs": ["ROW-A", "ROW-B"],
                "basis_refs": ["KP-C1076-1", "KP-C1076-2"],
                "reason": "generic local resistance candidates do not establish the drive-end torque-transfer path or the station actuator stroke/position path",
                "engine_review_request": "Engine must review separate drive-end key/keyway torque-transfer and station-3 lift-actuator stroke/position mechanism scopes; do not let Knife create candidates",
            },
            {
                "fact_id": "S3", "coverage_status": "covered",
                "candidate_refs": ["ROW-A", "ROW-C", "ROW-D"],
                "basis_refs": ["KP-C1076-1", "KP-C1076-3", "KP-C1076-4"],
                "reason": "the predictions cover generic local resistance patterns but do not identify a root cause",
            },
        ]
        result = review_candidate_coverage(
            candidate_snapshot_ref=h["candidate_snapshot"]["snapshot_id"],
            state_packet_ref=h["state_packet_ref"],
            candidate_refs=candidate_refs,
            symptom_facts=h["symptom_facts"],
            assessments=assessments,
            candidate_prediction_refs=prediction_refs,
            allowed_basis_refs=[
                p["knife_prediction_id"] for p in predictions
            ] + [fact["source_ref"] for fact in h["symptom_facts"]] + [
                ref for definition in h["mechanism_definitions"].values()
                for ref in definition["knowledge_refs"]
            ],
        )
        self.assertEqual("engine_review_required", result["review_status"])
        self.assertEqual(["S2"], [gap["fact_id"] for gap in result["coverage_gaps"]])
        self.assertFalse(result["formal_candidate_created"])
        self.assertFalse(result["formal_candidate_state_mutated"])

if __name__ == "__main__":
    unittest.main()
