import tempfile
import unittest
from pathlib import Path

from engine_runtime.engine_authority_store import EngineAuthorityStore
from engine_runtime.engine_state_publication import publish_generated_engine_state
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


def full_engine_packet():
    return {
        "owner": "Engine", "case_id": "PUB-1", "run_id": "RUN-PUB-1",
        "state_version": 1, "state_sequence": 1,
        "engine_mechanism_ids": ["M1", "M2"],
        "candidate_views": {
            "snapshot_id": "PUB-CV-1", "candidate_count": 2, "sigma": 0.8,
            "rows": [
                {"view_row_id": "C1", "row_no": 1, "row_status": "active",
                 "explanation_claim": "M1 explains the observed symptom",
                 "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M1", "registration_id": "REG-1", "revision_id": "REV-1"}],
                 "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["F1"], "score_inherited": False},
                {"view_row_id": "C2", "row_no": 2, "row_status": "active",
                 "explanation_claim": "M2 explains the observed symptom",
                 "composition_type": "single_mechanism",
                 "member_registrations": [{"mechanism_id": "M2", "registration_id": "REG-2", "revision_id": "REV-2"}],
                 "confidence_value": 0.4, "score_owner": "candidate_hypothesis",
                 "score_basis_refs": ["F2"], "score_inherited": False},
            ],
        },
        "candidate_ids": ["C1", "C2"],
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
        ],
    }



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
        "expected_range": ({"lower": 22, "upper": 24} if mid == "M1" else {"lower": 8, "upper": 10}),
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
            self.assertEqual(result["status"], "identity_mismatch")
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
            self.assertEqual(result["status"], "rejected")
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_insufficient_evidence_does_not_create_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            result = publish_generated_engine_state(
                full_engine_packet(), store,
                lambda _request: {"status": "insufficient_evidence", "reason": "No usable threshold"},
            )
            self.assertEqual(result["status"], "insufficient_evidence")
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))

    def test_existing_prediction_or_receipt_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = full_engine_packet()
            packet["mechanism_predictions"] = [{"prediction_id": "fake"}]
            result = publish_generated_engine_state(packet, store, lambda _request: model_response())
            self.assertEqual(result["status"], "rejected")
            self.assertIsNone(store.get_state_packet("PUB-1", "RUN-PUB-1"))


    def test_projected_engine_state_reaches_real_knife_assembler(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = full_engine_packet()
            packet["engine_fact_registry"][1]["epistemic_status"] = "observed"
            packet["knife_prediction_contracts"] = [
                _knife_contract("M1", "P1", "coil_voltage", "test_point_M1", "F1"),
                _knife_contract("M2", "P2", "load_reference_voltage", "test_point_M2", "F2"),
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
