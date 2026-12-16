"""Guard the v1.35 execution order against accidental reordering."""

from pathlib import Path
import unittest


CORE = Path(__file__).resolve().parents[1] / "09_统一对话排故引擎执行核心_v1.35-exp.1.md"


class EngineV135OrderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = CORE.read_text(encoding="utf-8")

    def test_core_file_exists_and_declares_v135(self) -> None:
        self.assertIn("# 统一对话排故引擎执行核心 v1.35-exp.1", self.text)

    def test_execution_order_places_knowledge_before_formal_mechanisms(self) -> None:
        sequence_start = self.text.index("以下为每轮强制执行编排")
        sequence_end = self.text.index("**禁止恢复 v1.26", sequence_start)
        sequence = self.text[sequence_start:sequence_end]
        tokens = [
            "A 接收与核对输入",
            "B0 关系事实/约束提取",
            "C0 知识与结构预检",
            "B.1 因果模型生成与比较",
            "B.2 条件模块选择",
            "C1 对 B.1/B.2 新暴露触发项做定向补检",
            "B 方向与机理状态重评",
            "D 身份解析与登记",
            "E 证据效力与状态结算",
        ]
        positions = [sequence.index(token) for token in tokens]
        self.assertEqual(positions, sorted(positions))

    def test_c1_retrieval_loops_back_into_causal_model(self) -> None:
        self.assertIn("C1 读取结果后回到 B.1/B.2 重比较", self.text)
        self.assertIn("没有新增触发项时结束回环", self.text)
        self.assertIn("按条目/触发 ID 去重", self.text)

    def test_formal_registration_waits_for_c0_and_c1_closure(self) -> None:
        self.assertIn("只有 C0 完成且所有由 B.1/B.2 新暴露的 C1 触发项均已处置后，才允许进入 D 身份解析与正式登记", self.text)
        self.assertIn("仅在 A、B0、C0 完成后按 §0.1 执行", self.text)


    def test_excerpt_digest_is_not_treated_as_source_authentication(self) -> None:
        self.assertIn("不证明摘录确实来自所声明的源文件", self.text)
        self.assertIn("来源真实性未独立验证", self.text)

    def test_c1_is_triggered_only_by_newly_exposed_items(self) -> None:
        self.assertIn("C1 对这些新增触发项定向检索", self.text)
        self.assertIn("C1 不得重新扫描无关全库", self.text)

    def test_retrieved_knowledge_requires_a_verifiable_excerpt(self) -> None:
        for field in (
            "retrieval_query",
            "retrieval_method",
            "retrieval_result_refs",
            "asset_excerpt",
            "SHA-256",
        ):
            with self.subTest(field=field):
                self.assertIn(field, self.text)


if __name__ == "__main__":
    unittest.main()
