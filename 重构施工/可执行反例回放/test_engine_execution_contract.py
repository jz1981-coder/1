import pathlib
import unittest

from runtime_trace import ENGINE_EVENTS, REQUIRED

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = {
    "l0": ROOT / "02_L0_v2.44_L0_v0.7-R2_D1-D5修订候选_非现行.txt",
    "knife": ROOT / "05_刀法_七阶段方法论.md",
    "state": ROOT / "06_引擎状态包与事件接口_v0.2.md",
    "protocol": ROOT / "07_元宝普通对话运行协议_v0.8.md",
    "core": ROOT / "09_统一对话排故引擎执行核心_v1.0.md",
    "manual": ROOT / "04_引擎使用说明书_v34.md",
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
        self.assertIn("统一对话排故引擎执行核心 v1.0", self.core)
        self.assertIn("状态包与事件接口 v0.2", self.state)
        self.assertIn("运行协议 v0.8", self.protocol)
        self.assertIn("Engine 冻结状态包准入", self.knife)
        self.assertIn("06 §16", self.core)
        self.assertIn("07 §6", self.core)
        self.assertIn("09 v1.0", self.protocol)

    def test_root_cause_localization_closes_failure_site_and_origin_factor(self):
        for token in [
            "2.2.2 根因因果闭合",
            "症状/功能偏差",
            "故障传播链",
            "具体失效点与失效形态",
            "形成/触发原因",
            "observed",
            "inferred",
            "unknown",
            "contradicted",
            "具体故障点已证实",
            "形成原因已证实",
        ]:
            with self.subTest(token=token):
                self.assertIn(token, self.core)
        self.assertIn("因果链闭合与形成原因定位", self.protocol)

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

    def test_engine_is_model_reasoning_not_checklist_execution(self):
        for token in [
            "物理因果推理",
            "设备结构",
            "竞争机理",
            "复合因果",
            "三位工程师经验",
            "相容性",
            "直接支持",
            "关键未知",
            "元件级机理",
            "清单填写",
            "不是另一个模型",
        ]:
            self.assertIn(token, self.core)
        self.assertIn("L0", self.core)
        self.assertIn("06/07", self.core)
        self.assertIn("清单填写当作", self.core)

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
        self.assertIn("三位工程师", self.core)
        self.assertIn("一把主刀", self.core)
        self.assertIn("19 类刀型是经验参考", self.core)

    def test_cycle_events_remain_in_interface_and_facts_are_not_fabricated(self):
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
        self.assertIn("fired=not_triggered", self.protocol)
        self.assertIn("STOP-0", self.l0)
        self.assertIn("| `engine_run_manifest` |", self.state)
        self.assertIn("不得伪造", self.core)
        self.assertIn("06/07", self.core)

    def test_l0_authority_and_unapproved_gaps_are_preserved(self):
        self.assertIn("S6", self.l0)
        self.assertIn("D1–D7", self.l0)
        self.assertIn("不新增 L0 判据", self.core)
        self.assertIn("未获批准的 A/B 接口缺口", self.manual)
        self.assertIn("开卷", self.readme)
        self.assertIn("元宝独立盲测", self.runbook)
        self.assertIn("元宝 AI", self.core)
        self.assertIn("PROJECT_ARCHITECTURE_BASELINE.md", self.readme)

if __name__ == "__main__":
    unittest.main()
