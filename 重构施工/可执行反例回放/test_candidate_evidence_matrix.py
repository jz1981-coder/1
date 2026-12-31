import unittest

from candidate_evidence_matrix import CandidateEvidenceMatrixError, build_candidate_evidence_matrix


def candidate_snapshot(composition="single_mechanism"):
    members = [{
        "mechanism_id": "M-A", "registration_id": "R-A", "revision_id": "V-A",
        "registration_state": "active",
    }]
    if composition == "jointly_required":
        members.append({
            "mechanism_id": "M-B", "registration_id": "R-B", "revision_id": "V-B",
            "registration_state": "active",
        })
    return {
        "snapshot_id": "CV-1", "case_id": "CASE-1",
        "candidate_count": 1, "sigma": 0.4,
        "rows": [{
            "view_row_id": "ROW-1", "row_no": 1,
            "explanation_claim": "candidate claim",
            "composition_type": composition,
            "member_registrations": members,
        }],
    }


def judged(reading, mid="M-A", rid="R-A", rev="V-A", judgement="证伪",
           layer="node", axis="pressure", cycle="C-1", event_suffix=None):
    suffix = event_suffix or reading
    ledger_id = "LEDGER-" + suffix
    review_id = "REVIEW-" + suffix
    return [
        {
            "event_id": ledger_id, "event_type": "ledger_append",
            "payload": {"action_id": "ACTION-" + suffix,
                        "raw_observations": [{"reading_ref": reading, "values": {"p": 1}}]},
        },
        {
            "event_id": review_id, "event_type": "reading_effectiveness_reviewed",
            "payload": {
                "cycle_id": cycle, "reading_event_id": "INJECT-" + suffix,
                "o_matrix_rows": [{
                    "reading_ref": reading, "mechanism_ref": rid,
                    "evidence_layer": layer, "measurement_axis": axis,
                    "effectiveness_grade": "effective",
                }],
            },
        },
        {
            "event_id": "J-" + suffix, "event_type": "mechanism_evidence_judged",
            "payload": {
                "cycle_id": cycle, "mechanism_id": mid, "registration_id": rid,
                "revision_id": rev, "reading_ref": reading, "ledger_event_id": ledger_id,
                "o_matrix_review_event_id": review_id, "judgement": judgement,
                "formal_state_changed": False,
            },
        },
    ]


class CandidateEvidenceMatrixTests(unittest.TestCase):
    def test_single_observation_contradiction_is_only_a_clue_not_candidate_death(self):
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot(), events=judged("READ-1")
        )
        row = result["candidate_evidence"][0]
        self.assertEqual("保留，继续区分", row["candidate_status"])
        self.assertFalse(row["formal_candidate_state_changed"])
        self.assertEqual("存在证伪线索但未达到正式门槛", row["member_results"][0]["member_status"])

    def test_exact_revision_identity_prevents_cross_revision_evidence_leak(self):
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot(), events=judged("READ-1", rev="V-OLD")
        )
        self.assertEqual(0, result["candidate_evidence"][0]["member_results"][0]["observation_count"])

    def test_joint_candidate_does_not_die_when_one_member_has_one_contradiction(self):
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot("jointly_required"),
            events=judged("READ-1"),
        )
        row = result["candidate_evidence"][0]
        self.assertEqual("保留，继续区分", row["candidate_status"])
        self.assertEqual(2, len(row["member_results"]))
        self.assertEqual(0, row["member_results"][1]["observation_count"])

    def test_verified_member_death_threshold_flags_joint_rebuild_but_does_not_mutate(self):
        events = judged("READ-1")
        events.append({
            "event_id": "AGG-A", "event_type": "mechanism_evidence_aggregated",
            "payload": {
                "mechanism_id": "M-A", "registration_id": "R-A", "revision_id": "V-A",
                "death_confirmation_threshold_met": True, "judgement": "证伪",
                "policy_ref": "P-1", "required_axes": ["node::pressure"],
            },
        })
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot("jointly_required"), events=events
        )
        row = result["candidate_evidence"][0]
        self.assertEqual("候选关系需重建", row["candidate_status"])
        self.assertFalse(row["formal_candidate_state_changed"])
        self.assertEqual(["AGG-A"], row["member_results"][0]["aggregate_refs"])

    def test_same_axis_keeps_judgement_categories_separate(self):
        events = judged("READ-1", judgement="证伪")
        events += judged("READ-2", judgement="成立", event_suffix="READ-2")
        events += judged("READ-3", judgement="待核", event_suffix="READ-3")
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot(), events=events
        )
        counts = result["candidate_evidence"][0]["member_results"][0]["axis_judgement_counts"]
        self.assertEqual({"成立": 1, "证伪": 1, "待核": 1}, counts["node::pressure"])

    def test_unresolved_wrong_or_missing_review_is_not_mapped(self):
        events = judged("READ-1")
        events[-1]["payload"]["o_matrix_review_event_id"] = "MISSING"
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot(), events=events
        )
        self.assertEqual(0, result["candidate_evidence"][0]["member_results"][0]["observation_count"])

    def test_judgement_without_unique_raw_ledger_observation_is_not_mapped(self):
        events = judged("READ-1")
        events[0]["payload"]["raw_observations"] = []
        result = build_candidate_evidence_matrix(
            candidate_snapshot=candidate_snapshot(), events=events
        )
        self.assertEqual(0, result["candidate_evidence"][0]["member_results"][0]["observation_count"])

    def test_malformed_candidate_member_fails_closed(self):
        snapshot = candidate_snapshot()
        snapshot["rows"][0]["member_registrations"][0]["revision_id"] = ""
        with self.assertRaises(CandidateEvidenceMatrixError):
            build_candidate_evidence_matrix(candidate_snapshot=snapshot, events=[])


if __name__ == "__main__":
    unittest.main()
