import unittest

from engine_runtime.structure_asset_taxonomy import (
    FIVE_CHAIN_SEGMENT_COORDINATES,
    POSITION_CLASSES,
    POSITION_SUBCLASSES,
    validate_structure_source_credential,
)


class StructureAssetTaxonomyTests(unittest.TestCase):
    def test_all_nine_l0_position_classes_are_closed(self):
        self.assertEqual(len(POSITION_CLASSES), 9)
        for position_class in POSITION_CLASSES:
            if position_class in POSITION_SUBCLASSES:
                subclass = POSITION_SUBCLASSES[position_class][0]
                credential = {
                    "kind": "structure", "position_class": position_class,
                    "position_subclass": subclass, "source_ref": "L1://appendix7",
                }
            else:
                credential = {
                    "kind": "structure", "position_class": position_class,
                    "source_ref": "L0://position-class",
                }
            self.assertIsNone(validate_structure_source_credential(credential))

    def test_appendix_seven_subclasses_are_exact_for_four_position_classes(self):
        for position_class, subclasses in POSITION_SUBCLASSES.items():
            for subclass in subclasses:
                credential = {
                    "kind": "structure", "position_class": position_class,
                    "position_subclass": subclass, "source_ref": "L1://appendix7",
                }
                self.assertIsNone(validate_structure_source_credential(credential))

    def test_unknown_or_missing_subclass_blocks_for_appendix_seven_classes(self):
        missing = validate_structure_source_credential({
            "kind": "structure", "position_class": "连接界面", "source_ref": "L1://appendix7",
        })
        invented = validate_structure_source_credential({
            "kind": "structure", "position_class": "连接界面",
            "position_subclass": "3z invented connector", "source_ref": "L1://appendix7",
        })
        self.assertIn("exact L1 Appendix 7 subclass", missing)
        self.assertIn("invented or missing subclass", invented)

    def test_no_subcategories_are_invented_for_other_five_position_classes(self):
        for position_class in ("动力源", "传输路径", "控制节点", "介质", "调整量"):
            result = validate_structure_source_credential({
                "kind": "structure", "position_class": position_class,
                "position_subclass": "invented child", "source_ref": "L0://position",
            })
            self.assertIn("do not invent a position_subclass", result)

    def test_unknown_position_class_is_rejected(self):
        result = validate_structure_source_credential({
            "kind": "structure", "position_class": "电气侧",
            "position_subclass": "控制回路", "source_ref": "L0://invalid",
        })
        self.assertIn("nine L0 closed classes", result)

    def test_all_five_chains_and_four_segments_are_explicitly_enumerated(self):
        self.assertEqual(len(FIVE_CHAIN_SEGMENT_COORDINATES), 20)
        for coordinate in FIVE_CHAIN_SEGMENT_COORDINATES:
            self.assertIsNone(validate_structure_source_credential({
                "kind": "structure", "five_chain_segment": coordinate,
                "source_ref": "L0://five-chain",
            }))

    def test_unknown_chain_or_segment_is_rejected(self):
        for coordinate in ("control_chain:source_end", "signal_chain:middle", "power_chain:terminal"):
            result = validate_structure_source_credential({
                "kind": "structure", "five_chain_segment": coordinate,
                "source_ref": "L0://bad-chain",
            })
            self.assertIn("five L0 chains", result)

    def test_position_subclass_cannot_float_without_parent_class(self):
        result = validate_structure_source_credential({
            "kind": "structure", "direction_card_id": "D-01",
            "position_subclass": "3a 端子/压接", "source_ref": "L1://appendix7",
        })
        self.assertIn("parent position_class", result)

    def test_structure_credential_cannot_mix_coordinates_or_omit_source(self):
        mixed = validate_structure_source_credential({
            "kind": "structure", "direction_card_id": "D-01",
            "position_class": "动力源", "source_ref": "L0://mixed",
        })
        no_source = validate_structure_source_credential({
            "kind": "structure", "position_class": "动力源",
        })
        self.assertIn("exactly one", mixed)
        self.assertIn("replayable library source_ref", no_source)


if __name__ == "__main__":
    unittest.main()
