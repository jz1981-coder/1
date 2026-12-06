"""Static text-contract tests for L0 v2.45CA source provenance.
These tests validate document wiring only; they do not perform diagnosis or replace Yuanbao reasoning.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
L0_CANDIDATE = ROOT / "02_L0_v2.44_L0_v0.7-R2_D1-D5修订候选_非现行.txt"
L0_BASELINE = ROOT / "02_L0_v2.45AF_固有分岔与结算对账.txt"
L1 = ROOT / "03_L1_v2.44_AF同步注.txt"
STATE = ROOT / "06_引擎状态包与事件接口_v0.2.md"
ENGINE = ROOT / "09_统一对话排故引擎执行核心_v0.8.md"


class SourceProvenanceContractTests(unittest.TestCase):
    def test_candidate_l0_has_five_named_source_classes(self):
        text = L0_CANDIDATE.read_text(encoding="utf-8")
        for token in ("SITE_FACT", "ENGINEERING_ASSET", "PROCESS_PRIOR",
                      "VERIFIED_EXTERNAL", "CASE_RECORD", "v2.45CA"):
            self.assertIn(token, text)
        self.assertIn("谓词来源＝②", text)
        self.assertIn("source_asset_id", text)

    def test_candidate_l0_no_longer_has_ambiguous_blanket_exclusion(self):
        text = L0_CANDIDATE.read_text(encoding="utf-8")
        self.assertNotIn("知识来源闭集①–⑤属 §0⑥", text)
        self.assertIn("唯一例外是 v2.45AN 明确授权②", text)

    def test_baseline_copy_is_also_consistent(self):
        text = L0_BASELINE.read_text(encoding="utf-8")
        self.assertIn("v2.45CA", text)
        self.assertIn("ENGINEERING_ASSET", text)
        self.assertNotIn("知识来源闭集①–⑤属 §0⑥", text)

    def test_l1_contains_traceable_burner_asset_and_scope_limits(self):
        text = L1.read_text(encoding="utf-8")
        for token in ("ENG-COMB-01", "11.16.3", "TD-00-2-0700-0-008",
                      "950063-R2", "32-00049-01", "32M-92007-01", "Second Edition, 2007",
                      "不能把“离子电流低”直接等同于"):
            self.assertIn(token, text)

    def test_state_and_engine_require_asset_level_provenance(self):
        state = STATE.read_text(encoding="utf-8")
        engine = ENGINE.read_text(encoding="utf-8")
        self.assertIn("source_asset_id", state)
        self.assertIn("applicability_scope", state)
        self.assertIn("source_asset_id", engine)
        self.assertIn("ENGINEERING_ASSET", engine)


if __name__ == "__main__":
    unittest.main()
