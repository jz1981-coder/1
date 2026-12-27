import copy
import json
import unittest
from pathlib import Path

from experience_atom_library import (compile_static_atom_applications, prepare_experience_atom_candidates,
                                     validate_static_atom_catalog, validate_experience_atom_evidence_map,
                                     validate_source_case_evidence_ledger)


CATALOG_PATH = Path(__file__).with_name("experience_atom_catalog_v1.json")
EVIDENCE_MAP_PATH = Path(__file__).with_name("experience_atom_evidence_map_v1.json")
CASE_LEDGER_PATH = Path(__file__).with_name("experience_case_evidence_v1.json")


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

def load_evidence_map():
    return json.loads(EVIDENCE_MAP_PATH.read_text(encoding="utf-8"))

def load_case_ledger():
    return json.loads(CASE_LEDGER_PATH.read_text(encoding="utf-8"))


def app(snapshot="SNAP-CASE"):
    return {
        "atom_id": "D4", "strategy_operator_id": "K04", "snapshot_id": snapshot,
        "trigger_signature": "Engine reports input present and output absent during the same active fault window",
        "required_structure": ["input_to_transfer_edge", "transfer_to_output_edge"],
        "predicted_observables": ["first failed transfer boundary has input present and output absent"],
        "contrary_observables": ["input and output both present in the same fault window"],
        "trigger": {
            "required_fact_ids": ["F-IN"], "required_unknown_ids": ["U-BOUNDARY"],
            "any_fact_ids": ["F-OUT-ABSENT"], "forbidden_fact_ids": [],
            "required_path_roles": ["input", "transfer", "output"],
            "required_failure_classes": ["transfer_failure"],
        },
        "target_mapping": {
            "mapping_id": "MAP-D4-CASE", "source_role": "source input/output boundary",
            "target_role": "target transfer boundary", "mapping_evidence_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "target_object": "unresolved transfer boundary",
            "target_measure": "compare input and output at the same boundary and fault window",
            "state_window": "active fault window", "goal": "locate the first failed transfer boundary",
            "instrument_or_source": "approved existing observation or measurement",
            "cost": "low", "blind_spots": "does not reveal hidden internal construction",
            "recovery": "no state change", "atomic": True,
            "mechanism_ids": ["M1", "M2"], "covered_prediction_ids": ["P1", "P2"],
            "outcomes": [
                {"outcome_id": "OUTCOME-A", "operator_branch_id": "A", "outcome": "input present, output absent", "next_path": "Engine reviews transfer segment",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                       {"mechanism_id": "M2", "interpretation": "unresolved"}]},
                {"outcome_id": "OUTCOME-B", "operator_branch_id": "B", "outcome": "input and output present", "next_path": "Engine reviews downstream load or timing",
                 "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                       {"mechanism_id": "M2", "interpretation": "supports"}]},
            ],
        },
        "operator_application": {
            "operator_id": "K04",
            "action_realization": "在已识别输入—传递—输出路径上，选一个尚未核实的边界，在同一故障窗口比较输入与输出。",
            "action_policy_contract": {
                "action_kind": "information_request",
                "requested_operations": ["measure"],
                "question_count": 1,
                "evidence_claims": [],
                "safety": {"G0_status": "pass", "requires_fault_reproduction": False,
                           "requires_bypass_of_safety_device": False, "requires_live_work": False},
                "window": {"preserves_unique_trigger_window": True},
                "existing_records": {"checked_before_new_operation": True},
                "path_role_mapping_status": "Engine_mapped",
                "target_boundary_id": "transfer",
                "same_state_comparison": True,
                "all_terminal_scan": False
            },
            "matched_trigger_fact_ids": ["F-IN", "F-OUT-ABSENT"],
            "disable_condition_checks": [
                {"condition_index": 0, "status": "not_triggered",
                 "basis_fact_ids": ["F-IN", "F-OUT-ABSENT"],
                 "application_constraint": "已确认输入—传递—输出角色，使用同一故障窗口，不做无目标全端子扫测。"},
                {"condition_index": 1, "status": "not_triggered",
                 "basis_fact_ids": ["F-IN"], "application_constraint": "当前案例已映射具体测量边界、状态窗口和可区分结果分支。"}
            ],
            "branch_mapping": [
                {"operator_branch_id": "A", "case_outcome_id": "OUTCOME-A"},
                {"operator_branch_id": "B", "case_outcome_id": "OUTCOME-B"}
            ]
        },
    }


def context():
    return {
        "owner": "Engine", "snapshot_id": "SNAP-CASE",
        "experience_catalog_id": "three-master-experience-atoms-v1",
        "signal_vocabulary_version": "1.1.0",
        "engine_fact_registry": [
            {"fact_id": "F-IN", "epistemic_status": "observed", "source_ref": "FACT-IN"},
            {"fact_id": "F-OUT-ABSENT", "epistemic_status": "observed", "source_ref": "FACT-OUT"},
            {"fact_id": "U-BOUNDARY", "epistemic_status": "unknown", "source_ref": "UNKNOWN-BOUNDARY"},
        ],
        "observed_fact_ids": ["F-IN", "F-OUT-ABSENT"], "unknown_ids": ["U-BOUNDARY"],
        "path_roles": ["input", "transfer", "output"], "failure_classes": ["transfer_failure"],
        "structure_relations": ["input_to_transfer_edge", "transfer_to_output_edge"],
        "same_state_comparison": True,
        "safety_assessment": {"G0_status": "pass"},
        "engine_signal_registry": [
            {"signal_tag": "path_boundary_unknown", "epistemic_status": "observed",
             "fact_ids": ["F-IN", "F-OUT-ABSENT"]},
            {"signal_tag": "signal_or_energy_chain", "epistemic_status": "observed",
             "fact_ids": ["F-IN", "F-OUT-ABSENT"]},
        ],
    }


class StaticAtomCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        cls.evidence_map = load_evidence_map()
        cls.case_ledger = load_case_ledger()

    def test_real_method_catalog_is_valid_and_contains_all_28_atoms(self):
        result = validate_static_atom_catalog(self.catalog)
        self.assertEqual(result["status"], "validated_static_catalog")
        self.assertEqual(result["atom_count"], 28)
        self.assertEqual(result["operator_count"], 19)
        self.assertEqual(result["action_generation"], "prohibited_without_separate_case_application")

    def test_stage1_retrieval_exposes_the_model_side_executor_contract(self):
        result = prepare_experience_atom_candidates(self.catalog, context())
        self.assertIn(result["status"], ("experience_atom_candidates_ready", "no_experience_atom_candidates"))
        contract = result["executor_contract"]
        self.assertEqual(contract["contract_version"], "knife_reasoning_executor_v1")
        self.assertEqual(contract["strategy_protocol_version"], "method_execution_v2")
        self.assertEqual(contract["snapshot_id"], "SNAP-CASE")
        self.assertEqual(
            {row["operator_id"] for row in contract["retrieved_operators"]},
            {row["operator_id"] for row in result["candidate_operators"]},
        )
        self.assertIn(
            "R1_PHYSICAL_CAUSAL_MODEL",
            {row["step"] for row in contract["required_reasoning_sequence"]},
        )
        self.assertEqual(contract["source_evidence"]["scope"], "source_only_not_target_case_facts")
        self.assertTrue(contract["source_evidence"]["atom_records"])
        self.assertTrue(contract["source_evidence"]["case_records"])
        self.assertTrue(all("transfer_boundary" in row for row in contract["source_evidence"]["case_records"]))

    def test_case_mapping_cannot_be_written_into_static_atom(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["atoms"][0]["target_mapping"] = {"mapping_id": "CASE-LEAK"}
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("target_mapping must remain null" in e for e in result["errors"]))

    def test_missing_source_closure_is_not_silently_filled(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["atoms"][0]["source_result"] = "repaired successfully"
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("preserve missing closure" in e for e in result["errors"]))

    def test_duplicate_atom_identity_is_rejected(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["atoms"][1]["atom_id"] = catalog["atoms"][0]["atom_id"]
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unique non-empty" in e for e in result["errors"]))

    def test_catalog_cannot_be_promoted_to_production_by_label(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["status"] = "production"
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")

    def test_case_application_is_bound_separately_and_compiles(self):
        catalog = copy.deepcopy(self.catalog)
        before = copy.deepcopy(catalog)
        result = compile_static_atom_applications(catalog, [app()], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "compiled", result)
        self.assertEqual(len(result["actions"]), 1)
        self.assertEqual(result["actions"][0]["strategy_operator_id"], "K04")
        self.assertEqual(result["operator_retrieval"]["candidate_count"], 1)
        self.assertEqual(result["application_binding"],
                         "static atom catalog + separate Engine-snapshot-bound case application")
        self.assertEqual(catalog, before)
        self.assertIsNone(catalog["atoms"][3]["target_mapping"])

    def test_disable_condition_without_observed_engine_evidence_is_rejected(self):
        bad = app()
        bad["operator_application"]["disable_condition_checks"][1]["basis_fact_ids"] = []
        result = compile_static_atom_applications(self.catalog, [bad], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unsupported" in e for e in result["errors"]))

    def test_stale_application_snapshot_is_rejected(self):
        result = compile_static_atom_applications(self.catalog, [app("SNAP-OLD")],
                                                  context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("does not match current Engine snapshot" in e for e in result["errors"]))

    def test_application_cannot_use_unretrieved_strategy_operator(self):
        bad = app()
        bad["strategy_operator_id"] = "K12"
        result = compile_static_atom_applications(self.catalog, [bad], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("not triggered by observed Engine signals" in e for e in result["errors"]))

    def test_application_atom_must_be_linked_to_selected_operator(self):
        bad = app()
        bad["atom_id"] = "D3"
        case = context()
        case["engine_signal_registry"].extend([
            {"signal_tag": "multiple_symptoms_or_branches", "epistemic_status": "observed", "fact_ids": ["F-IN"]},
            {"signal_tag": "shared_dependency_candidate", "epistemic_status": "observed", "fact_ids": ["F-OUT-ABSENT"]},
        ])
        result = compile_static_atom_applications(self.catalog, [bad], case, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("not a source atom linked to the selected strategy operator" in e for e in result["errors"]))

    def test_operator_catalog_rejects_unlinked_source_atom(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["strategy_operators"][3]["source_atom_ids"] = ["D99"]
        result = validate_static_atom_catalog(catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("source_atom_ids must reference known static atoms" in e for e in result["errors"]))

    def test_application_cannot_reference_unknown_static_atom(self):
        bad = app()
        bad["atom_id"] = "D99"
        result = compile_static_atom_applications(self.catalog, [bad], context(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("does not reference a catalog atom" in e for e in result["errors"]))


    def test_source_evidence_map_covers_all_atoms_with_expected_grades(self):
        result = validate_experience_atom_evidence_map(self.evidence_map, self.catalog)
        self.assertEqual(result["status"], "validated_evidence_map", result)
        self.assertEqual(result["atom_count"], 28)
        self.assertEqual(result["grade_counts"], {"A": 12, "B": 7, "C": 9})
        self.assertEqual(result["runtime_effect"], "provenance_only_not_used_to_generate_actions")

    def test_evidence_map_rejects_missing_atom_coverage(self):
        evidence_map = copy.deepcopy(self.evidence_map)
        evidence_map["atoms"] = evidence_map["atoms"][:-1]
        result = validate_experience_atom_evidence_map(evidence_map, self.catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("coverage mismatch" in e for e in result["errors"]))

    def test_evidence_map_rejects_duplicate_atom_ids(self):
        evidence_map = copy.deepcopy(self.evidence_map)
        evidence_map["atoms"][1]["atom_id"] = evidence_map["atoms"][0]["atom_id"]
        result = validate_experience_atom_evidence_map(evidence_map, self.catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unique non-empty" in e for e in result["errors"]))

    def test_evidence_map_cannot_contain_case_target_mapping(self):
        evidence_map = copy.deepcopy(self.evidence_map)
        evidence_map["atoms"][0]["target_mapping"] = {"mechanism_id": "M-LEAK"}
        result = validate_experience_atom_evidence_map(evidence_map, self.catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("must not contain case target_mapping" in e for e in result["errors"]))


    def test_individual_source_cases_keep_independent_evidence_grades(self):
        result = validate_source_case_evidence_ledger(self.case_ledger, self.catalog)
        self.assertEqual(result["status"], "validated_case_evidence_ledger", result)
        self.assertEqual(result["case_count"], 20)
        self.assertEqual(result["grade_counts"], {"A": 14, "B": 4, "C": 2})
        q1 = {row["source_case_id"]: row for row in self.case_ledger["cases"]
              if "Q1" in row["linked_atom_ids"]}
        self.assertEqual(q1["Q-9"]["evidence_grade"], "A")
        self.assertEqual(q1["Q-43"]["evidence_grade"], "B")
        self.assertEqual(q1["Q-45"]["evidence_grade"], "A")
        self.assertNotEqual(q1["Q-9"]["resolution_status"], q1["Q-43"]["resolution_status"])

    def test_case_ledger_rejects_grade_inheritance_or_false_closure(self):
        ledger = copy.deepcopy(self.case_ledger)
        q43 = next(row for row in ledger["cases"] if row["source_case_id"] == "Q-43")
        q43["evidence_grade"] = "A"
        result = validate_source_case_evidence_ledger(ledger, self.catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("A-grade source case must report individual" in e for e in result["errors"]))

    def test_case_ledger_rejects_target_engine_state_leakage(self):
        ledger = copy.deepcopy(self.case_ledger)
        ledger["cases"][0]["mechanism_ids"] = ["M-FAKE"]
        result = validate_source_case_evidence_ledger(ledger, self.catalog)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("must not contain target-case mapping" in e for e in result["errors"]))

    # Regression guard: case mappings remain external to the immutable source catalog.

if __name__ == "__main__":
    unittest.main()
