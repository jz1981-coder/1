import unittest

from compile_experience_action import compile_experience_actions


def valid_experience():
    return {
        "experience_id": "E-42",
        "trigger_match": "match",
        "mapping_status": "pass",
        "target_mapping": [{
            "mapping_id": "TM-1",
            "source_role": "信号链输入/输出边界",
            "target_role": "液压供油输入/泵输出边界",
            "evidence": "同一运行窗口存在输入压力与输出流量差异",
            "target_object": "泵入口与出口边界",
            "target_measure": "入口绝对压力和出口有效流量",
            "state_window": "故障负载窗口",
            "goal": "区分入口供油不足与泵输出能力异常",
            "instrument_or_source": "已确认的厂家测试口和合适量程仪表",
            "cost": "中",
            "blind_spots": "无法单独排除内部磨损",
            "recovery": "不改变设备状态，测试口按规程复位",
            "atomic": True,
            "mechanism_ids": ["M1", "M2"],
            "covered_prediction_ids": ["P1", "P2"],
            "coverage_flags": {
                "covers_cross_path_coupling": False,
                "covers_peer_comparison": False,
                "covers_thermal_dynamic": False,
                "covers_state_dependent_path": False,
                "covers_fracture_material": False,
            },
            "outcomes": [
                {
                    "outcome": "入口压力低且与流量下降同步",
                    "next_path": "Engine复核入口供油不足机理",
                    "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "与预测一致"},
                        {"mechanism_id": "M2", "interpretation": "尚不能排除"},
                    ],
                },
                {
                    "outcome": "入口压力正常但出口流量低",
                    "next_path": "Engine复核泵内部/控制机理",
                    "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "受到限制"},
                        {"mechanism_id": "M2", "interpretation": "与预测一致"},
                    ],
                },
            ],
        }],
    }


class ExperienceActionCompilerTests(unittest.TestCase):
    def test_compiles_passing_mapping_into_draft_action(self):
        result = compile_experience_actions(valid_experience(), ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "compiled")
        self.assertEqual(len(result["actions"]), 1)
        action = result["actions"][0]
        self.assertEqual(action["origin"], "experience")
        self.assertEqual(action["experience_id"], "E-42")
        self.assertEqual(action["covered_prediction_ids"], ["P1", "P2"])
        self.assertEqual(action["safety_status"], "unknown")
        self.assertNotIn("candidate_status", action)

    def test_unmatched_trigger_generates_no_action(self):
        exp = valid_experience()
        exp["trigger_match"] = "no_match"
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "not_compiled")
        self.assertEqual(result["actions"], [])

    def test_rejected_mapping_generates_no_action(self):
        exp = valid_experience()
        exp["mapping_status"] = "reject"
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "not_compiled")
        self.assertEqual(result["actions"], [])

    def test_non_atomic_mapping_rejected(self):
        exp = valid_experience()
        exp["target_mapping"][0]["atomic"] = False
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("atomic must be true" in e for e in result["errors"]))

    def test_missing_outcome_branch_rejected(self):
        exp = valid_experience()
        exp["target_mapping"][0]["outcomes"] = exp["target_mapping"][0]["outcomes"][:1]
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("at least two branches" in e for e in result["errors"]))

    def test_unknown_engine_prediction_rejected(self):
        exp = valid_experience()
        exp["target_mapping"][0]["covered_prediction_ids"] = ["P1", "P-UNKNOWN"]
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("unknown Engine predictions" in e for e in result["errors"]))

    def test_each_outcome_must_interpret_all_mapped_mechanisms(self):
        exp = valid_experience()
        exp["target_mapping"][0]["outcomes"][0]["mechanism_effects"] = [
            {"mechanism_id": "M1", "interpretation": "一致"}
        ]
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("must interpret every mapped Engine mechanism" in e for e in result["errors"]))

    def test_safety_remains_unknown_until_site_review(self):
        exp = valid_experience()
        result = compile_experience_actions(exp, ["M1", "M2"], ["P1", "P2"])
        self.assertEqual(result["actions"][0]["safety_status"], "unknown")
        self.assertIn("Safety remains unknown", result["notice"])


if __name__ == "__main__":
    unittest.main()
