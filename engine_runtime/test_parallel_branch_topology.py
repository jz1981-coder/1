"""Phase115 graph-topology reconciliation tests for L0 §0.9.9."""
from __future__ import annotations

import unittest

from engine_runtime.parallel_branch_topology import validate_parallel_branch_topology


def inventory():
    return {
        "inventory_id": "INV-QF1-01",
        "inventory_status": "complete",
        "source_ref": "fixture://verified-panel-trace",
        "scope_statement": "All outgoing loads from QF1 lower terminals to terminal loads.",
        "completeness_basis": "Every outgoing conductor was traced to a terminal load in this synthetic fixture.",
        "protected_device_node_id": "QF1",
        "inventory_fact_ids": ["F-PROTECT"],
        "nodes": [
            {"node_id": "QF1", "node_type": "protected_device", "name": "QF1 6A breaker",
             "observed_fact_ids": ["F-PROTECT"]},
            {"node_id": "J1", "node_type": "junction", "name": "QF1 lower-terminal junction",
             "observed_fact_ids": ["F-JUNCTION"]},
            {"node_id": "KM1", "node_type": "load", "name": "KM1 contactor coil branch",
             "observed_fact_ids": ["F-KM1"]},
            {"node_id": "CL1", "node_type": "load", "name": "DC clutch rectifier branch",
             "observed_fact_ids": ["F-CL1"]},
        ],
        "edges": [
            {"edge_id": "E1", "from_node_id": "QF1", "to_node_id": "J1",
             "relation": "feeds", "observed_fact_ids": ["F-E1"]},
            {"edge_id": "E2", "from_node_id": "J1", "to_node_id": "KM1",
             "relation": "feeds", "observed_fact_ids": ["F-E2"]},
            {"edge_id": "E3", "from_node_id": "J1", "to_node_id": "CL1",
             "relation": "feeds", "observed_fact_ids": ["F-E3"]},
        ],
    }


def gate():
    common = {
        "basis_fact_ids": ["F-PROTECT"],
        "action_engagement_fact_ids": ["F-ACTION"],
        "explanation_fact_ids": ["F-SYMPTOM"],
        "action_engagement": "yes",
        "explains_all_symptoms": "no",
        "exclusion_reason": "The branch is action-engaged but cannot explain the full symptom set in this synthetic fixture.",
        "reconciled": True,
    }
    return {
        "protected_device": "QF1 6A breaker",
        "triggering_action": "Press START",
        "enumerated_count": 2,
        "topology_inventory": inventory(),
        "branches": [
            dict(common, branch_id="B-KM1", branch_name="KM1 coil branch",
                 load_node_id="KM1", path_node_ids=["QF1", "J1", "KM1"],
                 path_edge_ids=["E1", "E2"]),
            dict(common, branch_id="B-CL1", branch_name="DC clutch rectifier branch",
                 load_node_id="CL1", path_node_ids=["QF1", "J1", "CL1"],
                 path_edge_ids=["E1", "E3"]),
        ],
    }


class ParallelBranchTopologyTests(unittest.TestCase):
    def test_complete_graph_reconciles_every_load_one_to_one(self):
        result = validate_parallel_branch_topology(gate(), set())
        self.assertEqual(result["status"], "graph_reconciled", result)
        self.assertEqual(result["reachable_load_node_ids"], ["CL1", "KM1"])
        self.assertEqual(set(result["branch_load_node_ids"]), {"KM1", "CL1"})

    def test_missing_load_branch_is_rejected(self):
        data = gate()
        data["branches"].pop()
        data["enumerated_count"] = 1
        result = validate_parallel_branch_topology(data, set())
        self.assertEqual(result["status"], "blocked")
        self.assertTrue(any("enumerate every reachable downstream load" in e for e in result["errors"]))

    def test_disconnected_or_wrong_path_edge_is_rejected(self):
        data = gate()
        data["branches"][1]["path_edge_ids"] = ["E1", "E2"]
        result = validate_parallel_branch_topology(data, set())
        self.assertTrue(any("does not connect its declared adjacent path nodes" in e for e in result["errors"]))

    def test_incomplete_topology_cannot_be_used_to_release_candidates(self):
        data = gate()
        data["topology_inventory"]["inventory_status"] = "incomplete"
        result = validate_parallel_branch_topology(data, set())
        self.assertTrue(any("must be complete" in e for e in result["errors"]))

    def test_every_topology_node_and_edge_requires_observed_fact_refs(self):
        data = gate()
        data["topology_inventory"]["nodes"][2]["observed_fact_ids"] = []
        data["topology_inventory"]["edges"][0]["observed_fact_ids"] = []
        result = validate_parallel_branch_topology(data, set())
        self.assertTrue(any("topology node KM1 requires observed_fact_ids" in e for e in result["errors"]))
        self.assertTrue(any("topology edge E1 requires observed_fact_ids" in e for e in result["errors"]))

    def test_orphan_topology_node_is_rejected_as_outside_protection_boundary(self):
        data = gate()
        data["topology_inventory"]["nodes"].append({
            "node_id": "ORPHAN", "node_type": "load", "name": "Unconnected external outlet",
            "observed_fact_ids": ["F-CL1"],
        })
        result = validate_parallel_branch_topology(data, set())
        self.assertTrue(any("disconnected from the protected device" in e for e in result["errors"]))

    def test_action_engaged_whole_symptom_branch_requires_main_candidate(self):
        data = gate()
        data["branches"][1]["explains_all_symptoms"] = "yes"
        result = validate_parallel_branch_topology(data, set())
        self.assertTrue(any("has no main candidate claim" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
