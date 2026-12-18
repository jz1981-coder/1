import unittest

from validate_ec_plan import validate_plan


def valid_plan():
    return {
        "case_id": "DEV-01",
        "run_id": "RUN-01",
        "engine_mechanism_ids": ["M1", "M2"],
        "facts": ["轴侧转动、套侧停止"],
        "unknowns": ["连接结构未知"],
        "safety": {"status": "pass", "restrictions": ["仅只读核验"]},
        "target_model": {
            "nodes": ["轴", "连接界面", "套", "负载"],
            "edges": ["轴→连接界面", "连接界面→套", "套→负载"],
            "coverage_limit": "连接形式和负载状态未知",
            "cross_path_coupling_scan": {"reviewed": True, "shared_resource_types_reviewed": ["机械传动", "负载约束", "润滑/冷却"], "mode_difference_present": False, "mode_specific_loads_reviewed": True, "mode_specific_loads": [], "findings": [], "unresolved": ["连接界面形式未知", "下游负载约束未知"], "no_finding_reason": "题面没有提供共享资源拓扑，不能确认具体共因", "conclusion": "已检查共享路径，仍有结构未知项"},
        },
        "experiences": [{
            "experience_id": "E1",
            "source_id": "source#1",
            "source_grade": "C",
            "source_domain": "电气信号链",
            "source_observation": "输入存在、输出缺失",
            "causal_invariant": "沿传递链比较边界输入/输出",
            "trigger_match": "match",
            "mapping_status": "pass",
            "transferable_part": "边界定位方法",
            "nontransferable_part": "电压值、芯片引脚",
            "misuse_boundary": "目标设备没有对应传递链时不得迁移",
            "target_mapping": ["轴输入→扭矩输入", "传动套→链路输出"],
        }],
        "mechanism_predictions": [
            {"mechanism_id": "M1", "preconditions": ["刚性连接"], "predictions": [
                {"object": "连接界面", "measure": "相对位移", "state_window": "故障时", "expected": "相对运动", "contrary": "保持刚性同步"}
            ]},
            {"mechanism_id": "M2", "preconditions": ["摩擦传递"], "predictions": [
                {"object": "摩擦界面", "measure": "滑差", "state_window": "故障时", "expected": "出现滑差", "contrary": "无相对滑动"}
            ]},
        ],
        "actions": [
            {
                "action_id": "A1", "origin": "experience", "experience_id": "E1",
                "purpose": "discriminating", "goal": "确认连接结构",
                "target_boundary": "轴—套界面", "state_window": "停机资料核验",
                "measure": "图纸/BOM连接形式", "instrument_or_source": "现有图纸",
                "safety_status": "pass", "feasibility": "有资料时可执行",
                "cost": "低", "blind_spots": "资料可能缺失",
                "recovery": "无设备状态改变", "decision_basis": "未被其他动作支配",
                "atomic": True, "covers_cross_path_coupling": True, "relevant_mechanism_ids": ["M1", "M2"],
                "prediction_matrix": [
                    {"outcome": "刚性连接", "next_path": "检查连接约束", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "适用"},
                        {"mechanism_id": "M2", "interpretation": "降低优先级"}]},
                    {"outcome": "摩擦连接", "next_path": "检查摩擦能力和负载", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "不适用"},
                        {"mechanism_id": "M2", "interpretation": "适用"}]},
                ],
            },
            {
                "action_id": "A2", "origin": "physical_model", "purpose": "discriminating",
                "goal": "拆检界面", "target_boundary": "轴—套界面",
                "state_window": "停机隔离后", "measure": "连接件形貌",
                "instrument_or_source": "目视/量具", "safety_status": "pass",
                "feasibility": "需要拆卸", "cost": "高", "blind_spots": "不能还原动态负载",
                "recovery": "按图纸复装", "decision_basis": "侵入性高",
                "atomic": True, "covers_cross_path_coupling": True, "relevant_mechanism_ids": ["M1", "M2"],
                "prediction_matrix": [
                    {"outcome": "连接件损伤", "next_path": "核实损伤机制", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "支持"},
                        {"mechanism_id": "M2", "interpretation": "未排除"}]},
                    {"outcome": "无可见损伤", "next_path": "检查动态传递条件", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "未排除"},
                        {"mechanism_id": "M2", "interpretation": "未排除"}]},
                ],
            },
        ],
        "dominance": [{"dominated_action_id": "A2", "dominating_action_id": "A1", "reason": "先核实结构，低侵入且决定拆检边界"}],
        "pairwise_comparisons": [{"action_a_id": "A1", "action_b_id": "A2", "result": "a_dominates_b", "reason": "A1低侵入并决定A2的具体拆检边界"}],
        "generation_audit": {"experience_action_ids": ["A1"], "physical_model_action_ids": ["A2"], "existing_evidence_action_ids": [], "no_experience_action_reason": "", "no_physical_model_action_reason": ""},
        "selected_action_id": "A1",
        "counterfactual_challenge": {
            "better_direct_measurement": "故障观察已给出轴套运动差异，动态重复观察增量有限",
            "lower_intrusion_alternative": "先查现有图纸/BOM",
            "negative_result_exclusion_power": "资料缺失不排除任何机理，只说明模型未闭合",
            "omitted_action_check": "已比较动态观察、拆检和负载代理",
        },
        "experience_contribution": {
            "changed_decision": True,
            "details": "将信号链边界定位迁移为扭矩传递边界建模",
            "claimed_success": True,
        },
    }


class ECValidatorTests(unittest.TestCase):
    def test_valid_plan_passes(self):
        self.assertEqual(validate_plan(valid_plan()), [])

    def test_missing_matrix_rejected(self):
        p = valid_plan()
        p["actions"][0]["prediction_matrix"] = []
        self.assertTrue(any("prediction_matrix" in e for e in validate_plan(p)))

    def test_unsafe_selection_fails_closed(self):
        p = valid_plan()
        p["safety"]["status"] = "unknown"
        self.assertTrue(any("fail-closed" in e for e in validate_plan(p)))

    def test_rejected_experience_cannot_generate_action(self):
        p = valid_plan()
        p["experiences"][0]["mapping_status"] = "reject"
        self.assertTrue(any("partial/rejected experience mapping" in e for e in validate_plan(p)))

    def test_dominated_action_cannot_be_selected(self):
        p = valid_plan()
        p["selected_action_id"] = "A2"
        self.assertTrue(any("selected action is dominated" in e for e in validate_plan(p)))



    def test_cross_path_coupling_audit_required(self):
        p = valid_plan()
        del p["target_model"]["cross_path_coupling_scan"]
        self.assertTrue(any("cross_path_coupling_scan is required" in e for e in validate_plan(p)))

    def test_unresolved_shared_path_must_affect_action_set(self):
        p = valid_plan()
        for action in p["actions"]:
            action["covers_cross_path_coupling"] = False
        self.assertTrue(any("no action addresses it" in e for e in validate_plan(p)))

    def test_missing_pairwise_comparison_rejected(self):
        p = valid_plan()
        p["pairwise_comparisons"] = []
        self.assertTrue(any("missing pairwise comparisons" in e for e in validate_plan(p)))

    def test_generation_audit_must_account_for_each_action(self):
        p = valid_plan()
        p["generation_audit"]["physical_model_action_ids"] = []
        self.assertTrue(any("omits actions" in e for e in validate_plan(p)))

    def test_non_atomic_action_rejected(self):
        p = valid_plan()
        p["actions"][0]["atomic"] = False
        self.assertTrue(any("must be atomic" in e for e in validate_plan(p)))

    def test_discriminating_action_must_change_path(self):
        p = valid_plan()
        p["actions"][0]["prediction_matrix"][1]["next_path"] = "检查连接约束"
        self.assertTrue(any("does not change the next diagnostic path" in e for e in validate_plan(p)))


if __name__ == "__main__":
    unittest.main()
