import copy
import unittest

from engine_runtime.structure_asset_taxonomy import POSITION_CLASSES, FIVE_CHAINS, FOUR_SEGMENTS
from engine_runtime.structure_coverage_ledger import validate_structure_coverage_ledger, screen_structure_triggers, _iter_fact_references


def valid_ledger():
    hold_rows = []
    positions = {}
    for index, position in enumerate(POSITION_CLASSES):
        hold_id = "HP-" + str(index)
        hold_rows.append({
            "hold_id": hold_id, "coordinate": position,
            "reason": "Position is not localized in this fixture.",
            "source_ref": "fixture://position/" + position,
            "survival_predicate": "A compatible same-state observation keeps this branch alive.",
            "death_predicate": "A contradictory observation falsifies this branch.",
            "chain_effect": "If confirmed, trace its linked downstream segment.",
            "abandon_predicate": "Abandon if the verified structure proves this position absent.",
        })
        positions[position] = {
            "status": "pending", "reason": "The case input does not localize this position.",
            "hold_row_ids": [hold_id],
        }
    chains = {
        chain: {
            "trigger_status": "not_indicated",
            "reason": "No chain-carrier trigger is present in this fixture.",
            "basis_fact_ids": ["fixture://chain-screen/" + chain],
        }
        for chain in FIVE_CHAINS
    }
    return {
        "schema": "l0_structure_coverage_v1",
        "owner": "Engine", "case_id": "CASE-1", "run_id": "RUN-1",
        "positions": positions, "chains": chains, "hold_rows": hold_rows,
        "parallel_branch_gate": {
            "trigger_status": "not_triggered",
            "reason": "No L0 parallel-branch trigger is present in this fixture.",
            "basis_fact_ids": ["fixture://branch-screen"], "branches": [],
        },
    }


class StructureCoverageLedgerTests(unittest.TestCase):
    def validate(self, ledger, rows=None):
        return validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1",
            candidate_rows=rows or [], ledger=ledger,
        )

    def test_complete_nine_position_and_explicit_chain_screen_is_accepted(self):
        result = self.validate(valid_ledger())
        self.assertEqual(result["status"], "structurally_complete", result)
        self.assertEqual(result["positions_covered"], 9)
        self.assertEqual(result["chain_types_accounted"], 5)


    def fact_registry(self):
        from engine_runtime.structure_asset_taxonomy import FIVE_CHAINS
        rows = [
            {"fact_id": "fixture://chain-screen/" + chain, "epistemic_status": "observed",
             "case_id": "CASE-1", "run_id": "RUN-1"}
            for chain in FIVE_CHAINS
        ]
        rows.append({"fact_id": "fixture://branch-screen", "epistemic_status": "observed",
                     "case_id": "CASE-1", "run_id": "RUN-1"})
        return rows

    def test_phase113_rejects_fact_reference_absent_from_current_registry(self):
        ledger = valid_ledger()
        ledger["chains"]["power_chain"]["basis_fact_ids"] = ["F-DOES-NOT-EXIST"]
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=self.fact_registry(),
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("absent from the current Engine fact registry" in error for error in result["errors"]))

    def test_phase113_requires_observed_fact_for_chain_trigger_screen(self):
        ledger = valid_ledger()
        facts = self.fact_registry()
        facts[0]["epistemic_status"] = "inferred"
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("requires Engine-observed evidence" in error for error in result["errors"]))

    def test_phase113_rejects_fact_from_another_case_or_run(self):
        ledger = valid_ledger()
        facts = self.fact_registry()
        facts[0]["case_id"] = "OTHER-CASE"
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("different case/run" in error for error in result["errors"]))

    def test_phase113_rejects_pending_evidence_as_an_accepted_fact(self):
        ledger = valid_ledger()
        facts = self.fact_registry()
        facts[0]["epistemic_status"] = "pending_review"
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("not an accepted observed/inferred Engine fact" in error for error in result["errors"]))


    def test_phase115_topology_and_branch_judgment_fact_fields_require_observed_evidence(self):
        references = list(_iter_fact_references({
            "topology_inventory": {
                "inventory_fact_ids": ["F-INVENTORY"],
                "nodes": [{"observed_fact_ids": ["F-NODE"]}],
                "edges": [{"observed_fact_ids": ["F-EDGE"]}],
            },
            "branches": [{
                "basis_fact_ids": ["F-BRANCH"],
                "action_engagement_fact_ids": ["F-ACTION"],
                "explanation_fact_ids": ["F-EXPLANATION"],
            }],
        }))
        observed_requirements = {fact_id: observed_only for _, fact_id, observed_only in references}
        self.assertEqual(observed_requirements, {
            "F-INVENTORY": True, "F-NODE": True, "F-EDGE": True,
            "F-BRANCH": True, "F-ACTION": True, "F-EXPLANATION": True,
        })

    def test_phase114_positive_power_chain_screen_comes_from_observed_facts_not_fixture_or_inference(self):
        facts = [
            {"fact_id": "OBS-POWER", "epistemic_status": "observed",
             "statement": "Control supply voltage falls during failed start."},
            {"fact_id": "INF-FLUID", "epistemic_status": "inferred",
             "statement": "Hydraulic pressure may be low."},
            {"fact_id": "FIXTURE", "epistemic_status": "observed",
             "fact_type": "test_fixture", "statement": "Synthetic breaker trip power chain."},
        ]
        result = screen_structure_triggers(facts, symptom_fact_ids=["OBS-POWER"])
        self.assertEqual(result["chain_screen"]["power_chain"]["status"], "triggered")
        self.assertEqual(result["chain_screen"]["power_chain"]["fact_ids"], ["OBS-POWER"])
        self.assertEqual(result["chain_screen"]["fluid_chain"]["status"], "unknown")
        self.assertNotIn("FIXTURE", result["screened_observed_fact_ids"])
        self.assertFalse(result["negative_inference_permitted"])

    def test_phase114_l0_sg5_signature_requires_connection_medium_and_body_positions_retained(self):
        facts = [{
            "fact_id": "SYM-INTERMITTENT", "epistemic_status": "observed",
            "fact_type": "symptom", "statement": "Equipment fails intermittently.",
        }]
        result = screen_structure_triggers(facts, symptom_fact_ids=["SYM-INTERMITTENT"])
        self.assertIn("S-G5", result["signature_screen"])
        ledger = valid_ledger()
        ledger["positions"]["连接界面"] = {
            "status": "not_applicable", "reason": "No connector is thought to be involved.",
            "observed_exclusion_fact_ids": ["SYM-INTERMITTENT"],
        }
        audit = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts, symptom_fact_ids=["SYM-INTERMITTENT"],
        )
        self.assertEqual(audit["status"], "blocked")
        self.assertTrue(any("S-G5 symptom signature requires position 连接界面" in e for e in audit["errors"]))

    def test_phase114_parallel_branch_trip_signature_is_positive_and_fact_bound(self):
        facts = [{
            "fact_id": "OBS-TRIP", "epistemic_status": "observed",
            "statement": "Pressing the start button trips the 6A breaker instantly.",
        }]
        result = screen_structure_triggers(facts)
        self.assertEqual(result["parallel_branch_screen"]["status"], "triggered")
        self.assertEqual(result["parallel_branch_screen"]["fact_ids"], ["OBS-TRIP"])

    def test_phase114_no_positive_match_is_unresolved_not_proven_absent(self):
        facts = [{
            "fact_id": "SYM-1", "epistemic_status": "observed",
            "fact_type": "symptom", "statement": "Machine performance is abnormal.",
        }]
        result = screen_structure_triggers(facts, symptom_fact_ids=["SYM-1"])
        self.assertEqual(result["chain_screen"]["signal_chain"]["status"], "unknown")
        self.assertEqual(result["parallel_branch_screen"]["status"], "unknown")
        self.assertFalse(result["negative_inference_permitted"])


    def test_phase114_observed_power_and_breaker_facts_override_negative_ledger_declarations(self):
        facts = [{
            "fact_id": "OBS-TRIP", "epistemic_status": "observed",
            "statement": "Pressing start trips the 6A breaker instantly.",
        }]
        ledger = valid_ledger()
        for chain in FIVE_CHAINS:
            ledger["chains"][chain]["basis_fact_ids"] = ["OBS-TRIP"]
        ledger["parallel_branch_gate"]["basis_fact_ids"] = ["OBS-TRIP"]
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("observed facts trigger the parallel-branch STOP gate" in e for e in result["errors"]))
        self.assertTrue(any("observed facts trigger power_chain" in e for e in result["errors"]))

    def test_phase114_no_positive_match_cannot_be_recorded_as_proven_not_indicated(self):
        facts = [{
            "fact_id": "OBS-GENERAL", "epistemic_status": "observed",
            "statement": "Machine performance is abnormal.",
        }]
        ledger = valid_ledger()
        for chain in FIVE_CHAINS:
            ledger["chains"][chain]["basis_fact_ids"] = ["OBS-GENERAL"]
        ledger["parallel_branch_gate"]["basis_fact_ids"] = ["OBS-GENERAL"]
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("no positive signal_chain match is not proof of absence" in e for e in result["errors"]))
        self.assertTrue(any("no positive parallel-branch match is not proof of absence" in e for e in result["errors"]))

    def test_missing_position_class_blocks(self):
        ledger = valid_ledger()
        ledger["positions"].pop("调整量")
        result = self.validate(ledger)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("exactly all nine" in error for error in result["errors"]))

    def test_pending_position_requires_a_falsifiable_hold_row(self):
        ledger = valid_ledger()
        ledger["positions"]["动力源"]["hold_row_ids"] = []
        result = self.validate(ledger)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("pending disposition requires linked falsifiable hold rows" in error for error in result["errors"]))

    def test_triggered_chain_requires_all_four_segments(self):
        ledger = valid_ledger()
        ledger["chains"]["power_chain"] = {
            "trigger_status": "triggered",
            "basis_fact_ids": ["fixture://chain-screen/power_chain"],
            "segments": {
                "source_end": {"status": "pending", "reason": "Supply source is not localized.",
                               "hold_row_ids": ["HC-1"]},
                "middle_segment": {"status": "pending", "reason": "Intermediate path is not localized.",
                                   "hold_row_ids": ["HC-2"]},
                "receiving_end": {"status": "pending", "reason": "Receiving boundary is not localized.",
                                  "hold_row_ids": ["HC-3"]},
            },
        }
        for i, segment in enumerate(FOUR_SEGMENTS[:3], start=1):
            ledger["hold_rows"].append({
                "hold_id": "HC-" + str(i), "coordinate": "power_chain:" + segment,
                "reason": "Unknown chain segment.", "source_ref": "fixture://power/" + segment,
                "survival_predicate": "Compatible observation keeps it alive.",
                "death_predicate": "Contradictory observation falsifies it.",
                "chain_effect": "Trace downstream if confirmed.",
                "abandon_predicate": "Abandon if verified topology excludes it.",
            })
        result = self.validate(ledger)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("all four L0 segments" in error for error in result["errors"]))

    def test_candidate_alpha_position_must_match_ledger(self):
        ledger = valid_ledger()
        rows = [{
            "explanation_claim": "Candidate at connection interface",
            "source_credential": {"kind": "structure", "position_class": "连接界面",
                                  "position_subclass": "3a 端子/压接",
                                  "source_ref": "fixture://alpha/connection"},
        }]
        result = self.validate(ledger, rows)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("alpha position coordinate absent" in error for error in result["errors"]))

    def test_triggered_parallel_branch_must_become_candidate_or_be_excluded(self):
        ledger = valid_ledger()
        ledger["parallel_branch_gate"] = {
            "trigger_status": "triggered", "protected_device": "QF1",
            "triggering_action": "pressing the start control",
            "basis_fact_ids": ["fixture://branch-screen"],
            "enumerated_count": 1, "reconciled_count": 1,
            "qualifying_candidate_count": 1,
            "topology_inventory": {
                "inventory_id": "INV-1", "inventory_status": "complete",
                "source_ref": "fixture://panel-trace", "scope_statement": "All QF1 outgoing loads.",
                "completeness_basis": "All lower-terminal conductors traced in this synthetic fixture.",
                "protected_device_node_id": "QF1", "inventory_fact_ids": ["F-branch-1"],
                "nodes": [
                    {"node_id": "QF1", "node_type": "protected_device", "name": "QF1",
                     "observed_fact_ids": ["F-branch-1"]},
                    {"node_id": "LOAD1", "node_type": "load", "name": "Clutch rectifier",
                     "observed_fact_ids": ["F-branch-1"]},
                ],
                "edges": [{"edge_id": "E1", "from_node_id": "QF1", "to_node_id": "LOAD1",
                           "relation": "feeds", "observed_fact_ids": ["F-branch-1"]}],
            },
            "branches": [{
                "branch_id": "BR-1", "branch_name": "feed clutch rectifier branch",
                "load_node_id": "LOAD1", "path_node_ids": ["QF1", "LOAD1"], "path_edge_ids": ["E1"],
                "action_engagement": "yes", "action_engagement_fact_ids": ["F-branch-1"],
                "explains_all_symptoms": "yes", "explanation_fact_ids": ["F-branch-1"],
                "basis_fact_ids": ["F-branch-1"], "reconciled": True,
            }],
        }
        result = self.validate(ledger, [{"explanation_claim": "Candidate A"}])
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("must become a main-area candidate row" in error for error in result["errors"]))

        ledger["parallel_branch_gate"]["branches"][0]["candidate_claim"] = "Candidate A"
        # With an active source screen, a lexical miss is unresolved, not not_indicated.
        for chain in FIVE_CHAINS:
            segments = {}
            for segment in FOUR_SEGMENTS:
                hold_id = "HC-" + chain + "-" + segment
                ledger["hold_rows"].append({
                    "hold_id": hold_id, "coordinate": chain + ":" + segment,
                    "reason": "Synthetic fixture retains unresolved topology.",
                    "source_ref": "fixture://chain/" + chain + "/" + segment,
                    "survival_predicate": "Compatible evidence retains this segment.",
                    "death_predicate": "Contradictory evidence falsifies this segment.",
                    "chain_effect": "Reconcile downstream chain state.",
                    "abandon_predicate": "Abandon if verified topology proves absence.",
                })
                segments[segment] = {
                    "status": "pending", "reason": "No positive cue; physical absence is unproven.",
                    "hold_row_ids": [hold_id],
                }
            ledger["chains"][chain] = {
                "trigger_status": "unknown", "reason": "No positive cue; retain unresolved.",
                "basis_fact_ids": ["fixture://chain-screen/" + chain],
                "segments": segments,
            }
        candidate_rows = [{"explanation_claim": "Candidate A"}]
        result = self.validate(ledger, candidate_rows)
        self.assertEqual(result["status"], "structurally_complete", result)

    def test_parallel_branch_n_over_n_must_reconcile_every_branch(self):
        ledger = valid_ledger()
        ledger["parallel_branch_gate"] = {
            "trigger_status": "triggered", "protected_device": "QF1",
            "triggering_action": "pressing the start control",
            "enumerated_count": 2, "reconciled_count": 1,
            "qualifying_candidate_count": 0,
            "branches": [{
                "branch_id": "BR-1", "branch_name": "control branch",
                "action_engagement": "no", "explains_all_symptoms": "no",
                "basis_fact_ids": ["F-1"], "exclusion_reason": "Not energized by the action.",
                "reconciled": True,
            }],
        }
        result = self.validate(ledger)
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("enumeration n/n" in error for error in result["errors"]))


    def test_phase118_physical_evidence_bundle_feeds_graph_gate_and_fact_registry(self):
        ledger = valid_ledger()
        ledger["parallel_branch_gate"] = {
            "trigger_status": "triggered", "protected_device": "QF1",
            "triggering_action": "field-verified test action",
            "basis_fact_ids": ["F-TRIGGER"], "enumerated_count": 1,
            "reconciled_count": 1, "qualifying_candidate_count": 0,
            "branches": [{
                "branch_id": "BR-KM1", "branch_name": "KM1 branch",
                "load_node_id": "KM1-N", "path_node_ids": ["QF1-N", "KM1-N"],
                "path_edge_ids": ["TRACE-1"],
                "action_engagement": "no", "explains_all_symptoms": "no",
                "basis_fact_ids": ["F-BRANCH"],
                "action_engagement_fact_ids": ["F-ACTION"],
                "explanation_fact_ids": ["F-SYMPTOM"],
                "exclusion_reason": "This branch is not engaged by the triggering action.",
                "reconciled": True,
            }],
            "physical_connection_evidence_bundle": {
                "source_artifacts": [{
                    "artifact_id": "SRC-PANEL", "revision": "rev-7",
                    "artifact_uri": "repo://case/panel-trace",
                    "case_id": "CASE-1", "run_id": "RUN-1",
                }],
                "current_source_revisions": {"SRC-PANEL": "rev-7"},
                "records": [{
                    "record_id": "TRACE-1", "case_id": "CASE-1", "run_id": "RUN-1",
                    "source_artifact_id": "SRC-PANEL", "source_revision": "rev-7",
                    "source_locator": "field-log:line-12", "evidence_type": "field_trace",
                    "epistemic_status": "observed", "from_device": "QF1", "from_terminal": "2",
                    "to_device": "KM1", "to_terminal": "A1", "relation": "feeds",
                    "observed_fact_ids": ["F-EDGE"],
                }],
                "inventory_manifest": {
                    "inventory_id": "INV-PHYSICAL-1", "source_ref": "field-log:rev-7",
                    "scope_statement": "All outgoing terminals in this synthetic QF1 fixture.",
                    "completeness_basis": "Every declared terminal is mapped to the traced record.",
                    "protected_device_node_id": "QF1-N", "inventory_fact_ids": ["F-INVENTORY"],
                    "inventory_declared_complete": True,
                    "nodes": [
                        {"node_id": "QF1-N", "node_type": "protected_device", "name": "QF1",
                         "device": "QF1", "terminal": "2", "observed_fact_ids": ["F-QF1"]},
                        {"node_id": "KM1-N", "node_type": "load", "name": "KM1 coil",
                         "device": "KM1", "terminal": "A1", "observed_fact_ids": ["F-KM1"]},
                    ],
                },
            },
        }
        facts = self.fact_registry()
        facts.extend([
            {"fact_id": fact_id, "epistemic_status": "observed", "case_id": "CASE-1", "run_id": "RUN-1"}
            for fact_id in ("F-TRIGGER", "F-BRANCH", "F-ACTION", "F-SYMPTOM",
                            "F-EDGE", "F-INVENTORY", "F-QF1", "F-KM1")
        ])
        # A lexical miss is unresolved, never a proven negative; retain all four
        # segments for every chain while exercising the Phase118 physical bundle.
        for chain in FIVE_CHAINS:
            segments = {}
            for segment in FOUR_SEGMENTS:
                hold_id = "PH118-" + chain + "-" + segment
                ledger["hold_rows"].append({
                    "hold_id": hold_id, "coordinate": chain + ":" + segment,
                    "reason": "Physical chain segment is not localized in this synthetic fixture.",
                    "source_ref": "fixture://phase118/" + chain + "/" + segment,
                    "survival_predicate": "Compatible evidence retains this segment.",
                    "death_predicate": "Contradictory evidence falsifies this segment.",
                    "chain_effect": "Continue tracing the linked chain boundary.",
                    "abandon_predicate": "Abandon only after source-bound physical exclusion.",
                })
                segments[segment] = {
                    "status": "pending", "reason": "No positive cue; retain unresolved.",
                    "hold_row_ids": [hold_id],
                }
            ledger["chains"][chain] = {
                "trigger_status": "unknown", "reason": "No positive cue; absence is unproven.",
                "basis_fact_ids": ["fixture://chain-screen/" + chain],
                "segments": segments,
            }
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
            fact_registry=facts,
        )
        self.assertEqual(result["status"], "structurally_complete", result)
        self.assertEqual(result["parallel_branch_topology_receipt"]["status"], "graph_reconciled")
        self.assertEqual(result["physical_connection_evidence_receipt"]["verified_edges"][0]["record_ids"],
                         ["TRACE-1"])

    def test_phase118_invalid_physical_bundle_blocks_instead_of_using_handwritten_graph(self):
        ledger = valid_ledger()
        ledger["parallel_branch_gate"] = {
            "trigger_status": "triggered", "protected_device": "QF1",
            "triggering_action": "field-verified test action",
            "basis_fact_ids": ["F-TRIGGER"], "enumerated_count": 1,
            "reconciled_count": 1, "qualifying_candidate_count": 0,
            "branches": [{
                "branch_id": "BR-KM1", "branch_name": "KM1 branch",
                "load_node_id": "KM1-N", "path_node_ids": ["QF1-N", "KM1-N"],
                "path_edge_ids": ["HANDWRITTEN-EDGE"],
                "action_engagement": "no", "explains_all_symptoms": "no",
                "basis_fact_ids": ["F-BRANCH"],
                "action_engagement_fact_ids": ["F-ACTION"],
                "explanation_fact_ids": ["F-SYMPTOM"],
                "exclusion_reason": "Not engaged.", "reconciled": True,
            }],
            "topology_inventory": {
                "inventory_id": "INVENTED", "inventory_status": "complete",
                "source_ref": "fixture://invented", "scope_statement": "invented",
                "completeness_basis": "invented", "protected_device_node_id": "QF1-N",
                "inventory_fact_ids": ["F-INVENTORY"],
                "nodes": [
                    {"node_id": "QF1-N", "node_type": "protected_device", "name": "QF1",
                     "observed_fact_ids": ["F-QF1"]},
                    {"node_id": "KM1-N", "node_type": "load", "name": "KM1",
                     "observed_fact_ids": ["F-KM1"]},
                ],
                "edges": [{"edge_id": "HANDWRITTEN-EDGE", "from_node_id": "QF1-N",
                           "to_node_id": "KM1-N", "relation": "feeds",
                           "observed_fact_ids": ["F-EDGE"]}],
            },
            "physical_connection_evidence_bundle": {
                "records": [], "source_artifacts": [],
                "inventory_manifest": {},
            },
        }
        result = validate_structure_coverage_ledger(
            case_id="CASE-1", run_id="RUN-1", candidate_rows=[], ledger=ledger,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("Phase118 physical topology projection" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
