"""Phase116: source-bound topology discovery must not infer connections."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from engine_runtime.topology_evidence_discovery import discover_topology_evidence


class TopologyEvidenceDiscoveryTests(unittest.TestCase):
    def test_component_comention_does_not_create_a_connection(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "observed",
             "statement": "QF1, KM1 contactor coil and clutch rectifier are present."},
        ])
        self.assertEqual(result["explicit_relation_count"], 0)
        self.assertEqual(result["status"], "no_explicit_topology_relation_found")
        mentions = {row["term"] for row in result["asset_mentions"]}
        self.assertIn("QF1", mentions)
        self.assertIn("contactor", mentions)
        self.assertTrue(all(row["mention_status"] == "mention_only_not_topology_node"
                            for row in result["asset_mentions"]))

    def test_explicit_observed_directed_relation_is_only_a_review_candidate(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "observed",
             "source_ref": "field-note:17",
             "statement": "QF1 lower terminal feeds J1 junction."},
        ])
        self.assertEqual(result["explicit_relation_count"], 1)
        edge = result["relation_evidence"][0]
        self.assertEqual(edge["fact_ids"], ["F1"])
        self.assertEqual(edge["discovery_status"], "explicit_relation_requires_physical_review")
        self.assertFalse(edge["may_populate_verified_topology"])
        self.assertEqual(result["completeness"], "not_assessed")

    def test_asset_identifier_mention_is_not_promoted_to_a_topology_node(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "observed",
             "statement": "QF1 and KM1 are mentioned in the maintenance note."},
        ])
        self.assertEqual(result["explicit_relation_count"], 0)
        self.assertEqual({row["term"] for row in result["asset_mentions"]}, {"QF1", "KM1"})

    def test_unknown_fact_cannot_create_edge_but_is_preserved_as_gap(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "unknown",
             "statement": "The downstream load connections have not been traced."},
        ])
        self.assertEqual(result["explicit_relation_count"], 0)
        self.assertEqual(result["unresolved_fact_ids"], ["F1"])
        self.assertEqual(result["unresolved_inspection_gaps"][0]["reason"],
                         "Unknown/unmeasured fact is an inspection gap, not a topology edge.")

    def test_inferred_fact_cannot_create_edge(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "inferred",
             "statement": "QF1 feeds J1."},
        ])
        self.assertEqual(result["explicit_relation_count"], 0)

    def test_chinese_explicit_relation_is_surfaced_but_not_verified(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "observed",
             "statement": "QF1下口供电给J1汇接端。"},
        ])
        self.assertEqual(result["explicit_relation_count"], 1)
        self.assertFalse(result["relation_evidence"][0]["may_populate_verified_topology"])

    def test_duplicate_relation_from_two_facts_retains_both_fact_receipts(self):
        result = discover_topology_evidence([
            {"fact_id": "F1", "epistemic_status": "observed", "statement": "QF1 feeds J1."},
            {"fact_id": "F2", "epistemic_status": "observed", "statement": "QF1 feeds J1."},
        ])
        self.assertEqual(result["explicit_relation_count"], 1)
        self.assertEqual(result["relation_evidence"][0]["fact_ids"], ["F1", "F2"])

    def test_phase94_seven_source_snapshots_do_not_fabricate_topology(self):
        source = Path(__file__).resolve().parents[1] / "blind_tests" / "phase94_inputs" / "phase94_engine_snapshots_v1.json"
        payload = json.loads(source.read_text(encoding="utf-8"))
        self.assertFalse(payload.get("answer_rows_opened"))
        self.assertEqual(len(payload["cases"]), 7)
        for case in payload["cases"]:
            result = discover_topology_evidence(case["engine_snapshot"]["engine_fact_registry"])
            self.assertEqual(
                result["explicit_relation_count"], 0,
                f"{case['case_id']} unexpectedly emitted a topology relation",
            )
            self.assertEqual(result["completeness"], "not_assessed")
            self.assertEqual(result["physical_verification"], "not_performed")


if __name__ == "__main__":
    unittest.main()
