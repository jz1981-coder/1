import unittest

from engine_runtime.candidate_generation_audit import validate_candidate_generation_audit


CLAIMS = [
    "Candidate A: unit self-driven mechanism",
    "Candidate B: sustained external source mechanism",
    "Candidate C: display or measurement distortion mechanism",
]


def _test_structure_coverage_ledger(case_id, run_id):
    from engine_runtime.structure_asset_taxonomy import POSITION_CLASSES, FIVE_CHAINS
    hold_rows = []
    positions = {}
    for index, position in enumerate(POSITION_CLASSES):
        hold_id = "HOLD-" + str(index)
        hold_rows.append({
            "hold_id": hold_id, "coordinate": position,
            "reason": "Synthetic test fixture retains this unlocalized position.",
            "source_ref": "fixture://position/" + position,
            "survival_predicate": "A same-state observation remains compatible.",
            "death_predicate": "A contradictory same-state observation falsifies this branch.",
            "chain_effect": "Reconcile dependent downstream branches if confirmed.",
            "abandon_predicate": "Abandon if the physical position is absent in the verified structure.",
        })
        positions[position] = {
            "status": "pending", "reason": "Synthetic fixture: unresolved position is explicitly retained.",
            "hold_row_ids": [hold_id],
        }
    chains = {
        chain: {"trigger_status": "not_indicated",
                "reason": "Synthetic fixture contains no chain-carrier indication.",
                "basis_fact_ids": ["fixture://chain-screen/" + chain]}
        for chain in FIVE_CHAINS
    }
    return {
        "schema": "l0_structure_coverage_v1", "owner": "Engine",
        "case_id": case_id, "run_id": run_id,
        "positions": positions, "chains": chains, "hold_rows": hold_rows,
        "parallel_branch_gate": {
            "trigger_status": "not_triggered",
            "reason": "Synthetic fixture does not meet any L0 parallel-branch trigger.",
            "basis_fact_ids": ["fixture://branch-screen"],
            "branches": [],
        },
    }


def valid_audit():
    return {
        "owner": "Engine", "case_id": "CASE-AUDIT",
        "structure_coverage_ledger": _test_structure_coverage_ledger("CASE-AUDIT", "RUN-AUDIT"),
        "g1_three_layer_coverage": {
            "unit_self_driven": [CLAIMS[0]],
            "external_sustained_source": [CLAIMS[1]],
            "display_measurement_distortion": [CLAIMS[2]],
        },
        "g2_dynamics_separation": {
            "self_decay_layer_separate": True,
            "sustained_external_source_layer_separate": True,
            "display_measurement_distortion_not_displacing_g1": True,
        },
        "g3_structural_slots": {
            "b": {"status": "filled", "candidate_claim": CLAIMS[0], "structure_source_ref": "L0://structure/0"},
            "f": {"status": "zero_hit", "zero_hit_reason": "No matching library structure source exists for this case."},
        },
        "g4_seat_accounting": {
            "all_legal_rows_entered_main_area_accounting": True,
            "accounted_candidate_claims": list(CLAIMS),
            "terminal_not_counted_rows": [],
        },
        "g5_downgrade_proofs": {
            "status": "downgrades_present",
            "rows": [{
                "mechanism_id": "MECH-DOWN-1",
                "full_exclusion_enumeration": ["Candidate A", "Candidate B", "Candidate C"],
                "mechanism_incompatibility": "Observed direction contradicts the registered causal requirement.",
                "destination": "reserve",
                "reentry_condition": "Re-enter if the measured boundary changes under the same operating window.",
            }],
        },
        "g6_capacity_declaration": {
            "owner": "Engine", "case_id": "CASE-AUDIT", "declared_capacity": 4,
            "decision_id": "CAP-1", "declared_before_generation_ref": "ledger://before-generation/1",
        },
        "g7_self_check": {
            "performed_before_candidate_release": True,
            "self_check_event_ref": "ledger://self-check/1",
            "candidate_release_event_ref": "ledger://release/1",
            "self_check_sequence": 1, "candidate_release_sequence": 2,
            "g1": True, "g2": True, "g3_b_f_and_zero_hit": True,
            "g4": True, "g5": True, "g6": True, "g8": True,
        },
        "g8_row_credentials": {
            "rows": [
                {"candidate_claim": claim, "credential_kind": "alpha_structure",
                 "credential_ref": "L0://structure/" + str(index)}
                for index, claim in enumerate(CLAIMS)
            ]
        },
    }


def candidate_rows():
    return [{
        "explanation_claim": claim,
        "source_credential": {"kind": "structure", "source_ref": "L0://structure/" + str(index)},
        "l0_g1_layer": ("unit_self_driven", "external_sustained_source", "display_measurement_distortion")[index],
    } for index, claim in enumerate(CLAIMS)]


class CandidateGenerationAuditTests(unittest.TestCase):
    def test_complete_g1_to_g8_receipts_are_structurally_accepted(self):
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=valid_audit()
        )
        self.assertEqual(result["status"], "structurally_complete", result)
        self.assertEqual(result["gates"], ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"])
        self.assertEqual(result["semantic_verification"], "not_proven_by_structural_receipt")

    def test_missing_one_g1_layer_blocks(self):
        audit = valid_audit()
        audit["g1_three_layer_coverage"]["external_sustained_source"] = []
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("G1 external_sustained_source" in error for error in result["errors"]))

    def test_g1_forbids_one_candidate_claim_from_occupying_multiple_layers(self):
        audit = valid_audit()
        audit["g1_three_layer_coverage"]["external_sustained_source"] = [CLAIMS[0]]
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("mutually exclusive G1 layers" in error for error in result["errors"]))

    def test_g2_cannot_collapse_self_decay_and_sustained_source(self):
        audit = valid_audit()
        audit["g2_dynamics_separation"]["sustained_external_source_layer_separate"] = False
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")

    def test_g3_zero_hit_requires_explicit_reason(self):
        audit = valid_audit()
        audit["g3_structural_slots"]["f"]["zero_hit_reason"] = ""
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")

    def test_g4_forbids_terminal_not_counted_rows(self):
        audit = valid_audit()
        audit["g4_seat_accounting"]["terminal_not_counted_rows"] = ["Candidate C"]
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")

    def test_g5_downgrade_requires_full_proof(self):
        audit = valid_audit()
        audit["g5_downgrade_proofs"]["rows"][0]["reentry_condition"] = ""
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")

    def test_g6_capacity_overflow_blocks_without_truncation(self):
        audit = valid_audit()
        audit["g6_capacity_declaration"]["declared_capacity"] = 2
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("exceeds declared capacity" in error for error in result["errors"]))

    def test_g3_filled_slot_must_match_exact_candidate_structure_reference(self):
        audit = valid_audit()
        audit["g3_structural_slots"]["b"]["structure_source_ref"] = "L0://wrong-structure"
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("exact replayable structure credential" in error for error in result["errors"]))

    def test_g4_requires_exact_row_accounting_not_a_boolean_only(self):
        audit = valid_audit()
        audit["g4_seat_accounting"]["accounted_candidate_claims"].pop()
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("enumerate every actual candidate claim exactly once" in error for error in result["errors"]))

    def test_g7_self_check_event_must_precede_candidate_release(self):
        audit = valid_audit()
        audit["g7_self_check"]["self_check_sequence"] = 2
        audit["g7_self_check"]["candidate_release_sequence"] = 2
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("strictly earlier" in error for error in result["errors"]))

    def test_g8_credential_must_match_exact_source_type_and_reference(self):
        audit = valid_audit()
        audit["g8_row_credentials"]["rows"][0]["credential_ref"] = "L0://wrong-source"
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("exact replayable source reference" in error for error in result["errors"]))

    def test_g8_every_candidate_requires_replayable_credential(self):
        audit = valid_audit()
        audit["g8_row_credentials"]["rows"].pop()
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")

    def test_g7_self_check_cannot_claim_success_when_a_gate_is_missing(self):
        audit = valid_audit()
        audit["g7_self_check"]["g3_b_f_and_zero_hit"] = False
        result = validate_candidate_generation_audit(
            case_id="CASE-AUDIT", candidate_rows=candidate_rows(), audit=audit
        )
        self.assertEqual(result["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
