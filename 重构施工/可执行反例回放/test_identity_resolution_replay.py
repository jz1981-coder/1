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
    replay_idempotency_vector,
    validate_fixture_pair,
    validate_dimensional_comparison_pilot,
    validate_n12_special_cases,
    validate_legacy_dimensional_review,
)

ROOT = Path(__file__).parent
PAIRED = json.loads((ROOT / "fixtures/identity_resolution_paired_cases_v0.5.json").read_text(encoding="utf-8"))
ADVERSARIAL = json.loads((ROOT / "fixtures/identity_resolution_adversarial_lifecycle_v0.5.json").read_text(encoding="utf-8"))
PILOT = json.loads((ROOT / "fixtures/e_kb10_dimensional_comparison_pilot_v0.1.json").read_text(encoding="utf-8"))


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
        case["candidate"]["causal_subject"] = None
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
        errors = self.errors()
        self.assertTrue(any("observation-axis mapping cannot be relabeled" in e
                            for e in errors))

    def test_create_new_requires_coverage_evidence_reference(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P04")
        case["identity_resolution"]["evidence_refs"] = [
            ref for ref in case["identity_resolution"]["evidence_refs"] if ref != "P04-COVERAGE-01"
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

    def test_l01_event_evidence_revision_binding_is_exact(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L01")
        event = next(x for x in case["event_records"] if x["event_id"] == "L01-EV-11")
        event["mechanism_definition_revision_refs"] = []
        self.assertTrue(any("mechanism revision refs do not equal cited evidence revisions" in e
                            for e in self.errors()))

    def test_l04_requests_must_have_independent_revisions(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        case["requests"][1]["claim_revision_id"] = case["requests"][0]["claim_revision_id"]
        self.assertTrue(any("independent claim revisions" in e for e in self.errors()))

    def test_l03_uses_server_recomputed_projection_not_caller_digest(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L03")
        case["server_recomputation_contract"]["server_action"] = "trust caller content_digest"
        self.assertTrue(any("caller digest must be ignored" in e for e in self.errors()))

    def test_four_layer_state_must_match_expected(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P01")
        case["identity_resolution"]["status"] = "create_new"
        self.assertTrue(any("differs from expected" in e for e in self.errors()))

    def test_invalid_state_enum_is_rejected(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P01")
        case["formal_registration"]["status"] = "implicitly_created"
        self.assertTrue(any("invalid enum" in e for e in self.errors()))

    def test_l05_multi_active_registration_conflict_fails_closed(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L05")
        case["multi_active_registration_conflict"]["expected"] = "pick_first_active"
        self.assertTrue(any("must fail closed" in e for e in self.errors()))

    def test_l04_commit_result_must_match_request_revision_and_decision(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        case["commit_results"][1]["claim_revision_id"] = "CL-L04-A-R1"
        self.assertTrue(any("claim_revision_id does not match request" in e
                            for e in self.errors()))

    def test_l06_terminal_registration_requires_new_registration(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L06")
        case["event_sequence"][-1] = "reuse_terminal_registration"
        self.assertTrue(any("terminal-registration renewal order/content mismatch" in e
                            for e in self.errors()))

    def test_l08_conflicting_registration_state_must_block_reuse(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L08")
        case["event_sequence"].remove("registration_reuse_blocked")
        self.assertTrue(any("conflict-blocking order/content mismatch" in e
                            for e in self.errors()))

    def test_l05_reuse_event_must_reference_exact_active_registration(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L05")
        case["event_records"][-1]["result_registration_id"] = "REG-L05-OTHER"
        self.assertTrue(any("reused registration must be the exact found active ID" in e
                            for e in self.errors()))

    def test_l05_conflict_branch_must_preserve_all_registration_ids(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L05")
        case["conflict_branch"]["event_records"][2]["registration_refs"] = ["REG-L05-C1"]
        self.assertTrue(any("must preserve all conflicting registration IDs" in e
                            for e in self.errors()))

    def test_l06_new_registration_must_not_reuse_terminal_id(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L06")
        case["created_registration"]["registration_id"] = "REG-L06-OLD"
        self.assertTrue(any("new registration must have a distinct ID" in e
                            for e in self.errors()))

    def test_l08_snapshot_conflict_must_be_real_and_referenced(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L08")
        case["registration_snapshots"][1]["status"] = "active"
        case["event_records"][2]["registration_refs"] = ["REG-L08-A"]
        self.assertTrue(any("actual registration-state conflict" in e
                            or "must retain all registration IDs" in e
                            for e in self.errors()))

    def test_l03_executes_server_recomputed_idempotency_vectors(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L03")
        vectors = case["idempotency_replay_vectors"]
        same = replay_idempotency_vector(vectors[0])
        conflict = replay_idempotency_vector(vectors[1])
        self.assertEqual("reuse_existing_decision", same["action"])
        self.assertEqual("DEC-L03-001", same["decision_id"])
        self.assertEqual("SYN-M-L03-001", same["mechanism_id"])
        self.assertEqual("reject_revision_content_conflict", conflict["action"])
        self.assertEqual("", conflict["decision_id"])
        self.assertEqual("", conflict["mechanism_id"])

    def test_l03_caller_digest_cannot_change_server_replay_result(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L03")
        vector = copy.deepcopy(case["idempotency_replay_vectors"][0])
        expected = replay_idempotency_vector(vector)
        vector["caller_content_digest"] = "f" * 64
        self.assertEqual(expected, replay_idempotency_vector(vector))

    def test_l03_same_revision_different_projection_is_rejected_even_with_matching_caller_digest(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L03")
        vector = copy.deepcopy(case["idempotency_replay_vectors"][1])
        vector["caller_content_digest"] = projection_digest(vector["stored_definition_projection"])
        self.assertEqual("reject_revision_content_conflict",
                         replay_idempotency_vector(vector)["action"])

    def test_global_evidence_refs_must_not_alias_across_cases(self) -> None:
        a = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N01")
        b = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N02")
        b["positive_distinction"][0]["evidence_ref"] = a["positive_distinction"][0]["evidence_ref"]
        self.assertTrue(any("global.evidence_ref" in e for e in self.errors()))

    def test_l04_declared_event_sequence_cannot_be_reordered_or_rewritten(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        c["event_sequence"][11], c["event_sequence"][12] = c["event_sequence"][12], c["event_sequence"][11]
        self.assertTrue(any("canonical serialization sequence mismatch" in e for e in self.errors()))

    def test_l04_event_ids_must_be_unique(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        c["event_records"][1]["event_id"] = c["event_records"][0]["event_id"]
        self.assertTrue(any("event_id values must be unique" in e for e in self.errors()))

    def test_l04_event_records_must_match_sequence(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        c["event_records"][11], c["event_records"][12] = c["event_records"][12], c["event_records"][11]
        self.assertTrue(any("normal serialized path order/content mismatch" in e for e in self.errors()))

    def test_l04_a_final_decision_requires_distinction_and_coverage(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        e = next(x for x in c["event_records"] if x["event_type"] == "final_identity_resolution_decided(create_new)" and x["request_id"] == "REQ-L04-A")
        e["evidence_refs"] = ["L04-A-DIST-01"]
        self.assertTrue(any("final decision lacks its exact positive evidence closure" in e for e in self.errors()))

    def test_l04_a_distinction_must_match_catalog_identity_definition(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        c["catalog_identity_definitions"][0]["definition_projection"] = copy.deepcopy(
            c["claim_definition_projections"]["CL-L04-A-R1"])
        self.assertTrue(any("real definition-level distinction" in e for e in self.errors()))

    def test_l04_b_equivalence_must_target_winning_identity(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        e = next(x for x in c["evidence_objects"] if x["evidence_ref"] == "L04-B-EQ-01")
        e["compared_endpoints"] = ["claim_revision:CL-L04-B-R1", "identity:SYN-M-OTHER"]
        self.assertTrue(any("does not target the winning canonical identity" in x for x in self.errors()))

    def test_l04_exception_recovery_requires_persistence_conflict(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L04")
        c["exception_recovery_branch"]["trigger"] = "normal serialized execution"
        self.assertTrue(any("explicitly conditional on persistence conflict" in e for e in self.errors()))

    def test_l07_r2_must_not_inherit_r1_identity_mapping(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L07")
        c["revision_two_identity_resolution"]["mechanism_id"] = "SYN-M-L07-EXISTING"
        c["revision_two_identity_resolution"]["inherited_from_revision_id"] = "CL-L07-R1"
        self.assertTrue(any("R1 identity mapping must not be inherited" in e for e in self.errors()))

    def test_l07_r2_fresh_review_requires_bound_append_only_events(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L07")
        c["event_records"].pop()
        self.assertTrue(any("records must match the R2 fresh-review sequence" in e for e in self.errors()))

    def test_l07_revision_snapshots_must_share_claim_id(self) -> None:
        c = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L07")
        c["revision_snapshots"][1]["claim_id"] = "CL-L07-OTHER"
        self.assertTrue(any("same claim_id" in e for e in self.errors()))

    def test_p02_case_observation_cannot_be_used_as_identity_evidence(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P04")
        evidence = next(x for x in case["comparison_identities"][0]["positive_difference"]
                        if x["evidence_ref"] == "P04-CMP1-positive_difference-1")
        evidence["evidence_role"] = "case_observation"
        errors = self.errors()
        self.assertTrue(any("case observation cannot be used as identity-definition evidence" in e
                            for e in errors))
        self.assertTrue(any("case observation cannot coexist with not_assessed" in e
                            for e in errors))

    def test_p12_needs_definition_cannot_be_promoted_by_placeholder_strings(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P12")
        case["candidate"]["definition_projection"] = copy.deepcopy(
            case["candidate"]["incomplete_definition_fragments"])
        self.assertTrue(any("needs_definition cannot carry a complete definition projection" in e
                            for e in self.errors()))

    def test_l01_evidence_only_supplement_must_preserve_definition_projection(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L01")
        case["supplement_revision_snapshot"]["definition_projection"]["causal_process"] = "changed process"
        self.assertTrue(any("evidence-only supplement changed immutable definition projection" in e
                            for e in self.errors()))

    def test_l02_create_new_must_bind_a_real_definition_difference(self) -> None:
        case = next(x for x in self.adversarial["lifecycle_cases"] if x["case_id"] == "L02")
        case["comparison_identity_definition"]["definition_projection"] = copy.deepcopy(
            case["claim_revision_snapshot"]["definition_projection"])
        self.assertTrue(any("create_new requires a real definition-level distinction" in e
                            for e in self.errors()))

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


    def test_audit_exploit_map_existing_rejects_replaced_unrelated_mechanism(self) -> None:
        """Audit probe: stale equivalence evidence survives a changed comparison definition."""
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P01")
        comparison = case["comparison_identities"][0]["definition_projection"]
        comparison.update({
            "causal_subject": "独立液压执行器",
            "causal_process": "液压阀卡滞导致执行器压力无法建立",
            "operating_preconditions": ["液压泵运行且阀芯卡滞"],
            "result_boundary": "执行器无法动作",
            "falsifiable_axis": ["执行器两腔压力与阀芯位置"],
            "counterfactual_prediction": "阀芯恢复自由运动后压力应建立",
        })
        errors = self.errors()
        self.assertTrue(any("differs from the exact source mechanism definition revision" in e
                            for e in errors), "\\n".join(errors))

    def test_audit_exploit_create_new_rejects_identical_candidate_and_comparison(self) -> None:
        """Audit probe: stale distinction evidence survives identical causal projections."""
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P02")
        comparison = case["comparison_identities"][0]["definition_projection"]
        for field in PROJECTION_FIELDS:
            case["candidate"][field] = copy.deepcopy(comparison[field])
        errors = self.errors()
        self.assertTrue(any("differs from the exact source claim revision content" in e
                            for e in errors), "\\n".join(errors))


    def dimensional_errors(self):
        return validate_dimensional_comparison_pilot(PILOT, self.paired, self.adversarial)

    def test_dimensional_pilot_binds_all_six_cases_to_source_revisions(self) -> None:
        errors = self.dimensional_errors()
        self.assertEqual([], errors, "\n".join(errors))

    def test_same_causal_identity_cannot_remain_unresolved(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P03")
        comp = case["comparison_assessments"][0]
        comp["causal_relation_assessment"]["relation_type"] = "same_causal_identity"
        comp["comparison_outcome"] = "unresolved"
        self.assertTrue(any("same_causal_identity requires equivalent_for_identity outcome" in e
                            for e in validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)))

    def test_p01_replaced_comparison_definition_is_rejected_by_revision_binding(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P01")
        case["comparison_identities"][0]["definition_projection"].update({
            "causal_subject": "独立液压执行器",
            "causal_process": "液压阀卡滞导致执行器压力无法建立",
            "operating_preconditions": ["液压泵运行且阀芯卡滞"],
            "result_boundary": "执行器无法动作",
            "falsifiable_axis": ["执行器两腔压力与阀芯位置"],
            "counterfactual_prediction": "阀芯恢复自由运动后压力应建立",
        })
        self.assertTrue(any("differs from the exact source mechanism definition revision" in e
                            for e in self.dimensional_errors()))

    def test_p02_identical_candidate_and_comparison_is_rejected_by_revision_binding(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P02")
        comparison = case["comparison_identities"][0]["definition_projection"]
        for field in PROJECTION_FIELDS:
            case["candidate"][field] = copy.deepcopy(comparison[field])
        self.assertTrue(any("differs from the exact source claim revision content" in e
                            for e in self.dimensional_errors()))

    def test_map_existing_cannot_use_observational_only_dimension(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P03")
        source_case = next(x for x in self.paired["cases"] if x["case_id"] == "P03")
        source_case["identity_resolution"]["status"] = "map_existing"
        source_case["expected"]["identity_resolution"] = "map_existing"
        case["identity_resolution"]["status"] = "map_existing"
        case["identity_resolution"]["target_mechanism_id"] = "SYN-M-003"
        case["comparison_assessments"][0]["comparison_outcome"] = "equivalent_for_identity"
        case["comparison_assessments"][0].pop("observation_axis_mapping", None)
        case["coverage"]["coverage_status"] = "complete_within_declared_synthetic_scope"
        case["coverage"]["unresolved_identity_refs"] = []
        self.assertTrue(any("complete observation-axis mapping" in e
                            for e in validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)))

    def test_map_existing_allows_observational_axis_with_explicit_mapping(self) -> None:
        mutated = copy.deepcopy(PILOT)
        paired = copy.deepcopy(self.paired)
        source_case = next(x for x in paired["cases"] if x["case_id"] == "P03")
        source_case["identity_resolution"]["status"] = "map_existing"
        source_case["expected"]["identity_resolution"] = "map_existing"
        case = next(x for x in mutated["cases"] if x["case_id"] == "P03")
        case["identity_resolution"]["status"] = "map_existing"
        case["identity_resolution"]["target_mechanism_id"] = "SYN-M-003"
        case["comparison_assessments"][0]["comparison_outcome"] = "equivalent_for_identity"
        case["comparison_assessments"][0]["causal_relation_assessment"]["relation_type"] = "same_causal_identity"
        case["coverage"]["coverage_status"] = "complete_within_declared_synthetic_scope"
        case["coverage"]["unresolved_identity_refs"] = []
        coverage_ref = "P03-COVERAGE-PILOT-01"
        comp = case["comparison_assessments"][0]
        comp["evidence_register"].append({
            "evidence_ref": coverage_ref,
            "evidence_kind": "comparison_coverage",
            "statement": "声明范围内的比较覆盖完成",
            "claim_ref": {"claim_id": "CL-P03-B", "claim_revision_id": "CL-P03-B-R1"},
            "compared_endpoints": ["claim_revision:CL-P03-B-R1", "identity:SYN-M-003"],
            "mechanism_definition_revision_refs": [{
                "mechanism_id": "SYN-M-003",
                "mechanism_definition_revision_id": "SYN-M-003-DEF-R1"
            }],
            "provenance": "fixture_oracle"
        })
        case["coverage"]["coverage_evidence_refs"] = [coverage_ref]
        self.assertEqual([], validate_dimensional_comparison_pilot(mutated, paired, self.adversarial))

    def _make_p02_distinct_pilot(self):
        mutated = copy.deepcopy(PILOT)
        paired = copy.deepcopy(self.paired)
        source = next(x for x in paired["cases"] if x["case_id"] == "P02")
        source["identity_resolution"]["status"] = "create_new"
        source["expected"]["identity_resolution"] = "create_new"
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        case["identity_resolution"]["status"] = "create_new"
        case["identity_resolution"]["target_mechanism_id"] = None
        comp = case["comparison_assessments"][0]
        comp["comparison_outcome"] = "distinct_mechanism_candidate"
        comp["causal_relation_assessment"]["relation_type"] = "independent"
        case["coverage"]["coverage_status"] = "complete_within_declared_synthetic_scope"
        case["coverage"]["unresolved_identity_refs"] = []
        comp["evidence_register"][1]["evidence_kind"] = "positive_distinction"
        coverage_ref = "P02-COVERAGE-PILOT-01"
        comp["evidence_register"].append({
            "evidence_ref": coverage_ref,
            "evidence_kind": "comparison_coverage",
            "statement": "声明范围内的比较覆盖完成",
            "claim_ref": {"claim_id": "CL-P02-B", "claim_revision_id": "CL-P02-B-R1"},
            "compared_endpoints": ["claim_revision:CL-P02-B-R1", "identity:SYN-M-002"],
            "mechanism_definition_revision_refs": [{
                "mechanism_id": "SYN-M-002",
                "mechanism_definition_revision_id": "SYN-M-002-DEF-R1"
            }],
            "provenance": "fixture_oracle"
        })
        case["coverage"]["coverage_evidence_refs"] = [coverage_ref]
        return mutated, paired

    def test_coverage_evidence_refs_must_resolve_and_bind_exact_revisions(self) -> None:
        mutated, paired = self._make_p02_distinct_pilot()
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        case["coverage"]["coverage_evidence_refs"] = ["MISSING-COVERAGE-REF"]
        errors = validate_dimensional_comparison_pilot(mutated, paired, self.adversarial)
        self.assertTrue(any("coverage: unresolved coverage evidence ref MISSING-COVERAGE-REF" in e for e in errors),
                        "\\n".join(errors))

    def test_coverage_evidence_cannot_bind_another_claim_revision(self) -> None:
        mutated, paired = self._make_p02_distinct_pilot()
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        comp = case["comparison_assessments"][0]
        ev = copy.deepcopy(comp["evidence_register"][-1])
        ev["evidence_ref"] = "P02-WRONG-COVERAGE-REV"
        ev["claim_ref"]["claim_revision_id"] = "OTHER-REVISION"
        comp["evidence_register"].append(ev)
        case["coverage"]["coverage_evidence_refs"] = [ev["evidence_ref"]]
        errors = validate_dimensional_comparison_pilot(mutated, paired, self.adversarial)
        self.assertTrue(any("coverage: evidence P02-WRONG-COVERAGE-REV is not bound" in e for e in errors),
                        "\\n".join(errors))

    def test_coverage_ref_arrays_reject_non_string_values_without_crashing(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        case["coverage"]["compared_identity_refs"] = [{"forged": "identity"}]
        case["coverage"]["unresolved_identity_refs"] = [{"forged": "identity"}]
        case["coverage"]["coverage_evidence_refs"] = [{"forged": "evidence"}]
        errors = validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)
        self.assertTrue(any("compared_identity_refs: must be a list of non-empty identity refs" in e for e in errors))
        self.assertTrue(any("unresolved_identity_refs: every ref must be a non-empty string" in e for e in errors))
        self.assertTrue(any("coverage_evidence_refs: every ref must be a non-empty string" in e for e in errors))

    def test_dimension_supporting_refs_reject_duplicate_and_non_string_values(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        assessment = case["comparison_assessments"][0]["dimension_assessments"][0]
        ref = assessment["supporting_evidence_refs"][0]
        assessment["supporting_evidence_refs"] = [ref, ref, {"forged": "ref"}]
        errors = validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)
        self.assertTrue(any("supporting_evidence_refs: every ref must be a non-empty string" in e for e in errors))
        self.assertTrue(any("supporting_evidence_refs: duplicate evidence refs" in e for e in errors))

    def test_complete_coverage_requires_explicit_evidence_refs(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        case["coverage"]["coverage_status"] = "complete_within_declared_synthetic_scope"
        case["coverage"]["unresolved_identity_refs"] = []
        errors = validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)
        self.assertTrue(any("complete coverage requires explicit coverage_evidence_refs" in e for e in errors),
                        "\\n".join(errors))

    def test_create_new_requires_positive_causal_difference_and_coverage(self) -> None:
        mutated, paired = self._make_p02_distinct_pilot()
        self.assertEqual([], validate_dimensional_comparison_pilot(mutated, paired, self.adversarial))

    def test_create_new_is_blocked_when_composable_identity_boundary_is_unresolved(self) -> None:
        mutated, paired = self._make_p02_distinct_pilot()
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        causal = case["comparison_assessments"][0]["causal_relation_assessment"]
        causal["relation_type"] = "composable"
        causal["identity_boundary_resolution"]["status"] = "unresolved"
        errors = validate_dimensional_comparison_pilot(mutated, paired, self.adversarial)
        self.assertTrue(any("unresolved identity boundary requires related_or_composable or unresolved outcome" in e
                            for e in errors))

    def test_unresolved_composable_boundary_can_remain_blocked(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        comp = case["comparison_assessments"][0]
        causal = comp["causal_relation_assessment"]
        causal["relation_type"] = "composable"
        causal["identity_boundary_resolution"]["status"] = "unresolved"
        comp["comparison_outcome"] = "related_or_composable"
        self.assertEqual([], validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial))

    def test_identity_boundary_evidence_refs_must_resolve_and_bind_exact_revisions(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        boundary = case["comparison_assessments"][0]["causal_relation_assessment"]["identity_boundary_resolution"]
        boundary["supporting_evidence_refs"] = ["DOES-NOT-EXIST"]
        errors = validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)
        self.assertTrue(any("identity_boundary_resolution: unresolved evidence ref DOES-NOT-EXIST" in e
                            for e in errors), "\\n".join(errors))

    def test_identity_boundary_evidence_cannot_bind_another_candidate_revision(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        comp = case["comparison_assessments"][0]
        boundary = comp["causal_relation_assessment"]["identity_boundary_resolution"]
        ev = copy.deepcopy(comp["evidence_register"][0])
        ev["evidence_ref"] = "P02-BOUNDARY-EVIDENCE"
        ev["claim_ref"]["claim_revision_id"] = "OTHER-CLAIM-R9"
        boundary["supporting_evidence_refs"] = [ev["evidence_ref"]]
        comp["evidence_register"].append(ev)
        errors = validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)
        self.assertTrue(any("identity_boundary_resolution: evidence P02-BOUNDARY-EVIDENCE is not bound" in e
                            for e in errors), "\\n".join(errors))

    def test_related_outcome_cannot_be_detached_from_related_causal_relation(self) -> None:
        mutated = copy.deepcopy(PILOT)
        case = next(x for x in mutated["cases"] if x["case_id"] == "P02")
        comp = case["comparison_assessments"][0]
        comp["causal_relation_assessment"]["relation_type"] = "independent"
        comp["comparison_outcome"] = "related_or_composable"
        self.assertTrue(any("related_or_composable outcome requires" in e
                            for e in validate_dimensional_comparison_pilot(mutated, self.paired, self.adversarial)))

    def test_explicit_entailment_refinement_requires_locatable_path(self) -> None:
        mutated = copy.deepcopy(PILOT)
        paired = copy.deepcopy(self.paired)
        source_case = next(x for x in paired["cases"] if x["case_id"] == "P03")
        source_case["identity_resolution"]["status"] = "map_existing"
        source_case["expected"]["identity_resolution"] = "map_existing"
        case = next(x for x in mutated["cases"] if x["case_id"] == "P03")
        case["identity_resolution"]["status"] = "map_existing"
        case["identity_resolution"]["target_mechanism_id"] = "SYN-M-003"
        case["comparison_assessments"][0]["comparison_outcome"] = "equivalent_for_identity"
        case["coverage"]["coverage_status"] = "complete_within_declared_synthetic_scope"
        case["coverage"]["unresolved_identity_refs"] = []
        pre = next(x for x in case["comparison_assessments"][0]["dimension_assessments"] if x["dimension"] == "operating_preconditions")
        pre["relation"] = "refinement"
        pre["refinement_type"] = "explicit_entailment"
        self.assertTrue(any("explicit_entailment requires a locatable path" in e
                            for e in validate_dimensional_comparison_pilot(mutated, paired, self.adversarial)))


    def test_legacy_identity_states_are_downgraded_when_dimensional_review_is_unresolved(self) -> None:
        for case_id in ("P01", "P02", "P03", "P08", "P11"):
            case = next(x for x in self.paired["cases"] if x["case_id"] == case_id)
            self.assertEqual("blocked_unknown", case["identity_resolution"]["status"])
        n05 = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N05")
        self.assertEqual("blocked_unknown", n05["identity_resolution"]["status"])

    def test_n12_case_evidence_insufficiency_does_not_block_identity_resolution(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N12A")
        case["case_evidence_assessment"]["status"] = "insufficient"
        case["identity_resolution"]["status"] = "map_existing"
        self.assertFalse(any("must not block" in e for e in validate_n12_special_cases(self.adversarial)))

    def test_n12a_must_map_to_the_exact_magnetic_identity(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N12A")
        case["expected"]["identity_target"] = "SYN-M-THERM-001"
        self.assertTrue(any("must target the declared existing magnetic-trip identity" in e
                            for e in validate_n12_special_cases(self.adversarial)))

    def test_n12b_cannot_create_new_from_catalog_absence_alone(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N12B")
        case["identity_resolution"]["evidence_refs"] = ["N12B-COV-1"]
        self.assertTrue(any("both positive distinction objects and coverage evidence" in e
                            for e in validate_n12_special_cases(self.adversarial)))


    def test_legacy_map_create_oracles_are_explicitly_quarantined(self) -> None:
        case = next(x for x in self.paired["cases"] if x["case_id"] == "P04")
        case.pop("production_decision_authorized", None)
        errors = validate_fixture_pair(self.paired, self.adversarial)
        self.assertTrue(any("legacy map/create oracle must be explicitly quarantined" in e for e in errors))

    def test_n12_cases_are_marked_synthetic_and_not_production_authorized(self) -> None:
        case = next(x for x in self.adversarial["adversarial_cases"] if x["case_id"] == "N12B")
        case["production_decision_authorized"] = True
        self.assertTrue(any("quarantined from production decisions" in e for e in validate_n12_special_cases(self.adversarial)))


    def test_legacy_ten_case_textual_review_is_source_bound_and_blocked(self) -> None:
        pilot = copy.deepcopy(PILOT)
        review = pilot["legacy_review"]
        errors = validate_legacy_dimensional_review(review, self.paired, self.adversarial)
        self.assertEqual([], errors)
        self.assertEqual(10, len(review["cases"]))
        self.assertTrue(all(x["production_decision_status"] == "blocked_unknown" for x in review["cases"]))

    def test_legacy_review_rejects_candidate_projection_drift(self) -> None:
        pilot = copy.deepcopy(PILOT)
        case = next(x for x in pilot["legacy_review"]["cases"] if x["case_id"] == "N03")
        case["candidate_definition_projection"]["causal_process"] = "unrelated process"
        errors = validate_legacy_dimensional_review(pilot["legacy_review"], self.paired, self.adversarial)
        self.assertTrue(any("differs from exact source claim revision" in e for e in errors))

    def test_legacy_review_rejects_missing_or_duplicate_dimension(self) -> None:
        pilot = copy.deepcopy(PILOT)
        case = next(x for x in pilot["legacy_review"]["cases"] if x["case_id"] == "P04")
        case["dimension_assessments"].pop()
        errors = validate_legacy_dimensional_review(pilot["legacy_review"], self.paired, self.adversarial)
        self.assertTrue(any("each canonical dimension must appear exactly once" in e for e in errors))

    def test_legacy_review_cannot_authorize_production_decision(self) -> None:
        pilot = copy.deepcopy(PILOT)
        case = next(x for x in pilot["legacy_review"]["cases"] if x["case_id"] == "P07")
        case["production_decision_authorized"] = True
        case["production_decision_status"] = "create_new"
        errors = validate_legacy_dimensional_review(pilot["legacy_review"], self.paired, self.adversarial)
        self.assertTrue(any("production decision must remain blocked_unknown" in e for e in errors))

    def test_legacy_review_cannot_promote_fixture_oracle_to_evidence(self) -> None:
        pilot = copy.deepcopy(PILOT)
        case = next(x for x in pilot["legacy_review"]["cases"] if x["case_id"] == "N04")
        case["dimension_assessments"][0]["supporting_evidence_refs"] = ["N04-EQ-1"]
        errors = validate_legacy_dimensional_review(pilot["legacy_review"], self.paired, self.adversarial)
        self.assertTrue(any("must not promote fixture references" in e for e in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)

# N12 regression tests preserve the distinction between identity and case evidence.

# Legacy identity oracles are explicitly synthetic and quarantined from production decisions.
