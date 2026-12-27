import unittest

from validate_ec_plan import validate_plan
from compile_ec_plan import compile_plan


def valid_plan():
    return {
        "case_id": "DEV-01",
        "run_id": "RUN-01",
        "minimum_information_request": {
            "request_id": "MIR-1",
            "target_unknown": "连接界面实际结构",
            "question": "现有竣工资料是否明确记录轴与套之间的连接形式？",
            "one_unknown": True,
            "source_type": "existing_record",
            "availability": "confirmed",
            "access_status": "pass",
            "burden": "低：只查现有记录",
            "expected_outcomes": [
                {"outcome": "资料明确为刚性连接", "next_path": "核对刚性连接约束", "mechanism_effects": [
                    {"mechanism_id": "M1", "interpretation": "supports"},
                    {"mechanism_id": "M2", "interpretation": "conflicts"}]},
                {"outcome": "资料明确为摩擦连接", "next_path": "核对摩擦传递能力", "mechanism_effects": [
                    {"mechanism_id": "M1", "interpretation": "conflicts"},
                    {"mechanism_id": "M2", "interpretation": "supports"}]},
            ],
            "alternatives_considered": [
                {"source_type": "external_visual", "reason_rejected": "当前测试设定已有竣工资料可直接读取"}
            ],
            "selected_action_id": "A1"
        },
        "engine_mechanism_ids": ["M1", "M2"],
        "facts": ["轴侧转动、套侧停止"],
        "unknowns": ["连接结构未知"],
        "safety": {"status": "pass", "restrictions": ["仅只读核验"]},
        "target_model": {
            "nodes": ["轴", "连接界面", "套", "负载"],
            "edges": ["轴→连接界面", "连接界面→套", "套→负载"],
            "coverage_limit": "连接形式和负载状态未知",
            "cross_path_coupling_scan": {"reviewed": True, "shared_resource_types_reviewed": ["机械传动", "负载约束", "润滑/冷却"], "mode_difference_present": False, "mode_specific_loads_reviewed": True, "mode_specific_loads": [], "findings": [], "unresolved": ["连接界面形式未知", "下游负载约束未知"], "no_finding_reason": "题面没有提供共享资源拓扑，不能确认具体共因", "conclusion": "已检查共享路径，仍有结构未知项"},
            "peer_comparison_scan": {"reviewed": True, "peer_status": "none", "screening_basis": "审查题面中的设备编号、并联系统和同类单元线索", "trigger_basis": "", "peer_candidates": [], "comparison_dimensions": [], "findings": [], "unresolved": [], "no_peer_reason": "本测试题面没有同机/同型设备对照线索", "conclusion": "已审查自然对照可能性，无可确认对照对象"},
            "thermal_dynamic_scan": {"reviewed": True, "relevance": "relevant", "trigger_basis": "旋转轴系和传动套在运行负载下可能存在动态相对运动", "cold_hot_comparison_considered": True, "dynamic_observables": ["运行状态下轴系相对运动"], "findings": [], "unresolved": ["热态间隙尚未测量"], "conclusion": "已纳入动态几何审查"},
            "state_dependent_path_scan": {"reviewed": True, "operating_states": ["单一故障状态"], "path_differences": [], "unresolved": [], "no_state_difference_reason": "本测试题面没有模式/速度/档位切换信息", "conclusion": "未发现状态依赖传动路径线索"},
            "fracture_damage_scan": {"reviewed": True, "fracture_or_breakage_present": False, "fragments_or_debris_possible": False, "secondary_damage_possible": False, "material_structure_reviewed": True, "material_structure_checks": [], "damage_sequence_hypotheses": [], "unresolved": [], "no_fracture_reason": "测试题面未描述断裂、碎片或二次损伤", "conclusion": "已审查，无断裂序列线索"},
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
            "target_mapping": [{
                "source_role": "信号链输入/输出边界",
                "target_role": "机械扭矩传递输入/输出边界",
                "evidence": "题面给出轴侧转动而套侧停止",
                "target_object": "轴—套连接界面",
                "target_measure": "相对位移/滑差",
                "state_window": "故障发生时",
                "expected": "若传递失效则界面出现相对运动",
                "contrary": "若刚性同步则无相对运动",
                "covered_prediction_ids": ["P1", "P2"],
                "mapping_id": "TM-1",
                "goal": "确认连接界面传递方式并区分竞争机理",
                "instrument_or_source": "现有图纸/BOM及安全测量工具",
                "cost": "低至中",
                "blind_spots": "图纸可能与实物不符",
                "recovery": "资料核对不改变设备状态",
                "atomic": True,
                "mechanism_ids": ["M1", "M2"],
                "coverage_flags": {
                    "covers_cross_path_coupling": False,
                    "covers_peer_comparison": False,
                    "covers_thermal_dynamic": False,
                    "covers_state_dependent_path": False,
                    "covers_fracture_material": False,
                },
                "outcomes": [
                    {"outcome": "刚性连接", "next_path": "核对刚性连接约束", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "一致"},
                        {"mechanism_id": "M2", "interpretation": "不一致"}]},
                    {"outcome": "摩擦连接", "next_path": "核对摩擦传递能力", "mechanism_effects": [
                        {"mechanism_id": "M1", "interpretation": "不一致"},
                        {"mechanism_id": "M2", "interpretation": "一致"}]},
                ],
            }],
        }],
        "mechanism_predictions": [
            {"prediction_id": "P1", "mechanism_id": "M1", "preconditions": ["刚性连接"], "predictions": [
                {"object": "连接界面", "measure": "相对位移", "state_window": "故障时", "expected": "相对运动", "contrary": "保持刚性同步"}
            ]},
            {"prediction_id": "P2", "mechanism_id": "M2", "preconditions": ["摩擦传递"], "predictions": [
                {"object": "摩擦界面", "measure": "滑差", "state_window": "故障时", "expected": "出现滑差", "contrary": "无相对滑动"}
            ]},
        ],
        "actions": [
            {
                "action_id": "A1", "origin": "experience", "experience_id": "E1", "minimum_information_request_id": "MIR-1",
                "purpose": "discriminating", "goal": "确认连接结构",
                "target_boundary": "轴—套界面", "state_window": "停机资料核验",
                "measure": "图纸/BOM连接形式", "instrument_or_source": "现有图纸",
                "safety_status": "pass", "feasibility": "有资料时可执行",
                "cost": "低", "blind_spots": "资料可能缺失",
                "recovery": "无设备状态改变", "decision_basis": "未被其他动作支配",
                "atomic": True, "covers_cross_path_coupling": True, "covers_peer_comparison": False, "covers_thermal_dynamic": True, "covers_state_dependent_path": False, "covers_fracture_material": False, "relevant_mechanism_ids": ["M1", "M2"], "covered_prediction_ids": ["P1", "P2"],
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
                "atomic": True, "covers_cross_path_coupling": True, "covers_peer_comparison": False, "covers_thermal_dynamic": True, "covers_state_dependent_path": False, "covers_fracture_material": False, "relevant_mechanism_ids": ["M1", "M2"], "covered_prediction_ids": ["P1", "P2"],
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
        "generation_audit": {"experience_action_ids": ["A1"], "physical_model_action_ids": ["A2"], "existing_evidence_action_ids": [], "natural_comparator_action_ids": [], "no_experience_action_reason": "", "no_physical_model_action_reason": "", "no_natural_comparator_action_reason": "本测试题面无同机/同型对照线索"},
        "selected_action_id": "A1",
        "counterfactual_challenge": {
            "better_direct_measurement": "故障观察已给出轴套运动差异，动态重复观察增量有限",
            "lower_intrusion_alternative": "先查现有图纸/BOM",
            "negative_result_exclusion_power": "资料缺失不排除任何机理，只说明模型未闭合",
            "omitted_action_check": "已比较动态观察、拆检和负载代理",
        },
        "experience_contribution": {
            "changed_decision": True,
            "action_ids": ["A1"],
            "details": "将信号链边界定位迁移为扭矩传递边界建模",
            "claimed_success": True,
        },
    }


class ECValidatorTests(unittest.TestCase):
    def test_valid_plan_passes(self):
        self.assertEqual(validate_plan(valid_plan()), [])

    def test_minimum_information_request_is_required(self):
        p = valid_plan()
        del p["minimum_information_request"]
        self.assertTrue(any("minimum_information_request is required" in e for e in validate_plan(p)))

    def test_oem_document_request_rejected_when_availability_unknown(self):
        p = valid_plan()
        p["minimum_information_request"]["source_type"] = "OEM_document"
        p["minimum_information_request"]["availability"] = "unknown"
        self.assertTrue(any("availability is confirmed" in e for e in validate_plan(p)))

    def test_minimum_information_request_must_change_path(self):
        p = valid_plan()
        p["minimum_information_request"]["expected_outcomes"][1]["next_path"] = p["minimum_information_request"]["expected_outcomes"][0]["next_path"]
        self.assertTrue(any("must change the next diagnostic path" in e for e in validate_plan(p)))

    def test_selected_action_must_reference_minimum_request(self):
        p = valid_plan()
        p["actions"][0]["minimum_information_request_id"] = "OTHER"
        self.assertTrue(any("must reference the minimum_information_request_id" in e for e in validate_plan(p)))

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





    def test_possible_peer_requires_explicit_trigger_basis(self):
        p = valid_plan()
        p["target_model"]["peer_comparison_scan"]["peer_status"] = "possible"
        p["target_model"]["peer_comparison_scan"]["trigger_basis"] = ""
        self.assertTrue(any("explicit trigger_basis" in e for e in validate_plan(p)))

    def test_thermal_dynamic_scan_required(self):
        p = valid_plan()
        del p["target_model"]["thermal_dynamic_scan"]
        self.assertTrue(any("thermal_dynamic_scan is required" in e for e in validate_plan(p)))

    def test_relevant_thermal_scan_requires_action(self):
        p = valid_plan()
        for action in p["actions"]:
            action["covers_thermal_dynamic"] = False
        self.assertTrue(any("no action addresses it" in e for e in validate_plan(p)))





    def test_compile_plan_generates_and_audits_experience_action(self):
        p = valid_plan()
        p["actions"] = [p["actions"][1]]
        p["dominance"] = []
        p["pairwise_comparisons"] = []
        p["selected_action_id"] = "A2"
        p["minimum_information_request"]["selected_action_id"] = "A2"
        p["actions"][0]["minimum_information_request_id"] = "MIR-1"
        p["generation_audit"]["experience_action_ids"] = []
        p["generation_audit"]["no_experience_action_reason"] = "待编译"
        p["experience_contribution"]["action_ids"] = []
        p["experience_contribution"]["changed_decision"] = False
        p["experience_contribution"]["claimed_success"] = False
        result = compile_plan(p)
        self.assertEqual(result["status"], "compiled")
        self.assertEqual(result["generated_action_ids"], ["EXP-E1-TM-1"])
        generated = next(a for a in result["plan"]["actions"] if a["action_id"] == "EXP-E1-TM-1")
        self.assertEqual(generated["origin"], "experience")
        self.assertEqual(generated["safety_status"], "unknown")
        self.assertEqual(result["plan"]["selected_action_id"], "A2")
        self.assertIn("EXP-E1-TM-1", result["plan"]["generation_audit"]["experience_action_ids"])

    def test_compile_plan_rejects_non_atomic_experience_mapping(self):
        p = valid_plan()
        p["actions"] = [p["actions"][1]]
        p["dominance"] = []
        p["pairwise_comparisons"] = []
        p["selected_action_id"] = "A2"
        p["minimum_information_request"]["selected_action_id"] = "A2"
        p["actions"][0]["minimum_information_request_id"] = "MIR-1"
        p["generation_audit"]["experience_action_ids"] = []
        p["generation_audit"]["no_experience_action_reason"] = "待编译"
        p["experience_contribution"]["action_ids"] = []
        p["experience_contribution"]["changed_decision"] = False
        p["experience_contribution"]["claimed_success"] = False
        p["experiences"][0]["target_mapping"][0]["atomic"] = False
        result = compile_plan(p)
        self.assertEqual(result["status"], "error")
        self.assertTrue(any("atomic must be true" in e for e in result["errors"]))

    def test_engine_prediction_must_be_covered_by_action(self):
        p = valid_plan()
        for action in p["actions"]:
            action["covered_prediction_ids"] = ["P1"]
        self.assertTrue(any("Engine predictions without an action" in e for e in validate_plan(p)))

    def test_passing_experience_must_compile_to_action(self):
        p = valid_plan()
        p["actions"][0]["origin"] = "physical_model"
        p["actions"][0].pop("experience_id", None)
        p["generation_audit"]["experience_action_ids"] = []
        p["generation_audit"]["no_experience_action_reason"] = "人为测试：未生成经验动作"
        self.assertTrue(any("has no derived action" in e for e in validate_plan(p)))

    def test_experience_mapping_must_be_structured(self):
        p = valid_plan()
        p["experiences"][0]["target_mapping"] = ["只写了类比，没有对象和测量量"]
        self.assertTrue(any("must be a structured object" in e for e in validate_plan(p)))

    def test_experience_action_must_cover_mapped_prediction(self):
        p = valid_plan()
        p["experiences"][0]["target_mapping"][0]["covered_prediction_ids"] = ["P1"]
        p["actions"][0]["covered_prediction_ids"] = ["P2"]
        self.assertTrue(any("does not cover its mapped Engine prediction" in e for e in validate_plan(p)))

    def test_fracture_damage_scan_required(self):
        p = valid_plan()
        del p["target_model"]["fracture_damage_scan"]
        self.assertTrue(any("fracture_damage_scan is required" in e for e in validate_plan(p)))

    def test_fracture_or_secondary_damage_requires_action(self):
        p = valid_plan()
        p["target_model"]["fracture_damage_scan"]["fracture_or_breakage_present"] = True
        p["target_model"]["fracture_damage_scan"]["fragments_or_debris_possible"] = True
        p["target_model"]["fracture_damage_scan"]["secondary_damage_possible"] = True
        self.assertTrue(any("no action tests material or damage sequence" in e for e in validate_plan(p)))

    def test_fracture_material_action_clears_gate(self):
        p = valid_plan()
        p["target_model"]["fracture_damage_scan"]["fracture_or_breakage_present"] = True
        p["target_model"]["fracture_damage_scan"]["fragments_or_debris_possible"] = True
        p["target_model"]["fracture_damage_scan"]["secondary_damage_possible"] = True
        p["actions"][0]["covers_fracture_material"] = True
        self.assertFalse(any("no action tests material or damage sequence" in e for e in validate_plan(p)))

    def test_state_dependent_path_scan_required(self):
        p = valid_plan()
        del p["target_model"]["state_dependent_path_scan"]
        self.assertTrue(any("state_dependent_path_scan is required" in e for e in validate_plan(p)))

    def test_unresolved_state_path_requires_action(self):
        p = valid_plan()
        p["target_model"]["state_dependent_path_scan"]["operating_states"] = ["low speed", "high speed"]
        p["target_model"]["state_dependent_path_scan"]["unresolved"] = ["whether different gear pairs are engaged"]
        self.assertTrue(any("no action addresses it" in e for e in validate_plan(p)))

    def test_state_path_action_clears_gate(self):
        p = valid_plan()
        p["target_model"]["state_dependent_path_scan"]["operating_states"] = ["low speed", "high speed"]
        p["target_model"]["state_dependent_path_scan"]["unresolved"] = ["whether different gear pairs are engaged"]
        p["actions"][0]["covers_state_dependent_path"] = True
        self.assertFalse(any("state-dependent operating path" in e for e in validate_plan(p)))

    def test_peer_comparison_scan_required(self):
        p = valid_plan()
        del p["target_model"]["peer_comparison_scan"]
        self.assertTrue(any("peer_comparison_scan is required" in e for e in validate_plan(p)))

    def test_possible_peer_requires_comparator_action(self):
        p = valid_plan()
        p["target_model"]["peer_comparison_scan"]["peer_status"] = "possible"
        p["target_model"]["peer_comparison_scan"]["peer_candidates"] = ["same-station numbered pumps"]
        p["target_model"]["peer_comparison_scan"]["unresolved"] = ["actual peer units and their condition are unknown"]
        errors = validate_plan(p)
        self.assertTrue(any("no action compares peer equipment" in e for e in errors))
        self.assertTrue(any("no natural_comparator action was generated" in e for e in errors))

    def test_natural_comparator_action_is_accepted_and_audited(self):
        p = valid_plan()
        p["target_model"]["peer_comparison_scan"]["peer_status"] = "possible"
        p["target_model"]["peer_comparison_scan"]["trigger_basis"] = "题面明确标注5#泵，提示可能存在同站编号泵组"
        p["target_model"]["peer_comparison_scan"]["peer_candidates"] = ["same-station numbered pumps"]
        p["target_model"]["peer_comparison_scan"]["unresolved"] = ["peer condition needs confirmation"]
        a3 = dict(p["actions"][0])
        a3["action_id"] = "A3"
        a3["origin"] = "natural_comparator"
        a3.pop("experience_id", None)
        a3["peer_basis"] = "同站编号泵可能构成天然对照，需先核实是否同型号/同工况"
        a3["covers_peer_comparison"] = True
        p["actions"].append(a3)
        p["pairwise_comparisons"].extend([
            {"action_a_id": "A1", "action_b_id": "A3", "result": "neither", "reason": "A1核对总体拓扑，A3直接比较同类设备差异"},
            {"action_a_id": "A2", "action_b_id": "A3", "result": "neither", "reason": "A2是动态测量，A3先确认自然对照条件"},
        ])
        p["generation_audit"]["natural_comparator_action_ids"] = ["A3"]
        p["generation_audit"]["no_natural_comparator_action_reason"] = ""
        self.assertEqual(validate_plan(p), [])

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
