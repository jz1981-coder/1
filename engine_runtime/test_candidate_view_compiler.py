"""Tests for L0-aligned Engine candidate-view compilation."""
import tempfile
import unittest
from pathlib import Path

from engine_runtime.candidate_view_compiler import compile_engine_candidate_view
from engine_runtime.mechanism_registry import EngineMechanismRegistry


def fact_registry():
    return [
        {"fact_id": "SYM-1", "epistemic_status": "observed",
         "statement": "The equipment fails to start intermittently."},
        {"fact_id": "F1", "epistemic_status": "observed",
         "statement": "Control supply voltage falls during the failed-start window."},
        {"fact_id": "F2", "epistemic_status": "inferred",
         "statement": "The disturbance is upstream of the load terminal."},
        {"fact_id": "UNK", "epistemic_status": "unknown",
         "statement": "The condition of the intermediate connector is not known."},
        {"fact_id": "PRIOR-1", "epistemic_status": "inferred",
         "fact_type": "frequency_prior", "statement": "Reviewed prior evidence for the control-feed failure family."},
        *[
            {"fact_id": "fixture://chain-screen/" + chain, "epistemic_status": "observed",
             "fact_type": "test_fixture", "statement": "Synthetic test-only chain trigger screen."}
            for chain in ("signal_chain", "power_chain", "fluid_chain", "enable_chain", "mechanical_chain")
        ],
        {"fact_id": "fixture://branch-screen", "epistemic_status": "observed",
         "fact_type": "test_fixture", "statement": "Synthetic test-only parallel branch screen."},
    ]


def mechanism_payload(claim, mode, fact_id):
    return {
        "semantic_claim": claim, "failure_mode": mode,
        "physical_process": "The voltage drop propagates across the identified control path.",
        "necessary_conditions": ["The path is loaded during the failed-start window."],
        "falsification_axes": ["Voltage drop across the identified boundary under the same load."],
        "source_fact_ids": [fact_id],
    }


def decision(decision_id):
    return {
        "owner": "Engine", "review_status": "approved",
        "review_scope": "mechanism_identity_and_physical_claim",
        "decision_id": decision_id, "review_ref": "review://" + decision_id,
    }


def score(case_id, decision_id, value=0.4, tested="untested"):
    return {
        "owner": "Engine", "review_status": "approved", "case_id": case_id,
        "decision_id": decision_id, "review_ref": "score-review://" + decision_id,
        "confidence_value": value, "evidence_state": tested,
        "basis": {
            "morphology_hook": {"rationale": "The symptom shape matches this physical path.", "source_refs": ["SYM-1"]},
            "mechanism_similarity": {"rationale": "The registered physical chain matches the observed boundary.", "source_refs": ["F1"]},
            "prior_strength": {"rationale": "The prior is independently reviewed and case-scoped.", "source_refs": ["PRIOR-1"]},
        },
    }


def candidate(mid, claim, decision_id, value=0.4, fact_id="F1", g1_layer=None):
    return {
        "explanation_claim": claim,
        **({"l0_g1_layer": g1_layer} if g1_layer else {}),
        "composition_type": "single_mechanism",
        "mechanism_ids": [mid],
        "covered_symptom_fact_ids": ["SYM-1"],
        "source_credential": {
            "kind": "structure", "position_class": "连接界面",
            "position_subclass": "3a 端子/压接", "source_ref": "L0-structure://control-feed",
        },
        "score_decision": score("CASE-1", decision_id, value),
    }


def _test_structure_coverage_ledger(case_id, run_id, candidate_rows=None):
    from engine_runtime.structure_asset_taxonomy import POSITION_CLASSES, FIVE_CHAINS, FOUR_SEGMENTS
    rows = candidate_rows or []
    hold_rows = []
    positions = {}
    chains = {}
    def add_hold(hold_id, coordinate):
        hold_rows.append({
            "hold_id": hold_id, "coordinate": coordinate,
            "reason": "Synthetic test fixture retains this unlocalized coordinate.",
            "source_ref": "fixture://structure/" + coordinate,
            "survival_predicate": "A same-state compatible observation keeps this branch alive.",
            "death_predicate": "A contradictory same-state observation falsifies this branch.",
            "chain_effect": "Reconcile linked downstream segments if confirmed.",
            "abandon_predicate": "Abandon if verified topology proves the coordinate absent.",
        })
    position_claims = {position: [] for position in POSITION_CLASSES}
    chain_claims = {chain: {segment: [] for segment in FOUR_SEGMENTS} for chain in FIVE_CHAINS}
    for row in rows:
        credential = row.get("source_credential", {}) if isinstance(row, dict) else {}
        claim = row.get("explanation_claim") if isinstance(row, dict) else None
        if not isinstance(credential, dict) or credential.get("kind") != "structure":
            continue
        position = credential.get("position_class")
        if position in position_claims:
            position_claims[position].append(claim)
        coordinate = credential.get("five_chain_segment")
        if isinstance(coordinate, str) and ":" in coordinate:
            chain, segment = coordinate.split(":", 1)
            if chain in chain_claims and segment in chain_claims[chain]:
                chain_claims[chain][segment].append(claim)
    for index, position in enumerate(POSITION_CLASSES):
        hold_id = "HOLD-P-" + str(index)
        add_hold(hold_id, position)
        if position_claims[position]:
            positions[position] = {
                "status": "candidate", "candidate_claims": position_claims[position],
                "source_refs": ["fixture://position/" + position],
            }
        else:
            positions[position] = {
                "status": "pending", "reason": "Synthetic fixture: unresolved position is explicitly retained.",
                "hold_row_ids": [hold_id],
            }
    for chain in FIVE_CHAINS:
        segments = {}
        for segment in FOUR_SEGMENTS:
            hold_id = "HOLD-" + chain + "-" + segment
            add_hold(hold_id, chain + ":" + segment)
            if chain_claims[chain][segment]:
                segments[segment] = {
                    "status": "candidate", "candidate_claims": chain_claims[chain][segment],
                    "source_refs": ["fixture://" + chain + "/" + segment],
                }
            else:
                segments[segment] = {
                    "status": "pending", "reason": "Synthetic fixture: unresolved chain segment is retained.",
                    "hold_row_ids": [hold_id],
                }
        # F1 is an observed control-supply voltage fact and independently screens
        # the power chain positive; all other unhit chains remain unresolved.
        if any(chain_claims[chain].values()) or chain == "power_chain":
            basis = ["F1"] if chain == "power_chain" else ["SYM-1"]
            chains[chain] = {"trigger_status": "triggered", "basis_fact_ids": basis, "segments": segments}
        else:
            chains[chain] = {
                "trigger_status": "unknown",
                "reason": "Synthetic fixture has no positive match; absence is not proven.",
                "basis_fact_ids": ["SYM-1"], "segments": segments,
            }
    return {
        "schema": "l0_structure_coverage_v1", "owner": "Engine",
        "case_id": case_id, "run_id": run_id,
        "positions": positions, "chains": chains, "hold_rows": hold_rows,
        "parallel_branch_gate": {
            "trigger_status": "unknown",
            "reason": "Synthetic fixture has no positive match; absence is not proven.",
            "basis_fact_ids": ["SYM-1"],
            "branches": [],
        },
    }


def generation_audit(case_id, candidates, capacity, decision_id):
    claims = [row["explanation_claim"] for row in candidates]
    credential_rows = []
    for row in candidates:
        source_credential = row["source_credential"]
        source = source_credential.get("source_ref") or source_credential.get("fact_id") or "fixture://invalid-credential"
        credential_kind = {
            "structure": "alpha_structure",
            "retrieval": "beta_retrieval",
            "field_fact": "gamma_field_fact",
        }.get(source_credential.get("kind"), "alpha_structure")
        credential_rows.append({
            "candidate_claim": row["explanation_claim"],
            "credential_kind": credential_kind,
            "credential_ref": source,
        })
    structure_candidate = next(
        (row for row in candidates if row["source_credential"].get("kind") == "structure"), None
    )
    g3_b = (
        {"status": "filled", "candidate_claim": structure_candidate["explanation_claim"],
         "structure_source_ref": structure_candidate["source_credential"]["source_ref"]}
        if structure_candidate else
        {"status": "zero_hit", "zero_hit_reason": "No structure credential in this synthetic fixture."}
    )
    return {
        "owner": "Engine", "case_id": case_id,
        "structure_coverage_ledger": _test_structure_coverage_ledger(case_id, "RUN-1", candidates),
        "g1_three_layer_coverage": {
            layer: [row["explanation_claim"] for row in candidates if row.get("l0_g1_layer") == layer]
            for layer in ("unit_self_driven", "external_sustained_source", "display_measurement_distortion")
        },
        "g2_dynamics_separation": {
            "self_decay_layer_separate": True,
            "sustained_external_source_layer_separate": True,
            "display_measurement_distortion_not_displacing_g1": True,
        },
        "g3_structural_slots": {
            "b": g3_b,
            "f": {"status": "zero_hit", "zero_hit_reason": "No matching structure asset in this synthetic fixture."},
        },
        "g4_seat_accounting": {
            "all_legal_rows_entered_main_area_accounting": True,
            "accounted_candidate_claims": claims,
            "terminal_not_counted_rows": [],
        },
        "g5_downgrade_proofs": {"status": "no_downgrades", "reason": "Synthetic fixture has no downgraded rows."},
        "g6_capacity_declaration": {
            "owner": "Engine", "case_id": case_id, "declared_capacity": capacity,
            "decision_id": decision_id, "declared_before_generation_ref": "ledger://pre-generation/" + decision_id,
        },
        "g7_self_check": {
            "performed_before_candidate_release": True,
            "self_check_event_ref": "ledger://self-check/" + decision_id,
            "candidate_release_event_ref": "ledger://candidate-release/" + decision_id,
            "self_check_sequence": 1, "candidate_release_sequence": 2,
            "g1": True, "g2": True, "g3_b_f_and_zero_hit": True,
            "g4": True, "g5": True, "g6": True, "g8": True,
        },
        "g8_row_credentials": {"rows": credential_rows},
    }


class CandidateViewCompilerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registry = EngineMechanismRegistry(Path(self.tmp.name) / "engine.sqlite3")
        self.facts = fact_registry()
        self.mechanisms = []
        for i, (claim, mode, fact_id) in enumerate((
            ("The control feed loses voltage before the coil terminal.", "control feed interruption", "F1"),
            ("The return path develops high resistance under load.", "high-resistance return connection", "F2"),
            ("The displayed voltage is sustained by an external source after the unit stops.", "external display sustainment", "F1"),
        ), start=1):
            created = self.registry.register_new(
                case_id="CASE-1", run_id="RUN-1", decision=decision(f"REG-{i}"),
                payload=mechanism_payload(claim, mode, fact_id), fact_registry=self.facts,
            )
            self.registry.transition_status(
                registration_id=created["registration_id"], new_status="active",
                decision={
                    "owner": "Engine", "review_status": "approved",
                    "review_scope": "mechanism_identity_and_physical_claim",
                    "decision_id": f"ACT-{i}", "review_ref": f"review://ACT-{i}",
                },
            )
            self.mechanisms.append(created["mechanism_id"])

    def tearDown(self):
        self.tmp.cleanup()

    def compile(self, candidates=None):
        if candidates is None:
            candidates = [
                candidate(self.mechanisms[0], "Candidate A: control-feed interruption", "SCORE-1", 0.42, "F1"),
                candidate(self.mechanisms[1], "Candidate B: high-resistance return", "SCORE-2", 0.31, "F2"),
                candidate(self.mechanisms[2], "Candidate C: external display sustainment", "SCORE-3", 0.10, "F1"),
            ]
        else:
            candidates = list(candidates)
            while len(candidates) < 3:
                index = len(candidates)
                candidates.append(candidate(
                    self.mechanisms[index], "Fixture candidate " + str(index + 1) + ": G1 coverage",
                    "SCORE-FIXTURE-" + str(index + 1), 0.10, "F1"
                ))
        layers = ("unit_self_driven", "external_sustained_source", "display_measurement_distortion")
        for index, row in enumerate(candidates):
            row.setdefault("l0_g1_layer", layers[index % 3])
        return compile_engine_candidate_view(
            case_id="CASE-1", run_id="RUN-1",
            required_symptom_fact_ids=["SYM-1"], fact_registry=self.facts,
            mechanism_registry=self.registry, candidate_hypotheses=candidates,
            capacity_declaration={
                "owner": "Engine", "case_id": "CASE-1", "main_area_capacity": 10,
                "decision_id": "CAPACITY-CASE-1", "review_ref": "capacity://CASE-1",
            },
            generation_audit=generation_audit("CASE-1", candidates, 10, "CAPACITY-CASE-1"),
        )

    def test_missing_g1_to_g8_generation_audit_blocks_candidate_compilation(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-A"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-B"),
        ]
        result = compile_engine_candidate_view(
            case_id="CASE-1", run_id="RUN-1",
            required_symptom_fact_ids=["SYM-1"], fact_registry=self.facts,
            mechanism_registry=self.registry, candidate_hypotheses=rows,
            capacity_declaration={
                "owner": "Engine", "case_id": "CASE-1", "main_area_capacity": 10,
                "decision_id": "CAPACITY-NO-AUDIT", "review_ref": "capacity://no-audit",
            },
            generation_audit={},
        )
        self.assertEqual(result["status"], "blocked_candidate_generation_audit")
        self.assertTrue(any("Engine-owned case-bound" in error for error in result["errors"]))

    def test_compiles_case_scoped_rows_with_registry_identity_and_sigma(self):
        result = self.compile()
        self.assertEqual(result["status"], "compiled", result)
        views = result["candidate_views"]
        self.assertEqual(views["candidate_count"], 3)
        self.assertAlmostEqual(views["sigma"], 0.83)
        self.assertEqual([row["row_no"] for row in views["rows"]], [1, 2, 3])
        self.assertEqual(
            [row["confidence_value"] for row in views["rows"]], [0.42, 0.31, 0.10]
        )
        self.assertTrue(all(row["score_owner"] == "candidate_hypothesis" for row in views["rows"]))
        self.assertTrue(all(row["score_inherited"] is False for row in views["rows"]))
        self.assertTrue(all(row["view_row_id"].startswith("VROW-") for row in views["rows"]))
        identity_by_id = {
            row["mechanism_id"]: row for row in result["mechanism_identity_snapshots"]
        }
        first_member = views["rows"][0]["member_registrations"][0]
        self.assertEqual(
            first_member["registration_id"],
            identity_by_id[first_member["mechanism_id"]]["registration_id"],
        )

    def test_each_new_snapshot_gets_fresh_row_ids(self):
        first = self.compile()
        second = compile_engine_candidate_view(
            case_id="CASE-1", run_id="RUN-1",
            required_symptom_fact_ids=["SYM-1"], fact_registry=self.facts,
            mechanism_registry=self.registry, candidate_hypotheses=[
                candidate(self.mechanisms[0], "Candidate A: control-feed interruption", "SCORE-3", 0.42, "F1", "unit_self_driven"),
                candidate(self.mechanisms[1], "Candidate B: high-resistance return", "SCORE-4", 0.31, "F2", "external_sustained_source"),
                candidate(self.mechanisms[2], "Candidate C: external display sustainment", "SCORE-5", 0.10, "F1", "display_measurement_distortion"),
            ], capacity_declaration={
                "owner": "Engine", "case_id": "CASE-1", "main_area_capacity": 10,
                "decision_id": "CAPACITY-CASE-1-R2", "review_ref": "capacity://CASE-1/R2",
            }, generation_audit=generation_audit("CASE-1", [
                candidate(self.mechanisms[0], "Candidate A: control-feed interruption", "SCORE-3", 0.42, "F1", "unit_self_driven"),
                candidate(self.mechanisms[1], "Candidate B: high-resistance return", "SCORE-4", 0.31, "F2", "external_sustained_source"),
                candidate(self.mechanisms[2], "Candidate C: external display sustainment", "SCORE-5", 0.10, "F1", "display_measurement_distortion"),
            ], 10, "CAPACITY-CASE-1-R2"), previous_snapshot_id=first["candidate_views"]["snapshot_id"],
        )
        self.assertEqual(second["status"], "compiled", second)
        first_ids = {row["view_row_id"] for row in first["candidate_views"]["rows"]}
        second_ids = {row["view_row_id"] for row in second["candidate_views"]["rows"]}
        self.assertFalse(first_ids.intersection(second_ids))
        self.assertEqual(second["candidate_views"]["previous_snapshot_id"], first["candidate_views"]["snapshot_id"])

    def test_unreviewed_or_cross_case_score_blocks(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        rows[0]["score_decision"]["review_status"] = "pending"
        self.assertEqual(self.compile(rows)["status"], "blocked")
        rows[0]["score_decision"] = score("OTHER-CASE", "SCORE-X")
        self.assertEqual(self.compile(rows)["status"], "blocked")

    def test_untested_score_over_half_is_blocked(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1", 0.7),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2", 0.3),
        ]
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("cannot exceed 0.5" in error for error in result["errors"]))

    def test_missing_score_dimension_blocks_without_estimation(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        rows[0]["score_decision"]["basis"].pop("prior_strength")
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("prior_strength" in error for error in result["errors"]))

    def test_score_basis_cannot_reference_unregistered_or_unknown_sources(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        rows[0]["score_decision"]["basis"]["prior_strength"]["source_refs"] = ["UNREGISTERED-PRIOR"]
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("not present in the Engine fact registry" in error for error in result["errors"]))

        rows[0]["score_decision"]["basis"]["prior_strength"]["source_refs"] = ["UNK"]
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("cannot cite unknown fact" in error for error in result["errors"]))

    def test_missing_observed_symptom_fact_blocks(self):
        result = compile_engine_candidate_view(
            case_id="CASE-1", run_id="RUN-1",
            required_symptom_fact_ids=["UNK"], fact_registry=self.facts,
            mechanism_registry=self.registry,
            candidate_hypotheses=[
                candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
                candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
            ],
            capacity_declaration={
                "owner": "Engine", "case_id": "CASE-1", "main_area_capacity": 10,
                "decision_id": "CAPACITY-UNKNOWN-FACT", "review_ref": "capacity://unknown-fact",
            },
            generation_audit={},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("Engine-observed" in error for error in result["errors"]))

    def test_invented_position_class_and_subclass_block_candidate_creation(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-A"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-B"),
            candidate(self.mechanisms[2], "Candidate C", "SCORE-C"),
        ]
        rows[0]["source_credential"]["position_class"] = "电气侧"
        rows[0]["source_credential"]["position_subclass"] = "控制回路"
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("nine L0 closed classes" in error for error in result["errors"]))

    def test_g8_retrieval_credential_requires_complete_provenance(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        rows[0]["source_credential"] = {
            "kind": "retrieval", "retrieval_zone": "zone-1",
            "query_text": "control feed connection failure",
            "source_grade": "S2", "source_ref": "source://case-library/entry-1",
        }
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("retrieval time" in error for error in result["errors"]))

    def test_field_fact_cannot_create_a_new_candidate(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        rows[0]["source_credential"] = {
            "kind": "field_fact", "fact_id": "F1", "round_id": "R1",
        }
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("cannot create a new candidate row" in error for error in result["errors"]))

    def test_six_candidates_are_not_rejected_by_a_hardcoded_five_row_compiler_limit(self):
        rows = [
            candidate(self.mechanisms[0], f"Candidate {i}", f"SCORE-{i}", 0.2)
            for i in range(6)
        ]
        result = self.compile(rows)
        self.assertEqual(result["status"], "compiled", result)
        self.assertEqual(result["candidate_views"]["candidate_count"], 6)
        self.assertEqual(result["candidate_views"]["s6_capacity_state"],
                         "original_rule_undefined_for_this_combination")

    def test_capacity_is_declared_per_case_and_never_silently_truncated(self):
        rows = [
            candidate(self.mechanisms[0], f"Candidate {i}", f"SCORE-{i}", 0.2)
            for i in range(3)
        ]
        result = compile_engine_candidate_view(
            case_id="CASE-1", run_id="RUN-1",
            required_symptom_fact_ids=["SYM-1"], fact_registry=self.facts,
            mechanism_registry=self.registry, candidate_hypotheses=rows,
            capacity_declaration={
                "owner": "Engine", "case_id": "CASE-1", "main_area_capacity": 2,
                "decision_id": "CAPACITY-LOW", "review_ref": "capacity://low",
            },
            generation_audit={},
        )
        self.assertEqual(result["status"], "capacity_declaration_exceeded")
        self.assertEqual(result["candidate_count"], 3)
        self.assertEqual(result["declared_main_area_capacity"], 2)
        self.assertTrue(any("no candidate was dropped" in error for error in result["errors"]))

    def test_missing_or_cross_case_capacity_declaration_blocks(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        result = compile_engine_candidate_view(
            case_id="CASE-1", run_id="RUN-1",
            required_symptom_fact_ids=["SYM-1"], fact_registry=self.facts,
            mechanism_registry=self.registry, candidate_hypotheses=rows,
            capacity_declaration={
                "owner": "Engine", "case_id": "OTHER", "main_area_capacity": 10,
                "decision_id": "CAPACITY-WRONG", "review_ref": "capacity://wrong",
            },
            generation_audit={},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("capacity declaration" in error for error in result["errors"]))

    def test_jointly_required_needs_connected_and_independently_falsifiable_members(self):
        rows = [{
            "explanation_claim": "The combined feed and return path faults are jointly required.",
            "composition_type": "jointly_required",
            "mechanism_ids": self.mechanisms[:2],
            "covered_symptom_fact_ids": ["SYM-1"],
            "source_credential": {
                "kind": "structure", "five_chain_segment": "signal_chain:source_end",
                "source_ref": "L0-structure://control-path",
            },
            "score_decision": score("CASE-1", "SCORE-JOINT", 0.45),
            "member_claims": {
                self.mechanisms[0]: {
                    "causal_role": "feed-side voltage loss",
                    "necessity_basis_ref": "F1",
                    "falsification_axis_ref": "Voltage drop across the identified boundary under the same load.",
                },
                self.mechanisms[1]: {
                    "causal_role": "return-side voltage loss",
                    "necessity_basis_ref": "F2",
                    "falsification_axis_ref": "Voltage drop across the identified boundary under the same load.",
                },
            },
            "joint_explanation": {
                "joint_relation": "AND", "explanation": "Both independent path failures are necessary for this complete symptom explanation.",
                "full_symptom_coverage": True, "every_member_necessary": True,
                "independently_falsifiable": True, "alternatives_separated": True,
                "not_multisite_same_mechanism": True, "covered_symptom_fact_ids": ["SYM-1"],
                "causal_links": [{
                    "from_mechanism_id": self.mechanisms[0],
                    "to_mechanism_id": self.mechanisms[1],
                    "causal_basis_ref": "F1",
                }],
            },
        }]
        result = self.compile(rows)
        self.assertEqual(result["status"], "compiled", result)
        members = result["candidate_views"]["rows"][0]["member_registrations"]
        self.assertTrue(all("causal_role" in member for member in members))

    def test_jointly_required_rejects_same_mechanism_multisite_shortcut(self):
        rows = [{
            "explanation_claim": "Two measurement sites on one mechanism explain the symptom.",
            "composition_type": "jointly_required",
            "mechanism_ids": [self.mechanisms[0]],
            "covered_symptom_fact_ids": ["SYM-1"],
            "source_credential": {
                "kind": "structure", "direction_card_id": "DIRECTION-01",
                "source_ref": "L0-structure://direction-01",
            },
            "score_decision": score("CASE-1", "SCORE-MULTI"),
        }]
        result = self.compile(rows)
        self.assertEqual(result["status"], "blocked")

    def test_answer_bearing_candidate_payload_is_rejected(self):
        rows = [
            candidate(self.mechanisms[0], "Candidate A", "SCORE-1"),
            candidate(self.mechanisms[1], "Candidate B", "SCORE-2"),
        ]
        rows[0]["answer_key"] = "hidden"
        self.assertEqual(self.compile(rows)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
