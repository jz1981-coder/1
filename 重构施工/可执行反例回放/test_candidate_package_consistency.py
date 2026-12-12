from __future__ import annotations

import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

STARTUP_FILES = {
    "02_L0_v2.44_L0_v0.7-R2_D1-D5修订候选_非现行.txt",
    "03_L1_v2.44_AF同步注.txt",
    "06_引擎状态包与事件接口_v0.2.md",
    "07_元宝普通对话运行协议_v0.8.md",
    "09_统一对话排故引擎执行核心_v1.0.md",
}
CONDITIONAL_FILES = {"05_刀法_七阶段方法论.md"}
OPTIONAL_FILES = {"04_引擎使用说明书_v34.md"}
UPLOAD_FILES = STARTUP_FILES | CONDITIONAL_FILES | OPTIONAL_FILES


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class CandidatePackageConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.readme = read("README_上传说明.md")
        cls.l0 = read("02_L0_v2.44_L0_v0.7-R2_D1-D5修订候选_非现行.txt")
        cls.l1 = read("03_L1_v2.44_AF同步注.txt")
        cls.manual = read("04_引擎使用说明书_v34.md")
        cls.knife = read("05_刀法_七阶段方法论.md")
        cls.interface = read("06_引擎状态包与事件接口_v0.2.md")
        cls.protocol = read("07_元宝普通对话运行协议_v0.8.md")
        cls.core = read("09_统一对话排故引擎执行核心_v1.0.md")
        cls.mapping = read("重构施工/刀法三库经验映射表_C_v0.1.md")
        cls.blind_prompts = read("重构施工/刀法盲测题包_T01-T15_v0.1.md")
        cls.blind_rubric = read("重构施工/刀法盲测评分规程_T01-T15_v0.1.md")

    def test_manifest_separates_startup_conditional_and_optional_files(self) -> None:
        section = self.readme.split("## 当前装载方式：五件启动 + 一件按需 + 一件参阅", 1)[1].split("## 基线与候选的区分", 1)[0]
        startup = section.split("### A. 新对话启动时必需上传（5 件）", 1)[1].split("### B.", 1)[0]
        conditional = section.split("### B. 仅在需要进入 Knife 阶段时上传（1 件）", 1)[1].split("### C.", 1)[0]
        optional = section.split("### C. 仅供参阅，不属于例行运行装载（1 件）", 1)[1].split("**不要上传本 README。**", 1)[0]
        startup_files = set(re.findall(r"^\d+\. `([^`]+)`", startup, flags=re.MULTILINE))
        conditional_files = set(re.findall(r"^- `([^`]+)`", conditional, flags=re.MULTILINE))
        optional_files = set(re.findall(r"^- `([^`]+)`", optional, flags=re.MULTILINE))
        self.assertEqual(STARTUP_FILES, startup_files)
        self.assertEqual(CONDITIONAL_FILES, conditional_files)
        self.assertEqual(OPTIONAL_FILES, optional_files)
        self.assertIn("next_stage=knife", section)
        self.assertIn("不上传不构成缺件", section)

    def test_manifest_blob_shas_match_the_exact_upload_bytes(self) -> None:
        manifest = {}
        for line in self.readme.splitlines():
            match = re.match(r"^\| [^|]+ \| `([^`]+)` \| `([0-9a-f]{40})` \|$", line)
            if match:
                manifest[match.group(1)] = match.group(2)
        self.assertEqual(UPLOAD_FILES, set(manifest))
        for filename in sorted(UPLOAD_FILES):
            data = (ROOT / filename).read_bytes()
            git_blob = hashlib.sha1(
                f"blob {len(data)}\0".encode("utf-8") + data
            ).hexdigest()
            with self.subTest(filename=filename):
                self.assertEqual(manifest[filename], git_blob)

    def test_all_staged_upload_files_exist(self) -> None:
        for path in UPLOAD_FILES:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file(), path)

    def test_base_l0_is_not_mistaken_for_the_candidate_upload(self) -> None:
        section = self.readme.split("### A. 新对话启动时必需上传（5 件）", 1)[1].split("### B.", 1)[0]
        self.assertNotIn("02_L0_v2.45AF_固有分岔与结算对账.txt", section)
        self.assertNotIn("02_L0_v2.44_L0_v0.7-R2_完整候选_非现行.txt", section)
        self.assertIn("02_L0_v2.45AF_固有分岔与结算对账.txt", self.readme.split("## 基线与候选的区分", 1)[1])

    def test_l0_interface_references_resolve_to_packaged_filename(self) -> None:
        self.assertGreaterEqual(self.l0.count("《06_引擎状态包与事件接口_v0.1.md》"), 2)
        self.assertNotIn("重构施工/引擎状态包与事件接口_v0.1.md", self.l0)
        self.assertTrue((ROOT / "06_引擎状态包与事件接口_v0.1.md").is_file())

    def test_manual_paths_match_the_current_candidate_branch(self) -> None:
        self.assertIn("engine-v08-openbook-build-01", self.manual)
        self.assertIn("《06_引擎状态包与事件接口_v0.2.md》", self.manual)
        self.assertIn("《README_上传说明.md》", self.manual)
        self.assertNotIn("重构施工/引擎状态包与事件接口_v0.1.md", self.manual)
        self.assertNotIn("元宝装载件/README_上传说明.md", self.manual)

    def test_l0_contains_both_formula_and_candidate_view_contracts(self) -> None:
        self.assertIn("D1–D5统一结算规则", self.l0)
        for heading in (
            "D1｜候选展示行语义与聚合资格",
            "D2｜拆分后重建",
            "D3｜死亡后重建",
            "D4｜canonical 当前 registration",
            "D5｜展示行身份",
            "D6｜候选行分数与 Σ",
            "D7｜重推与快照重建",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, self.l0)

    def test_supporting_audit_and_replay_assets_are_present(self) -> None:
        required = (
            "重构施工/四模块职责与接口基线_v0.1.md",
            "重构施工/刀法三库经验映射表_C_v0.1.md",
            "重构施工/刀法盲测题包_T01-T15_v0.1.md",
            "重构施工/刀法盲测评分规程_T01-T15_v0.1.md",
            "重构施工/刀法盲测记录模板_T01-T15_3runs_v0.1.md",
            "重构施工/审计报告/E-KB-10_D1-D7_正式裁决与实施规格_v1.1.md",
            "重构施工/可执行反例回放/runtime_trace.py",
            "重构施工/可执行反例回放/identity_resolution_replay.py",
            "重构施工/可执行反例回放/candidate_view_contract.py",
            "重构施工/可执行反例回放/schemas/e_kb_10_dimensional_comparison_v0.2.schema.json",
            "重构施工/可执行反例回放/test_dimensional_comparison_v0_2.py",
            "重构施工/可执行反例回放/test_workflow_security.py",
            "重构施工/可执行反例回放/test_knowledge_hook_receipts.py",
            "重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.5.json",
            "重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.5.json",
        )
        for path in required:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file(), path)

    def test_legacy_python_and_history_paths_are_not_misrepresented(self) -> None:
        self.assertIn("历史 Python 原型资产边界", self.readme)
        self.assertIn("不是可运行的完整 Python 引擎", self.readme)
        self.assertIn("不得据此宣称当前候选分支存在完整可执行 Python 引擎", self.l0)
        self.assertIn("本轮未运行或复验该生成器", self.l1)
        self.assertIn("5-刀法_七阶段方法论.md", self.knife)
        self.assertIn("5-刀法_七阶段方法论.md", self.protocol)
        self.assertIn("当前 GitHub 候选分支中不存在", self.knife)
        self.assertNotIn("重构施工/刀法历史溯源附录_旧方法全文_v1.0.md", self.protocol)

    def test_blind_prompts_and_scoring_key_are_separated(self) -> None:
        self.assertIn("仅含题面，不含评分答案", self.blind_prompts)
        self.assertNotIn("直接失败情形", self.blind_prompts)
        self.assertIn("直接失败情形", self.blind_rubric)
        self.assertIn("每个 T 题至少运行 3 次", self.blind_prompts)
        self.assertIn("未执行，不得宣称通过", read("重构施工/刀法盲测记录模板_T01-T15_3runs_v0.1.md"))

    def test_knife_mapping_table_covers_19_templates_and_states_gaps(self) -> None:
        rows = re.findall(r"^\| 6\.\d+ [^|]+\|", self.mapping, flags=re.MULTILINE)
        self.assertEqual(19, len(rows))
        self.assertIn("非全量逐条语料索引", self.mapping)
        self.assertIn("未发现完整展示安全空载—带载成对对照", self.mapping)
        self.assertIn("未发现直接展示反向复现原故障", self.mapping)
        self.assertIn("Q11「程序/配置克隆与系统迁移」属于", self.mapping)
        self.assertIn("Q#52", self.mapping)
        self.assertIn("D#7713501377699529189", self.mapping)

    def test_d1_d7_source_blob_lineage_is_explicit(self) -> None:
        self.assertIn("835173790db0417cd397e6aad94d65824ef89238", self.readme)
        self.assertIn("17c847b0e4240c9605b1ff6b73db70fff29651ad", self.readme)
        self.assertIn("严格前缀", self.readme)
        self.assertIn("77 行 D1–D7", self.readme)

    def test_candidate_and_supporting_files_are_not_mislabeled_as_production(self) -> None:
        self.assertIn("非现行", self.l0[:1200])
        self.assertIn("非生产发布件", self.readme)
        self.assertIn("施工稿", self.readme)
        self.assertNotIn("cf581401ef6ddee6aeeebb750f92fd2d9f4d8076", self.l1)
        self.assertIn("同一对话", self.protocol)
        self.assertIn("同一对话", self.core)
        self.assertIn("元宝 AI", self.protocol)
        self.assertIn("不得改造成 OpenAI API", self.readme)
        self.assertIn("PROJECT_ARCHITECTURE_BASELINE.md", self.readme)


    def test_stop_receipt_requires_proof_carrying_closure_and_rule_conflict_register(self) -> None:
        for required in (
            "### 2.7 STOP 证据闭合",
            "规则来源一致性核验",
            "v2.45AN",
            "v2.45AH",
            "代表件与标准失效模式全量物化",
            "存活／死刑／疤痕",
            "物理量×触发窗×作业状态",
            "逐件、逐轴、逐支对账",
            "反向审计",
        ):
            with self.subTest(core=required):
                self.assertIn(required, self.core)
        for required in (
            "## 16.3 STOP 闭合差集与规则冲突记录",
            "rule_conflict_register",
            "blocked_by_rule_conflict",
            "failure_mode_row_id",
            "axis_coverage_ledger",
            "component_mechanism_reconciliation",
            "branch_candidate_reconciliation",
            "轴清 n/n",
        ):
            with self.subTest(interface=required):
                self.assertIn(required, self.interface)

    def test_readme_records_resolved_l0_source_namespace_and_no_false_acceptance(self) -> None:
        self.assertIn("v2.45CA", self.readme)
        for source_class in ("SITE_FACT", "ENGINEERING_ASSET", "PROCESS_PRIOR", "VERIFIED_EXTERNAL", "CASE_RECORD"):
            with self.subTest(source_class=source_class):
                self.assertIn(source_class, self.readme)
        self.assertIn("原来源冲突已在候选件内解决", self.readme)
        self.assertNotIn("不得由 Engine 自行选边", self.readme)
        self.assertIn("C133 不能计为补强后的通过样本", self.readme)


if __name__ == "__main__":
    unittest.main()
