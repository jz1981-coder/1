import tempfile
import unittest
from pathlib import Path

from engine_runtime.engine_authority_store import EngineAuthorityStore
from engine_runtime.engine_state_publication import (
    publish_generated_engine_state, publish_registered_engine_state,
)
from engine_runtime.mechanism_registry import EngineMechanismRegistry
from engine_runtime.candidate_view_compiler import compile_engine_candidate_view
from knife_runtime_entry import assemble_action_pool


def _proposal(mid, pid, registration, revision, failure_mode, source_node, target_node,
              source_variable, target_variable, fact_id):
    return {
        "mechanism_id": mid, "prediction_id": pid,
        "registration_id": registration, "revision_id": revision,
        "initiating_condition": "intermittent failed start",
        "initiating_variable": source_variable, "initiating_direction": "decrease",
        "failure_mode": failure_mode,
        "physical_process": "the initiating disturbance propagates to the measured boundary",
        "source_node_id": source_node, "target_node_id": target_node,
        "causal_nodes": [
            {"node_id": source_node, "variable": source_variable},
            {"node_id": target_node, "variable": target_variable},
        ],
        "causal_edges": [{
            "edge_id": mid + "-E1", "from_node": source_node, "to_node": target_node,
            "polarity": "positive", "basis_fact_ids": [fact_id],
        }],
        "necessary_conditions": ["the measured variable falls during the failed-start window"],
        "prediction_target": {
            "variable": target_variable, "expected_direction": "decrease",
            "observation_selector": {
                "kind": "voltage", "source": "test_point_" + mid,
                "unit": "V", "window_id": "fault_active",
            },
            "outcomes": [
                {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                 "interpretation": "supports"},
                {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                 "interpretation": "contradicts"},
            ],
        },
    }


def _test_structure_coverage_ledger(case_id, run_id, candidate_rows=None):
    from engine_runtime.structure_asset_taxonomy import POSITION_CLASSES, FIVE_CHAINS
    rows = candidate_rows or []
    hold_rows = []
    positions = {}
    position_claims = {position: [] for position in POSITION_CLASSES}
    for row in rows:
        credential = row.get("source_credential", {}) if isinstance(row, dict) else {}
        if isinstance(credential, dict) and credential.get("kind") == "structure":
            position = credential.get("position_class")
            if position in position_claims:
                position_claims[position].append(row.get("explanation_claim"))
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
    chains = {}
    from engine_runtime.structure_asset_taxonomy import FOUR_SEGMENTS
    for chain in FIVE_CHAINS:
        segments = {}
        for segment in FOUR_SEGMENTS:
            hold_id = "HOLD-" + chain + "-" + segment
            hold_rows.append({
                "hold_id": hold_id, "coordinate": chain + ":" + segment,
                "reason": "Synthetic fixture retains this unresolved chain segment.",
                "source_ref": "fixture://chain/" + chain + "/" + segment,
                "survival_predicate": "A same-state compatible observation keeps this branch alive.",
                "death_predicate": "A contradictory same-state observation falsifies this branch.",
                "chain_effect": "Reconcile dependent downstream segments if confirmed.",
                "abandon_predicate": "Abandon if verified topology proves the segment absent.",
            })
            segments[segment] = {
                "status": "pending",
                "reason": "Synthetic fixture: unresolved segment is explicitly retained.",
                "hold_row_ids": [hold_id],
            }
        chains[chain] = {
            "trigger_status": "triggered" if chain == "power_chain" else "unknown",
            "reason": "Observed supply-voltage fact screens power chain positive." if chain == "power_chain"
                     else "No positive lexical match; absence is not proven.",
            "basis_fact_ids": ["F1"] if chain == "power_chain" else ["SYM-1"],
            "segments": segments,
        }
    return {
        "schema": "l0_structure_coverage_v1", "owner": "Engine",
        "case_id": case_id, "run_id": run_id,
        "positions": positions, "chains": chains, "hold_rows": hold_rows,
        "parallel_branch_gate": {
            "trigger_status": "unknown",
            "reason": "No positive branch pattern; absence is not proven.",
            "basis_fact_ids": ["SYM-1"],
            "branches": [],
        },
    }


def _publication_generation_audit(case_id, rows, capacity, decision_id):
    claims = [row["explanation_claim"] for row in rows]
    return {
        "owner": "Engine", "case_id": case_id,
        "structure_coverage_ledger": _test_structure_coverage_ledger(case_id, "RUN-PUB-1", rows),
        "g1_three_layer_coverage": {
            layer: [row["explanation_claim"] for row in rows if row.get("l0_g1_layer") == layer]
            for layer in ("unit_self_driven", "external_sustained_source", "display_measurement_distortion")
        },
        "g2_dynamics_separation": {
            "self_decay_layer_separate": True,
            "sustained_external_source_layer_separate": True,
            "display_measurement_distortion_not_displacing_g1": True,
        },
        "g3_structural_slots": {
            "b": {"status": "filled", "candidate_claim": claims[0], "structure_source_ref": rows[0]["source_credential"]["source_ref"]},
            "f": {"status": "zero_hit", "zero_hit_reason": "No matching structure asset in this synthetic publication fixture."},
        },
        "g4_seat_accounting": {
            "all_legal_rows_entered_main_area_accounting": True,
            "accounted_candidate_claims": claims,
            "terminal_not_counted_rows": [],
        },
        "g5_downgrade_proofs": {"status": "no_downgrades", "reason": "Synthetic publication fixture has no downgraded rows."},
        "g6_capacity_declaration": {
            "owner": "Engine", "case_id": case_id, "declared_capacity": capacity,
            "decision_id": decision_id, "declared_before_generation_ref": "fixture://pre-generation/" + decision_id,
        },
        "g7_self_check": {
            "performed_before_candidate_release": True,
            "self_check_event_ref": "fixture://self-check/" + decision_id,
            "candidate_release_event_ref": "fixture://release/" + decision_id,
            "self_check_sequence": 1, "candidate_release_sequence": 2,
            "g1": True, "g2": True, "g3_b_f_and_zero_hit": True,
            "g4": True, "g5": True, "g6": True, "g8": True,
        },
        "g8_row_credentials": {"rows": [
            {"candidate_claim": row["explanation_claim"], "credential_kind": "alpha_structure",
             "credential_ref": row["source_credential"]["source_ref"]}
            for row in rows
        ]},
    }


def full_engine_packet():
    packet = {
        "owner": "Engine", "case_id": "PUB-1", "run_id": "RUN-PUB-1",
        "state_version": 1, "state_sequence": 1,
        "engine_mechanism_ids": ["M1", "M2"],
        "candidate_views": {
            "snapshot_id": "PUB-CV-1", "candidate_count": 3, "sigma": 0.8,
            "declared_main_area_capacity": 5, "capacity_decision_id": "CAP-PUB-1",
            "s6_capacity_state": "not_yet_at_s6_capacity_gate",
            "rows": [
                {"view_row_id": "C1", "row_no": 1, "row_status": "active",
                 "explanation_claim": "M1 explains the observed symptom",
                 "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}],
                 "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["F1"], "score_inherited": False,
                 "source_credential": {"kind": "structure", "source_ref": "fixture://structure/M1"},
                 "l0_g1_layer": "unit_self_driven"},
                {"view_row_id": "C2", "row_no": 2, "row_status": "active",
                 "explanation_claim": "M2 explains the observed symptom",
                 "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"}],
                 "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["F2"], "score_inherited": False,
                 "source_credential": {"kind": "structure", "source_ref": "fixture://structure/M2"},
                 "l0_g1_layer": "external_sustained_source"},
                {"view_row_id": "C3", "row_no": 3, "row_status": "active",
                 "explanation_claim": "M1 display measurement is sustained by an external source",
                 "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}],
                 "confidence_value": 0.0, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["F1"], "score_inherited": False,
                 "source_credential": {"kind": "structure", "source_ref": "fixture://structure/M3"},
                 "l0_g1_layer": "display_measurement_distortion"},
            ],
        },
        "candidate_ids": ["C1", "C2", "C3"],
        "mechanism_identity_snapshots": [
            {"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"},
            {"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"},
        ],
        "experiences": [], "actions": [],
        "equipment_context": {
            "asset_type": "motor-driven conveyor",
            "function": "transport material",
            "operating_mode": "automatic",
            "current_state": "motor fails to start intermittently",
        },
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": "observed",
             "fact_type": "measurement", "statement": "control supply voltage falls during failed start",
             "value": 8, "unit": "V", "source": "meter", "window_id": "fault_active"},
            {"fact_id": "F2", "epistemic_status": "inferred",
             "fact_type": "causal_context", "statement": "the reduced supply is upstream of the load terminal"},
            *[
                {"fact_id": "fixture://chain-screen/" + chain, "epistemic_status": "observed",
                 "fact_type": "test_fixture", "statement": "Synthetic test-only chain trigger screen."}
                for chain in ("signal_chain", "power_chain", "fluid_chain", "enable_chain", "mechanical_chain")
            ],
            {"fact_id": "fixture://branch-screen", "epistemic_status": "observed",
             "fact_type": "test_fixture", "statement": "Synthetic test-only parallel branch screen."},
        ],
    }
    packet["candidate_views"]["generation_audit"] = _publication_generation_audit(
        "PUB-1", packet["candidate_views"]["rows"], 5, "CAP-PUB-1"
    )
    packet["candidate_views"]["generation_audit_status"] = "structurally_complete"
    return packet


def _knife_contract(mid, pid, variable, source, fact_id):
    axis = "AXIS-" + mid
    fields = (
        "prediction_axis_id", "mechanism_preconditions", "physical_variable",
        "trigger_window", "work_state", "survival_prediction", "death_prediction",
    )
    contract = {
        "mechanism_id": mid, "prediction_id": pid,
        "prediction_axis_id": axis,
        "mechanism_preconditions": "Engine-recorded mechanism preconditions",
        "physical_variable": variable, "trigger_window": "fault_active",
        "work_state": "automatic operation during failed start",
        "survival_prediction": "voltage remains within the Engine-recorded normal range",
        "death_prediction": "voltage crosses the Engine-recorded failure boundary",
        "survival_outcome_id": "normal" if mid == "M1" else "low",
        "death_outcome_id": "low" if mid == "M1" else "normal",
    }
    contract["source_fact_ids"] = {field: [fact_id] for field in fields}
    text_fields = (
        "observable_id", "prediction_axis_id", "measurand", "unit",
        "target_boundary", "operating_window", "collection_mode",
        "safe_constraints", "blind_spots",
    )
    list_fields = ("measurement_sources",)
    numeric_fields = ("expected_range.lower", "expected_range.upper", "uncertainty")
    observable = {
        "observable_id": "OBS-SHARED-VOLTAGE", "prediction_axis_id": axis,
        "measurand": variable, "unit": "V",
        "target_boundary": "Engine-recorded load terminal",
        "operating_window": "fault_active",
        "collection_mode": "instrumented_measurement",
        "safe_constraints": "site-approved rated meter only; no bypass or disconnection",
        "measurement_sources": ["test_point_M1"],
        "blind_spots": "single-point sampling may miss a transient",
        "expected_range": ({"lower": 22, "upper": 24} if fact_id == "F1" else {"lower": 8, "upper": 10}),
        "uncertainty": 1,
    }
    observable["source_fact_ids"] = {
        field: [fact_id] for field in text_fields + list_fields + numeric_fields
    }
    contract["observables"] = [observable]
    return contract

def model_response():
    return {"hypotheses": [
        _proposal("M1", "P1", "REG-1", "REV-1", "control feed interruption",
                 "N1", "N2", "feed_voltage", "coil_voltage", "F1"),
        _proposal("M2", "P2", "REG-2", "REV-2", "high-resistance return connection",
                 "N3", "N4", "return_voltage", "load_reference_voltage", "F2"),
    ]}


class EngineStatePublicationTests(unittest.TestCase):
    def test_registry_issued_identities_flow_through_publication_to_real_knife_assembler(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "engine.sqlite3"
            store = EngineAuthorityStore(db_path)
            registry = EngineMechanismRegistry(db_path)
            source_packet = full_engine_packet()
            source_packet["engine_fact_registry"][1]["epistemic_status"] = "observed"
            registrations = []
            for index, (claim, mode, fact_id) in enumerate((
                ("Control feed loses voltage before the coil terminal.", "control feed interruption", "F1"),
                ("Return path develops high resistance under load.", "high-resistance return connection", "F2"),
            ), start=1):
                created = registry.register_new(
                    case_id="PUB-1", run_id="RUN-PUB-1",
                    decision={
                        "owner": "Engine", "review_status": "approved",
                        "review_scope": "mechanism_identity_and_physical_claim",
                        "decision_id": f"REG-DEC-{index}", "review_ref": f"review://registry/{index}",
                    },
                    payload={
                        "semantic_claim": claim, "failure_mode": mode,
                        "physical_process": "The voltage drop propagates across the identified control path.",
                        "necessary_conditions": ["The path is loaded during failed start."],
                        "falsification_axes": ["Measure the same path boundary during the failed-start window."],
                        "source_fact_ids": [fact_id],
                    },
                    fact_registry=source_packet["engine_fact_registry"],
                )
                registry.transition_status(
                    registration_id=created["registration_id"], new_status="active",
                    decision={
                        "owner": "Engine", "review_status": "approved",
                        "review_scope": "mechanism_identity_and_physical_claim",
                        "decision_id": f"ACT-DEC-{index}", "review_ref": f"review://activate/{index}",
                    },
                )
                registrations.append(created)

            packet = full_engine_packet()
            packet["engine_fact_registry"][1]["epistemic_status"] = "observed"
            packet["engine_fact_registry"].extend([
                {
                    "fact_id": "SYM-1", "epistemic_status": "observed",
                    "fact_type": "symptom", "statement": "The equipment fails to start intermittently.",
                },
                {
                    "fact_id": "PRIOR-1", "epistemic_status": "inferred",
                    "fact_type": "frequency_prior", "statement": "Reviewed case-family prior for control-feed interruption.",
                },
                {
                    "fact_id": "PRIOR-2", "epistemic_status": "inferred",
                    "fact_type": "frequency_prior", "statement": "Reviewed case-family prior for return-path resistance.",
                },
            ])
            mechanism_ids = [row["mechanism_id"] for row in registrations]
            compiled_view = compile_engine_candidate_view(
                case_id="PUB-1", run_id="RUN-PUB-1",
                required_symptom_fact_ids=["SYM-1"],
                fact_registry=packet["engine_fact_registry"],
                mechanism_registry=registry,
                capacity_declaration={
                    "owner": "Engine", "case_id": "PUB-1", "main_area_capacity": 4,
                    "decision_id": "CAPACITY-PUB-1", "review_ref": "capacity://PUB-1",
                },
                generation_audit=_publication_generation_audit("PUB-1", [
                    {"explanation_claim": "Candidate A: control-feed interruption explains the failed start.",
                     "source_credential": {"kind": "structure", "position_class": "连接界面", "source_ref": "L0-structure://control-feed"},
                     "l0_g1_layer": "unit_self_driven"},
                    {"explanation_claim": "Candidate B: high-resistance return connection explains the failed start.",
                     "source_credential": {"kind": "structure", "position_class": "连接界面", "source_ref": "L0-structure://control-return"},
                     "l0_g1_layer": "external_sustained_source"},
                    {"explanation_claim": "Candidate C: display voltage is sustained by an external source after the unit stops.",
                     "source_credential": {"kind": "structure", "position_class": "传感节点", "source_ref": "L0-structure://display-source"},
                     "l0_g1_layer": "display_measurement_distortion"},
                ], 4, "CAPACITY-PUB-1"),
                candidate_hypotheses=[
                    {
                        "explanation_claim": "Candidate A: control-feed interruption explains the failed start.",
                        "l0_g1_layer": "unit_self_driven",
                        "composition_type": "single_mechanism",
                        "mechanism_ids": [mechanism_ids[0]],
                        "covered_symptom_fact_ids": ["SYM-1"],
                        "source_credential": {
                            "kind": "structure", "position_class": "连接界面",
                            "position_subclass": "3a 端子/压接", "source_ref": "L0-structure://control-feed",
                        },
                        "score_decision": {
                            "owner": "Engine", "review_status": "approved", "case_id": "PUB-1",
                            "decision_id": "SCORE-PUB-1", "review_ref": "review://score/PUB-1",
                            "confidence_value": 0.42, "evidence_state": "untested",
                            "basis": {
                                "morphology_hook": {"rationale": "The symptom shape matches this control path.", "source_refs": ["SYM-1"]},
                                "mechanism_similarity": {"rationale": "The registered mechanism matches the observed voltage boundary.", "source_refs": ["F1"]},
                                "prior_strength": {"rationale": "The case-scoped prior was independently reviewed.", "source_refs": ["PRIOR-1"]},
                            },
                        },
                    },
                    {
                        "explanation_claim": "Candidate B: high-resistance return connection explains the failed start.",
                        "l0_g1_layer": "external_sustained_source",
                        "composition_type": "single_mechanism",
                        "mechanism_ids": [mechanism_ids[1]],
                        "covered_symptom_fact_ids": ["SYM-1"],
                        "source_credential": {
                            "kind": "structure", "position_class": "连接界面",
                            "position_subclass": "3c 汇接层", "source_ref": "L0-structure://control-return",
                        },
                        "score_decision": {
                            "owner": "Engine", "review_status": "approved", "case_id": "PUB-1",
                            "decision_id": "SCORE-PUB-2", "review_ref": "review://score/PUB-2",
                            "confidence_value": 0.38, "evidence_state": "untested",
                            "basis": {
                                "morphology_hook": {"rationale": "The symptom shape matches this return path.", "source_refs": ["SYM-1"]},
                                "mechanism_similarity": {"rationale": "The registered mechanism matches the inferred return boundary.", "source_refs": ["F2"]},
                                "prior_strength": {"rationale": "The case-scoped prior was independently reviewed.", "source_refs": ["PRIOR-2"]},
                            },
                        },
                    },
                    {
                        "explanation_claim": "Candidate C: display voltage is sustained by an external source after the unit stops.",
                        "l0_g1_layer": "display_measurement_distortion",
                        "composition_type": "single_mechanism",
                        "mechanism_ids": [mechanism_ids[0]],
                        "covered_symptom_fact_ids": ["SYM-1"],
                        "source_credential": {
                            "kind": "structure", "position_class": "传感节点",
                            "position_subclass": "6b 模拟与检测回路", "source_ref": "L0-structure://display-source",
                        },
                        "score_decision": {
                            "owner": "Engine", "review_status": "approved", "case_id": "PUB-1",
                            "decision_id": "SCORE-PUB-3", "review_ref": "review://score/PUB-3",
                            "confidence_value": 0.10, "evidence_state": "untested",
                            "basis": {
                                "morphology_hook": {"rationale": "The display symptom is independently represented.", "source_refs": ["SYM-1"]},
                                "mechanism_similarity": {"rationale": "The source hypothesis is registered for this fixture.", "source_refs": ["F1"]},
                                "prior_strength": {"rationale": "The fixture prior is separately reviewed.", "source_refs": ["PRIOR-1"]},
                            },
                        },
                    },
                ],
            )
            self.assertEqual(compiled_view["status"], "compiled", compiled_view)
            packet["engine_mechanism_ids"] = compiled_view["engine_mechanism_ids"]
            packet["mechanism_identity_snapshots"] = compiled_view["mechanism_identity_snapshots"]
            packet["candidate_views"] = compiled_view["candidate_views"]
            packet["candidate_ids"] = compiled_view["candidate_ids"]
            packet["knife_prediction_contracts"] = [
                _knife_contract(mechanism_ids[0], "P1", "coil_voltage", "test_point_M1", "F1"),
                _knife_contract(mechanism_ids[1], "P2", "coil_voltage", "test_point_M1", "F2"),
            ]

            def adapter(request):
                response = model_response()
                allowed = {
                    row["mechanism_id"]: row
                    for row in request["input_payload"]["allowed_mechanism_identities"]
                }
                for proposal in response["hypotheses"]:
                    identity = allowed[mechanism_ids[0] if proposal["prediction_id"] == "P1" else mechanism_ids[1]]
                    proposal["mechanism_id"] = identity["mechanism_id"]
                    proposal["registration_id"] = identity["registration_id"]
                    proposal["revision_id"] = identity["revision_id"]
                # The two hypotheses must share the same observable for Knife's action pool.
                response["hypotheses"][1]["prediction_target"]["variable"] = "coil_voltage"
                response["hypotheses"][1]["causal_nodes"][1]["variable"] = "coil_voltage"
                response["hypotheses"][1]["prediction_target"]["observation_selector"]["source"] = "test_point_M1"
                response["hypotheses"][1]["prediction_target"]["outcomes"] = [
                    {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                     "interpretation": "supports"},
                    {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                     "interpretation": "contradicts"},
                ]
                return response

            result = publish_registered_engine_state(packet, registry, store, adapter)
            self.assertEqual(result["status"], "engine_state_persisted", result)
            persisted = store.get_state_packet("PUB-1", "RUN-PUB-1")
            self.assertEqual(
                persisted["mechanism_identity_snapshots"],
                registry.identity_snapshot(
                    case_id="PUB-1", run_id="RUN-PUB-1",
                    mechanism_ids=packet["engine_mechanism_ids"],
                ),
            )
            self.assertEqual(result["knife_runtime_status"],
                             "prediction_contract_projected_pending_action_pool_audit")
            persisted["strategy_reasoning"] = {"information_requests": []}
            assembled = assemble_action_pool(persisted)
            self.assertEqual(assembled["status"], "assembled", assembled)
            self.assertEqual(assembled["selection_state"],
                             "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT")
            self.assertGreater(assembled["action_count"], 0)

    def test_publication_blocks_when_mandatory_generation_audit_is_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            packet = full_engine_packet()
            packet["candidate_views"].pop("generation_audit")
            packet["candidate_views"].pop("generation_audit_status")
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            result = publish_generated_engine_state(
                packet, store, lambda _request: self.fail("missing G1-G8 audit must block before model invocation")
            )
            self.assertEqual(result["status"], "blocked_candidate_generation_audit")
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_publication_accepts_six_rows_when_declared_capacity_and_s6_allow(self):
        with tempfile.TemporaryDirectory() as tmp:
            packet = full_engine_packet()
            rows = []
            for index in range(6):
                source = packet["candidate_views"]["rows"][index % 2]
                row = dict(source)
                row["view_row_id"] = f"C{index + 1}"
                row["row_no"] = index + 1
                row["explanation_claim"] = f"Candidate {index + 1}: independently registered mechanism explanation"
                row["l0_g1_layer"] = ("unit_self_driven", "external_sustained_source", "display_measurement_distortion")[index % 3]
                row["source_credential"] = {
                    "kind": "structure", "source_ref": f"fixture://structure/C{index + 1}"
                }
                row["confidence_value"] = 0.1
                rows.append(row)
            packet["candidate_views"].update({
                "candidate_count": 6, "sigma": 0.6,
                "declared_main_area_capacity": 6,
                "capacity_decision_id": "CAP-SIX",
                "s6_capacity_state": "not_yet_at_s6_capacity_gate",
                "rows": rows,
            })
            packet["candidate_views"]["generation_audit"] = _publication_generation_audit(
                "PUB-1", rows, 6, "CAP-SIX"
            )
            packet["candidate_ids"] = [row["view_row_id"] for row in rows]
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            result = publish_generated_engine_state(packet, store, lambda _request: model_response())
            self.assertEqual(result["status"], "engine_state_persisted", result)
            self.assertEqual(store.get_state_packet("PUB-1", "RUN-PUB-1")["candidate_views"]["candidate_count"], 6)

    def test_publication_blocks_s6_undefined_combination_without_truncating_or_invoking_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            packet = full_engine_packet()
            rows = []
            for index in range(6):
                source = packet["candidate_views"]["rows"][index % 2]
                row = dict(source)
                row["view_row_id"] = f"U{index + 1}"
                row["row_no"] = index + 1
                row["explanation_claim"] = f"Candidate {index + 1}: independent mechanism explanation for undefined S6 fixture"
                row["l0_g1_layer"] = ("unit_self_driven", "external_sustained_source", "display_measurement_distortion")[index % 3]
                row["source_credential"] = {
                    "kind": "structure", "source_ref": f"fixture://structure/U{index + 1}"
                }
                row["confidence_value"] = 0.2
                rows.append(row)
            packet["candidate_views"].update({
                "candidate_count": 6, "sigma": 1.2,
                "declared_main_area_capacity": 6,
                "capacity_decision_id": "CAP-SIX-UNDEFINED",
                "s6_capacity_state": "original_rule_undefined_for_this_combination",
                "rows": rows,
            })
            packet["candidate_views"]["generation_audit"] = _publication_generation_audit(
                "PUB-1", rows, 6, "CAP-SIX-UNDEFINED"
            )
            packet["candidate_ids"] = [row["view_row_id"] for row in rows]
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            result = publish_generated_engine_state(
                packet, store, lambda _request: self.fail("undefined S6 cell must block before model invocation")
            )
            self.assertEqual(result["status"], "blocked_s6_original_rule_undefined", result)
            self.assertEqual(len(rows), 6)
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_registry_and_authority_must_share_one_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            registry = EngineMechanismRegistry(Path(tmp) / "separate-registry.sqlite3")
            result = publish_registered_engine_state(
                full_engine_packet(), registry, store,
                lambda _request: self.fail("model adapter must not be called"),
            )
            self.assertEqual(result["status"], "rejected", result)
            self.assertTrue(any("same durable Engine database" in error for error in result["errors"]))

    def test_registry_publication_rejects_missing_or_caller_forged_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "engine.sqlite3"
            store = EngineAuthorityStore(db_path)
            registry = EngineMechanismRegistry(db_path)
            packet = full_engine_packet()
            result = publish_registered_engine_state(packet, registry, store, lambda _request: self.fail("called"))
            self.assertEqual(result["status"], "mechanism_set_mismatch")
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_generated_hypotheses_are_identity_bound_and_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            calls = []
            def adapter(request):
                calls.append(request["request_id"])
                self.assertEqual(
                    request["input_payload"]["allowed_mechanism_identities"],
                    full_engine_packet()["mechanism_identity_snapshots"],
                )
                return model_response()
            result = publish_generated_engine_state(full_engine_packet(), store, adapter)
            self.assertEqual(result["status"], "engine_state_persisted", result)
            self.assertEqual(result["knife_runtime_status"], "blocked_missing_or_invalid_diagnostic_contract")
            self.assertTrue(result["knife_projection_errors"])
            self.assertEqual(len(calls), 1)
            persisted = store.get_state_packet("PUB-1", "RUN-PUB-1")
            self.assertEqual(persisted["candidate_views"]["snapshot_id"], "PUB-CV-1")
            self.assertEqual(len(persisted["mechanism_predictions"]), 2)
            self.assertEqual(
                {row["mechanism_id"] for row in persisted["mechanism_predictions"]},
                {"M1", "M2"},
            )
            self.assertEqual(result["physical_validation"]["status"], "validated")
            self.assertEqual(store.verify_integrity()["status"], "valid")

    def test_model_cannot_invent_or_substitute_registration_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            bad = model_response()
            bad["hypotheses"][0]["registration_id"] = "MODEL-INVENTED"
            result = publish_generated_engine_state(
                full_engine_packet(), store, lambda _request: bad
            )
            self.assertEqual(result["status"], "identity_mismatch", result)
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_incomplete_engine_packet_blocks_before_model_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = full_engine_packet()
            packet.pop("experiences")
            calls = []
            result = publish_generated_engine_state(packet, store, lambda request: calls.append(request))
            self.assertEqual(result["status"], "engine_packet_incomplete")
            self.assertEqual(calls, [])
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_unknown_facts_block_generation_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            bad = model_response()
            bad["hypotheses"][0]["causal_edges"][0]["basis_fact_ids"] = ["UNKNOWN"]
            result = publish_generated_engine_state(
                full_engine_packet(), store, lambda _request: bad
            )
            self.assertEqual(result["status"], "rejected", result)
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_insufficient_evidence_does_not_create_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            result = publish_generated_engine_state(
                full_engine_packet(), store,
                lambda _request: {"status": "insufficient_evidence", "reason": "No usable threshold"},
            )
            self.assertEqual(result["status"], "insufficient_evidence", result)
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_existing_prediction_or_receipt_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = full_engine_packet()
            packet["mechanism_predictions"] = [{"prediction_id": "fake"}]
            result = publish_generated_engine_state(packet, store, lambda _request: model_response())
            self.assertEqual(result["status"], "rejected", result)
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))


    def test_projected_engine_state_reaches_real_knife_assembler(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = full_engine_packet()
            packet["engine_fact_registry"][1]["epistemic_status"] = "observed"
            packet["knife_prediction_contracts"] = [
                _knife_contract("M1", "P1", "coil_voltage", "test_point_M1", "F1"),
                _knife_contract("M2", "P2", "coil_voltage", "test_point_M1", "F2"),
            ]
            response = model_response()
            response["hypotheses"][0]["prediction_target"]["outcomes"] = [
                {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                 "interpretation": "contradicts"},
                {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                 "interpretation": "supports"},
            ]
            response["hypotheses"][1]["prediction_target"]["variable"] = "coil_voltage"
            response["hypotheses"][1]["causal_nodes"][1]["variable"] = "coil_voltage"
            response["hypotheses"][1]["prediction_target"]["observation_selector"]["source"] = "test_point_M1"
            response["hypotheses"][1]["prediction_target"]["outcomes"] = [
                {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                 "interpretation": "supports"},
                {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                 "interpretation": "contradicts"},
            ]
            result = publish_generated_engine_state(
                packet, store, lambda _request: response
            )
            self.assertEqual(result["status"], "engine_state_persisted", result)
            self.assertEqual(
                result["knife_runtime_status"],
                "prediction_contract_projected_pending_action_pool_audit",
            )
            persisted = store.get_state_packet("PUB-1", "RUN-PUB-1")
            persisted["strategy_reasoning"] = {"information_requests": []}
            assembled = assemble_action_pool(persisted)
            self.assertEqual(assembled["status"], "assembled", assembled)
            self.assertEqual(assembled["selection_state"], "BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT")
            self.assertGreater(assembled["action_count"], 0)
            self.assertEqual(
                {row["mechanism_id"] for row in persisted["mechanism_predictions"]},
                {"M1", "M2"},
            )



if __name__ == "__main__":
    unittest.main()
