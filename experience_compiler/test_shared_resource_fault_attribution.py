import unittest

from shared_resource_fault_attribution import assess_shared_resource_scope


class SharedResourceAttributionTests(unittest.TestCase):
    def setUp(self):
        self.artifacts = [{
            "artifact_id": "drive-map",
            "revision": "R3",
            "case_id": "CASE-1",
            "run_id": "RUN-1",
            "artifact_uri": "artifact://drive-map/R3",
        }]
        self.records = [
            {
                "record_id": "M-Z", "case_id": "CASE-1", "run_id": "RUN-1",
                "resource_id": "DUAL-DRIVE-1", "member_id": "Z-axis",
                "source_artifact_id": "drive-map", "source_revision": "R3",
                "source_locator": "sheet-2/axis-assignment", "evidence_type": "axis_assignment_check",
                "observed_fact_id": "F-Z", "epistemic_status": "observed",
            },
            {
                "record_id": "M-T", "case_id": "CASE-1", "run_id": "RUN-1",
                "resource_id": "DUAL-DRIVE-1", "member_id": "T-axis",
                "source_artifact_id": "drive-map", "source_revision": "R3",
                "source_locator": "sheet-2/axis-assignment", "evidence_type": "axis_assignment_check",
                "observed_fact_id": "F-T", "epistemic_status": "observed",
            },
        ]

    def assess(self, records=None, facts=None, revisions=None):
        return assess_shared_resource_scope(
            case_id="CASE-1", run_id="RUN-1", alarm_display_member="Z-axis",
            resource_membership_records=self.records if records is None else records,
            source_artifacts=self.artifacts,
            observed_fact_ids=["F-Z", "F-T"] if facts is None else facts,
            current_source_revisions={"drive-map": "R3"} if revisions is None else revisions,
        )

    def test_verified_dual_axis_mapping_marks_scope_shared_not_fault_owner(self):
        result = self.assess()
        self.assertEqual(result["status"], "shared_resource_scope_verified")
        self.assertEqual(result["fault_owner"], "unresolved_within_shared_resource")
        self.assertEqual(result["shared_resources"][0]["members"], ["T-axis", "Z-axis"])

    def test_alarm_label_alone_never_proves_fault_owner(self):
        result = self.assess(records=[])
        self.assertEqual(result["status"], "scope_unverified")
        self.assertEqual(result["fault_owner"], "unresolved")

    def test_one_member_does_not_prove_exclusive_resource(self):
        result = self.assess(records=self.records[:1], facts=["F-Z"])
        self.assertEqual(result["status"], "membership_only_not_exclusive")
        self.assertEqual(result["fault_owner"], "unresolved")

    def test_cross_run_membership_is_rejected(self):
        rows = [dict(self.records[0], run_id="OTHER-RUN")]
        result = self.assess(records=rows, facts=["F-Z"])
        self.assertEqual(result["status"], "scope_unverified")
        self.assertEqual(result["rejected_records"][0]["reason"], "case/run mismatch")

    def test_unobserved_membership_is_rejected(self):
        rows = [dict(row, epistemic_status="inferred") for row in self.records]
        result = self.assess(records=rows)
        self.assertEqual(result["status"], "scope_unverified")

    def test_unbound_fact_cannot_verify_membership(self):
        result = self.assess(facts=["F-Z"])
        self.assertEqual(result["status"], "membership_only_not_exclusive")

    def test_stale_source_revision_is_rejected(self):
        result = self.assess(revisions={"drive-map": "R4"})
        self.assertEqual(result["status"], "scope_unverified")
        self.assertEqual(result["rejected_records"][0]["reason"], "stale source revision")

    def test_wrong_source_case_is_rejected(self):
        artifacts = [dict(self.artifacts[0], case_id="OTHER-CASE")]
        result = assess_shared_resource_scope(
            case_id="CASE-1", run_id="RUN-1", alarm_display_member="Z-axis",
            resource_membership_records=self.records, source_artifacts=artifacts,
            observed_fact_ids=["F-Z", "F-T"],
        )
        self.assertEqual(result["status"], "scope_unverified")
        self.assertTrue(result["rejected_records"])


if __name__ == "__main__":
    unittest.main()
