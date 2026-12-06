import pathlib
import unittest

from runtime_trace import ENGINE_EVENTS, REQUIRED

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = {
    "l0": ROOT / "02_L0_v2.44_L0_v0.7-R2_D1-D5修订候选_非现行.txt",
    "knife": ROOT / "05_刀法_七阶段方法论.md",
    "state": ROOT / "06_引擎状态包与事件接口_v0.2.md",
    "protocol": ROOT / "07_元宝普通对话运行协议_v0.5.md",
    "core": ROOT / "09_统一对话排故引擎执行核心_v0.7.md",
    "manual": ROOT / "04_引擎使用说明书_v33.md",
    "readme": ROOT / "README_上传说明.md",
    "runbook": ROOT / "重构施工/开卷案例回归规程_v0.2.md",
}

def read(key):
    path = FILES[key]
    if not path.exists():
        raise AssertionError(f"missing required build artifact: {path}")
    return path.read_text(encoding="utf-8")

class EngineExecutionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.l0 = read("l0")
        cls.knife = read("knife")
        cls.state = read("state")
        cls.protocol = read("protocol")
        cls.core = read("core")
        cls.manual = read("manual")
        cls.readme = read("readme")
        cls.runbook = read("runbook")

    def test_version_and_cross_document_wiring(self):
        self.assertIn("统一对话排故引擎执行核心 v0.7", self.core)
        self.assertIn("状态包与事件接口 v0.2", self.state)
        self.assertIn("运行协议 v0.5", self.protocol)
        self.assertIn("Engine 冻结状态包准入", self.knife)
        self.assertIn("06 §16", self.core)
        self.assertIn("07 §6", self.core)
        self.assertIn("09 v0.7", self.protocol)

    def test_four_completion_states_are_separate(self):
        required = [
            "candidate_generation_status",
            "formal_registration_status",
            "candidate_view_status",
            "s6_result",
            "handoff_status",
            "engine_run_manifest",
        ]
        for token in required:
            self.assertIn(token, self.state)
            self.assertIn(token, self.core)
            self.assertIn(token, self.protocol)

    def test_build_pipeline_coverage_is_explicit(self):
        for token in [
            "14 个方向卡片",
            "两遍",
            "九类位置",
            "五链四段",
            "支路枚举",
            "S-G",
            "S-C",
            "STOP",
            "六槽",
            "结构资产",
            "§2 报警码表",
            "§3 现象词表",
            "§4 症状词表",
            "§5 表达模式",
            "S-G1–S-G15",
            "§12.3",
            "S6",
        ]:
            self.assertIn(token, self.core)

    def test_candidate_view_d1_d7_is_wired(self):
        for token in [
            "single_mechanism",
            "jointly_required",
            "candidate_hypothesis",
            "state_re_evaluated",
            "view_row_id",
        ]:
            self.assertIn(token, self.state)
            self.assertIn(token, self.core)
        for token in ["candidate_view_snapshot_created", "candidate_view_rebuilt"]:
            self.assertIn(token, self.state)

    def test_no_knife_without_frozen_context(self):
        for token in ["module_stage=engine_frozen", "next_stage=knife", "handoff_status=frozen"]:
            self.assertIn(token, self.core)
            self.assertIn(token, self.knife)
        self.assertIn("action_context_ref", self.state)
        self.assertIn("action_context_ref", self.knife)
        self.assertIn("不得自行补建候选", self.knife)
        self.assertIn("05 不属于 Engine 冻结前置", self.core)
        self.assertIn("05 v1.1 已实际装载", self.knife)
        self.assertNotIn("05 v1.1 已实际装载并核验；未装载不得进入 Knife", self.core)

    def test_knife_has_only_action_authority(self):
        for token in ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7"]:
            self.assertIn(token, self.knife)
        self.assertIn("不维护正式候选集", self.knife)
        self.assertIn("不裁决机理生死", self.knife)

    def test_cycle_order_and_event_honesty(self):
        for token in [
            "reading_injected",
            "reading_effectiveness_reviewed",
            "dual_layer_reordered",
            "full_matrix_snapshotted",
            "state_packet_reissued",
            "seal_and_backup_reviewed",
            "cycle_audit_completed",
        ]:
            self.assertIn(token, self.state)
            self.assertIn(token, ENGINE_EVENTS)
            self.assertIn(token, REQUIRED)
        self.assertIn("fired=not_triggered", self.core)
        self.assertIn("STOP-0", self.core)
        self.assertIn("三类互斥处置", self.core)
        self.assertIn("| `engine_run_manifest` |", self.state)
        self.assertIn("不得伪造", self.core)

    def test_l0_authority_and_unapproved_gaps_are_preserved(self):
        self.assertIn("S6", self.l0)
        self.assertIn("D1–D7", self.l0)
        self.assertIn("不新增 L0 判据", self.core)
        self.assertIn("未获批准的 A/B 接口缺口", self.manual)
        self.assertIn("开卷", self.readme)
        self.assertIn("元宝独立盲测", self.runbook)

if __name__ == "__main__":
    unittest.main()
