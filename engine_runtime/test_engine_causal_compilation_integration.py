import tempfile
import unittest
from pathlib import Path

from engine_runtime.engine_authority_store import EngineAuthorityStore


def bootstrap_packet():
    return {
        "owner": "Engine",
        "case_id": "CASE-COMPILER",
        "run_id": "RUN-COMPILER",
        "state_version": 1,
        "state_sequence": 1,
        "engine_mechanism_ids": ["M1"],
        "candidate_views": {
            "snapshot_id": "CV1",
            "candidate_count": 1,
            "rows": [{"view_row_id": "C1", "row_no": 1, "row_status": "active"}],
        },
        "engine_fact_registry": [
            {"fact_id": "F1", "epistemic_status": "observed"},
            {"fact_id": "F2", "epistemic_status": "inferred"},
        ],
        "physical_causal_hypotheses": [{
            "mechanism_id": "M1",
            "prediction_id": "P1",
            "registration_id": "REG1",
            "revision_id": "REV1",
            "initiating_condition": "control supply interruption",
            "initiating_variable": "supply_voltage",
            "initiating_direction": "decrease",
            "failure_mode": "contactor coil does not energize",
            "physical_process": "reduced supply propagates to reduced coil voltage",
            "source_node_id": "N1",
            "target_node_id": "N2",
            "causal_nodes": [
                {"node_id": "N1", "variable": "supply_voltage"},
                {"node_id": "N2", "variable": "coil_voltage"},
            ],
            "causal_edges": [{
                "edge_id": "E1", "from_node": "N1", "to_node": "N2",
                "polarity": "positive", "basis_fact_ids": ["F1", "F2"],
            }],
            "necessary_conditions": ["coil voltage falls during fault"],
            "prediction_target": {
                "variable": "coil_voltage",
                "expected_direction": "decrease",
                "observation_selector": {
                    "kind": "voltage", "source": "coil_terminal",
                    "unit": "V", "window_id": "fault_active",
                },
                "outcomes": [
                    {"outcome_id": "low", "predicate": {"operator": "lte", "value": 10},
                     "interpretation": "supports"},
                    {"outcome_id": "normal", "predicate": {"operator": "gt", "value": 10},
                     "interpretation": "contradicts"},
                ],
            },
        }],
    }


class EngineCausalCompilationIntegrationTests(unittest.TestCase):
    def test_engine_bootstrap_compiles_and_persists_model_proposals(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = bootstrap_packet()
            result = engine.install_initial_state(packet)
            self.assertEqual(result["status"], "installed")
            persisted = engine.get_state_packet("CASE-COMPILER", "RUN-COMPILER")
            self.assertEqual(persisted["mechanism_predictions"][0]["prediction_id"], "P1")
            self.assertEqual(persisted["mechanism_physical_models"][0]["predicted_direction"], "decrease")
            self.assertEqual(persisted["mechanism_falsification_policies"][0]["required_prediction_ids"], ["P1"])
            self.assertEqual(persisted["causal_model_compilation"]["compiler"], "signed_directed_causal_path_v1")
            self.assertNotIn("physical_causal_hypotheses", persisted)

    def test_engine_bootstrap_refuses_unverified_causal_edge_basis(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = EngineAuthorityStore(Path(tmp) / "engine.sqlite3")
            packet = bootstrap_packet()
            packet["physical_causal_hypotheses"][0]["causal_edges"][0]["basis_fact_ids"] = ["UNKNOWN"]
            with self.assertRaisesRegex(ValueError, "physical causal model compilation blocked"):
                engine.install_initial_state(packet)
            self.assertIsNone(engine.get_state_packet("CASE-COMPILER", "RUN-COMPILER"))


if __name__ == "__main__":
    unittest.main()
