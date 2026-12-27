"""Phase117 tests for source-bound physical connection evidence normalization."""
from __future__ import annotations

import unittest

from engine_runtime.physical_connection_evidence import (
    normalize_physical_connection_evidence,
    build_parallel_branch_topology_inventory,
)


CASE, RUN = "C-test", "R-test"


def artifact(kind="field_trace", revision="rev-A"):
    return {"artifact_id": "SRC1", "revision": revision, "artifact_uri": "repo://case/source",
            "case_id": CASE, "run_id": RUN, "kind": kind}


def record(**updates):
    row = {
        "record_id": "E1", "case_id": CASE, "run_id": RUN,
        "source_artifact_id": "SRC1", "source_revision": "rev-A",
        "source_locator": "sheet-2/row-8", "evidence_type": "field_trace",
        "epistemic_status": "observed", "from_device": "QF1",
        "from_terminal": "2", "to_device": "KM1", "to_terminal": "A1",
    }
    row.update(updates)
    return row


def normalize(records, **kwargs):
    defaults = dict(case_id=CASE, run_id=RUN, records=records,
                    source_artifacts=[artifact()], current_source_revisions={"SRC1": "rev-A"})
    defaults.update(kwargs)
    return normalize_physical_connection_evidence(**defaults)


class PhysicalConnectionEvidenceTests(unittest.TestCase):
    def test_field_trace_is_verified_and_bound_to_exact_source(self):
        result = normalize([record()])
        self.assertEqual(len(result["verified_edges"]), 1)
        edge = result["verified_edges"][0]
        self.assertEqual(edge["source_locator"], "sheet-2/row-8")
        self.assertEqual(edge["verification_level"], "field_traced")

    def test_drawing_only_record_remains_proposed(self):
        result = normalize([record(evidence_type="wiring_diagram")],
                           source_artifacts=[artifact("wiring_diagram")])
        self.assertEqual(len(result["proposed_edges"]), 1)
        self.assertEqual(result["verified_edges"], [])

    def test_stale_source_revision_is_rejected(self):
        result = normalize([record()], current_source_revisions={"SRC1": "rev-B"})
        self.assertTrue(any("stale revision" in item for item in result["errors"]))
        self.assertEqual(result["verified_edges"], [])

    def test_conflicting_direction_is_held_unresolved(self):
        reverse = record(record_id="E2", from_device="KM1", from_terminal="A1",
                         to_device="QF1", to_terminal="2")
        result = normalize([record(), reverse])
        self.assertEqual(len(result["conflicts"]), 1)
        self.assertEqual(result["verified_edges"], [])

    def test_untraced_terminal_prevents_inventory_completion(self):
        result = normalize([record()], terminal_inventory=[
            {"device": "QF1", "terminal": "2"},
            {"device": "KM1", "terminal": "A1"},
            {"device": "M1", "terminal": "U"},
        ], inventory_declared_complete=True)
        self.assertEqual(result["untraced_terminals"], ["M1:U"])
        self.assertFalse(result["inventory_complete"])

    def test_duplicate_records_keep_each_provenance(self):
        second = record(record_id="E2", source_locator="field-log:line-9")
        result = normalize([record(), second])
        self.assertEqual(len(result["verified_edges"]), 2)
        self.assertEqual({row["record_ids"][0] for row in result["verified_edges"]}, {"E1", "E2"})

    def test_measurement_requires_measurement_id(self):
        result = normalize([record(evidence_type="continuity_test")],
                           source_artifacts=[artifact("continuity_test")])
        self.assertTrue(any("measurement_id" in item for item in result["errors"]))
        self.assertEqual(result["verified_edges"], [])

    def test_case_run_mismatch_is_rejected(self):
        result = normalize([record(run_id="another-run")])
        self.assertTrue(any("case_id/run_id" in item for item in result["errors"]))
        self.assertEqual(result["verified_edges"], [])

    def test_missing_terminal_identity_is_not_reconstructed(self):
        result = normalize([record(to_terminal="")])
        self.assertEqual(result["untraceable_records"][0]["missing_fields"], ["to_terminal"])
        self.assertEqual(result["verified_edges"], [])

    def test_terminal_not_in_inventory_is_reported(self):
        result = normalize([record()], terminal_inventory=[
            {"device": "QF1", "terminal": "2"},
        ])
        self.assertEqual(result["terminals_missing_from_inventory"], ["KM1:A1"])
        self.assertFalse(result["inventory_complete"])

    def test_voltage_measurement_keeps_measurement_receipt(self):
        result = normalize([record(evidence_type="voltage_test", measurement_id="MTR-7")],
                           source_artifacts=[artifact("voltage_test")])
        self.assertEqual(result["verified_edges"][0]["measurement_id"], "MTR-7")
        self.assertEqual(result["verified_edges"][0]["verification_level"], "measurement_verified")


    def test_verified_source_edges_project_into_phase115_graph(self):
        fact = record(relation="feeds", observed_fact_ids=["F-EDGE"])
        manifest = {
            "inventory_id": "INV-1", "source_ref": "panel-trace:rev-A",
            "scope_statement": "All outgoing QF1 terminals in this synthetic fixture.",
            "completeness_basis": "Every terminal in the declared fixture scope was traced.",
            "protected_device_node_id": "QF1-N", "inventory_fact_ids": ["F-INVENTORY"],
            "inventory_declared_complete": True,
            "nodes": [
                {"node_id": "QF1-N", "node_type": "protected_device", "name": "QF1",
                 "device": "QF1", "terminal": "2", "observed_fact_ids": ["F-QF1"]},
                {"node_id": "KM1-N", "node_type": "load", "name": "KM1 coil",
                 "device": "KM1", "terminal": "A1", "observed_fact_ids": ["F-KM1"]},
            ],
        }
        receipt = normalize([fact], terminal_inventory=[
            {"device": "QF1", "terminal": "2"}, {"device": "KM1", "terminal": "A1"},
        ], inventory_declared_complete=True)
        projected = build_parallel_branch_topology_inventory(receipt=receipt, inventory_manifest=manifest)
        self.assertEqual(projected["status"], "projected", projected)
        graph = projected["topology_inventory"]
        self.assertEqual(graph["inventory_status"], "complete")
        self.assertEqual(graph["edges"][0]["from_node_id"], "QF1-N")
        self.assertEqual(graph["edges"][0]["to_node_id"], "KM1-N")
        self.assertEqual(graph["edges"][0]["observed_fact_ids"], ["F-EDGE"])

    def test_drawing_only_connection_cannot_become_phase115_graph_edge(self):
        drawing = record(evidence_type="wiring_diagram", relation="feeds",
                         observed_fact_ids=["F-DRAWING"])
        manifest = {
            "inventory_id": "INV-1", "source_ref": "drawing:rev-A",
            "scope_statement": "Fixture scope.", "completeness_basis": "Declared fixture scope.",
            "protected_device_node_id": "QF1-N", "inventory_fact_ids": ["F-INVENTORY"],
            "inventory_declared_complete": True,
            "nodes": [
                {"node_id": "QF1-N", "node_type": "protected_device", "name": "QF1",
                 "device": "QF1", "terminal": "2", "observed_fact_ids": ["F-QF1"]},
                {"node_id": "KM1-N", "node_type": "load", "name": "KM1",
                 "device": "KM1", "terminal": "A1", "observed_fact_ids": ["F-KM1"]},
            ],
        }
        receipt = normalize([drawing], source_artifacts=[artifact("wiring_diagram")],
                            terminal_inventory=[{"device": "QF1", "terminal": "2"},
                                                {"device": "KM1", "terminal": "A1"}],
                            inventory_declared_complete=True)
        projected = build_parallel_branch_topology_inventory(receipt=receipt, inventory_manifest=manifest)
        self.assertEqual(projected["status"], "blocked")
        self.assertTrue(any("no source-bound verified physical edges" in e for e in projected["errors"]))

    def test_missing_edge_observed_fact_binding_blocks_graph_projection(self):
        manifest = {
            "inventory_id": "INV-1", "source_ref": "panel-trace:rev-A",
            "scope_statement": "Fixture scope.", "completeness_basis": "Declared fixture scope.",
            "protected_device_node_id": "QF1-N", "inventory_fact_ids": ["F-INVENTORY"],
            "inventory_declared_complete": True,
            "nodes": [
                {"node_id": "QF1-N", "node_type": "protected_device", "name": "QF1",
                 "device": "QF1", "terminal": "2", "observed_fact_ids": ["F-QF1"]},
                {"node_id": "KM1-N", "node_type": "load", "name": "KM1",
                 "device": "KM1", "terminal": "A1", "observed_fact_ids": ["F-KM1"]},
            ],
        }
        receipt = normalize([record(relation="feeds")], terminal_inventory=[
            {"device": "QF1", "terminal": "2"}, {"device": "KM1", "terminal": "A1"},
        ], inventory_declared_complete=True)
        projected = build_parallel_branch_topology_inventory(receipt=receipt, inventory_manifest=manifest)
        self.assertEqual(projected["status"], "blocked")
        self.assertTrue(any("requires observed_fact_ids" in e for e in projected["errors"]))

    def test_incomplete_terminal_inventory_cannot_project_complete_graph(self):
        manifest = {
            "inventory_id": "INV-1", "source_ref": "panel-trace:rev-A",
            "scope_statement": "Fixture scope.", "completeness_basis": "Declared fixture scope.",
            "protected_device_node_id": "QF1-N", "inventory_fact_ids": ["F-INVENTORY"],
            "inventory_declared_complete": True,
            "nodes": [
                {"node_id": "QF1-N", "node_type": "protected_device", "name": "QF1",
                 "device": "QF1", "terminal": "2", "observed_fact_ids": ["F-QF1"]},
                {"node_id": "KM1-N", "node_type": "load", "name": "KM1",
                 "device": "KM1", "terminal": "A1", "observed_fact_ids": ["F-KM1"]},
                {"node_id": "M1-N", "node_type": "load", "name": "M1",
                 "device": "M1", "terminal": "U", "observed_fact_ids": ["F-M1"]},
            ],
        }
        receipt = normalize([record(relation="feeds", observed_fact_ids=["F-EDGE"])],
                            terminal_inventory=[
                                {"device": "QF1", "terminal": "2"}, {"device": "KM1", "terminal": "A1"},
                                {"device": "M1", "terminal": "U"},
                            ], inventory_declared_complete=True)
        projected = build_parallel_branch_topology_inventory(receipt=receipt, inventory_manifest=manifest)
        self.assertEqual(projected["status"], "blocked")
        self.assertTrue(any("not reconciled" in e for e in projected["errors"]))


if __name__ == "__main__":
    unittest.main()
