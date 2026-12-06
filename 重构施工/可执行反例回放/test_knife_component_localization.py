import unittest

from knife_component_localization import (
    KnifeLocalizationError, validate_component_localization,
)

TOPOLOGY = {
    "snapshot_id": "TOPO-1",
    "nodes": [
        {"node_id": "NODE-BRG", "component_id": "BEARING-HOUSING",
         "source_ref": "ASSET-DRAWING-1"},
        {"node_id": "NODE-BASE", "component_id": "BASE-FRAME",
         "source_ref": "ASSET-DRAWING-2"},
    ],
}
ALLOWED = ["ASSET-DRAWING-1", "ASSET-DRAWING-2", "FACT-1"]

def assessment(status="unlocalized"):
    return {
        "localization_status": status,
        "target_node_ids": [],
        "target_component_ids": [],
        "basis_refs": [],
        "rationale": "available evidence does not localize the source",
        "unresolved_boundary": "exact physical origin remains unknown",
    }

class ComponentLocalizationTests(unittest.TestCase):
    def test_missing_topology_allows_only_explicit_unlocalized_result(self):
        result = validate_component_localization(
            assessment=assessment(), topology_snapshot=None, allowed_basis_refs=ALLOWED,
        )
        self.assertEqual("not_established", result["physical_localization_status"])
        self.assertFalse(result["field_verified"])

    def test_component_hypothesis_must_resolve_to_host_topology(self):
        item = assessment("component_hypothesis")
        item.update({
            "target_node_ids": ["NODE-BRG"],
            "target_component_ids": ["BEARING-HOUSING"],
            "basis_refs": ["ASSET-DRAWING-1"],
            "rationale": "topology reference identifies the bearing housing node",
            "unresolved_boundary": "physical damage and causal role remain unverified",
        })
        result = validate_component_localization(
            assessment=item, topology_snapshot=TOPOLOGY, allowed_basis_refs=ALLOWED,
        )
        self.assertEqual(["BEARING-HOUSING"], result["target_component_ids"])
        self.assertEqual("hypothesis_only_not_field_verified", result["physical_localization_status"])
        self.assertFalse(result["field_verified"])

    def test_invented_component_is_rejected(self):
        item = assessment("component_hypothesis")
        item.update({
            "target_node_ids": ["NODE-BRG"], "target_component_ids": ["IMAGINARY-SHAFT"],
            "basis_refs": ["ASSET-DRAWING-1"], "rationale": "claimed component",
        })
        with self.assertRaises(KnifeLocalizationError):
            validate_component_localization(
                assessment=item, topology_snapshot=TOPOLOGY, allowed_basis_refs=ALLOWED,
            )

    def test_component_hypothesis_without_topology_is_rejected(self):
        item = assessment("component_hypothesis")
        item.update({
            "target_node_ids": ["NODE-BRG"], "target_component_ids": ["BEARING-HOUSING"],
            "basis_refs": ["ASSET-DRAWING-1"], "rationale": "claimed component",
        })
        with self.assertRaises(KnifeLocalizationError):
            validate_component_localization(
                assessment=item, topology_snapshot=None, allowed_basis_refs=ALLOWED,
            )

    def test_each_target_node_requires_its_source_ref(self):
        item = assessment("zone_hypothesis")
        item.update({
            "target_node_ids": ["NODE-BRG"], "basis_refs": [],
            "rationale": "candidate zone", "unresolved_boundary": "which component failed",
        })
        with self.assertRaises(KnifeLocalizationError):
            validate_component_localization(
                assessment=item, topology_snapshot=TOPOLOGY, allowed_basis_refs=ALLOWED,
            )

    def test_zone_hypothesis_cannot_claim_exact_component(self):
        item = assessment("zone_hypothesis")
        item.update({
            "target_node_ids": ["NODE-BRG"], "target_component_ids": ["BEARING-HOUSING"],
            "basis_refs": ["ASSET-DRAWING-1"], "rationale": "zone only",
        })
        with self.assertRaises(KnifeLocalizationError):
            validate_component_localization(
                assessment=item, topology_snapshot=TOPOLOGY, allowed_basis_refs=ALLOWED,
            )

if __name__ == "__main__":
    unittest.main()
