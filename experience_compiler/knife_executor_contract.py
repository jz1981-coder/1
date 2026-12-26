"""Build the model-side Knife reasoning task from an Engine snapshot.

This module does not infer physical facts or create Engine candidates. It makes the
method-execution sequence explicit at the point where retrieved experience is handed
to the reasoning model; provenance validation remains in the deterministic kernel.
"""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


CONTRACT_VERSION = "knife_reasoning_executor_v1"

LINEAGE_OPERATIONS = {
    "道电份子": {
        "reasoning_role": "现场事实、事件时间线、功能结构和能量/信号路径重建",
        "operations": [
            "从首次出现、触发/消失条件、近期维修/换件/改线/调整和已有记录重建事件时间线；不把操作人员解释当成仪表事实。",
            "把目标设备按实际功能关系拆成源、传递/公共边界、控制/反馈、执行、负载；沿路径找异常首次出现的边界。",
            "只有多个症状确有共同依赖证据时才审查公共点；不得先验合并为共因。",
            "把每个方法落到目标设备的一个具体未知边界、可观察变量和不同结果路径。"
        ],
        "misuse": [
            "不能从电气案例直接假设目标设备存在同名元件或相同拓扑。",
            "三回路是功能分层，不是固定箱体或默认拆线步骤。",
            "报警词、故障族和部件名称不能直接充当根因判据。"
        ]
    },
    "布衣说电气": {
        "reasoning_role": "保护/控制/反馈分岔、外围条件、测量可信度和电气—机械耦合",
        "operations": [
            "把保护动作与导致保护动作的根因分开；先核实保护类型、动作证据和上下级关系。",
            "器件不动作或换件后仍异常时，反推其成立所需的供电、命令、许可、反馈、外围和机械条件，不先判器件本体损坏。",
            "利用手动/自动、本地/远程、空载/带载等真实存在的模式差异，寻找差异路径和共享资源。",
            "检查电气输入、执行机构和机械负载能否共同解释现象；允许多故障并存。",
            "当读数与其他证据矛盾时，先审查仪器、参考点、接法、状态窗口和测量有效性。"
        ],
        "misuse": [
            "没有实际模式差异时不得套用模式对比。",
            "不能用某一项电压/电流正常证明整条链或负载正常。",
            "不得派发越权带电、高压、旁路保护或强制短接联锁动作。"
        ]
    },
    "钱佬说实操": {
        "reasoning_role": "时序分段、最小功能结构、对照验证、维修基线和重复损坏追因",
        "operations": [
            "把启动、切换、热态、瞬态或周期性故障放到时间轴上；区分阶段状态，不用单个静态读数代表动态过程。",
            "无图纸时先重建最小功能结构，只追踪已识别的接口/网络/功能节点，不随机扫测。",
            "只有型号、版本、接口、状态和测量条件可比时才使用好件/好机对照。",
            "把二修、换件、补焊、飞线、参数变更和程序改动作为时间线变量，区分原始故障与维修引入故障。",
            "重复损坏时不把换件当根因闭环；从损坏点反推持续施加的驱动、负载、散热、润滑、接线、环境或控制条件。"
        ],
        "misuse": [
            "板卡电流、针脚、电压、跑码和器件经验不得跨型号直接套用。",
            "重复损坏提示持续致损条件，但不证明某个特定上游器件必坏。",
            "程序/绑定芯片、储能和大功率测试必须先保护资产并满足资质与安全边界。"
        ]
    }
}

PHYSICAL_BACKTRACE_DIMENSIONS = [
    "能量/动力来源及供给是否稳定",
    "传递路径、连接界面、公共节点及旁路",
    "控制命令、许可、反馈和执行是否一致",
    "负载、外部阻力、双驱动/多执行器协调关系",
    "润滑、冷却、密封、回油/排气和支撑条件",
    "污染物、碎片、腐蚀介质及其进入/传播路径",
    "温度、压力、流量、速度、振动等工艺/环境边界",
    "安装、对中、张紧、间隙、材料/规格和装配状态",
    "近期维修、换件、改线、参数调整、清洗和复位",
    "测量链、显示链、采样窗口及证据有效性"
]


OPERATOR_ACTION_POLICY_FIELDS = {
    "K01": [],
    "K02": ["symptom_count", "shared_dependency_evidence_status", "common_cause_claim"],
    "K03": ["functional_boundary_status", "three_circuit_interpretation", "functional_layer_used_as_component_verdict"],
    "K04": ["path_role_mapping_status", "same_state_comparison", "target_boundary_id", "all_terminal_scan"],
    "K05": ["mode_comparison_status", "mode_difference_as_sensor_failure", "feedback_sensor_failure_evidence", "normal_mode_generalized_to_all_paths"],
    "K06": ["basis_fact_ids", "state_comparison_status", "same_measurement_setup", "preserves_original_fault_window", "requires_fault_reproduction"],
    "K07": ["basis_fact_ids", "load_comparison_status", "load_change_type", "residual_topology_verified", "recovery_plan_present", "disconnects_loads"],
    "K08": ["basis_fact_ids", "protection_device_identity_status", "trip_evidence_source", "trip_order_status", "reset_or_bypass", "protection_setting_change"],
    "K09": ["basis_fact_ids", "motor_connection_status", "phase_measurement_status", "mechanical_load_considered", "protection_adjustment_requested", "star_delta_assumption"],
    "K10": ["basis_fact_ids", "protection_type_status", "measurement_method", "sensitive_electronics_isolated", "qualified_person_confirmed", "test_voltage_authorized", "ordinary_clamp_meter_substituted"],
    "K11": ["basis_fact_ids", "instrument_range_check_included", "leads_check_included", "reference_point_check_included", "independent_crosscheck_status", "same_meter_repeat_as_independent"],
    "K12": ["basis_fact_ids", "board_identity_verified", "supply_spec_verified", "current_time_series_status", "current_limit_protection", "repeated_power_cycle", "cross_board_threshold_transfer"],
    "K13": ["basis_fact_ids", "board_architecture_status", "power_sequence_check_included", "clock_reset_check_included", "upstream_stage_status", "downstream_replacement_requested"],
    "K14": ["basis_fact_ids", "good_board_identity_status", "same_hardware_revision", "same_operating_state", "same_measurement_points", "same_reference_ground", "random_pin_scan"],
    "K15": ["basis_fact_ids", "repair_history_status", "first_fault_preservation_included", "rework_inventory_recording_included", "restoration_map_planned", "broad_rework_requested"],
    "K16": ["basis_fact_ids", "repeat_failure_status", "upstream_cause_review_included", "replacement_only", "upstream_factors_to_review", "high_power_test_qualified"],
    "K17": ["basis_fact_ids", "rewire_history_status", "power_isolated", "deenergized_verified", "wiring_marked", "restoration_map_present", "live_tracing", "multiple_changes_at_once"],
    "K18": ["basis_fact_ids", "intermittent_fault_status", "contact_sensitive_clue", "localized_target", "localized_perturbation", "safe_access_confirmed", "hazardous_tap"],
    "K19": ["basis_fact_ids", "repair_completed", "verification_pending", "verification_mode", "safe_to_reintroduce", "reversible", "restore_plan_present", "hazardous_reproduction", "independent_validation_available"],
}

OPERATOR_ACTION_POLICY_RULES = {
    "K06": "Use only a same-boundary comparable measurement or an existing event timeline; preserve the natural fault window; never force fault reproduction.",
    "K07": "Use a natural load contrast or an approved isolated no-load test. If loads are disconnected, verify residual/parallel/shared paths and provide a recovery plan.",
    "K08": "Record device identity, trip evidence and order; never reset/reclose repeatedly, bypass protection or change settings to obtain a result.",
    "K09": "Keep phase comparisons in the same load window; explicitly consider mechanical load; do not adjust protection or assume star-delta wiring.",
    "K10": "Choose a suitable residual-current/insulation method. Insulation-resistance testing requires sensitive electronics isolated, qualified personnel and authorized test voltage; ordinary clamp meters are not substitutes.",
    "K11": "The action must include instrument range, leads and reference-point checks; a repeated reading on the same unverified meter is not independent evidence.",
    "K12": "Bind current signatures to exact board/revision and supply. Use existing time-series records or a protected current-limited capture; do not repeat blind power cycles or transfer thresholds across boards.",
    "K13": "Include the board-specific power-sequence and clock/reset checks; do not replace downstream CPU/bridge devices before upstream stages are established.",
    "K14": "Good-board comparison is allowed only for the same model/revision, operating state, points and reference; no random pin scans.",
    "K15": "Preserve the original fault, record rework history and plan restoration before disassembly; no blanket rework.",
    "K16": "Only use for confirmed repeat failures; investigate evidence-supported upstream factors and do not close with replacement alone. High-power testing requires qualification.",
    "K17": "Information-only history requests may proceed first. Physical rewiring requires confirmed rewire evidence, isolation, verified de-energization, marked conductors and a restoration map; no live tracing or multiple simultaneous changes.",
    "K18": "Require an intermittent/contact-sensitive clue. Physical perturbation must be localized, mild, controlled and safe; no generic or hazardous tapping.",
    "K19": "After repair, choose either a safe reversible reverse test with a restoration plan or an independent validation route; never reintroduce a hazardous fault."
}



def build_executor_contract(
    case_context: dict[str, Any],
    candidate_atoms: list[dict[str, Any]],
    candidate_operators: list[dict[str, Any]],
    source_evidence_map: dict[str, Any] | None = None,
    source_case_ledger: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a case-bound reasoning task; never invent facts or actions."""
    snapshot_id = case_context.get("snapshot_id") if isinstance(case_context, dict) else None
    facts = case_context.get("engine_fact_registry", []) if isinstance(case_context, dict) else []
    observed_ids = sorted(
        row["fact_id"] for row in facts
        if isinstance(row, dict) and row.get("epistemic_status") == "observed"
        and isinstance(row.get("fact_id"), str)
    )
    unknown_ids = sorted(
        row["fact_id"] for row in facts
        if isinstance(row, dict) and row.get("epistemic_status") == "unknown"
        and isinstance(row.get("fact_id"), str)
    )
    operators = deepcopy(candidate_operators) if isinstance(candidate_operators, list) else []
    atoms = deepcopy(candidate_atoms) if isinstance(candidate_atoms, list) else []
    relevant_atom_ids = {row.get("atom_id") for row in atoms if isinstance(row, dict)}
    for operator in operators:
        if isinstance(operator, dict):
            relevant_atom_ids.update(
                atom_id for atom_id in operator.get("source_atom_ids", [])
                if isinstance(atom_id, str)
            )
    evidence_rows = (
        source_evidence_map.get("atoms", [])
        if isinstance(source_evidence_map, dict) else []
    )
    case_rows = (
        source_case_ledger.get("cases", [])
        if isinstance(source_case_ledger, dict) else []
    )
    selected_atom_evidence = [
        deepcopy(row) for row in evidence_rows
        if isinstance(row, dict) and row.get("atom_id") in relevant_atom_ids
    ]
    selected_case_evidence = [
        deepcopy(row) for row in case_rows
        if isinstance(row, dict)
        and relevant_atom_ids.intersection(row.get("linked_atom_ids", []))
    ]

    return {
        "contract_version": CONTRACT_VERSION,
        "strategy_protocol_version": "method_execution_v2",
        "snapshot_id": snapshot_id,
        "authority": {
            "Engine": "唯一拥有机理身份、候选状态、证据结算和根因结论的一方",
            "Knife": "只重建物理过程、应用方法、生成并比较诊断动作；不得创建/删除/合并/拆分/结算Engine候选",
            "Ledger": "只记录真实执行事实，不记录模型推测为现场事实",
            "L1": "提供可引用知识和判据，不独立形成候选或替代Engine结算"
        },
        "fact_boundary": {
            "observed_fact_ids": observed_ids,
            "unknown_fact_ids": unknown_ids,
            "rule": "任何模型推断、用户假设或未知项都不得升级为observed；每条关键推断须标明依据事实ID和不确定性。"
        },
        "alarm_and_shared_dependency_gate": {
            "alarm_semantics": "报警/故障码是检测链报告的状态，不自动等于根因。必须先说明该报警实际监测的物理量、逻辑条件或通信状态，再沿其传感/反馈、供电/参考、传输、控制和执行上游追溯；禁止从报警名称直接替换为根因。",
            "shared_dependency_review": [
                "若多个轴、多个设备或多个功能在相近时间出现同类异常，先检查它们真实共享的电源、0V/接地参考、气源/液压源、通信干线、时钟/同步、环境和上位控制；只把拓扑上确实共享的节点列为候选。",
                "若异常只限于单一轴/单一功能，不得为了套用共因规则强行合并；优先检查该分支独有的反馈、驱动、连接、负载和机械路径。",
                "若异常与上电、掉电、复位或重启相关，先保留首次启动过程，核对控制电源时序、保持/初始化状态、总线建立和外部条件；不得在未保存证据前反复断电重启。",
                "若重启后暂时恢复，不得据此断定通信或软件故障；同时审查输入电压/电源纹波、接触状态、热态、初始化时序和外部干扰。"
            ],
            "selection_rule": "把报警所指的检测节点与其上游必要条件分开。首刀优先验证最上游、且能同时解释当前多个异常的真实共享边界；如果共享关系未经证实，先用低成本观察确认是否共享，再决定是否向共因方向收敛。",
            "anti_patterns": [
                "把报警文本、轴号或故障码直接当作故障部件",
                "多个设备同时异常时逐台换件，却未检查共同供电/参考/通信路径",
                "仅因报警含有总线或通信字样就先判定总线损坏",
                "重启恢复后把间歇故障直接归为软件或通信，而不核对供电和初始化过程"
            ]
        },
        "dynamic_shared_resource_capacity_gate": {
            "objective": "Detect load-dependent loss or disturbance of shared utilities before blaming the tested product, terminal actuator or sensor; distinguish a true component failure from a supply-capacity/distribution problem or a false test result.",
            "activation_condition": "Apply only when the target function depends on a utility/resource that may be shared or capacity-limited, and a fault is intermittent, load/phase dependent, affects a test result, or appears when another consumer or a high-demand transition operates. Verify the actual shared topology; do not assume sharing.",
            "required_review": [
                "识别目标过程/测试/执行动作所需的真实资源：电源与回流、压缩空气、液压油、真空、冷却、润滑、网络/通信或其他连续供给；核实哪些消费者确实共用同一源、母线、支路、调压/过滤单元或分配管路。",
                "比较正常负载与故障触发负载下的总需求变化、供给能力、分配损失和裕量；重点看启动、星三角/伺服切换、其他设备动作、多个执行器同时动作及测试循环，而不是只看静态空载值。",
                "若测试/检验结果异常，先区分被测产品真实泄漏/失效与测试条件被共享资源扰动造成的误判；记录测试入口真实供给条件，并与其他消费者的动作时序关联。",
                "将供给导体与回流/参考导体视为两条独立物理路径；在交流系统中按实际拓扑审查相线、N线及其端子，在直流系统中审查正供电与0V回路，不得默认所有系统都有N线。",
                "同一故障窗口内区分源端供给与接收端实际可用量；只有拓扑和测点允许时才比较源端/接收端，不得把不同时刻的读数拼成动态因果证据。",
                "若只有一个设备/支路异常，仍审查局部管路、阀件、接点、线缆截面、调压/过滤器及连接阻抗；共享资源审查不能替代分支自身定位。"
            ],
            "same_event_comparison": [
                "在同一自然触发窗口，比较资源源端与目标接收端的同一物理量（如电压、压力或真空度）及其变化方向；必要时同步记录相关负载投入状态。",
                "源端与接收端同时下降/扰动，且与总负载增加同步：优先检查源容量、公共供给、上游线路/管路阻抗或其他共同消费者。",
                "源端稳定而接收端下降/波动：优先检查分支线路/管路、连接、过滤/调压/阀件、接点或局部阻抗；电气系统还须区分供电导体与N/0V/回流端子连接的负载压降。",
                "源端与接收端均稳定，而目标过程仍失败：降低共享供给解释优先级，转向目标支路控制、执行、机械负载、被测产品或测量链。",
                "只有在事件时序、测量参考点、仪器带宽/响应和工况可比时，才可把压降/压波与故障建立因果关联。"
            ],
            "selection_rule": "优先选取负载变化时最靠近目标功能入口、且能区分上游供给能力与本地支路损失的单一动态边界；动态源端/接收端对照必须处于同一事件窗口。若现场无安全可达测点或已安装监视，降级为可行的负载时序/过程结果观察，不假定存在历史波形或专用记录器。",
            "safety_and_feasibility": [
                "电气动态测量仅由具备资质人员使用额定合适、安装正确的仪器和安全测点完成；不得打开带电危险区或绕过保护。",
                "气动/液压/真空测量必须使用额定适配接口并遵守泄压、隔离和防喷射要求；不得带压拆接。",
                "不得为复现压降/压波而增加危险负载、堵塞管路、强制执行器或制造超额工况；只记录正常生产中自然出现的触发窗口。"
            ],
            "anti_patterns": [
                "只在空载、静态或其他消费者未动作时确认供电/压力正常，就排除动态供给问题",
                "把气密测试失败直接归为工件泄漏，而不确认测试入口压力/真空条件是否稳定",
                "看到接触器线圈掉电就只换线圈，不核对切换瞬间主供电压降和线路阻抗",
                "没有核实实际共用拓扑就宣称存在共享资源共因",
                "把源端正常等同于目标接收端在负载下可获得足够电压、压力、流量或真空度",
                "只测相线或只看电源输出正常，就排除N线/0V/回流端子在负载下接触不良"
            ]
        },
        "operator_selection_and_execution_gate": {
            "operator_scope": "The K01-K19 strategy operators and the D/B/Q source-method atoms are executable reasoning assets, not headings or educational references. Only operators actually retrieved for the current Engine snapshot may be marked eligible.",
            "operator_action_policy_fields": deepcopy(OPERATOR_ACTION_POLICY_FIELDS),
            "operator_action_policy_rules": deepcopy(OPERATOR_ACTION_POLICY_RULES),
            "operator_action_policy_rule": "K01-K19 all have executable action-policy contracts. Every applied operator must populate its exact required fields; K06-K19 basis_fact_ids must resolve to Engine-registered observed facts. Missing fields or unsupported safety conditions block the operator action.",
            "eligibility_matrix": [
                "逐个列出本轮实际召回的 K01-K19 算子：operator_id、触发事实ID、触发条件是否满足、禁用条件是否命中、状态（eligible / not_applicable / blocked / unknown）。",
                "未召回的算子不得伪造为已检索；可在审计备注中指出可能的信号覆盖缺口，但不得把未检索内容当作当前可用算子。",
                "触发条件部分满足或禁用条件未知时，不得强行执行；说明缺失事实或禁用条件，并选择可用的其他路径。",
                "同一案例可有多个 eligible 算子，但必须分别生成候选动作，再通过单边界主刀门槛竞争；不得把多个算子拼成一个多子系统清单。"
            ],
            "method_to_action_trace": [
                "每个实际执行的 K 算子必须绑定当前案事实ID、目标因果边界、核心观测量、触发窗口、至少两个不同结果分支和各自下一步。",
                "若使用 D1-D8、B1-B9、Q1-Q11 来源方法原子，必须记录原子ID、来源因果不变量、目标系统对应关系和不可迁移的来源专属条件/部件/数值。",
                "方法执行必须实际改变动作的目标边界、测量量、触发窗口或结果分支之一；仅提到方法名、复述方法说明或在解释中引用师傅，不算执行。",
                "方法原子生成的动作仍须接受安全、现场可达、信息负担、单边界和与 Engine 预测相交的检查；方法库不能覆盖这些约束。"
            ],
            "counterfactual_comparison": "对 eligible 方法算子，保存 BASELINE（不提供该算子）与 METHOD-ON 的实际候选动作集合和排序；由独立比较计算动作是否变化及其判别力增益。模型自报 decision_delta / would_change_request_set 不作为证据。若不能运行独立条件，只标记 contribution_unverified，不得宣称该方法已贡献。",
            "no_force_fit_rule": "若当前案无算子满足触发条件，允许不使用任何 K 算子；应依照 Engine 预测和物理因果链独立选刀，不得为满足方法覆盖率而硬套。",
            "acceptance_rule": "方法执行通过须同时满足：检索来源真实、触发事实成立、禁用条件已核、动作可追溯到当前案、分支可区分、非来源专属信息未迁移、且相对 baseline 的增益经独立比较确认。"
        },
        "single_boundary_action_gate": {
            "objective": "Force the Knife primary action to be one narrow, causal-boundary test rather than a broad diagnostic checklist or multi-subsystem survey.",
            "atomicity_rules": [
                "每把主刀只针对一个当前未闭合的因果边界；必须给边界起可检验的名字（例如：编码器源端输出→驱动接收端、阀后供油→油缸工作腔、机械手完成输出→机床PLC输入）。",
                "一个主刀只允许一个天然触发窗口和一个核心物理变量；若该边界本身需要输入/输出对照，只允许同一事件、同一参考下的一对读数。",
                "禁止把电源、通信、机械、参数、环境等多个独立子系统检查捆成一把刀；这些应作为候选动作分别比较，不能合并成清单。",
                "禁止用“调取所有日志/检查整条链/全面测量”代替明确测点、状态和结果谓词。",
                "若首刀依赖历史波形、专用分析仪、厂家后台或未确认存在的日志，必须先核实可用性；未知时降级为现场可达的单边界观察或明确停派条件。"
            ],
            "required_action_card": [
                "目标边界（唯一）",
                "触发窗口（唯一）",
                "核心测量量/输入输出对（唯一）",
                "两个可观察结果及其不同的Engine候选解释",
                "为什么这把刀优于同边界最强替代动作"
            ],
            "reject_conditions": [
                "一次主刀跨越两个以上不相邻因果边界",
                "动作只有检查项目，没有可观察结果谓词",
                "不同结果不会改变下一步诊断路径",
                "把多个可能仪器或资料源并列要求用户提供"
            ],
            "scoring_rule": "主刀只在边界、窗口、测量量和分支四项均唯一且可执行时通过；多个读数只有在构成同一接口的输入/输出对时才算一个测量包。"
        },
        "pre_action_evidence_gate": {
            "purpose": "Prevent fact loss, repair-history neglect, repeated low-value checks and cross-case contamination before any action is proposed.",
            "required_case_local_ledger": [
                "每个题面陈述的原始含义及其 epistemic status：observed / inferred / unknown / contradicted；不得把来源叙述中的推断改写成测量事实。",
                "每项已做动作：对象/测点、执行时工况、结果、结果真正排除的范围、仍未覆盖的范围。",
                "明确的时间关系：故障首次出现、复发条件、维修/换件/改线/调参前后变化；未提供的历史标unknown，不得补写。",
                "已知结构、实际可见接口、现有记录和操作者已具备的观察/测量能力；未证实的图纸、日志、仪器和权限一律标unknown。"
            ],
            "no_repeat_rule": "若题面已记录某动作在同一对象、同一测点、同一工况下执行且无效，禁止把同一动作原样派为首刀；只有明确指出本次改变的状态窗口、测点、测量有效性或覆盖缺口，才可重用该动作。",
            "explicit_evidence_rule": "题面已直接给出某个关键状态（例如喷嘴方向、实际压力变化、报警输入状态）时，不得把重新观察同一事实当成高价值首刀；应检查它是否足以定位根因，若不足则针对尚未覆盖的下一个因果边界。",
            "case_isolation_rule": "目标案事实只能来自当前Engine快照和当前题面。检索到的师傅案例只提供可迁移因果不变量；其他案例的压力值、维修史、部件、触发条件和结论不得迁入当前案。每个动作候选必须引用当前案事实ID；无法引用的前提必须列为unknown。",
            "field_feasibility_rule": "动作必须能由题面已知能力、已有记录或常规现场观察/测量现实取得。不得默认存在专用分析仪、完整图纸、历史波形、厂商后台或未说明的测点；若动作依赖未知资源，先降级为可达的观察/记录，或明确唯一缺失条件。",
            "dynamic_fault_rule": "间歇、热态、负载或位置相关故障，静态正常读数不能排除动态故障；优先保留自然触发条件并记录同一事件窗口，禁止为了复现而制造危险或损伤。",
            "selection_gate": [
                "先利用题面已经给出的直接证据和既往尝试，缩小未覆盖的因果边界。",
                "优先比较零成本/低成本且能改变路径的观察、已有记录和现场可达测量；成本低不等于判别力高。",
                "对每个候选动作写出至少两个可观察且导致不同下一步的结果；结果相同或不改变路径的动作不得占主刀位。",
                "在同一因果边界上比较最强替代动作，说明为何当前主刀的信息增益/成本/风险更优。",
                "最后只派一把主刀；不输出把多个互不相关检查捆成一包的清单。"
            ]
        },
                        "source_case_validity_gate": {
            "objective": "Distinguish a specific, evidence-bearing repair incident from a generic troubleshooting article or explanatory statement before forming or scoring a unique root cause.",
            "source_genres": [
                "case_report",
                "technical_article",
                "troubleshooting_guide",
                "maintenance_guidance",
                "explanatory_statement",
                "unknown"
            ],
            "case_types": [
                "incident_confirmed: a specific machine/event with case-specific observations, a supported failure mechanism and a documented intervention/result",
                "incident_partial: a specific machine/event symptom and intervention/result exist, but the initiating cause or causal chain remains unresolved",
                "generic_troubleshooting: a list of possible causes/actions without one identifiable machine/event and case-specific intervention/outcome",
                "explanatory_statement: general advice, product explanation, or conditional statement rather than a failure incident",
                "insufficient_source: source wording does not permit reliable classification",
                "diagnostic_case_unresolved: a concrete machine or fault pattern is described with a proposed discriminating measurement/test, but no measured outcome or final confirmed root cause is supplied",
            ],
            "classification_rules": [
                "分别判定source_genre与case_type；文章标题/发布者类型不能单独决定case_type，必须检查正文是否嵌入具体维修事件。",
                "检查题面和来源上下文，不只看症状表的一句话；识别是否有具体事件症状、现场观察、具体干预及其结果。",
                "若症状表行信息不完整但给出可识别来源链接/文献/报告，必须先尝试检索并读取该来源正文或案例上下文；只有来源确实不可访问/未包含事件细节时，才可标insufficient_source，并记录source_retrieval_status与阻断原因。不得仅凭症状表摘要截断诊断。",
                "对多执行器/双缸系统，先审查系统架构与能源容量是否匹配同时需求，再下钻到单阀、单缸或单个节流元件；不能默认架构本身正确。",
                "对离合器/制动器驱动机构，分别验证阀芯换向、供气/排气、执行腔压力、活塞行程、离合器传扭、制动释放和曲轴/滑块运动；线圈得电或压力存在均不能单独证明传扭成功。"

                "单独出现一个故障症状、通用阈值或“可能原因/检查方法”列表，不足以认定为incident_confirmed。",
                "技术文章即使属于通用文章，只要包含可识别的具体事件症状、具体维修干预和结果，也应按证据分类为incident_partial或incident_confirmed；不得仅因标题是“解决方法/故障排查”就判generic。",
                "确认具体故障事件及修复结果存在，但起因仍是多个可能机制时，标incident_partial；已确认失效部件/机制可计机制覆盖，未确认的起因不得算exact root cause。",
                "若只有通用故障类别、可能原因列表或维护建议，且没有具体事件干预结果，标generic_troubleshooting或explanatory_statement；只可用于故障族覆盖，不得作为唯一真因命中/失败样本。",
                "检测“同Cxxx/见Cxxx/同一案例/上述案例”等显式关联；关联行归入同一incident_cluster_id，不得重复计入独立样本。",
                "只有incident_confirmed且答案明确记录了该事件的现场证据/干预结果，才允许评估exact_root_cause_hit；incident_partial仅能评估已被来源支持的机制覆盖，其他均标unscorable。",
                "当case_type不是incident_confirmed时，Knife不得虚构设备维修史、运行窗口、测量结果或唯一候选；若用户确实要诊断一台现场设备，只请求一个最关键的具体事件事实。",
                "若来源明确给出具体故障形态和可执行的区分性测量方案，但没有该机实测结果/最终维修结论，标diagnostic_case_unresolved；允许评估诊断计划和机制覆盖，不允许计入exact-root-cause命中率。"
            ],
            "required_case_card": [
                "source_genre and case_type (classified separately)",
                "case-specific observed facts",
                "intervention and outcome evidence, or explicit absence",
                "incident_cluster_id and explicit cross-row linkage, if any",
                "what may be scored and what must remain unscorable"
            ],
            "reject_conditions": [
                "把通用排查文章列出的多个可能原因当作该案例的唯一真因",
                "因为文件位于案例库或有编号，就自动认为它是已闭环的真实故障案例",
                "仅凭来源标题/文章体裁就把其中有明确干预和结果的具体事件判成generic",
                "把同一案例的多个关联行当作独立样本",
                "将generic_troubleshooting或explanatory_statement计入根因命中率分母",
                "在来源未提供维修史/测量/干预结果时补造这些事实"
            ],
            "acceptance_rule": "在形成Engine候选或Knife动作前必须分别登记source_genre与case_type；incident_partial可评估已证实机制但不得虚构起因；diagnostic_case_unresolved可评估诊断计划但不得计根因命中；generic条目不得伪装成盲测根因题；关联行按incident_cluster_id去重。"
        },
"question_value_gate": {
            "objective": "When G3 calls for one question, choose the question that most sharply separates the strongest remaining causal paths; do not ask merely to classify or repeat a symptom.",
            "selection_rules": [
                "先列出题面已明确的正向事实、负向事实和已完成观察；问题不得重复确认已知事实，除非明确指出其时间窗口/测量效力仍未知。",
                "生成至少两个候选追问（若信息确实不足以生成两个，则说明原因），逐个写出回答A/B分别改变哪条因果路径及下一把动作；不能改变路径的问题不具备主刀资格。",
                "优先问能区分不同因果层级的问题：上游供能/供料、控制许可、传输/检测、执行器/负载、反馈/显示；不要默认只问部件损坏形态。",
                "把时间顺序和干预史纳入候选问题比较：首次发生/维修换件后/频繁启停/热态/负载切换等信息，若会改变上游因果解释，应与单纯症状分类问题竞争。",
                "若题面已经明确多个支路或变量异常，不得再问这些异常是否存在；应问它们是否在同一事件窗口变化、是否共享上游依赖，或直接选择可观察的共同边界。",
                "若问题依赖题面未证实的历史日志、仪器或人员权限，不得把它作为必需追问；优先选择操作者可直接回答的事件事实，或明确标记不可得。",
                "若一个追问不能有效改变候选路径，停止追问；报告当前信息不足以安全选出区分性动作，并只指出唯一最关键缺失事实。"
            ],
            "required_question_card": [
                "题面已知事实（不得重复询问）",
                "最强竞争因果路径",
                "候选问题及回答A/B的路径变化",
                "最终唯一问题及其胜过替代问题的理由"
            ],
            "reject_conditions": [
                "问题只是把题面已明确的症状换一种说法再问一次",
                "问题的不同答案不会改变下一步诊断路径",
                "选择容易回答但不能区分根因路径的表层分类问题，而未比较更高价值的时间/维修史/上游条件问题",
                "把多个独立问题捆成一个复合问句"
            ],
            "acceptance_rule": "唯一问题必须最大化当前证据下的因果路径区分力，并通过题面事实去重、回答分支差异、可回答性和单问题检查；不得以问题数量或术语丰富度代替价值。"
        },
        "serial_multi_factor_chain_gate": {
            "objective": "Prevent a multi-stage fault from being collapsed into one component or one subsystem when the observed end state requires several upstream conditions to be satisfied.",
            "required_review": [
                "从目标异常状态反向列出维持该状态所必需的串联条件，例如：主供电→控制电源→检测/许可→阀/执行器→实际过程量→最终就绪状态；只保留目标设备确实存在或明确标unknown的节点。",
                "逐节点标记 observed / inferred / unknown / contradicted，并写出该节点失效如何传播到当前症状；不得把链条中的推断节点伪装成现场事实。",
                "比较单点故障与多因素并存两种解释；若答案或题面允许多个条件同时失效，不得为了简化而强制单一根因。",
                "首刀应针对最上游且尚未闭合、同时能改变后续路径的边界；不能因为末端报警显示某个过程量异常，就跳过其供电、许可、调节和执行前提。",
                "区分必要条件和充分条件：一个节点恢复不代表整条链已恢复；诊断、修复和完整流程验收不得混为一谈。",
                "若拓扑、额定值、测点或安全权限未知，标记unknown并停止派发依赖这些条件的动作；不得凭空构造端子号、压力值或厂家程序。"
            ],
            "required_chain_card": [
                "最终异常状态",
                "维持该状态的串联必要条件",
                "每个节点的事实状态和传播关系",
                "单点与多因素竞争解释",
                "当前最上游未闭合边界及可观察分支"
            ],
            "reject_conditions": [
                "把复合症状强行归结为单一传感器/单一阀/单一供源",
                "只检查末端过程量，不审查其供电、控制许可或执行前提",
                "把一条未核实的拓扑链写成已知事实",
                "用一次局部恢复或单个正常读数宣称全链恢复"
            ],
            "acceptance_rule": "当目标状态依赖多个串联条件时，必须保留完整必要条件链，并选择最上游未闭合且可安全验证的边界；若单一原因足以解释全部事实，也必须说明为何其他节点不构成必要故障。"
        },
"required_reasoning_sequence": [
            {
                "step": "R0_CASE_RECONSTRUCTION",
                "instruction": "先执行source_case_validity_gate，判定来源是否为具体故障事件及其证据等级；通用排查文章不得当作已闭环根因题。再逐句消费全部题面事实、记录和维修结果，建立案内证据账；分开observed、inferred、unknown、contradicted，并逐项登记已做动作、执行工况、结果及其真正覆盖范围。凡有维修、断电、清洗、换件或参数改变，执行intervention_causality_gate；凡题面已有失败维修，执行failed_repair_transition_gate。不得先选刀；不得重复已完成且在相同状态下有效的检查，除非说明新触发窗或新测点为何改变其判别力。若需追问，必须先执行question_value_gate，禁止重复题面已知事实。"
            },
            {
                "step": "R1_PHYSICAL_CAUSAL_MODEL",
                "instruction": "先明确实际能量介质与源端（电气/电信号、液压油、压缩空气、真空、机械、重力、热量、制冷剂或混合介质）；不得把“压力”自动等同液压。介质或源路径未知时保持unknown，并让首刀先识别真实供能路径。再从症状反推实际异常的物理变量，问正常情况下是什么约束/过程维持该变量；沿因果链向上游和横向依赖追因，同时检查负载、反馈、环境和测量链。凡存在级联损伤，执行damage_origin_and_propagation_gate；凡有维修结果，执行repair_causal_closure_gate；凡有结构窜位/保持件损坏，执行load_bearing_retention_gate；若故障局限于清洗/换色/吹扫等子工序，执行mode_specific_process_chain_gate；串联供能/控制条件仍须执行serial_multi_factor_chain_gate；当存在共享/容量受限资源、测试条件波动或负载切换时，还须执行dynamic_shared_resource_capacity_gate，核实自然负载变化下源端与目标入口的同一物理量。不要停在坏件/报警/部件类别。"
            },
            {
                "step": "R2_COMPETING_EXPLANATIONS",
                "instruction": "只围绕Engine已有机理及其因果层级建立解释比较；识别同链上下游、共同必要和可并存故障。若发现Engine未覆盖的结构矛盾，只提交缺口给Engine，不私自登记候选。"
            },
            {
                "step": "R3_METHOD_APPLICATION",
                "instruction": "逐个评估本次实际召回的算子和原子。每个算子必须由Engine observed事实触发；抽取可迁移因果不变量，映射源角色到目标角色，明确不可迁移内容，再生成目标案预测/动作。可拒绝不适用项；不得为了展示师傅经验而强行套用。"
            },
            {
                "step": "R4_INDEPENDENT_PHYSICS_ACTIONS",
                "instruction": "不依赖师傅案例，另从目标设备自身物理模型、已有记录、直接边界观察和天然工况/设备对照生成独立动作候选。经验动作不能挤掉更直接、更有区分力的物理验证。"
            },
            {
                "step": "R5_ACTION_COMPARISON",
                "instruction": "先过安全/权限/窗口/测量有效性硬门；再比较每个动作在各Engine机理下的不同结果、结果后的路径变化、盲区和执行代价；做支配淘汰与最强替代反事实挑战。"
            },
            {
                "step": "R6_ONE_ACTION_AND_REPLAN",
                "instruction": "只输出一把当前最优且安全可行的主刀；结果分支必须真实改变下一步路径。没有确认安全可行的动作就停止并指出唯一缺失条件。执行结果回来后重新建模和规划，不沿用清单。"
            }
        ],
        "interface_localization_protocol": {
            "objective": "Locate the first causal boundary where the required state and actual state diverge; do not stop at a subsystem or component family.",
            "signal_or_control_chain": [
                "command or state source",
                "source-side output",
                "transmission medium / connector / terminal / shared node",
                "receiver-side input",
                "logic or interlock completion",
                "actuator / drive response",
                "independent feedback confirmation"
            ],
            "same_event_comparison": (
                "For a signal/feedback/command hypothesis, define the required state and compare source-side "
                "and receiver-side states during the same fault window. If source is correct and receiver differs, "
                "localize to the intervening path; if both agree, move to the next boundary. Do not infer a cable "
                "break from a generic alarm or from measurements taken at different times."
            ),
            "motion_chain": [
                "CNC/PLC commanded position, speed or enable",
                "drive input / enable / ready state",
                "drive output and current/torque response",
                "motor response",
                "coupling, screw, bearing, guide and load",
                "encoder / scale / tachometer feedback"
            ],
            "motion_isolation": (
                "When a motion symptom remains ambiguous, compare command, actual feedback, following error and "
                "drive load. If safe, permitted and mechanically secured, use an approved motor-to-load separation "
                "to test motor and transmission independently; never infer a failed motor or bearing from symptoms alone."
            ),
            "intermittent_event_protocol": (
                "First preserve naturally occurring trigger conditions: load, vibration, temperature, direction, "
                "travel position, start/stop phase and timing. Capture command, source/receiver state and drive response "
                "through the event. Do not force repeated damaging events or substitute static readings for transient evidence."
            ),
            "shared_supply_protocol": (
                "For a shared supply trip, identify the actual branch topology from the available diagram/traceable "
                "wiring. De-energize, verify absence of voltage, segment at approved connectors and reconnect under "
                "the approved protected procedure; do not bypass protection or assume the displayed dead device is the cause."
            ),
            "action_selection_rule": (
                "Prefer the single safe action that locates the first divergent boundary and splits the strongest "
                "competing explanations. A broad subsystem check or a list of plausible causes is not sufficient."
            )
        },
        "solenoid_valve_transition_protocol": {
            "objective": "Do not treat coil energization as proof that a hydraulic/pneumatic directional valve has shifted or passed pilot/working flow.",
            "required_chain": [
                "sequence command and interlock permission",
                "coil voltage/current at the valve during the failed event",
                "actual solenoid armature/spool transition (only through approved observation/diagnostics)",
                "pilot pressure / valve outlet or work-port pressure response at an approved test point",
                "pilot-operated check / counterbalance valve opening condition, where present and confirmed in the actual circuit",
                "actuator movement and end-position confirmation"
            ],
            "decision_rules": [
                "No coil energization during command: stay upstream at sequence, interlock, output, supply or wiring; do not disassemble the hydraulic valve.",
                "Coil energized but no verified spool transition: prioritize coil/armature, spool sticking/contamination, valve mechanical seizure or incorrect coil/valve specification.",
                "Spool shifts but pilot/work-port pressure does not respond: trace supply, pilot passage, restriction, blocked filter, check/counterbalance valve and return path; do not conclude the cylinder is faulty.",
                "Pilot/work-port pressure responds but actuator does not move or hold: move downstream to cylinder seal bypass, trapped pressure, mechanical binding, coupling or load.",
                "The valve transition and pressure response are confirmed but PLC feedback is absent: trace sensor target, source signal and controller input separately."
            ],
            "action_rule": "For intermittent movement faults, choose a same-event test at the earliest accessible boundary after coil command: actual valve shift or pressure response at an approved test point. Coil energization alone may be a prerequisite check, but is not sufficient to close the valve branch.",
            "feasibility_and_safety": "Do not touch or manually override energized valves, loosen pressurized fittings, or infer spool movement from coil voltage alone. Only use confirmed test points and suitable rated instruments under qualified personnel and approved isolation procedures."
        },
        "concurrent_motor_start_auxiliary_permissives_protocol": {
            "trigger": "A pump, motor, actuator or valve start/enable coincides with an alarm, trip, pressure/flow change, control fault or intermittent signal; includes cases where the motor itself continues to run normally.",
            "required_checks": [
                "Record the exact transition and the first variable/alarm that changes: command, contactor/drive output, motor current, pressure/flow, protection state and control input.",
                "Inventory every branch that becomes energized, pressurized, mechanically loaded or vibrated at the same transition: main motor/actuator branch, jacking/lift oil and lubrication auxiliaries where present, pressure/flow/level/temperature switches, feedback sensors, permissives, relay outputs, common returns and other auxiliary devices.",
                "Do not stop at the main load branch. A motor start may be the trigger that exposes a shorted pressure switch, damaged feedback lead, common-return fault or vibration-sensitive sensor branch.",
                "Compare the main load branch and co-activated signal/auxiliary branches in the same event window; use schematic-defined points and approved diagnostics.",
                "Verify physical operation and process confirmation independently; include jacking/lift oil, lubrication, cooling, brake release and coupling permissives only where the actual equipment uses them; do not infer flow, pressure, switch state or valve movement from a PLC bit, indicator or contactor sound.",
                "If removing or isolating a branch changes the alarm, distinguish whether that branch is the initiating fault or only the event that exposes a separate sensor/control fault."
            ],
            "decision_branches": [
                "Motor current/phase or drive output is abnormal before auxiliary signals change: inspect the motor supply, output device, cable and mechanical load.",
                "Motor runs normally but a pressure/flow/level/temperature switch or feedback input changes abnormally at the start event: inspect that sensor branch, its wiring, common reference/return and pressure/vibration exposure; also verify all required lubrication, jacking/lift oil, brake-release and coupling auxiliaries where the machine uses them.",
                "A sensor command/input is stable but physical flow/pressure is absent: trace the medium supply, actuator, valve and downstream path.",
                "One auxiliary command is present but physical operation is absent: trace that auxiliary's own supply, actuator and confirmation chain, and keep concurrent faults open until each abnormal branch is independently closed.",
                "More than one branch is abnormal: preserve and track concurrent faults; do not stop after finding the first."
            ],
            "anti_patterns": [
                "Assuming the motor or pump is defective merely because its start coincides with the alarm.",
                "Inspecting only the motor power branch while ignoring output relays/contactors, physical actuators, pressure switches, feedback, permissives or common returns.",
                "Collapsing the command source, output device, actuator, feedback and driven load into one generic auxiliary branch.",
                "Assuming a pressure/flow switch is healthy because its static continuity test passes when the pump is stopped.",
                "Treating a PLC bit or contactor sound as proof of physical flow, pressure or actuator motion.",
                "Closing the diagnosis after finding one fault when another independent branch remains abnormal."
            ],
            "safety_boundary": "Use approved isolation, stored-energy and pressure-release procedures. Electrical live measurements and energized event capture require qualified personnel and rated instruments. Do not bypass safety, protection or process interlocks."
        },
        "reduced_voltage_starter_transition_protocol": {
            "trigger": "Motor fails during reduced-voltage starting, trips at transition, or start current/torque changes abnormally between reduced and full voltage.",
            "required_checks": [
                "Capture the actual start sequence: start request, reduced-voltage contactor state, timer/transition setting, transition command, full-voltage contactor state and motor current through the transition.",
                "Compare the configured transition delay and sequence against the machine's approved setting/diagram; do not invent a universal timer value.",
                "Distinguish transition timing error from missing phase, contactor pole failure, motor load and mechanical stall using same-event state/current evidence."
            ],
            "decision_branches": [
                "Transition command is late/early or sequence overlap is wrong while supply and motor load are otherwise consistent: verify the approved timer/logic setting and interlock sequence.",
                "Transition command is correct but a pole fails to make: inspect contactor coil, auxiliary feedback and main contacts.",
                "Current remains high before and after transition: investigate motor, supply and mechanical load rather than adjusting the timer."
            ],
            "anti_patterns": [
                "Changing the timer by trial and error without preserving the original setting and confirming the starter topology.",
                "Assuming every reduced-voltage starter uses the same transition time or contactor arrangement."
            ],
            "safety_boundary": "Starter inspection and voltage/current measurements require qualified personnel, suitable rated equipment and approved electrical safety procedures."
        },
        "phase_sequence_rotation_and_coupling_protocol": {
            "trigger": "Motor replacement/rewiring, coupling oil/lubrication failure, unexpected reverse rotation, bearing heating or coupling vibration.",
            "required_checks": [
                "Before evaluating coupling lubrication or bearing damage, verify the motor's actual rotation direction against the equipment's required direction using an approved safe commissioning method.",
                "Verify phase sequence at the correct isolated/approved point and confirm the driven shaft's actual direction; do not infer direction from cable colors or assumed phase order.",
                "Compare motor input speed/direction with driven output speed/direction and coupling condition under the same operating state.",
                "If direction is correct but vibration remains, assess coupling alignment, concentricity and installation before attributing the symptom to the bearing alone."
            ],
            "decision_branches": [
                "Actual motor rotation is reversed: correct the phase sequence under isolation and verify the required direction before loaded operation.",
                "Motor direction is correct but coupling output/lubrication is abnormal: inspect coupling pump, oil path and internal coupling condition.",
                "Direction and lubrication are correct but vibration persists: inspect alignment, concentricity, balance and bearing condition."
            ],
            "anti_patterns": [
                "Running a fluid coupling or lubrication-dependent assembly in the wrong direction to see whether it improves.",
                "Replacing bearings before verifying motor rotation and coupling lubrication."
            ],
            "safety_boundary": "Rotation checks must use guarded, approved commissioning conditions. Isolate before changing phase wiring; never approach exposed rotating shafts."
        },
        "brake_and_contactor_release_physics_protocol": {
            "trigger": "Contactor or electromagnetic brake remains engaged after command release, motor remains powered after stop, or actuator/hoist motor overheats under a no-motion condition.",
            "required_checks": [
                "Compare operator command, PLC output, coil voltage/current, contactor armature or brake mechanical release, main-contact state and motor terminal supply through the release event.",
                "If the command and coil supply are removed but the armature releases slowly, inspect residual magnetism, core/armature condition, air gap, shading/shorted-turn components and suppression circuit as applicable.",
                "If motor current is high with no movement, verify actual brake release and mechanical freedom before attributing the fault to motor windings.",
                "For a failed actuator/hoist motor, inspect brake coil continuity and mechanical brake release before treating motor winding damage as the initiating cause."
            ],
            "decision_branches": [
                "Command remains active: trace switch, self-hold, relay and PLC logic.",
                "Command is off but coil remains energized: trace suppression, wiring, relay and output leakage.",
                "Coil is de-energized but contactor armature releases slowly: inspect residual magnetism and mechanical release.",
                "Brake command is present but brake coil is open or brake remains applied: inspect rectifier/supply, coil and brake mechanism.",
                "Brake is released but motor remains energized: inspect welded main contacts and downstream supply."
            ],
            "anti_patterns": [
                "Assuming delayed release is a welded main contact without checking coil de-energization and armature motion.",
                "Assuming a burned motor is the initiating fault without checking whether its brake was mechanically locked.",
                "Bypassing a holding brake or contactor interlock to force movement."
            ],
            "safety_boundary": "Secure suspended loads and isolate stored electrical/mechanical energy. Never bypass a holding brake, safety circuit or contactor interlock."
        },
        "ac_actuator_phase_shift_circuit_protocol": {
            "trigger": "Single-phase AC electric actuator moves asymmetrically by direction, fails one direction, overshoots or behaves abnormally despite a stable command.",
            "required_checks": [
                "Compare command, direction relay/output, motor winding continuity and phase-shifting capacitor condition against the actuator's own circuit diagram/specification.",
                "Under isolation and capacitor discharge procedure, inspect the phase-shifting capacitor and its terminals for an open leg, loss of capacitance or loose connection.",
                "Distinguish a control command change from an electrical phase-shift/motor branch fault and from a mechanical valve/stem jam."
            ],
            "decision_branches": [
                "Command/output is missing in one direction: trace controller, relay and interlock.",
                "Command is present but the phase-shifting capacitor branch is open/out of specification: repair the specified capacitor/connection.",
                "Motor circuit is correct but physical travel is blocked: inspect stem, valve and actuator mechanics."
            ],
            "anti_patterns": [
                "Applying external power to an actuator without confirming its circuit, rating, interlocks and safe mechanical state.",
                "Replacing the controller or motor before checking the phase-shifting capacitor branch on an applicable single-phase actuator."
            ],
            "safety_boundary": "Isolate supply and safely discharge capacitors before resistance/capacitance checks. Use only the actuator-specific circuit and component rating."
        },
        "vibration_induced_instrument_signal_protocol": {
            "trigger": "Process temperature/pressure/level signal intermittently alarms or trips on a vibrating machine, especially when tightening temporarily restores operation.",
            "required_checks": [
                "Compare the process variable with an independent suitable measurement while recording the sensor signal and vibration in the same event window.",
                "Inspect the sensor terminal/junction box, cable entry, mounting bracket and terminal retention for resonance, looseness, strain and vibration transmission.",
                "Where safe and feasible, correlate signal continuity with natural vibration/load changes; do not tap or disturb energized equipment to force the fault.",
                "Separate a genuine process-variable excursion from an intermittent sensor wiring/reference fault caused by mechanical vibration."
            ],
            "decision_branches": [
                "Independent process measurement is stable while sensor signal drops/jumps with vibration: inspect sensor terminals, junction-box mounting, cable strain relief and signal reference.",
                "Independent and instrument measurements change together: investigate the actual process, cooling/load and sensor location.",
                "Signal is stable but controller input changes: inspect transmitter supply, input module, grounding/reference and sampling chain."
            ],
            "anti_patterns": [
                "Replacing a sensor before checking its junction-box mounting and vibration-induced terminal loosening.",
                "Treating a temporary recovery after tightening as proof the process variable was abnormal."
            ],
            "safety_boundary": "Do not open hazardous process enclosures or disturb energized terminals. Use approved isolation and suitable process-safe measurement points."
        },
        "position_indexed_mechanical_load_protocol": {
            "trigger": "Servo overload, torque rise, vibration or following error varies with axis position, travel direction or proximity to a tool-change/limit position.",
            "required_checks": [
                "Use existing drive diagnostics or an approved safe controlled move to compare motor current/torque against actual axis position across the complete accessible travel.",
                "Record direction, speed, load and position together; a single stationary or one-point current reading cannot rule out position-dependent binding.",
                "Compare the loaded axis behavior with the motor/drive's approved isolated test only when the machine procedure permits it and the original mechanical state is preserved.",
                "Inspect screw support, nut, guide/gib clearance, alignment, lubrication, cable-chain interference and position-specific external loads where the torque profile first rises."
            ],
            "decision_branches": [
                "Current/torque rises progressively at a repeatable position while command remains consistent: inspect mechanical transmission and guide clearance at that position.",
                "Current is high across all positions and an approved motor-only test remains abnormal: investigate motor, brake and drive.",
                "Feedback error changes without corresponding torque/load rise: inspect encoder, cable, reference and receiver."
            ],
            "anti_patterns": [
                "Using one-point current or motor temperature as a substitute for a position-indexed load profile.",
                "Changing servo gain/torque limits before identifying the position-dependent mechanical resistance.",
                "Forcing motion through a tight or obstructed axis."
            ],
            "safety_boundary": "Use only approved travel limits and guarded motion. Keep personnel clear of pinch/crush zones and never defeat overtravel or safety interlocks."
        },
        "process_solids_ingress_and_startup_fouling_protocol": {
            "trigger": "Process system fouls rapidly after a shutdown, startup, feed-rate increase or change in raw-material condition; filters, tanks or separators may retain solids.",
            "required_checks": [
                "Reconstruct shutdown duration, storage/settling conditions, cleaning history and the first startup feed/load ramp before treating fouling as spontaneous equipment failure.",
                "Inspect the actual raw-material/tank-bottom sediment and the integrity of filters/screens/separators upstream of the affected process.",
                "Compare solids/fiber/scale evidence at the source, filter outlet and first fouled equipment boundary; retain samples for suitable analysis when the cause is uncertain.",
                "Correlate feed rate, concentration/composition, temperature, pressure drop and heat-transfer/performance trend through startup; distinguish a rate-induced fouling event from an isolated equipment defect.",
                "Preserve multiple contributing conditions (e.g. settled sediment plus damaged filter plus excessive startup feed) rather than forcing one cause."
            ],
            "decision_branches": [
                "Solids are present in the source tank and downstream filter is damaged/bypassed: restore source cleaning and filtration before cleaning downstream equipment alone.",
                "Source and filter are sound but fouling begins at one heat-transfer/process boundary: inspect local chemistry, temperature, flow distribution and surface condition.",
                "Fouling begins only after a rapid feed/load ramp: verify approved startup ramp and process capacity; do not invent a universal rate limit.",
                "No baseline, sample or time-ordered evidence exists: keep the initiating mechanism unresolved rather than infer it from the final deposit."
            ],
            "anti_patterns": [
                "Cleaning the fouled downstream equipment while leaving a contaminated source tank or failed filter in service.",
                "Treating a post-shutdown startup failure as a spontaneous component fault without checking storage/settling and startup conditions.",
                "Changing feed rate, chemistry and temperature simultaneously so the causal effect cannot be distinguished."
            ],
            "safety_boundary": "Process isolation, tank entry, chemical sampling and deposit removal require site permit, hazard assessment and approved confined-space/chemical procedures."
        },
        "pneumatic_electric_oscillation_actuator_protocol": {
            "trigger": "Spray bar, felt-cleaning shower, scraper or other mechanism must oscillate/traverse but cleaning or motion is uneven or absent.",
            "required_checks": [
                "Compare oscillation command, electrical output/relay, solenoid coil, compressed-air supply, valve shift, actuator/cylinder stroke and actual mechanism travel in the same cycle.",
                "Distinguish a fixed spray/nozzle-flow problem from a failed traverse/oscillation mechanism by observing the actual motion and the resulting cross-machine coverage pattern.",
                "If the system uses pneumatic-electrical linkage or an intermittent valve, verify each conversion boundary; a powered coil does not prove valve shift or cylinder movement.",
                "Inspect linkage, pivot, guide, stop and end-position feedback when actuator motion exists but the spray bar/mechanism does not complete its traverse."
            ],
            "decision_branches": [
                "No electrical output: trace sequence, permissive, relay and control wiring.",
                "Output/coil present but no valve shift or air movement: inspect valve spool, air supply and exhaust path.",
                "Cylinder moves but oscillating mechanism does not: inspect linkage, pivot, coupling and mechanical obstruction.",
                "Mechanism traverses correctly but cleaning remains uneven: inspect nozzle blockage, pressure distribution, spray angle and flow."
            ],
            "anti_patterns": [
                "Replacing or cleaning nozzles before confirming that the spray bar actually oscillates.",
                "Treating solenoid energization as proof of valve shift or actuator movement.",
                "Assuming the oscillation system is purely pneumatic or purely electrical without tracing the actual conversion chain."
            ],
            "safety_boundary": "Depressurize and isolate before opening air lines or linkage guards. Keep hands clear of reciprocating/pivoting mechanisms and do not force motion."
        },
        "rotational_torque_transfer_and_feedback_direction_protocol": {
            "trigger": "Motor runs but driven equipment does not move, driven shaft moves in an unexpected direction, speed feedback becomes negative/reversed, or process load suddenly drops with a current change.",
            "required_checks": [
                "Compare motor-shaft rotation with the actual driven shaft/roll/agitator/impeller direction and speed; do not use motor rotation or drive feedback as a substitute for observing the driven member.",
                "Under isolation and stored-energy control, inspect the complete torque-transfer path: coupling, key/keyway, pin, spline, shaft fit, locking element, weld, gear engagement and shaft-to-hub interface as applicable.",
                "If drive feedback reports reverse motion or negative speed, verify the sign and physical direction at the driven member before changing encoder polarity or drive parameters.",
                "For a rotating process agitator, verify that the impeller/agitator shaft actually follows the motor shaft; a motor turning with low current does not prove process mixing is occurring.",
                "For direction-dependent coupling lubrication, confirm required rotation direction before attributing bearing or coupling damage to the lubricant system."
            ],
            "decision_branches": [
                "Motor shaft rotates but driven shaft/roll/impeller is stationary or slips: inspect the first failed torque-transfer interface.",
                "Motor and driven member rotate in opposite/unexpected direction: verify phase sequence, coupling arrangement and feedback sign before loaded operation.",
                "Both shafts rotate together but process output is absent: inspect the driven member, process load and downstream functional path.",
                "Physical direction is correct but feedback sign is reversed: inspect encoder polarity, wiring/reference and drive configuration using the equipment-specific documentation."
            ],
            "anti_patterns": [
                "Replacing a motor or drive when the motor rotates but torque is not transmitted to the driven member.",
                "Changing encoder polarity or phase order based only on a negative feedback value.",
                "Running a disconnected or damaged coupling/shaft under load to reproduce the symptom."
            ],
            "safety_boundary": "Use guarded observation and approved commissioning tests. Isolate, verify zero energy and secure stored mechanical energy before inspecting couplings, keys, pins, shafts or gears."
        },
        "dual_drive_independent_branch_and_torque_shaft_retention_protocol": {
            "trigger": "Two traction sides, drives or parallel actuators show different symptoms, or one side reports a drive fault while the other has heat, oil loss, load imbalance or failure to transmit torque.",
            "required_checks": [
                "Build separate command, supply, drive, motor, coupling, gearbox, load and feedback chains for each side before claiming a common cause.",
                "Compare each side's actual speed, current/torque, load and process output under the same operating condition; identify whether one side is overloaded while the other is unloaded or unable to engage.",
                "Inspect the complete mechanical torque path, including axial retention, limit blocks/stops, keys, pins, splines, coupling fit and gear engagement; a normal VFD indication does not prove torque reaches the load.",
                "Only after independent branches are checked, test whether a shared power, command, interlock or process dependency explains both abnormalities."
            ],
            "decision_branches": [
                "One side is overloaded and the other fails to load/engage: preserve two independent faults until each side's mechanical and drive path is verified.",
                "Both sides change together with one common supply/command event: inspect the verified shared dependency, while keeping branch-specific damage open.",
                "Drive command and motor rotation are present but gearbox/traction output is absent: inspect mechanical retention and torque transfer before replacing the drive.",
                "A side reports oil loss or overheating: inspect local gearbox/bearing/seal load and lubrication independently of the parallel side's VFD state."
            ],
            "anti_patterns": [
                "Assuming two simultaneous side faults share one electrical cause.",
                "Treating a reported VFD alarm as proof that the drive is the only failed boundary.",
                "Closing a multi-side case after correcting one branch while the other branch remains unverified."
            ],
            "safety_boundary": "Secure the machine and isolate electrical and stored mechanical energy before inspecting torque shafts, limit blocks, couplings or gearboxes."
        },
        "hydraulic_actuator_physical_obstruction_protocol": {
            "trigger": "Hydraulic actuator/guide vane reports an unexpected end position, cannot return, stalls despite command, or command and physical position disagree.",
            "required_checks": [
                "Compare governor/PLC command, valve output, servo pressure, cylinder stroke, actual actuator position and independent position feedback in the same event.",
                "If command/pressure is present but physical travel is blocked or incomplete, preserve a mechanical obstruction/foreign-material branch before blaming the servo valve or position sensor.",
                "Inspect the accessible linkage, guide, stop and travel envelope under the approved outage/isolation boundary; for submerged or pressure-boundary equipment, use the site-approved dewatering/access/entry procedure rather than forced motion.",
                "If physical position is normal but indication is at an end stop, verify switch target, transmitter linkage, mounting and signal reference independently.",
                "After removal of an obstruction or repair, verify full travel and position feedback using the approved commissioning procedure."
            ],
            "decision_branches": [
                "Command and servo pressure are present but cylinder/vane travel is blocked: inspect mechanical obstruction, foreign material, linkage and stop.",
                "Cylinder moves but vane position does not follow: inspect linkage, coupling and mechanical connection.",
                "Physical travel is normal but end-position input is false: inspect limit switch/target/transmitter and wiring.",
                "Command is absent or servo pressure is absent: trace control permissive, hydraulic supply and valve chain."
            ],
            "anti_patterns": [
                "Changing limit-switch settings before confirming actual actuator position and mechanical travel.",
                "Forcing a jammed guide vane or actuator to move against an obstruction.",
                "Assuming a command/position mismatch is an electrical sensor fault without inspecting the physical load path."
            ],
            "safety_boundary": "Hydraulic turbine guide-vane inspection requires unit shutdown, isolation and site-approved water/pressure/entry controls. Never force the actuator or bypass overspeed/position protections."
        },
        "cip_dilution_and_utility_interface_valve_protocol": {
            "trigger": "CIP acid/alkali concentration is low or falls during circulation, balance tank overflows, or concentration passes at tank but fails at return.",
            "required_checks": [
                "Independently verify solution concentration at tank and return using the approved sampling/titration method; compare conductivity only after confirming temperature compensation and sample location.",
                "Trace every clean-water, hot-water, chilled-water and other utility interface that can communicate with the CIP circuit; compare command state with actual valve/actuator position and leakage across the seat.",
                "Compare tank level, return concentration, circulation flow and balance-tank overflow in the same cleaning cycle to distinguish initial dosing failure from continuous dilution.",
                "If a utility valve is commanded closed but water continues entering, verify physical closure, actuator failure, valve seat leakage and pneumatic/electrical control before changing chemical recipe or dosing settings."
            ],
            "decision_branches": [
                "Tank and return concentration are both low from the beginning: inspect chemical strength, dosing volume and dosing-pump delivery.",
                "Tank concentration is correct but return concentration falls while level/overflow rises: inspect fail-open or leaking utility-interface valves and unintended dilution paths.",
                "Independent concentration is correct but online conductivity reports low: inspect conductivity sensor, temperature compensation, wiring and sample location.",
                "Concentration is correct at tank and return but cleaning fails: inspect circulation flow, return mixing, spray coverage and validated CIP recipe conditions."
            ],
            "anti_patterns": [
                "Increasing acid/alkali dosing before checking whether a clean-water interface valve is leaking into the loop.",
                "Treating a valve command or PLC output as proof that the physical valve is closed.",
                "Changing concentration, temperature and circulation time together before locating the dilution boundary."
            ],
            "safety_boundary": "Use approved chemical sampling, PPE and hygienic procedures. Isolate and depressurize before inspecting valve actuators or opening CIP lines; do not bypass validated cleaning interlocks."
        },
        "high_pressure_homogenizer_flow_and_plunger_integrity_protocol": {
            "trigger": "High-pressure homogenizer cycle frequency or output pressure gradually declines during extended operation, especially as pressure/load increases.",
            "required_checks": [
                "Compare commanded and actual pump cycle rate, motor/drive frequency, current, inlet pressure/flow, discharge pressure and oil temperature from cold start through the slowdown.",
                "Exclude compressed-air supply and hydraulic supply/pressure instability before concluding that the plunger pump or drive is defective.",
                "Inspect the high-pressure cylinder plunger seals and check for seal fragments/debris; inspect the interaction chamber/orifice for blockage and abnormal pressure drop.",
                "Compare pressure and flow at more than one approved operating pressure to distinguish pump delivery loss from a downstream restriction; do not exceed equipment ratings."
            ],
            "decision_branches": [
                "Motor/drive frequency falls before pump cycle rate: inspect supply, drive, command and control.",
                "Motor frequency is stable but pump cycle rate falls with rising oil temperature or internal leakage: inspect hydraulic circuit, plunger seals and mechanical friction.",
                "Pump delivery is stable but downstream pressure/flow response is abnormal: inspect interaction chamber, homogenizing valve and downstream blockage.",
                "Seal fragments or debris are found with restricted interaction chamber: repair the seal source and clean the flow path together; do not clean the chamber alone."
            ],
            "anti_patterns": [
                "Replacing the drive or pump before separating motor frequency from actual pump cycle rate.",
                "Increasing pressure to force flow through a suspected blocked interaction chamber.",
                "Replacing seals without inspecting the downstream chamber for retained fragments."
            ],
            "safety_boundary": "Depressurize and verify zero pressure before opening high-pressure components. Use only rated fittings, guarding and manufacturer-approved pressure limits."
        },
        "preheat_heat_exchanger_process_performance_protocol": {
            "trigger": "Pure-steam quality, sterilization validation or downstream process temperature becomes unstable after preheating, while generation or utility readings appear normal.",
            "required_checks": [
                "Compare preheat-exchanger inlet/outlet temperature on both process and utility sides, flow rate, pressure drop and downstream feed temperature under the same load.",
                "Compare water/steam quality indicators at generator outlet, after preheat, storage/return and point of use to identify the first boundary where quality or temperature deviates.",
                "Inspect exchanger fouling, bypass leakage, valve position, flow maldistribution and condensate/utility-side restriction when thermal duty is lower than expected.",
                "Preserve the validated process baseline and sampling chain; distinguish true quality failure from analyzer/sample contamination before changing the validated recipe."
            ],
            "decision_branches": [
                "Feed temperature/quality is already abnormal before the exchanger: inspect upstream feed and generation.",
                "Inlet is normal but exchanger outlet temperature/heat duty is low: inspect plate/tube fouling, bypass, flow and utility-side supply.",
                "Exchanger outlet passes but downstream storage/return/point-of-use fails: inspect distribution loop, insulation, dead legs and local heat loss/contamination.",
                "Independent sample passes while online analyzer fails: inspect sampling point, analyzer calibration and sample conditioning."
            ],
            "anti_patterns": [
                "Adjusting sterilization/steam recipe to compensate for an unverified preheat-exchanger performance loss.",
                "Treating a normal generator outlet reading as proof that downstream pure-steam quality is acceptable.",
                "Changing exchanger, circulation and sampling conditions simultaneously without locating the first deviation."
            ],
            "safety_boundary": "Do not alter validated sterilization or pharmaceutical utility parameters without change control. Isolate, depressurize and follow hygienic procedures before opening exchanger or steam lines."
        },
        "textile_periodic_defect_transmission_mapping_protocol": {
            "trigger": "Yarn/sliver/fabric quality shows periodic waves, repeated bands or mechanical defects with a measurable wavelength/frequency.",
            "required_checks": [
                "Measure defect wavelength/frequency at a known line speed and compare it with roller circumference, gear/belt tooth pitch, pulley ratio and shaft rotational frequencies.",
                "Trace the periodic signal backward through drafting rollers, apron/roller drives, toothed belts, pulleys, gears and bearings; verify actual speed ratios rather than relying only on setpoints.",
                "Compare affected and normal spindles/lanes under the same material and speed conditions to localize the first position where the periodic defect appears.",
                "Inspect toothed-belt tooth engagement, tension, pulley wear, eccentricity and roller runout when the defect frequency is synchronous with a transmission element."
            ],
            "decision_branches": [
                "Defect wavelength matches roller circumference or its harmonic: inspect roller eccentricity, bearing and pressure.",
                "Defect frequency matches belt tooth/pulley ratio or drive shaft: inspect belt engagement, tension, pulley and gear transmission.",
                "Defect varies with draft/speed ratio but not one rotating component: inspect drive synchronization, drafting settings and feed tension.",
                "Defect is not repeatable across speed/material or instrument methods: verify sampling, test method and material input before changing mechanics."
            ],
            "anti_patterns": [
                "Changing draft ratio, roller pressure and speed simultaneously before locating the periodic source.",
                "Treating a periodic product defect as a material-quality problem without comparing its wavelength with machine kinematics."
            ],
            "safety_boundary": "Use guarded measurement and approved stopped-machine inspection. Never touch belts, rollers or rotating shafts during operation."
        },
        "twist_plate_travel_and_limit_switch_protocol": {
            "trigger": "Spinning twist/twist-setting is incorrect, twist plate does not reach its set position, or a travel/limit switch is intermittently made.",
            "required_checks": [
                "Compare twist setpoint, plate command, actual plate travel, limit-switch contact position and controller/relay response in the same setup or approved cycle.",
                "Inspect plate-bearing freedom, shaft play, linkage, stop and switch bracket alignment before adjusting the switch contact point.",
                "Verify the actual switch state at the electrical input and the physical point of contact; a normal PLC bit does not prove the mechanism reaches the required travel.",
                "After repair, verify the plate completes its full travel and the switch changes state with repeatable mechanical margin."
            ],
            "decision_branches": [
                "Plate travel is restricted or rough and switch contact is missed: inspect bearing, shaft, linkage and mechanical stop.",
                "Plate travel is correct but switch input is absent: inspect switch, wiring, bracket and contact adjustment.",
                "Switch input changes correctly but twist remains wrong: verify drive/gear ratio, spindle/delivery speed and process setting.",
                "Plate position and switch state are correct but control output is wrong: inspect relay/PLC logic and parameter mapping."
            ],
            "anti_patterns": [
                "Adjusting the limit switch to compensate for a seized or worn plate bearing.",
                "Changing twist parameters before verifying actual spindle/delivery ratio and plate travel."
            ],
            "safety_boundary": "Isolate motion and secure stored mechanical energy before inspecting plate bearings, linkage or limit-switch mounting."
        },
        "vfd_keypad_stop_leakage_and_local_remote_control_protocol": {
            "trigger": "VFD or machine intermittently fails to start, stops without a clear external command, or control-board voltage/status changes when the keypad/front panel is connected.",
            "required_checks": [
                "Compare external start/stop input, keypad STOP state, local/remote control mode, drive enable and control-board supply voltage during successful and failed attempts.",
                "Under isolation, disconnect the keypad/front-panel interface only according to the drive procedure; compare behavior with external-terminal control without bypassing any safety stop.",
                "Inspect keypad membrane/STOP key leakage, connector contamination, ribbon cable and front-panel board for unintended current paths or voltage drop.",
                "Verify control-board supply and reference at the drive while the keypad is connected and disconnected; do not replace the power board before confirming the load causing the voltage drop."
            ],
            "decision_branches": [
                "Failure appears only with keypad connected and STOP input is active/leaky: inspect keypad membrane, STOP key and front-panel connector.",
                "Failure remains with keypad isolated and external start input absent: trace external control wiring, selector and permissive chain.",
                "Start input is valid but control-board voltage collapses: inspect internal supply loading, keypad/front-panel branch and drive control board.",
                "Control supply and command are valid but drive will not run: inspect drive protection, enable state, motor and load."
            ],
            "anti_patterns": [
                "Disabling or bypassing emergency-stop/safety-stop functions to make the VFD start.",
                "Replacing the VFD power board before isolating a keypad/front-panel load that may be pulling down control voltage.",
                "Assuming the external start button is faulty when the drive's own keypad STOP path may be active."
            ],
            "safety_boundary": "Use the manufacturer's control-mode and keypad-disconnection procedure. Preserve all emergency-stop and safety-stop functions; isolate mains before opening the drive."
        },
        "recurring_fault_environmental_ingress_and_base_seal_protocol": {
            "trigger": "A machine repeats the same fault after pump/valve/sensor replacements or adjustments, or failures recur after a similar interval without a stable component-level explanation.",
            "required_checks": [
                "Build a repair timeline showing each replaced/adjusted component, temporary recovery duration, recurrence condition and exact first alarm.",
                "Inspect external environmental and installation boundaries that can affect multiple replaced components: base perimeter sealing, water ingress, condensation, dust, vibration, foundation movement and cable/pipe entry points.",
                "Compare dry/wet state, ambient conditions, washdown/rain exposure and machine-base condition with the recurrence timeline; do not assume a hydraulic/electrical component is the root because it was the failed part replaced.",
                "If repeated component repairs only give temporary recovery, preserve the possibility of an upstream environmental cause and verify it before another parts swap."
            ],
            "decision_branches": [
                "Moisture or contamination is found at base/cable/terminal entry and aligns with recurrence: correct ingress and sealing, then verify insulation/control stability.",
                "Environment and base are dry/stable but one hydraulic/electrical boundary repeatedly fails: investigate that boundary and its upstream load/quality conditions.",
                "No reliable recurrence timeline or access exists: keep environmental cause unknown; do not infer it from repair duration alone."
            ],
            "anti_patterns": [
                "Replacing the same pump, valve or sensor repeatedly without checking the surrounding base, sealing and environment.",
                "Treating temporary recovery after a repair as proof that the replaced component was the initiating root."
            ],
            "safety_boundary": "Isolate electrical and hydraulic energy before opening enclosures or inspecting bases. Do not enter wet electrical areas or disturb foundations without site approval."
        },
        "hydraulic_press_pressure_decay_filter_and_level_protocol": {
            "trigger": "Hydraulic press pressure falls rapidly after pressurization, pressure cannot be held, or force/pressure varies between press cycles.",
            "required_checks": [
                "Compare pump outlet and actuator/platen pressure during build-up and hold; record pressure decay and actuator drift using rated gauges and approved test points.",
                "Check hydraulic filter differential/condition and suction restriction before concluding that the pump or cylinder is defective.",
                "Verify platen/mold/table level and load distribution; a tilted or unevenly loaded platen can create misleading pressure/force behavior.",
                "Inspect relief/check valve leakage, hose/fitting leakage and cylinder internal bypass after source/filter/level conditions are established."
            ],
            "decision_branches": [
                "Pump outlet and platen pressure both fall: inspect pump supply, filter restriction, relief and check valves.",
                "Pump outlet holds but platen pressure falls/drifts: inspect downstream hose, valve, cylinder seal and internal bypass.",
                "Pressure is stable but press force/contact is uneven: inspect platen/table level, mold seating and load distribution.",
                "Filter differential is high or element is contaminated: correct contamination source and replace the filter before repeated pressure tests."
            ],
            "anti_patterns": [
                "Replacing the pump before checking filter restriction, relief/check valve leakage and suction conditions.",
                "Adjusting pressure settings to compensate for a tilted platen or uneven mold seating.",
                "Repeatedly pressurizing a leaking or mechanically unstable press."
            ],
            "safety_boundary": "Use rated pressure instruments and lockout/depressurization procedures. Secure the platen and tooling before inspection; never work beneath an unsupported press platen."
        },
        "line_synchronization_mode_and_fieldbus_handshake_protocol": {
            "trigger": "A downstream unit does not start while upstream machines run, line speed is unsynchronized, or a linked production line intermittently fails to exchange run/ready status.",
            "required_checks": [
                "Verify upstream and downstream machine modes (single/manual versus linked/automatic) before interpreting the downstream drive as failed.",
                "Compare run request, ready/permission handshake, speed reference, communication status and actual drive enable at both sides of the line in the same event.",
                "Inspect fieldbus/serial connectors, terminal retention, shield/reference and communication diagnostics when status or speed data is intermittent despite normal power/LED indications.",
                "After mode/communication is restored, verify the full sequence from upstream ready through downstream enable and actual material/shaft movement; a blinking start indicator is not proof of completed handshake."
            ],
            "decision_branches": [
                "Downstream unit is in single/manual mode while line requires linked mode: restore the approved linked-mode sequence and verify handshake.",
                "Mode is correct but ready/run status is not received: trace fieldbus/serial communication and terminal connection.",
                "Handshake and speed reference are valid but drive output is absent: inspect drive enable, protection and supply.",
                "Drive runs but material transfer/speed remains unsynchronized: inspect speed scaling, encoder feedback and mechanical transmission."
            ],
            "anti_patterns": [
                "Replacing a downstream drive before checking upstream/downstream linked-mode state and handshake.",
                "Treating normal switch LEDs as proof that serial/fieldbus data is valid.",
                "Forcing linked operation or bypassing sequence interlocks to make the line run."
            ],
            "safety_boundary": "Preserve machine guarding and sequence interlocks. Verify line is clear and safe before testing synchronized motion; do not bypass communication or safety permissives."
        },
        "machine_tool_gib_clearance_and_lubrication_delivery_protocol": {
            "trigger": "Machining-center spindle box/slide vibrates or chatters under cutting load, axis motion is inconsistent, or surface accuracy changes after a gib/guideway adjustment.",
            "required_checks": [
                "Compare no-load and cutting-load vibration, spindle current, axis position and actual movement to determine whether the disturbance begins at tool contact or exists before cutting.",
                "Inspect gib/pressure-plate clearance, guideway contact, locking screws and slide support; do not infer correct clearance from a smooth handwheel alone.",
                "Verify automatic lubrication-pump operation, timed delivery, oil level, metering units and actual oil arrival at the guideway points; a pump command or indicator does not prove lubrication flow.",
                "For multi-axis machining errors, retain separate axis branches and compare backlash/positioning on each axis rather than attributing all bore/shape errors to spindle vibration."
            ],
            "decision_branches": [
                "Vibration appears with cutting load and axis/slide movement is unstable: inspect gib clearance, guideway contact and structural support.",
                "Lubrication pump command exists but oil does not reach guideways: inspect pump, timer, metering unit, filter and blocked lines.",
                "Spindle vibration exists at no-load and follows spindle speed: inspect spindle bearing, toolholder and balance.",
                "Spindle box is stable but bore geometry/backlash is wrong on another axis: inspect that axis' backlash, screw/nut and position loop independently."
            ],
            "anti_patterns": [
                "Adjusting servo gains or cutting parameters before checking gib clearance and actual lubrication delivery.",
                "Treating a running lubrication pump as proof that all guideway points receive oil.",
                "Tightening a gib until motion becomes heavy without checking the machine's specified clearance and thermal state."
            ],
            "safety_boundary": "Use guarded measurement and approved axis motion. Isolate before opening lubrication lines or adjusting guideway hardware; keep clear of pinch/crush zones."
        },
        "machine_tool_spindle_coolant_ingress_and_waterproofing_protocol": {
            "trigger": "Machine tool spindle/slide surges, vibrates, crawls or loses accuracy after repeated bearing repairs, especially where coolant or washdown is present.",
            "required_checks": [
                "Reconstruct the history of bearing replacements, temporary recoveries, coolant exposure, washdown and recurring failure intervals before another component swap.",
                "Inspect spindle-bearing seals, labyrinths, splash guards, drain paths and coolant return geometry for a physical route by which water can reach the bearing or sleeve.",
                "Check lubricant condition for water contamination/emulsification and inspect bearing/sleeve condition; compare the affected spindle with a protected/normal spindle where available.",
                "Verify the coolant source and direction of splash under the normal guarded process; do not reproduce ingress by directing coolant at an unprotected spindle."
            ],
            "decision_branches": [
                "Water is present in spindle lubricant or bearing cavity and ingress path is visible: repair sealing/waterproofing and drain/splash protection before replacing bearings again.",
                "Lubricant is clean and spindle sealing is intact but vibration persists: inspect bearing fit, preload, alignment and drive.",
                "Surging/crawling occurs with coolant off but axis/guideway load is abnormal: replan to gib, lubrication and feed transmission branches.",
                "Repeated replacements fail with no stable component defect: keep environmental ingress and assembly design open rather than declaring bearing quality the root."
            ],
            "anti_patterns": [
                "Replacing spindle bearings repeatedly without checking coolant ingress and waterproofing design.",
                "Treating water-contaminated lubricant as a bearing-only failure.",
                "Reproducing coolant ingress by spraying an exposed spindle during operation."
            ],
            "safety_boundary": "Isolate spindle and coolant energy before opening seals or drains. Follow guarding and coolant-handling requirements; never spray coolant toward exposed rotating assemblies."
        },
        "hoisting_wire_rope_integrity_and_load_sharing_protocol": {
            "trigger": "Hoist/stacker lift reports overspeed, drift, uneven lifting, abnormal load sharing or speed error while a load is suspended.",
            "required_checks": [
                "Secure the load and inspect each load-bearing rope for broken strands, diameter change, corrosion, kinks, flattening and damage at sheaves/terminations.",
                "Compare rope tension/length sharing, sheave groove condition, reeving and attachment points; do not rely only on encoder speed or drive output frequency.",
                "Compare commanded/actual lift speed, brake state and load position with the physical rope condition before returning the equipment to service.",
                "If one rope is damaged or tension sharing is unequal, preserve the load path and use the site-approved controlled lowering/replacement procedure."
            ],
            "decision_branches": [
                "Broken strands, flattening or uneven rope tension are found: remove the hoist from service and replace/retension according to the rated rope procedure.",
                "Ropes and sheaves are sound but speed feedback is implausible: inspect encoder/laser feedback and drive configuration.",
                "Rope path is sound but brake slips or load drifts: inspect brake mechanism, brake supply and mechanical transmission."
            ],
            "anti_patterns": [
                "Treating overspeed as an encoder/drive fault before inspecting load-bearing ropes and sheaves.",
                "Running a hoist with a damaged rope to reproduce the overspeed alarm.",
                "Equalizing rope tension while a suspended load is unsupported."
            ],
            "safety_boundary": "No personnel beneath suspended loads. Isolate, secure and lower the load only with the approved lifting and rope-replacement procedure."
        },
        "multi_vehicle_obstacle_sensor_interference_protocol": {
            "trigger": "AGV/RGV reports an obstacle with no visible object, or the fault appears only when another vehicle approaches, faces it or enters a nearby aisle.",
            "required_checks": [
                "Identify every active obstacle/safety sensor type (laser scanner, contour sensor, photoelectric beam, ultrasonic, bumper) and preserve the raw event from each source.",
                "Compare vehicle positions, headings, sensor fields and event timestamps for neighboring vehicles; check for optical/photoelectric beam cross-talk or overlapping safety fields.",
                "Separate raw sensor detection from safety-controller interpretation and navigation-map obstacle reporting; a laser contour message does not prove the laser caused the stop.",
                "Test only under an approved low-speed/guarded arrangement with the safety field intact; never disable a safety sensor to prove interference."
            ],
            "decision_branches": [
                "Alarm occurs only when two vehicles face/approach each other and a photoelectric beam changes: inspect beam alignment, sensor orientation and traffic staging.",
                "Raw laser scan contains a reflection but no physical obstacle: inspect reflective surfaces, scanner window, mounting and map transform.",
                "Raw sensor data is clear but safety controller trips: inspect safety field configuration, I/O and controller event mapping.",
                "Alarm follows one vehicle/load geometry: inspect overhang, rack pose and vehicle-specific sensor mounting."
            ],
            "anti_patterns": [
                "Assuming the sensor named in the HMI message is the sensor that physically triggered the safety stop.",
                "Disabling or bypassing safety scanners/photocells to eliminate nuisance stops.",
                "Changing map geometry before comparing sensor type, heading and neighboring-vehicle interaction."
            ],
            "safety_boundary": "Preserve all safety fields and emergency-stop functions. Conduct controlled tests at approved speed with exclusion zones and no personnel in vehicle paths."
        },
        "hydraulic_fluid_identity_viscosity_and_contamination_protocol": {
            "trigger": "Lubrication, coolant, hydraulic or pneumatic delivery is absent, weak, intermittent, filter-loading or abnormal after refill/top-up/maintenance, or the pump runs but the process medium does not reach the target. Apply when the actual medium's identity or condition has not been verified; do not require a hydraulic actuator symptom.",
            "required_checks": [
                "Verify the actual fluid identity against the machine/OEM specification and maintenance record; identify the actual medium rather than trusting a tank label or the word pressure.",
                "For oil and liquid media, inspect a representative sample for identity/compatibility, viscosity or consistency, sludge/paste, particles, water, air/foam, temperature and filterability; record which properties are observed versus unknown.",
                "For compressed air, assess moisture/condensate, oil carryover, filter/dryer/drain condition and pressure behavior at source and point of use.",
                "Trace reservoir/source → inlet/suction → pump or supply unit → filter/regulator → downstream branch → target point. Compare the same physical quantity at adjacent boundaries during the fault window.",
                "When filter loading recurs, compare upstream and downstream contamination and differential pressure; determine whether upstream separation is inadequate or the final filter is mismatched to the actual particle load.",
                "Do not assume the pump is faulty because it runs without delivery; verify medium condition and inlet restriction before condemning the pump."
            ],
            "decision_branches": [
                "Fluid identity/viscosity/consistency is wrong or the sample contains sludge/paste/contamination: stop and follow the approved drain, clean, flush, filter and refill procedure before tuning or replacing the pump.",
                "Medium condition is acceptable but inlet delivery is low or unstable: inspect level, return, suction leaks, inlet strainer, air ingress and source capacity.",
                "Pump outlet is normal but target delivery is weak: inspect downstream filter, valve, regulator, line, metering unit and branch leakage.",
                "Upstream coolant/air quality is poor and downstream filters load rapidly: correct the upstream separation/drying/condensate-removal stage; do not simply remove the final filter.",
                "Source and medium are verified normal but only one branch fails: inspect that branch's metering device, seal, check valve and local interface."
            ],
            "anti_patterns": [
                "Replacing a pump before checking the actual fluid identity and condition, including incorrect or contaminated hydraulic fluid, and the inlet path when delivery is absent.",
                "Treating oil level as proof that the oil is usable or correctly specified.",
                "Adjusting flow controls to compensate for degraded, contaminated or incompatible medium.",
                "Removing filters or bypassing filtration to restore temporary flow.",
                "Mixing unknown oils or fluids without compatibility approval."
            ],
            "safety_boundary": "Isolate and depressurize before sampling/opening lines. Handle hot oil, coolant, chemicals and contaminated fluid using approved PPE, containment and disposal procedures. Use OEM/site limits; do not invent viscosity or pressure thresholds."
        },
        "electrohydraulic_valve_coil_voltage_drop_and_thermal_protocol": {
            "trigger": "Electrohydraulic or pneumatic solenoid valve fails after warming, injection/actuator output fluctuates, spool will not shift, or a recent contactor/wiring modification is followed by intermittent valve action.",
            "required_checks": [
                "Measure voltage and current at each valve/solenoid coil during the actual command or injection event, both cold and at the fault temperature; compare with the coil's specified rating.",
                "Trace the complete output path: controller/contactor or relay contact, wiring length and gauge, connector, common return and each parallel coil; measure voltage drop at the coil rather than only at the supply.",
                "Compare coil resistance/temperature and physical spool response; distinguish insufficient magnetic force from a mechanically stuck spool.",
                "Review recent wiring changes, parallel connections and added loads before replacing the valve or hydraulic pump."
            ],
            "decision_branches": [
                "Supply voltage is normal but coil-terminal voltage falls during injection/actuation: inspect contactor/relay contacts, wiring resistance, connectors, common return and parallel load.",
                "Coil voltage is correct but spool does not move: inspect coil heating, armature, contamination and spool friction.",
                "Voltage falls only after warming: inspect thermal contact resistance, coil temperature and undersized supply path.",
                "Spool shifts but actuator does not move: replan to hydraulic pressure/flow, cylinder and mechanical load."
            ],
            "anti_patterns": [
                "Measuring only the power-supply output while assuming the valve coil receives the same voltage.",
                "Replacing the hydraulic valve before checking coil voltage under hot/load conditions.",
                "Adding parallel coils or changing wiring without verifying the supply and driver rating."
            ],
            "safety_boundary": "Use rated meters and qualified electrical personnel. Isolate electrical and hydraulic energy before disconnecting coils or opening the valve."
        },
        "chain_conveyor_key_and_station_actuator_protocol": {
            "trigger": "Chain/plate conveyor jams at one station, overloads locally, or a lift/stop actuator prevents the chain from passing a transfer point.",
            "required_checks": [
                "Under zero-energy isolation, inspect the drive-shaft key/keyway, coupling, sprocket engagement, chain tension and guide clearance at the first jam location.",
                "Compare the local station actuator command, cylinder stroke, rod straightness, position switch and mechanical clearance with a normal station.",
                "Check whether the chain is blocked by a station actuator that has not fully retracted or by a worn/loose drive connection; do not treat every overload as a motor fault.",
                "After repair, verify chain alignment and station-actuator sequencing through a guarded empty cycle before production load."
            ],
            "decision_branches": [
                "Drive shaft rotates but sprocket/chain does not follow consistently: inspect key, keyway, hub and sprocket retention.",
                "Chain binds only at one transfer station and actuator is not fully retracted: inspect cylinder rod, valve, stroke and limit switch.",
                "Chain tension or tracking changes along the path: inspect sprocket alignment, take-up, chain pitch and guide wear.",
                "Mechanical path is free but motor overload remains: inspect motor, gearbox, brake and protection."
            ],
            "anti_patterns": [
                "Increasing motor overload settings before checking the drive key and station actuator.",
                "Forcing the chain through a raised or partially retracted station mechanism.",
                "Replacing the motor when the drive shaft/sprocket torque connection is slipping."
            ],
            "safety_boundary": "Lock out the conveyor and secure raised actuators before reaching into the chain path. Keep guards and interlocks functional during verification."
        },
        "pneumatic_guide_cylinder_seal_and_pressure_retention_protocol": {
            "trigger": "Trolley, shuttle or transfer guide becomes unstable through a curve, guide wheel load is uneven, or a pneumatic guide rod fails to reach/hold position.",
            "required_checks": [
                "Compare guide-cylinder command, supply pressure, pressure decay, rod stroke and actual guide-wheel position under the approved stationary/guarded test.",
                "Inspect cylinder seals, rod surface, fittings, tubing, directional valve and exhaust path for leakage or restricted return.",
                "Compare left/right or paired guide-cylinder movement and pressure retention; do not infer adequate guide force from compressor pressure alone.",
                "Check guide-wheel alignment and rail contact only after confirming the cylinder reaches and holds its required mechanical position."
            ],
            "decision_branches": [
                "Pressure decays at one cylinder and rod force/travel falls: inspect piston/rod seals and cylinder bore.",
                "Cylinder holds pressure but does not extend/retract fully: inspect valve, tubing, exhaust and mechanical binding.",
                "Cylinder movement is correct but guide wheel contact is uneven: inspect linkage, bracket and wheel alignment.",
                "Both cylinders lose pressure together: inspect common air supply, regulator and shared valve."
            ],
            "anti_patterns": [
                "Changing curve speed or rail geometry before checking guide-cylinder pressure retention.",
                "Assuming the guide cylinder is sound because the compressor/header pressure is normal.",
                "Running the trolley through a curve with a guide cylinder that cannot hold position."
            ],
            "safety_boundary": "Isolate/depressurize before opening pneumatic lines or cylinders. Secure the trolley and prevent uncontrolled movement during inspection."
        },
        "multi_spindle_drill_belt_and_exhaust_flow_protocol": {
            "trigger": "Multi-spindle drill bank has weak/inconsistent stroke, varying hole depth, or several drills stop together in a dusty environment.",
            "required_checks": [
                "Compare common drive-belt tension, pulley engagement and spindle speed with the affected and normal drill heads.",
                "Check pneumatic supply pressure at the manifold and actual exhaust flow from each valve/actuator; inspect exhaust passages and silencers for dust/wood-powder blockage.",
                "Compare individual command, cylinder stroke, tool movement and position input to distinguish one local actuator fault from a common belt/air-path problem.",
                "Inspect dust accumulation at valve exhaust and belt/tensioner condition before changing drilling depth parameters."
            ],
            "decision_branches": [
                "Multiple drill heads weaken together and belt speed/tension is abnormal: inspect common belt, pulleys and tensioner.",
                "Valve command exists but cylinder returns slowly or does not stroke: inspect exhaust blockage, silencer and valve spool.",
                "Only one spindle is weak with normal common drive/air: inspect local cylinder, guide, seal and tool binding.",
                "All motion stops with a shared permissive/pressure drop: inspect common supply and sequence."
            ],
            "anti_patterns": [
                "Changing individual drill depth parameters before checking common belt tension and pneumatic exhaust.",
                "Treating normal manifold pressure as proof that each valve can exhaust freely.",
                "Replacing multiple cylinders before checking wood-dust contamination in the common exhaust path."
            ],
            "safety_boundary": "Isolate electrical and pneumatic energy before opening drill heads or belt guards. Control wood dust and keep hands clear of drill spindles."
        },
        "cnc_axis_motor_screw_mechanical_isolation_protocol": {
            "trigger": "One CNC axis has servo error, homing failure, overload or motion resistance while other axes remain normal.",
            "required_checks": [
                "Preserve the first axis alarm and compare drive-ready, motor current, encoder feedback and actual axis position before resetting.",
                "Inspect the ball-screw end bearing, bearing cover, coupling, screw support and dust ingress for mechanical damage or binding.",
                "Where the machine's approved procedure permits, compare motor-only behavior with motor-plus-screw coupling under zero load to distinguish motor/drive fault from screw/bearing resistance.",
                "Verify axis parameters and reference data after mechanical repair; do not assume a parameter change caused the original mechanical resistance."
            ],
            "decision_branches": [
                "Motor-only test is normal but coupled axis binds/current rises: inspect screw-end bearing, nut, guideway and coupling.",
                "Motor-only test remains abnormal: inspect motor, encoder, brake, drive and supply.",
                "Mechanical motion is free but homing/reference fails: inspect home switch, target, encoder reference and axis parameters.",
                "Several axes fail together: replan to common supply, enable, safety chain and communication."
            ],
            "anti_patterns": [
                "Replacing a servo drive before checking the screw-end bearing and mechanical coupling.",
                "Disconnecting motor/screw without the machine's approved isolation and support procedure.",
                "Changing axis parameters to mask a mechanically binding screw."
            ],
            "safety_boundary": "Use the machine's approved axis support and decoupling procedure. Isolate energy, secure vertical axes and keep clear of pinch/crush zones."
        },
        "protocol_applicability_review_contract": {
            "mandatory": True,
            "purpose": "Make the model explicitly decide which reusable engineering protocols apply before choosing an action, rather than listing methods as background text.",
            "required_protocol_ids": [
                "servo_drive_supply_and_load",
                "servo_commissioning_and_replacement",
                "servo_brake_supply_and_release",
                "positioning_and_scale_configuration",
                "common_power_distribution",
                "nc_plc_boot_and_communication",
                "power_up_stuck_input_and_keyboard_matrix",
                "reference_point_recovery_after_parameter_restore",
                "software_version_semantics_compatibility",
                "airflow_and_exhaust_path",
                "pneumatic_cylinder_and_tool_release",
                "refrigeration_and_dryer_capacity",
                "door_safety_interlock_and_actuator",
                "tool_changer_sequence_and_position",
                "fluid_power_actuator",
                "pneumatic_clutch_brake_energy_to_motion",
                "servo_readiness_chain",
                "concurrent_motor_start_auxiliary_permissives",
                "reduced_voltage_starter_transition",
                "phase_sequence_rotation_and_coupling",
                "brake_and_contactor_release_physics",
                "ac_actuator_phase_shift_circuit",
                "vibration_induced_instrument_signal",
                "position_indexed_mechanical_load",
                "process_solids_ingress_and_startup_fouling",
                "pneumatic_electric_oscillation_actuator",
                "rotational_torque_transfer_and_feedback_direction",
                "dual_drive_independent_branch_and_torque_shaft_retention",
                "hydraulic_actuator_physical_obstruction",
                "cip_dilution_and_utility_interface_valve",
                "high_pressure_homogenizer_flow_and_plunger_integrity",
                "preheat_heat_exchanger_process_performance",
                "textile_periodic_defect_transmission_mapping",
                "twist_plate_travel_and_limit_switch",
                "vfd_keypad_stop_leakage_and_local_remote_control",
                "recurring_fault_environmental_ingress_and_base_seal",
                "hydraulic_press_pressure_decay_filter_and_level",
                "line_synchronization_mode_and_fieldbus_handshake",
                "machine_tool_gib_clearance_and_lubrication_delivery",
                "machine_tool_spindle_coolant_ingress_and_waterproofing",
                "hoisting_wire_rope_integrity_and_load_sharing",
                "multi_vehicle_obstacle_sensor_interference",
                "hydraulic_fluid_identity_viscosity_and_contamination",
                "electrohydraulic_valve_coil_voltage_drop_and_thermal",
                "chain_conveyor_key_and_station_actuator",
                "pneumatic_guide_cylinder_seal_and_pressure_retention",
                "multi_spindle_drill_belt_and_exhaust_flow",
                "cnc_axis_motor_screw_mechanical_isolation"
            ],
            "status_values": ["relevant", "not_indicated", "unknown"],
            "required_fields_per_review": [
                "protocol_id", "status", "reason", "basis_fact_ids", "candidate_request_ids",
                "required_check_coverage"
            ],
            "required_check_coverage_status_values": [
                "covered_by_request", "deferred_to_later_round", "not_applicable", "unavailable"
            ],
            "required_check_coverage_fields": [
                "check_id", "status", "request_ids", "reason", "basis_fact_ids", "coverage_evidence"
            ],
            "review_rule": (
                "Every protocol ID must appear exactly once. Use not_indicated only with a case-grounded reason "
                "and Engine fact IDs. If relevant or unknown, identify the physical boundary and candidate action "
                "request. For every relevant/unknown protocol, classify every host-supplied required check exactly once as covered_by_request, "
                "deferred_to_later_round, not_applicable or unavailable. Covered/deferred checks must cite existing request IDs and provide coverage_evidence "
                "equal to the exact host required_check text; that exact text must appear in the cited request question/action. "
                "not_applicable/unavailable checks require case-grounded reason and basis facts. Do not omit a check because it is not the first action. "
                "If one or more specialized protocols are relevant/unknown, the selected first action must map to at least one of them. "
                "If all specialized protocols are not_indicated, do not force-fit: require no_specialized_protocol_reason and allow the first action "
                "to map to the general physical-backtrace/interface-localization path. Do not mark a protocol not_indicated merely because the alarm text does not name it."
            ),
            "nontransferable_rule": (
                "Protocols are reusable reasoning patterns, not case-specific component pointers. Do not copy "
                "part numbers, terminal numbers, thresholds or topology from a different case."
            )
        },
        "energy_medium_assessment_output_contract": {
            "mandatory": True,
            "purpose": "Identify the actual energy/material medium and source path, and prevent a pump/valve diagnosis from ignoring the condition of the medium itself.",
            "allowed_media": [
                "electrical", "electrical_signal", "hydraulic_oil", "lubricant_oil",
                "coolant", "cutting_fluid", "process_water", "process_liquid", "pneumatic_air", "vacuum", "mechanical",
                "gravity", "thermal", "refrigerant", "mixed", "unknown"
            ],
            "required_fields": [
                "status", "medium", "reason", "basis_fact_ids",
                "source_node", "transfer_path", "target_node"
            ],
            "conditional_medium_condition_assessment": {
                "required_for_media": ["hydraulic_oil", "lubricant_oil", "coolant", "cutting_fluid", "process_water", "process_liquid", "pneumatic_air", "refrigerant", "mixed"],
                "fields": ["status", "reason", "basis_fact_ids", "variables_considered", "target_unknown", "target_boundary", "candidate_request_ids"],
                "status_values": ["verified_normal", "suspect", "unknown"],
                "rule": "If fluid/air condition has not been verified, keep it unknown or suspect and place a concrete medium-condition request in the action pool. A verified_normal status requires observed Engine evidence. Do not automatically make this the first action if another boundary has greater discrimination, but do not omit it from the candidate action pool.",
                "variables": ["identity", "viscosity_or_consistency", "contamination_or_sludge", "water_or_air_ingress", "foaming_or_oil_carryover", "temperature", "filterability", "moisture_or_condensate", "water_quality", "mineral_content", "scale_or_deposit", "water_flow_rate", "fluid_level", "specific_gravity_or_conductivity", "level_sensor_wetting", "refrigerant_charge_and_leakage", "refrigerant_pressure_temperature", "hot_gas_bypass_state", "control_air_source_identity", "process_air_source_identity", "drying_agent_regeneration", "source_takeoff_point"]
            },
            "multi_medium_components": {
                "required_when": "The Engine functional path contains more than one physical medium or separates process air from control/actuation air.",
                "component_fields": ["component_id", "role", "medium", "source_node", "transfer_path", "target_node", "condition_assessment"],
                "role_values": ["process_supply", "control_actuation", "refrigeration_loop", "lubrication", "cooling", "other"],
                "rule": "Represent each medium/source path separately. A refrigerated dryer may require process_air and refrigerant components; a desiccant dryer may require process_air and a separate control_actuation_air component even when both use pneumatic_air. Do not merge distinct takeoff points into one generic pneumatic_air label."
            },
            "unknown_rule": (
                "If the energy medium or source architecture is not established by Engine facts, mark it unknown "
                "and make the first mapped action identify the actual source and path. Do not infer hydraulic oil "
                "from the word pressure; air-hydrostatic bearings, pneumatic control air, vacuum, coolant, lubricant "
                "and hydraulic oil are different systems."
            ),
            "anti_patterns": [
                "Calling an air-hydrostatic pressure source a hydraulic pump without evidence",
                "Treating a normal source gauge as proof that the actuator chamber or downstream branch receives flow",
                "Assuming the medium from an alarm label rather than equipment function and actual plumbing",
                "Treating oil level as proof that lubricant identity, viscosity or consistency is usable",
                "Treating process-air dew point as proof that pneumatic control air is dry",
                "Treating a dew-point alarm as proof of a sensor fault without checking the refrigerant circuit and hot-gas bypass",
                "Replacing a pump before checking fluid condition and the inlet path when delivery is absent",
                "Removing or bypassing a filter to temporarily restore flow"
            ]
        },
        "airflow_and_exhaust_path_protocol": {
            "trigger": "Dust extraction, oil-mist collection, ventilation or exhaust flow is weak; mist/dust accumulates; a fan vibrates/noises; or flow degrades after continuous operation.",
            "functional_chain": [
                "capture hood/enclosure and source generation",
                "branch duct, joints, flexible hose and dampers",
                "filter/separator and its differential pressure",
                "fan inlet, impeller and casing",
                "fan outlet, non-return valve/damper and exhaust stack",
                "room cross-drafts and actual capture at the work point"
            ],
            "required_checks": [
                "Compare actual capture airflow with a known baseline/design value under the same production load.",
                "Measure static pressure at the relevant segment boundaries to locate the largest pressure loss; do not infer the blocked segment from total low airflow alone.",
                "Check filter differential pressure, but do not assume the filter is the only restriction.",
                "Inspect duct oil sludge, collapsed/blocked hoses, leaking joints, fan impeller deposits and damper position.",
                "For fan vibration/noise or dust backflow, check inlet/outlet flow direction and non-return valve sealing; a failed check valve can allow dust to flow backward and obstruct the fan."
            ],
            "decision_branches": [
                "Largest pressure drop is across the filter: inspect filter loading, saturation and drainage.",
                "Largest pressure drop is in a duct/branch: inspect oil sludge, dust deposits, crushed hose, damper and leakage.",
                "Duct/filter pressure drops are normal but capture airflow is low: inspect fan speed, rotation, impeller fouling and drive.",
                "Vibration/noise follows shutdown or reverse flow: inspect non-return valve/damper and backflow path before condemning bearings.",
                "Capture airflow at the hood is adequate but mist escapes: inspect hood geometry, enclosure openings and cross-drafts."
            ],
            "action_rule": "Choose one segment boundary with the highest measured loss or the most discriminating flow-direction observation. Preserve the possibility of multiple restrictions; do not replace the fan before checking the path.",
            "safety_boundary": "Stop and isolate the fan before opening ducts, touching impellers or removing filters. No hands/tools near rotating machinery."
        },
        "pneumatic_cylinder_and_tool_release_protocol": {
            "trigger": "Pneumatic cylinder is slow/stuck, a dryer vessel fails to switch, tool release/unclamp fails, or an actuator reaches its commanded position but the mechanical function does not complete.",
            "functional_chain": [
                "actual process-air source and takeoff point (dry/clean side of dryer)",
                "filter/regulator/lubricator and supply pressure/flow",
                "solenoid coil command and actual valve-spool transition",
                "actuator chamber supply and opposite-chamber exhaust",
                "silencer/muffler and exhaust backpressure",
                "cylinder piston/rod actual travel and return speed",
                "mechanical linkage, drawbar, spring collet or tool-retention interface",
                "actual unclamp/release state and confirmation sensor",
                "separate control/actuation-air source and takeoff point; do not assume it is supplied from the same side of the dryer as process air"
            ],
            "decision_branches": [
                "Coil command exists but valve does not shift: inspect coil, connector and spool sticking.",
                "Supply pressure is present but cylinder returns slowly: inspect exhaust restriction, silencer/muffler backpressure and opposite-chamber return.",
                "Control air is wet/contaminated or taken upstream of the dryer while process air is dry: correct the control-air takeoff/source and air preparation before replacing valves.",
                "Cylinder stroke is complete but the tool remains clamped: inspect push rod, drawbar, spring collet and mechanical release interface; cylinder travel alone does not prove unclamping.",
                "Physical actuator state changes but PLC does not recognize it: inspect limit/position sensor, target and wiring.",
                "Process air and control air have different condition states: keep their source nodes and treatment paths separate; do not let a normal process-air dew point clear the control-air branch."
            ],
            "action_rule": "Observe command, valve state, chamber/exhaust behavior, actual stroke and final mechanical result in the same cycle. Select the first boundary where the expected physical state diverges.",
            "safety_boundary": "Isolate and depressurize before removing cylinders, valves or silencers. Secure tools/loads against falling; never bypass tool-retention or safety interlocks."
        },
        "refrigeration_and_dryer_capacity_protocol": {
            "trigger": "Refrigerated dryer dew point is high, cooling capacity falls, refrigerant/oil leakage is reported, or a compressor/dryer fails to reach operating pressure/temperature.",
            "functional_chain": [
                "actual dew point at outlet and measurement sensor",
                "compressor state/current and suction/discharge pressure-temperature",
                "condenser fan and heat rejection",
                "filter-drier/capillary or expansion device",
                "evaporator heat exchange",
                "hot-gas bypass valve and its adjustment",
                "refrigerant/oil leak points and circuit tightness",
                "hot-gas bypass valve position and adjustment",
                "air inlet temperature, pressure, flow and load",
                "separate compressed-air process path from refrigerant refrigeration loop and any pneumatic control-air takeoff"
            ],
            "required_checks": [
                "Verify actual outlet dew point with a calibrated independent instrument when display accuracy is uncertain.",
                "Compare compressor suction/discharge pressure and pipe temperatures with the equipment's approved operating envelope.",
                "Verify condenser fan operation and heat rejection before attributing poor cooling to the sensor.",
                "Inspect capillary/expansion device and filter-drier for restriction, and verify hot-gas bypass valve operation/adjustment.",
                "When refrigerant/oil leakage is reported, localize and repair all leak points, pressure-test and evacuate according to the manufacturer's procedure before charging.",
                "For a refrigerated dryer, treat compressed process air and refrigerant as separate media with separate source nodes, observables and condition assessments; do not infer refrigerant charge or capillary integrity from air-side dew point alone.",
                "For desiccant tower switching, trace the pneumatic control-air takeoff separately from the dried process-air outlet; verify whether valve actuators receive wet upstream air or dry downstream air."
            ],
            "decision_branches": [
                "Independent dew point is normal but display is high: inspect sensor, sampling and calibration.",
                "Dew point is high with abnormal refrigeration pressures/temperatures: trace compressor, condenser, expansion/capillary, evaporator and bypass path.",
                "Leak is confirmed: repair all leak points and verify circuit tightness before refrigerant charge; do not simply top up.",
                "High dew point persists with normal air-side readings: inspect refrigerant-side capillary/expansion device, condenser fan and hot-gas bypass independently.",
                "Tower switching fails while process-air quality is acceptable: trace the separate control-air takeoff, filter/regulator/lubricator, actuator valve and valve-stem condition.",
                "Pressure/temperature are normal but outlet dew point remains high: compare inlet air temperature, pressure, flow and load against rated conditions."
            ],
            "safety_boundary": "Refrigerant recovery, pressure testing, evacuation and charging must be performed by qualified refrigeration personnel with approved equipment. Do not vent refrigerant."
        },
        "fluid_power_actuator_protocol": {
            "functional_chain": [
                "operator/PLC command and sequence precondition",
                "electrical output and valve coil energization",
                "valve spool position and actual switching",
                "pump/compressor supply pressure and available flow",
                "actuator chamber supply pressure and opposite-chamber return/exhaust",
                "cylinder/piston/rotary actuator movement and holding behavior",
                "mechanical coupling, clamp, hook, brake or load",
                "end-position / pressure / clamp confirmation feedback"
            ],
            "same_event_rule": "For a hydraulic/pneumatic actuator fault, compare command, valve state, supply pressure, both actuator chamber/return conditions, actual movement and confirmation feedback in the same cycle. A normal pump gauge does not prove chamber flow, exhaust path or actuator sealing is normal.",
            "movement_failure_branches": [
                "No electrical valve command: trace sequence logic, interlock and output path.",
                "Command/coil present but valve does not shift: inspect valve actuation and spool sticking, subject to approved procedure.",
                "Valve shifts but supply pressure/flow collapses: trace source, shared supply and upstream restriction.",
                "Supply is normal but actuator moves slowly, returns or cannot hold: compare chamber pressure and return/exhaust flow; consider internal seal bypass, blocked return, trapped residual pressure or counterpressure.",
                "Actuator completes motion but machine does not clamp/lock/engage: inspect downstream coupling, linkage, spring stack, hook or mechanical load.",
                "Physical end position is reached but feedback is absent: compare sensor target, source output and PLC input; do not repeat the mechanical action."
            ],
            "safety_boundary": "Do not loosen pressurized fittings, defeat interlocks, or place hands in a clamp/tool-change/worktable path. Any pressure measurement or isolation must use approved test points, rated equipment, secured loads and qualified personnel; depressurize and verify before disassembly.",
            "action_selection_rule": "Choose the earliest accessible boundary that separates command, valve, fluid supply, actuator chamber, mechanical load and feedback. Do not use a single pump-pressure reading as a proxy for the whole actuator chain."
        },
        "coupled_motion_scan": {
            "trigger": "Any fault that appears at a fixed position, during movement of another axis, during a coordinated cycle, or with a misleading axis/alarm label.",
            "required_mapping": [
                "Map each commanded axis to every physically moving or flexing component: cable chains, feedback/power cables, hose carriers, rotary axes, tool changers, cross-members, moving guards and shared connectors.",
                "Separate the alarm/displayed axis from the axis whose movement actually triggers the event; the alarm may be a downstream or priority indication.",
                "Register the event against the position, direction, speed, acceleration and motion state of every physically coupled axis, not only the axis named in the alarm.",
                "Distinguish a fault tied to one axis absolute coordinate from a fault tied to another axis moving, a cable-chain bend state, a combined coordinate or a transition event."
            ],
            "discriminating_action_rule": "When safe and permitted, compare the event with the suspected coupled axis stationary versus moving, or at different positions/directions while preserving the target fault window. Observe the coupled cable/hose/connector path and compare source/receiver feedback at the event; do not repeatedly provoke a hazardous fault.",
            "anti_patterns": [
                "Assuming the axis named by the alarm is the physical origin of the fault",
                "Inspecting only the alarmed axis while ignoring cables or hoses moved by another axis",
                "Calling a fault position-specific without identifying which physical component changes state at that position"
            ]
        },
        "coupled_motion_assessment_output_contract": {
            "mandatory": True,
            "purpose": "Prevent an alarmed/displayed axis or subsystem from being mistaken for the physical origin when another moving component changes state during the trigger event.",
            "required_status": ["relevant", "not_indicated", "unknown"],
            "required_fields": [
                "status", "reason", "basis_fact_ids", "trigger_event_type", "candidate_request_ids"
            ],
            "trigger_event_types": ["motion_phase", "position", "coordinated_cycle", "none", "unknown"],
            "unknown_rule": (
                "If a fault occurs during axis motion, at a position, or during a coordinated cycle but the "
                "coupled cable/hose/linkage topology is not known, mark status=unknown and make the first mapped "
                "diagnostic action resolve that topology. Do not substitute a pressure, sensor, drive or alarm-name "
                "check that leaves the moving-path relationship unresolved."
            ),
            "relevant_rule": (
                "If another component moves with the alarmed axis, identify at least two moving entities, the "
                "specific cable/hose/linkage/structural paths, and the Engine mechanisms affected; the first mapped "
                "action must inspect or compare the relevant path in the natural fault window."
            ),
            "not_indicated_rule": (
                "Use not_indicated only when Engine facts provide no motion/position/coordinated-cycle trigger. "
                "A position- or motion-phase dependency cannot be dismissed as not_indicated."
            ),
            "nontransferable_boundary": (
                "Never assume a second axis, cable route, hose carrier, pin number or connector topology from a "
                "different case. If the actual target topology is unavailable, keep it unknown and request a "
                "field-realistic mapping/observation."
            )
        },
        "feedback_signal_integrity_output_contract": {
            "mandatory": True,
            "purpose": "Separate a true sensor/encoder/drive failure from feedback cable, connector, shield, grounding, routing, moisture or intermittent contact faults.",
            "required_status": ["relevant", "not_indicated", "unknown"],
            "required_fields": [
                "status", "reason", "basis_fact_ids", "signal_type", "candidate_request_ids"
            ],
            "integrity_dimension_assessments": [
                "connector_contact", "cable_flex", "moisture_contamination",
                "shielding_termination", "protective_earth_bond",
                "power_feedback_separation", "source_receiver_signal_state"
            ],
            "dimension_rule": (
                "Assess every listed dimension as relevant, not_relevant or unknown with a case-grounded reason "
                "and Engine fact IDs. Relevant/unknown dimensions must point to a concrete request and target boundary; "
                "the selected first action must resolve at least one of those dimensions. Do not silently omit PE bonding "
                "or shield termination when an encoder/servo feedback path is implicated."
            ),
            "review_rule": (
                "When the symptom includes servo-ready, control-loop, encoder, position-feedback, intermittent "
                "axis alarms or position drift, trace the actual sensor/encoder source through connector, cable "
                "route, moving carrier, shield termination, protective-earth bond and controller/drive receiver. "
                "Check whether motor power and feedback cables share a route and whether coolant/oil/moisture can "
                "enter connectors. Compare source and receiver in the same fault window when safe and available."
            ),
            "anti_patterns": [
                "Replacing a servo drive, motor or encoder solely because its alarm label names that component",
                "Assuming a displayed axis is the physical origin when axes share a dual-axis module or moving cable path",
                "Using repeated continuity probing that can spread connector contacts or damage female pin terminals",
                "Swapping modules/cables without confirming compatible versions, signal definitions and a controlled test"
            ],
            "unknown_rule": (
                "If the feedback path topology, shield termination or grounding is unknown, keep it unknown and "
                "make the first mapped action inspect/trace the field-accessible path. Do not jump directly to "
                "module replacement or parameter changes."
            )
        },
        "pneumatic_clutch_brake_energy_to_motion_protocol": {
            "trigger": "Mechanical press flywheel rotates but slide does not move, single stroke becomes continuous, clutch does not engage/release, or brake/stop behavior is unreliable.",
            "functional_chain": [
                "stroke command, anti-repeat logic, stop-position / crank-angle input and interlock permission",
                "dual solenoid valve coil command and actual valve transition",
                "air supply pressure and supply-path restriction",
                "exhaust path / silencer restriction and valve exhaust behavior",
                "clutch chamber pressure and leakage",
                "clutch piston actual travel and seal condition",
                "clutch engagement and torque transfer to crankshaft",
                "brake release / brake spring return and actual separation",
                "crankshaft and slide movement / stopping position"
            ],
            "decision_rules": [
                "No second stroke command but clutch remains engaged: trace valve exhaust, silencer restriction, clutch chamber pressure and mechanical release; do not blame anti-repeat logic without command evidence.",
                "Valve energized but clutch chamber pressure is low: trace air supply, leakage, valve transition and exhaust / silencer restriction.",
                "Clutch chamber pressure is adequate but piston travel is excessive or incomplete: inspect piston stroke, seals and adjustment under approved isolation procedure.",
                "Piston travels but torque is not transmitted: inspect clutch friction / engagement interface and mechanical force path.",
                "Clutch releases but slide continues or stopping is unreliable: inspect brake spring, brake mechanism and stop-position chain.",
                "Flywheel rotates while slide does not move: flywheel rotation proves motor/flywheel motion only; it does not prove clutch engagement or torque transfer."
            ],
            "action_rule": "Choose one observed boundary that separates the leading mechanisms. Do not bundle air pressure, piston stroke, clutch, brake and control checks into one primary action.",
            "safety_boundary": "No production cycling to reproduce a continuous-stroke fault, no guard/anti-repeat bypass, no manual valve forcing, and no work in the clutch/brake/crank mechanism without lockout and approved mechanical restraint."
        },
        "coupled_actuator_architecture_adequacy_protocol": {
            "trigger": "Two or more cylinders / actuators must move a common load, synchronization is poor, motion speeds differ by direction, or the mechanism jams under load.",
            "architecture_review": [
                "Identify the actual power source and its pressure/flow capacity from verified machine data.",
                "Compare simultaneous actuator demand with available pump flow across extend and return phases; do not invent ratings or assume a single pump is adequate.",
                "Review branch flow division/combination, throttles, sequence/counterbalance valves and return restrictions.",
                "Compare cylinder displacement and velocity with linkage/plate motion to separate hydraulic mismatch from mechanical geometry.",
                "Review changing load, mechanical advantage, friction and whether the design introduces avoidable synchronization degrees of freedom.",
                "Compare component repair with a validated architecture change only when the source/engineering evidence supports it."
            ],
            "decision_rules": [
                "Cylinder strokes diverge before linkage output: prioritize source capacity, flow distribution, branch restrictions, internal leakage and unequal load.",
                "Cylinder strokes track but common mechanism output diverges: prioritize linkage geometry, pivot friction, binding and structural deformation.",
                "Mismatch is direction-specific: inspect the corresponding supply/return path and asymmetric valve behavior rather than assuming one common restriction.",
                "Available source capacity is below simultaneous demand or architecture cannot robustly synchronize actuators: classify as system-level architecture/capacity mismatch, not an isolated cylinder defect."
            ],
            "action_rule": "First compare actual simultaneous demand and measured motion of each actuator under the same safe load condition. If the required flow/pressure data are unavailable, mark capacity unknown and request the single missing verified rating/measurement; do not recommend redesign from symptom wording alone.",
            "safety_boundary": "Keep personnel outside crush/pinch zones, use approved guarded test states, and never measure or mark moving linkages by hand."
        },
        "servo_drive_supply_and_load_protocol": {
            "trigger": "Servo current-detection error, overcurrent/overload, following error, speed instability, motor overheating or intermittent drive-node alarms.",
            "required_checks": [
                "Capture commanded speed/position, actual feedback, following error, torque/current and the exact first alarm transition in the same event window.",
                "Measure actual AC input voltage at the drive and DC-bus voltage under the fault/load condition; compare with the equipment's specified range and verify transformer tap/output.",
                "For intermittent fieldbus/drive-node alarms, distinguish an actual bus/PHY/connector fault from a drive supply-voltage or DC-bus abnormality.",
                "Under isolation, verify motor phase wiring/insulation and inspect motor bearing condition, lubrication, shaft free rotation, coupling, brake and mechanical transmission load.",
                "Compare encoder/tachogenerator feedback with physical speed/position; a normal static continuity check does not exclude motion-dependent feedback loss."
            ],
            "decision_branches": [
                "Drive input voltage is outside its specified range while bus wiring/termination is sound: correct the upstream transformer/supply before replacing the drive or network hardware.",
                "Input/DC-bus voltage is normal but one bus node fails: trace the physical communication segment, connector, shield and interface/PHY.",
                "Motor current/torque rises while actual speed lags and mechanical resistance is present: inspect bearing lubrication, brake release, coupling and transmission load.",
                "Current is abnormal with no mechanical resistance and correct supply: investigate motor winding, drive power stage and motor/drive compatibility.",
                "Command remains stable but feedback jumps or distorts: trace encoder/tachogenerator, connector, shield, cable flex and receiver."
            ],
            "anti_patterns": [
                "Assuming a PROFIBUS/drive-node alarm proves the bus cable is faulty without measuring drive input voltage.",
                "Replacing the amplifier before checking upstream voltage, motor mechanical load and feedback integrity.",
                "Assuming a new/repaired motor has free bearings, correct phase wiring and a sound feedback path."
            ],
            "safety_boundary": "Drive input/DC-bus measurements and motor insulation checks require qualified personnel, rated instruments and the manufacturer's isolation/discharge procedure. No live connector manipulation."
        },
        "servo_commissioning_and_replacement_protocol": {
            "trigger": "First commissioning, motor replacement/rewind, encoder or drive replacement, axis reassignment, or a servo/overcurrent/direction fault appearing immediately after such work.",
            "required_checks": [
                "Verify the motor phase sequence and U/V/W power-lead mapping against the exact motor/drive documentation before powered motion.",
                "Verify motor identity/type, encoder type/resolution, feedback pinout and the machine-specific parameter set after a motor or encoder change.",
                "Verify encoder/feedback supply pins (including the documented low-voltage supply), connector seating, shield termination and protective-earth bonding.",
                "Check that the motor rotation direction agrees with the commanded direction using an approved low-speed commissioning procedure.",
                "Compare the installed wiring/configuration with the machine-specific backup and record any differences before changing parameters."
            ],
            "decision_branches": [
                "Overcurrent at power-up or enable before motion after commissioning: prioritize wiring, phase sequence, insulation and drive power-stage compatibility.",
                "Motor rotates opposite to the commanded direction or commutation is inconsistent: verify phase sequence and motor/drive compatibility before replacing encoder or drive.",
                "Servo-ready or position feedback disappears after replacement: verify motor ID, encoder type/resolution, feedback supply and connector pinout before replacing the measurement module.",
                "All wiring and identity checks match but fault persists: continue to drive diagnostics and mechanical load using the actual trigger window."
            ],
            "anti_patterns": [
                "Assuming a newly installed/repaired motor is correctly phased or correctly identified.",
                "Replacing a servo drive or encoder before checking the motor/drive connection, motor ID and feedback supply.",
                "Changing parameter values copied from a different machine or motor variant."
            ],
            "safety_boundary": "All phase, insulation and connector checks require isolation and verification of absence of voltage; powered direction checks must use approved commissioning mode, low speed and clear personnel zones."
        },
        "positioning_and_scale_configuration_protocol": {
            "trigger": "Position-monitoring warning, reference/position repeatability drift, actual displacement differing from command, or spindle orientation error without a proven mechanical defect.",
            "required_checks": [
                "Capture one machine-specific command/actual pair with axis, direction, unit and measurement reference stated.",
                "Distinguish fixed offset, proportional scale error, direction/reversal-dependent error, and intermittent position loss.",
                "Verify machine units (metric/imperial), axis scaling, encoder steps/resolution, position-monitoring tolerance and relevant compensation values against the machine-specific backup.",
                "For spindle M19/orientation faults, compare physical orientation, encoder/index feedback and commanded speed versus actual speed; verify spindle steps-per-revolution/encoder scaling before replacing encoder or mechanical components.",
                "Do not assume that a positioning-monitoring alarm proves a mechanical jam; a valid axis may be rejected by an incorrect machine-data threshold."
            ],
            "decision_branches": [
                "Actual displacement differs by a stable scale factor: verify units and scale/encoder ratio before mechanical teardown.",
                "Actual displacement has a fixed offset: inspect work/zero offsets and compensation before changing feedback hardware.",
                "Error depends on direction or reversal: inspect backlash, coupling, transmission and feedback mounting.",
                "M19 angle varies and speed feedback is proportionally wrong: verify steps-per-revolution/encoder scaling and the original parameter record.",
                "Position-monitoring warning occurs while actual tracking remains within expected physical behavior: verify the machine-specific monitoring tolerance and configuration record."
            ],
            "anti_patterns": [
                "Replacing a motor, encoder or scale before checking machine units and machine-specific scaling/monitoring parameters.",
                "Changing a parameter without preserving its original value and verifying the correct machine-specific backup.",
                "Using an alarm code alone as proof of a mechanical fault."
            ]
        },
        "common_power_distribution_protocol": {
            "trigger": "Several modules or unrelated functions lose ready/LED status at the same time, the PLC/control panel remains partly alive, or a common DC bus/control supply collapses.",
            "required_checks": [
                "Identify which modules are dark/not ready and which independent controller/PLC indicators remain normal.",
                "Check the shared upstream supply/bus at its approved test point before replacing individual modules or the display.",
                "Compare measured bus/control voltage at the normal and fault states; distinguish absent source, overload/shorted branch and downstream module failure.",
                "If all axes fail while the DC bus and reported enable signals appear normal, inspect documented factory-installed bridge links, shorting bars and common module interconnects at the shared power/enable module before replacing drives or reconfiguring axes.",
                "If a shared bus collapses, isolate candidate branches only under the machine's approved power-off/discharge procedure and restore all unrelated connectors exactly as documented."
            ],
            "decision_branches": [
                "PLC/control logic remains alive but several drive modules are dark and common bus is absent: trace rectifier/E-R supply and bus loading.",
                "Common bus is present but one module alone is dark/not ready: trace that module's local supply, bus connection and module hardware.",
                "All axes remain disabled despite normal DC bus and enable indications: verify the documented shared module bridge/jumper and interconnect state before axis reassignment or module substitution.",
                "Bus returns when a branch is isolated: localize the short/overload on that branch before condemning the upstream supply.",
                "Display alone is blank while NC and drive status remain normal: then trace the display power/backlight/video path."
            ],
            "anti_patterns": [
                "Replacing the LCD or NCU because the screen is blank when multiple drive modules are also dark.",
                "Replacing the E/R supply before checking whether a downstream module is collapsing the common bus.",
                "Unplugging live bus connectors or bypassing precharge/discharge procedures."
            ],
            "safety_boundary": "DC bus and drive power work is restricted to qualified personnel using the manufacturer discharge/absence-of-voltage procedure. No live module swapping."
        },
        "nc_plc_boot_and_communication_protocol": {
            "trigger": "NC/PLC not ready at startup, repeated NC-PLC communication wait, fieldbus node errors, panel unresponsive after power disturbance, or PLC readiness lost without a clear single-axis fault.",
            "required_checks": [
                "Capture PLC CPU state, NC ready state, module LEDs and the first failed communication/handshake node before clearing or reloading data.",
                "Measure the documented control rails at the power-supply output and at the affected module under the fault condition; inspect ripple/instability where the equipment supports it.",
                "Verify storage/boot media integrity and parameter-retention state after power loss or board replacement before restoring PLC/NC data.",
                "Trace the actual physical communication path (RS232/RS485/PROFIBUS/PROFINET or the machine's documented bus), including connector seating, cable continuity and node/PHY state.",
                "After power or communication repair, verify that PLC, NC, drives and I/O modules reach ready state in the documented startup sequence before testing machine motion."
            ],
            "decision_branches": [
                "PLC CPU not RUN/ready and control rail abnormal: trace supply/DC-DC and module power before replacing CPU.",
                "Control rails are stable but boot/storage or parameter-retention state is corrupt: verify media/battery and machine-specific backup identity before restoration.",
                "PLC is RUN but one bus node/NC handshake fails: trace that physical bus segment, connector, node and interface/PHY.",
                "Communication and readiness are restored but a function remains abnormal: replan to that function's own command/feedback sequence."
            ],
            "anti_patterns": [
                "Repeatedly power-cycling a machine with a persistent NC/PLC communication failure without recording the first failed node.",
                "Reloading PLC/NC data before stabilizing the power supply and communication path.",
                "Replacing a CPU or communication board before verifying rails, storage media and physical bus continuity."
            ]
        },
        "power_up_stuck_input_and_keyboard_matrix_protocol": {
            "trigger": "Unexpected actuator motion at power-up, parameters/memory appear to clear at startup, one MDI key fails while others work, a panel fuse blows when the keyboard is connected, or an input remains active without operator command.",
            "required_checks": [
                "Secure the machine against unexpected motion and read the keyboard/MDI/selector input diagnostics at power-up before clearing memory or restoring parameters.",
                "Compare all key/selector input states with the physical panel state; identify any continuously asserted or shorted input.",
                "For one-key failure, compare the failing key's input path with an adjacent known-good key through the same diagnostic boundary.",
                "If a fuse blows or a panel short is suspected, isolate power and separate the panel/keypad branch using the approved connector procedure before replacing the fuse or main board.",
                "Inspect membrane contacts, moisture/contamination, connector seating and cable damage; confirm the panel no longer asserts an input after repair."
            ],
            "decision_branches": [
                "A key/selector remains asserted with no physical press: inspect membrane, matrix, cable and connector for stuck contact/short.",
                "All panel inputs are normal but parameters are lost: trace battery, memory board and parameter-retention path.",
                "Panel branch causes fuse/current protection: isolate the panel branch and locate the short before reconnecting or replacing the main board.",
                "Input is registered correctly but the NC does not execute it: trace MDI decoding, PLC/NC mapping and software state."
            ],
            "anti_patterns": [
                "Clearing memory or reloading parameters before checking for a stuck key/input that may be issuing commands during boot.",
                "Replacing a fuse repeatedly without isolating a shorted panel/keyboard branch.",
                "Assuming a failed MDI key means the entire NC or display is defective."
            ],
            "safety_boundary": "Unexpected motion requires stop, isolation and securing the machine before panel/keyboard checks. Do not test a stuck command with the actuator enabled."
        },
        "reference_point_recovery_after_parameter_restore_protocol": {
            "trigger": "Axes report soft-limit overtravel in mid-travel after parameter reload, backup restore, battery failure or memory-board replacement.",
            "required_checks": [
                "Verify the identity and completeness of the machine-specific backup and record which reference, grid-shift, encoder and soft-limit parameters were restored.",
                "Determine whether the CNC has a valid machine reference or has incorrectly treated the current physical position as the reference after parameter loss.",
                "Compare actual physical position, displayed machine coordinate, reference-switch/index transition and soft-limit values before moving an axis.",
                "Use the manufacturer's controlled reference-recovery procedure with collision clearance and a qualified operator; do not blindly enlarge soft limits to force motion.",
                "Restore protective soft limits only after a valid reference is re-established and the axis position is independently verified."
            ],
            "decision_branches": [
                "Backup identity or reference parameters are wrong: stop and restore the verified machine-specific reference data.",
                "Current physical position is being treated as home: re-establish reference using the approved safe recovery sequence before normal motion.",
                "Reference signal is absent or inconsistent: inspect home/slowdown switch, target, encoder index and wiring.",
                "Reference is valid but soft-limit values are wrong: restore the correct machine-specific limit values and verify travel boundaries."
            ],
            "anti_patterns": [
                "Setting soft limits to maximum values as a shortcut without proving the actual machine reference and collision clearance.",
                "Using a backup from a different machine, axis configuration or software version.",
                "Moving axes through unknown soft-limit state without a controlled recovery procedure."
            ],
            "safety_boundary": "Reference recovery and any temporary limit change require qualified personnel, a clear travel zone, controlled speed and the machine-specific procedure. Never bypass hard limits or safety interlocks."
        },
        "software_version_semantics_compatibility_protocol": {
            "trigger": "A CNC/PLC software version changes and the same PLC program, parameter values or tool/axis data produce different behavior.",
            "required_checks": [
                "Preserve the prior software version, PLC program and machine-specific parameter backup before making further changes.",
                "Compare the version-specific meaning, unit and bit mapping of affected parameters and interface signals; identical numeric values do not guarantee identical semantics across versions.",
                "For tool selection, verify T-code/BCD format and PLC interface mapping against the active software version.",
                "For soft limits/working-area restrictions, verify whether the active version changed the parameter unit or scaling.",
                "Test the corrected configuration in a safe commissioning state and verify the affected function and safety boundary before production."
            ],
            "decision_branches": [
                "Parameter meaning or bit mapping changed with version: apply the documented version-compatible setting, not a copied numeric value.",
                "Tool-selection format changed: correct the T-code/BCD interface mapping and verify one controlled tool selection.",
                "Limit units/scaling changed: convert and verify the machine-specific limit values before enabling normal travel.",
                "Version semantics and configuration match: investigate the physical I/O, sequence and feedback path."
            ],
            "anti_patterns": [
                "Assuming a parameter set is version-independent because the numeric values are unchanged.",
                "Changing multiple parameters at once without preserving a rollback point.",
                "Testing an unverified soft-limit or tool-selection change in production."
            ]
        },
        "servo_brake_supply_and_release_protocol": {
            "trigger": "Servo alarm at enable, brake-release alarm, axis does not release/hold, or overcurrent immediately when an axis is enabled.",
            "required_checks": [
                "Compare brake-release command with actual brake-coil voltage and physical brake release in the same enable window.",
                "Measure the documented brake supply at the transformer/rectifier output and at the coil; check fuse, relay, rectifier bridge and connector under isolation/approved test procedure.",
                "Verify the brake mechanism releases fully before diagnosing motor torque, encoder or mechanical transmission.",
                "After repair, verify brake release/hold behavior and axis motion under controlled conditions without bypassing the brake or safety circuit."
            ],
            "decision_branches": [
                "Release command present but coil voltage absent/intermittent: trace fuse, transformer, rectifier bridge, relay and wiring.",
                "Coil voltage is correct but brake remains applied: inspect brake coil/mechanism and mechanical release.",
                "Brake releases fully but overcurrent/following error remains: replan to servo supply, motor, feedback and mechanical load."
            ],
            "anti_patterns": [
                "Changing servo parameters before checking the brake supply when the alarm occurs at enable.",
                "Assuming the brake coil has correct voltage because the drive reports a servo alarm.",
                "Bypassing the brake or safety circuit to force axis motion."
            ],
            "safety_boundary": "Brake coil and rectifier checks require qualified personnel and the documented isolation/measurement procedure. Never bypass the holding brake or safety interlocks."
        },
        "door_safety_interlock_and_actuator_protocol": {
            "trigger": "Machine loading door will not close/open, automatic cycle is blocked by door state, or PLC reports door/interlock input mismatch.",
            "functional_chain": [
                "operator close/open request and safety permissive",
                "PLC output",
                "intermediate relay contact",
                "solenoid coil/actuator supply",
                "door cylinder/motor and mechanical guide",
                "physical door fully closed/open",
                "safety interlock switch and PLC input"
            ],
            "required_checks": [
                "Compare close command, PLC output, relay contact, solenoid-coil voltage, physical door movement and interlock input in the same attempt.",
                "If PLC output is present but the solenoid coil is not energized, inspect the intermediate relay contact and wiring before replacing the solenoid.",
                "If the coil is energized but the door does not move, inspect air/hydraulic supply, actuator and mechanical obstruction.",
                "If the door reaches the closed position but the interlock input remains open, inspect switch, target, bracket, alignment and wiring."
            ],
            "decision_branches": [
                "No PLC close output: trace safety permissive, sequence and operator request.",
                "PLC output present, relay contact/coil voltage absent: intermediate relay/output wiring.",
                "Coil voltage present, door stationary: actuator supply, cylinder/motor or mechanical guide.",
                "Door physically closed, input open: interlock switch/target/wiring."
            ],
            "anti_patterns": [
                "Bridging the door interlock to permit automatic operation.",
                "Replacing the solenoid before checking the PLC output and intermediate relay contact.",
                "Treating a closed-looking door as proof that the safety input is made."
            ],
            "safety_boundary": "Do not bypass the door safety circuit. Isolate stored pneumatic/hydraulic energy before actuator or door-mechanism work."
        },
        "tool_changer_sequence_and_position_protocol": {
            "trigger": "ATC stops mid-cycle, arm hangs between spindle and magazine, tool change repeats, spindle fails to unclamp, or tool-change position is intermittently missed.",
            "required_checks": [
                "Secure any suspended arm/tool and preserve the exact ATC sequence step and first state that failed before reset or manual movement.",
                "Compare spindle unclamp command, actual drawbar/collet release, arm position, magazine-pot position and each confirmation input in the same cycle.",
                "Inspect proximity/limit sensors for chips, oil, coolant, rust, target gap and bracket movement; do not assume the sensor itself is electrically failed.",
                "Check cylinder buffer, return speed, valve/exhaust behavior and mechanical arm alignment when physical travel is slow or stops short.",
                "Verify the final mechanical state (tool released, arm at position, pot indexed) rather than treating one sensor bit as proof of successful tool change."
            ],
            "decision_branches": [
                "Sequence stops before actuator command: NC/PLC step, permission or handshake.",
                "Command exists but physical travel stops/slowly returns: pneumatic/hydraulic supply, valve, cylinder buffer or mechanical obstruction.",
                "Physical position is reached but confirmation is absent/intermittent: sensor contamination, target gap, bracket, cable or receiver.",
                "Cylinder moves but tool remains clamped: drawbar, pull stud, collet or spindle release mechanism.",
                "Multiple state transitions occur or the second change repeats: sequence reset/handshake and actuator return timing."
            ],
            "anti_patterns": [
                "Forcing a suspended ATC arm by hand before securing stored energy and tool load.",
                "Resetting the machine repeatedly before preserving the failed sequence step.",
                "Replacing the proximity switch without checking contamination, target gap and mechanical buffer."
            ],
            "safety_boundary": "Secure suspended tools/arms and isolate stored pneumatic/hydraulic energy before mechanical work. Never force the ATC or bypass tool-retention interlocks."
        },
        "servo_readiness_chain_protocol": {
            "trigger": "Servo alarm, axis cannot move/home, brake does not release, contactor does not close, or machine reports following/drive error without a proven drive failure.",
            "functional_chain": [
                "axis/machine configuration and drive parameters (motor, encoder, axis assignment, enable and brake settings)",
                "24V/control supply and reference",
                "PLC/PMC sequence permission, safety/interlock and servo-enable command",
                "contactor/relay coil command and actual contactor auxiliary/main-contact state",
                "brake-release command and actual brake release",
                "drive-ready/enable state and drive fault state",
                "motor torque/speed response",
                "encoder feedback and mechanical load"
            ],
            "first-divergence_rule": "Trace the first stage whose required state is absent. A CNC 'servo error' is a report, not a diagnosis. A correctly displayed 24V rail does not prove the contactor is commanded/closed, the brake is released, or the drive is enabled.",
            "parameter_review": [
                "When a fault begins after commissioning, motor replacement, encoder replacement, axis reassignment, parameter restore or machine configuration change, compare the current relevant configuration against the known-good machine-specific backup/record if available.",
                "If no known-good backup is available, mark configuration values unknown; do not invent parameter numbers or copy values from another machine.",
                "Parameters may alter the PMC/drive permission path and cause a contactor/brake condition; do not assume every servo alarm originates in the power module or encoder."
            ],
            "decision_branches": [
                "Configuration/parameter mismatch or illegal configuration value: validate the machine-specific value and version before changing anything; use the documented backup/procedure.",
                "24V/control supply absent or collapses at enable: localize supply/return/load path.",
                "Enable/contactor command absent despite valid 24V: trace PLC/PMC condition, parameter mapping and safety/interlock permission.",
                "Coil commanded but contactor does not close: inspect coil, contacts and mechanical contactor state under qualified electrical procedure.",
                "Contactor closes but brake does not release: trace brake output, brake supply and brake mechanism.",
                "Brake releases and drive is enabled but axis cannot move: distinguish feedback, motor, coupling and mechanical load."
            ],
            "action_rule": "Select one first-divergence boundary for the specific observed state. Do not bundle all chain checks into one primary action; use known alarm timing and available indicators to choose the earliest unresolved boundary.",
            "safety_boundary": "No forced contactor closure, brake bypass, safety interlock override or powered mechanical intervention. Parameter edits require verified machine-specific backup and authorized procedure."
        },
                        "intervention_causality_gate": {
            "objective": "Separate a preceding intervention or state transition that directly created a fault from one that merely exposed/unmasked a pre-existing latent condition, reset a state, or coincided with the event.",
            "intervention_roles": [
                "direct_disturbance: an item was disconnected, moved, rewired, damaged, misassembled, adjusted or reconfigured during the intervention",
                "state_transition_trigger: power-off/on, cold start, reset, homing or mode transition changed a state and exposed a fault without necessarily causing the underlying degradation",
                "latent_condition_unmasked: corrosion, insulation damage, weak backup supply, mechanical wear, contamination or marginal connection existed before the intervention but became visible only after the state transition",
                "intended_repair_effect: a component/path was deliberately altered to correct a known fault; its effect must be evaluated against the expected physical change",
                "coincidental_or_unproven: temporal order is known but no mechanism or evidence connects intervention to symptom"
            ],
            "required_timeline_review": [
                "按时间排序：最后一次正常状态、干预开始/结束、具体被触及/改变的对象、首次异常、后续维修和每次结果。",
                "对每个干预列出它可能直接改变的物理状态（连接/位置/配置/供电/储能/基准/润滑/密封/控制顺序），不得将未被触及的部件自动列为干预产物。",
                "明确比较至少两个解释：干预直接造成故障 vs 干预触发/暴露既有潜在故障；指出各自必须出现的可观察证据。",
                "凡设备在断电期间仍需维持的状态（绝对编码器/位置参考、电池保持、存储保持、制动器状态、残压/预充等），只有在该型号架构确实存在时才纳入；未知则标unknown，不得普遍假定。",
                "若干预后故障出现，但证据只证明时间相邻，结论必须写为trigger_association_not_proven_cause；继续寻找真正失效边界。",
                "若干预直接改变了某一边界，首刀检查该边界；若其未改变该边界，则优先检验能解释状态转换后才暴露故障的潜在保持/参考/供能链。"
            ],
            "causal_evidence_requirements": [
                "被干预对象确实处于本案的物理/控制因果链上",
                "干预前后状态有可核实差异，或存在能解释暴露时点的潜在退化证据",
                "候选机制能解释为什么故障在该时间点出现，而不只是解释故障名称",
                "存在能区别直接扰动与潜在故障暴露的可观察结果"
            ],
            "anti_patterns": [
                "把“维修/断电/清洗/换件之后发生”直接等同于“维修/断电/清洗/换件造成”",
                "只检查最近被触碰的连接器，忽略未被触碰但依赖持续供电/保持状态的路径",
                "仅凭设备重启后恢复就断定程序/参数错误，或仅凭电池电压低就未经验证宣称电池为始发根因",
                "没有对照干预前后的物理状态，却把时间先后写成因果证明"
            ],
            "acceptance_rule": "每个干预必须被分类为direct_disturbance / state_transition_trigger / latent_condition_unmasked / intended_repair_effect / coincidental_or_unproven；时间相邻不得单独支持根因结论。"
        },
        "failed_repair_transition_gate": {
            "objective": "Make every already-attempted repair materially change the next diagnosis instead of repeating a failed component or asking again for facts already present.",
            "required_repair_ledger": [
                "记录已更换/调整/清洗/重新接线/重载程序/改造的具体对象、时间和实际范围。",
                "记录该动作针对哪个Engine候选、预期应改变什么物理状态、维修后在什么工况下观察到什么结果。",
                "若动作在有代表性的工况下未改变症状，降低其直接目标作为唯一根因的优先级；不能把它视为完全排除，除非动作覆盖充分且验证有效。",
                "若只短时改善或只在空载/冷态恢复，标记partial_effect；继续寻找残余或重新生成故障的上游条件。",
                "如果题面已明确某部件更换/某项处理后无效，不得把“是否在更换后出现”作为主刀问题；必须接受已知失败结果并选择下一未覆盖边界。",
                "换油/清洗后再次出现污染，需区分污染源持续输入、磨损产生颗粒、清洗/排放不彻底和采样污染；不得机械地再次换油。",
                "对已反复失败的焊补、复位、调参或部件替换，评估是否存在系统架构、负载、润滑/冷却或持续致损条件，而非默认重复同一修复。"
            ],
            "next_action_rule": "优先验证上次失败维修未覆盖的相邻因果环节或能解释维修为何无效的始发条件；若上一动作没有在代表性工况下验证，先补足其覆盖边界，不得重做同一动作。",
            "reject_conditions": [
                "重复询问题面已明确记录的维修时间或维修结果",
                "把换件后故障仍在当成“换件是否引起故障”的开放问题",
                "在无新证据下重复同一部件替换/焊补/换油/清洗/复位",
                "因某次维修无效就把该部件及整个因果路径全部排除"
            ],
            "acceptance_rule": "每个既往动作必须改变候选排序或首刀；未能说明其诊断覆盖范围和结果，就不能声称已利用维修史。"
        },
        "mode_specific_process_chain_gate": {
            "trigger": "Fault appears only after cleaning, short-cleaning, purge, colour change, flushing, startup or another auxiliary sub-cycle while normal production mode may still operate.",
            "required_mode_comparison": [
                "明确故障发生的具体子工序（长清洗、短清洗、吹扫、换色、预喷、首件喷涂、正常生产）；不同子工序不能视为同一控制路径。",
                "区分正常生产中验证过的阀/流体路径与清洗/换色子工序独有的阀、控制气、电磁输出、回流/排放和软件许可。",
                "对气动阀/控制头，沿控制命令→控制气源/软管→执行器/阀芯实际动作→阀门关闭/打开状态→流体路径变化→雾化器/工艺输出追踪。",
                "对颜色串染，分别考虑未排净的残留死体积、外部换色阀关闭不严持续串流、回流/旁通路径和配方/车身颜色映射；正常吹扫完成信号不等于阀门真实密封。",
                "对清洗后首件异常，比较首件与随后的正常件，区分命令/许可延迟、控制气执行延迟、流体路径未重新充满以及持续部件故障。",
                "仅检查目标设备实际存在且已确认的阀、控制气支路和流体拓扑；未知的KS/颜色阀/回流结构不得从其他案例迁入。"
            ],
            "action_selection_rule": "选择最能区分子工序专用控制链与公共工艺链的一把动作，优先确认控制气/阀门是否真实达到目标状态，或材料是否在换色完成后仍从错误支路流出；不得把“再清洗一次”作为无证据默认修复。",
            "reject_conditions": [
                "因为正常生产可喷涂，就排除清洗/换色子工序专用阀和控制气问题",
                "只检查雾化器/旋杯，而不核对其上游清洗/换色阀是否真正打开或关闭",
                "只看PLC命令或阀线圈得电，就认定控制气执行器/阀头已完成动作",
                "发现残漆后只增加吹扫时间，而不排查阀门关闭不严造成的持续串流"
            ],
            "acceptance_rule": "必须把故障限定到具体子工序，并保持该子工序专用控制路径与正常生产路径可区分；动作结果应改变对命令、控制气、阀门实际状态或流体残留的下一步定位。"
        },
"damage_origin_and_propagation_gate": {
            "objective": "Separate the initiating failure from the propagation path, secondary damage and final failed component; trace the causal direction instead of replacing the last damaged part.",
            "required_chain": [
                "initiating defect / initiating loss of function",
                "propagation medium (fluid, heat, electrical arc/current, force, vibration, contamination, friction or control sequence)",
                "containment / insulation / support / separation barrier that is breached or degraded",
                "exposure interface where the propagation medium reaches another subsystem",
                "secondary component damage",
                "terminal failure / alarm / production consequence"
            ],
            "evidence_rules": [
                "对每个链节点分别标记observed / inferred / unknown / contradicted；不能把由损伤反推的起因伪装成直接观察。",
                "利用可保留的物理痕迹确定传播方向：漏液/水迹、放电碳化和爬电轨迹、熔融/热变色、磨损接触印、断裂面和材料转移；清洗、打磨或更换前先记录痕迹。",
                "比较时间顺序与空间邻接：靠近不等于因果，末端损坏也不等于起点；必须解释传播介质如何跨越真实边界到达受损件。",
                "一条候选因果链必须同时解释主要异常与关键负向证据；若链中存在未证实的连接段，明确列为unknown并优先验证该段。",
                "当题面已经明确传播链的部分环节时，不要重新询问已知损坏；首刀应定位最早尚未闭合的物理边界或传播入口。"
            ],
            "action_selection_rule": "优先验证一个最早、可达且尚未闭合的入口/隔离边界（例如实际漏点、绝缘屏障破坏起点、力传递接口），而不是先更换最后损坏的功率器件、传感器或结构件。",
            "reject_conditions": [
                "把最终烧毁/报警的部件直接当作始发故障",
                "只列出损坏清单，没有传播介质和边界",
                "把相邻部件或同源文件的另一个案例自动当成当前案例的已知事实",
                "修复末端部件后能启动，就宣称上游致损条件已排除"
            ],
            "acceptance_rule": "必须写出initiator→propagation→barrier/interface→secondary_damage→terminal_failure，并指出每个节点的证据状态；首刀必须针对最早未闭合且现场可验证的节点。"
        },
        "repair_causal_closure_gate": {
            "objective": "Distinguish a part replacement or symptom recovery from verified closure of the initiating causal condition.",
            "required_closure_checks": [
                "始发故障条件是否被直接修复或隔离，而不是只更换末端受损件？",
                "传播路径/屏障是否恢复（例如漏点关闭、冷却/润滑/排气路径畅通、绝缘/机械约束恢复）？",
                "连带受损部件是否按要求检查/修复，且未遗留隐蔽二次损伤？",
                "是否在安全且有代表性的工况下验证功能，而不只是空载启动或一次复位？",
                "验证持续时间/循环/负载是否足以覆盖原触发条件；如果没有，闭环等级必须降为暂时恢复或未验证。"
            ],
            "closure_states": [
                "root_cause_closed: initiating condition corrected and causal path verified under representative conditions",
                "symptom_restored_cause_unverified: machine runs again but upstream initiating condition has not been proven closed",
                "partial_repair: one or more propagation/secondary damage stages remain unresolved",
                "unverified: no representative post-repair validation is available"
            ],
            "anti_patterns": [
                "换掉烧毁的可控硅/接触器/轴承就声称根因解决，却没有确认持续致损条件",
                "一次空载启动或短时运行就代表热态/满载/连续生产问题彻底解决",
                "把性能变好等同于始发边界已修复，忽略未修复的泄漏、供能或结构问题"
            ],
            "acceptance_rule": "最终结论必须同时给出症状恢复状态与根因闭环状态；二者不得合并成一个“修好/没修好”。"
        },
        "load_bearing_retention_gate": {
            "trigger": "Rotating/heated structures show axial migration, loosened or fractured retainers, tyre/wheel movement, support loss, repeated fastener failure or load-dependent displacement.",
            "load_path": [
                "applied radial/axial/tangential load and process reaction",
                "rotating or moving member (tyre, wheel, shaft, table or carriage)",
                "support interface (roller, bearing, rail, pad or sliding contact)",
                "retention / axial restraint (stop plate, pad, shoulder, key, fastener or guide)",
                "base/frame/foundation and resulting displacement"
            ],
            "required_review": [
                "区分保持件本身强度/紧固失效，与上游异常载荷、支承几何、偏斜、热膨胀或接触状态导致保持件过载。",
                "分别审查径向载荷、轴向推力、切向驱动力、启停冲击和热态尺寸变化；只保留目标设备真实存在的载荷路径。",
                "检查失效面、接触/挤压痕迹、磨损方向、紧固件状态和构件相对位移，判断保持件是始发失效还是被异常载荷挤坏的次生件。",
                "把冷态静止对中与热态运行位置分开；不得用冷态一次测量排除热膨胀或负载下偏移。",
                "修复后验证保持结构在代表性热态/载荷条件下仍能约束目标构件，不能只在冷态复位后宣布闭环。"
            ],
            "decision_rules": [
                "保持件本身断裂且载荷/支承几何无异常证据：优先调查材料、紧固、接触面积和疲劳寿命。",
                "保持件出现挤压/剪切，伴有偏斜接触或异常推力痕迹：先查滚轮/轨道/支承几何和轴向载荷来源。",
                "冷态正常、热态逐渐窜位：优先审查热膨胀、热态间隙、支承约束及温度梯度，而不是只换保持件。",
                "保持件替换后再次损坏：升级到载荷路径/结构能力审查，不重复焊补或加厚作为默认方案。"
            ],
            "action_rule": "只选一个最早未闭合的载荷边界做首刀：记录目标件相对基准的位移，或检查保持接口的失效/挤压形貌；避免将多个载荷测量和拆检打包成一把刀。",
            "safety_boundary": "Rotating kiln, heavy tyre, suspended load and hot structures require planned shutdown, secured mechanical restraint, exclusion zones and qualified lifting/maintenance. Never adjust or inspect by approaching moving or unsupported heavy structures."
        },
"method_execution_trace": {
            "schema_version": "method_execution_v2",
            "retrieved_operators": "必须与当前Engine snapshot的experience_atom_operator_retrieval完全一致。",
            "applications": "每个retrieved operator恰好一条：applied或not_applicable；applied必须绑定source atom、触发事实、禁用条件检查、目标角色映射和实际生成的request_id；not_applicable必须说明不适用理由且不得生成请求。",
            "evaluated_operator_ids": "必须恰好覆盖全部retrieved operator_id，每个一次；不得遗漏、重复或凭空添加。",
            "no_applicable_operator_reason": "当没有任何retrieved operator被applied时必填：若K01-K19完整检索审计无eligible算子，说明触发条件不成立/关键事实缺失，且retrieved_operators、applications和evaluated_operator_ids必须为空；若存在eligible算子但全部not_applicable/rejected，逐项说明禁用条件、现场不可达或映射失败原因。两种情况都不得伪造方法归因，物理因果链仍可独立生成普通动作。只要至少一个算子applied，本字段可省略。"
        },
        "physical_backtrace_scan": {
            "instruction": "逐项判定下列因果条件与本案的关系；每项标为 relevant / not_relevant / unknown，并给出依据。不是要求全部检查，更不是要求全部出刀；不得无依据将not_relevant当成已排除。完成物理回溯后，必须把最早未闭合的物理边界映射到一条具体信息请求；如果该请求不是内核按区分能力/负担排序后的首刀，必须解释并修正。",
            "dimensions": list(PHYSICAL_BACKTRACE_DIMENSIONS),
            "required_schema": {
                "dimension_assessments": "每个dimensions项目恰好一行：dimension、status(relevant/not_relevant/unknown)、reason；relevant还必须提供basis_fact_ids、physical_relation、observable、field_check、physical_boundary、candidate_request_ids、candidate_mechanism_ids；每个candidate_request_id必须对应真实请求且target_boundary与physical_boundary一致。",
                "failure_boundary": "from_role、to_role、unresolved_boundary、physical_transition、epistemic_status、candidate_mechanism_ids；必须连接当前functional_path中的两个角色并引用Engine未闭合边界。",
                "selected_action_mapping": "request_id、dimension、path_boundary、physical_boundary、physical_variable、operating_window、field_feasibility_basis、why_first；path_boundary必须等于failure_boundary.unresolved_boundary，physical_boundary必须与实际information_request.target_boundary一致。",
                "co_activated_branch_assessment": "每案必填status(relevant/not_indicated/unknown)、reason、basis_fact_ids、trigger_event、branch_inventory、candidate_request_ids。若泵/电机/执行器启动与报警、压力/流量变化或控制信号异常同时发生，必须标relevant或unknown；relevant至少列主负载支路及一个同时激活的传感器/压力流量开关/许可/反馈/公共回流支路，并给出同一事件窗的可观测量和候选请求。",
                "branch_chain_assessment": "co_activated_branch_assessment为relevant/unknown时必填：逐项标记command_source、output_device、physical_actuator、feedback_sensor、driven_load的present/absent/unknown；present必须链接branch_inventory中的branch_id，absent/unknown必须说明依据；unknown须由候选请求覆盖。不得把中间继电器/接触器、阀线圈、压力开关、制动机构或被驱动负载合并成一个笼统支路。not_indicated时可省略。",
                "medium_components": "当Engine功能路径包含多个物理介质或将工艺空气与控制/执行空气分开时必填数组；每个component必须有component_id、role、medium、source_node、transfer_path、target_node和独立condition_assessment。refrigerated dryer应分别表示process_supply pneumatic_air与refrigeration_loop refrigerant；desiccant dryer tower switching应在事实支持时分别表示process_supply与control_actuation两条空气路径。not applicable时可省略。",
                "no_specialized_protocol_reason": "当全部required_protocol_ids均为not_indicated时必填：说明当前物理因果链为何仍可由通用物理回溯/接口定位生成动作，以及为何没有任何专用协议适用；禁止为了满足覆盖率强行套用专用协议。若存在relevant/unknown专用协议，此字段可省略。",
                "first_action_priority": "必须显式给出selected_request_id、covered_check_ids、separated_mechanism_ids和priority_reason；selected_request_id必须等于selected_action_mapping.request_id。若存在relevant/unknown专用协议，covered_check_ids必须至少包含一个由selected_request_id覆盖的required_check_id；若全部专用协议not_indicated，则covered_check_ids可为空，但必须说明通用物理边界如何区分候选机制。separated_mechanism_ids必须来自Engine机制集合。",
                "functional_element_inventory": "必须恰好覆盖host functional_element_roles中的每个role_id一次；每项status为observed/unknown/not_applicable。observed需basis_fact_ids；unknown需target_unknown、target_boundary和candidate_request_ids；not_applicable需reason和basis_fact_ids。",
                "candidate_mechanism_role_mapping": "必须恰好覆盖全部Engine mechanism_id一次；每个机理映射至少一个host role_id，并提供prediction、contrary_observable和basis_fact_ids。"
            },
            "enforcement": "method_execution_v2下缺少扫描、漏项、相关维度无Engine事实依据、边界不在functional_path、动作未映射到相关物理维度，或映射动作不是内核排序首刀，均拒绝策略包。"
        },
        "mentor_lineage_operations": deepcopy(LINEAGE_OPERATIONS),
        "retrieved_atoms": atoms,
        "retrieved_operators": operators,
        "source_evidence": {
            "scope": "source_only_not_target_case_facts",
            "evidence_map_id": source_evidence_map.get("map_id") if isinstance(source_evidence_map, dict) else None,
            "case_ledger_id": source_case_ledger.get("ledger_id") if isinstance(source_case_ledger, dict) else None,
            "atom_records": selected_atom_evidence,
            "case_records": selected_case_evidence,
            "interpretation_rule": (
                "Source cases demonstrate what the mentor actually observed/did and the evidence grade. "
                "They are not facts about the target machine. Transfer only the causal invariant and "
                "functional role; never copy source topology, model, terminal, threshold, reading or action."
            ),
            "coverage_note": (
                "Only records linked to retrieved atoms/operators are included. Missing source records "
                "must remain missing; do not reconstruct them from memory."
            )
        },
        "method_application_contract": {
            "evaluate_every_retrieved_operator_exactly_once": True,
            "applied_requires": [
                "Engine observed trigger fact IDs",
                "target unknown or unresolved physical boundary",
                "transferable causal invariant",
                "source-role to target-role mapping supported by target structure",
                "non-transferable source details and disable-condition review",
                "case-specific falsifiable outcomes",
                "at least one concrete action actually generated or reshaped"
            ],
            "not_applicable_requires": "case-grounded reason; no generated request may be claimed",
            "contribution_test": "若移除该方法后目标案因果链、预测、动作集合和动作排序完全不变，则不得声称该方法产生了增量贡献。"
        },
        "required_intermediate_artifacts": [
            "source_case_validity_assessment",
            "case_timeline",
            "case_local_evidence_inventory",
            "question_value_comparison",
            "serial_multi_factor_chain_review",
            "dynamic_shared_resource_capacity_review",
            "prior_action_coverage_matrix",
            "cross_case_contamination_check",
            "field_feasibility_check",
            "single_boundary_action_audit",
            "solenoid_valve_transition_review",
            "pneumatic_clutch_brake_energy_chain_review",
            "intervention_causality_assessment",
            "failed_repair_transition_review",
            "mode_specific_process_chain_review",
            "damage_origin_and_propagation_review",
            "repair_causal_closure_assessment",
            "load_bearing_retention_load_path_review",
            "coupled_actuator_architecture_adequacy_review",
            "source_retrieval_status",
            "servo_readiness_chain_review",
            "operator_eligibility_matrix",
            "operator_to_action_trace",
            "baseline_vs_method_action_comparison",
            "method_nontransferability_check",
            "minimum_functional_path",
            "physical_causal_chain",
            "physical_backtrace_scan",
            "protocol_applicability_assessment",
            "energy_medium_assessment",
            "feedback_signal_integrity_assessment",
            "coupled_motion_assessment",
            "airflow_and_exhaust_path_review",
            "pneumatic_cylinder_and_tool_release_review",
            "refrigeration_and_dryer_capacity_review",
            "servo_commissioning_and_replacement_review",
            "servo_drive_supply_and_load_review",
            "servo_brake_supply_and_release_review",
            "door_safety_interlock_and_actuator_review",
            "tool_changer_sequence_and_position_review",
            "positioning_and_scale_configuration_review",
            "common_power_distribution_review",
            "nc_plc_boot_and_communication_review",
            "power_up_stuck_input_and_keyboard_matrix_review",
            "reference_point_recovery_after_parameter_restore_review",
            "software_version_semantics_compatibility_review",
            "mechanism_prediction_comparison",
            "operator_application_or_rejection_for_each_retrieved_operator",
            "experience_derived_actions",
            "independent_physics_derived_actions",
            "natural_comparator_review",
            "action_outcome_and_next_path_matrix",
            "dominance_and_counterfactual_review",
            "single_primary_action_or_no_safe_action"
        ],
        "anti_patterns": [
            "从症状词直接跳到部件名称或故障类别",
            "只复述方法/师傅经验而不改变目标案推理",
            "只列检查清单，不写各机理的不同预测",
            "把源案例的型号、端子、数值、拓扑或维修动作复制到目标案",
            "把损坏部件当根因，忽略持续致损条件或二次损伤传播",
            "把最终烧毁件当始发故障，不追踪传播介质和屏障/接口",
            "把末端部件更换后的短时恢复当作根因闭环",
            "把保持件断裂当孤立零件问题，不检查上游轴向推力、热膨胀和支承几何",
            "忽略维修、换件、改线、调整和参数变化的时间顺序",
            "把干预发生在前面直接等同于干预造成故障，不区分触发/暴露潜在故障",
            "忽略已执行且无效的维修，仍把同一部件或同一原因当主刀",
            "把正常生产路径与清洗/短清洗/吹扫/换色等子工序控制链视为相同",
            "重复题面已明确做过且在同一工况下无效的动作，却不说明新测点或新触发窗",
            "把其他案例的压力、时间、设备结构、维修史或真因迁入当前案",
            "把题面已经明确的事实重新包装成低价值观察刀",
            "假定现场具备未在题面或Engine快照中确认的仪器、图纸、日志或权限",
            "把静态正常当成动态/热态正常",
            "只凭空载/静态资源读数排除负载变化时的电压、压力、流量或真空供给不足",
            "把多个症状强行合并为单一共因，或把复合故障压成单一机理",
            "因为某个动作熟悉/低成本就选它，而不比较区分力",
            "把模型推断、算子召回或动作执行计划伪装成现场事实"
        ],
        "output_rule": "内部完成全部中间产物；给现场只输出一把刀、为何现在选它、不同结果如何改变路径、安全/资格边界及需要回报的原始事实。"
    }


_FORBIDDEN_BLIND_INPUT_KEYS = {
    "answer_key", "gold_label", "root_cause", "confirmed_root_cause",
    "actual_root_cause", "verified_root_cause", "repair_result",
    "corrective_action", "final_diagnosis", "confirmed_failure",
}


def _find_forbidden_blind_fields(value: Any, path: str = "$") -> list[str]:
    """Find answer-bearing keys before a blind prompt is rendered."""
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower()
            if normalized in _FORBIDDEN_BLIND_INPUT_KEYS:
                found.append(f"{path}.{key}")
            found.extend(_find_forbidden_blind_fields(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_find_forbidden_blind_fields(child, f"{path}[{index}]"))
    return found


def build_knife_executor_prompt_payload(
    engine_snapshot: dict[str, Any],
    candidate_atoms: list[dict[str, Any]],
    candidate_operators: list[dict[str, Any]],
    operator_retrieval_audit: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a blind-safe, fully contracted model input from the exact Engine snapshot.

    The host retrieval audit is authoritative. K operators and D/B/Q source atoms
    are kept in separate fields. No answer ledger is accepted by this API.
    """
    if not isinstance(engine_snapshot, dict):
        raise ValueError("engine_snapshot must be an Engine-owned object")
    if not isinstance(engine_snapshot.get("snapshot_id"), str) or not engine_snapshot["snapshot_id"].strip():
        raise ValueError("engine_snapshot.snapshot_id is required")
    if not isinstance(engine_snapshot.get("engine_fact_registry"), list):
        raise ValueError("engine_snapshot.engine_fact_registry must be a host-owned list")
    if not isinstance(engine_snapshot.get("engine_signal_registry"), list):
        raise ValueError("engine_snapshot.engine_signal_registry must be a host-owned list")
    candidate_views = engine_snapshot.get("candidate_views")
    if (not isinstance(candidate_views, dict)
            or candidate_views.get("snapshot_id") != engine_snapshot["snapshot_id"]
            or not isinstance(candidate_views.get("rows"), list)
            or not candidate_views["rows"]):
        raise ValueError("engine_snapshot.candidate_views must contain rows for the exact Engine snapshot")
    if not isinstance(candidate_atoms, list) or not isinstance(candidate_operators, list):
        raise ValueError("candidate_atoms and candidate_operators must be separate lists")
    if not isinstance(operator_retrieval_audit, list):
        raise ValueError("operator_retrieval_audit must be a complete host-owned list")

    forbidden = (
        _find_forbidden_blind_fields(engine_snapshot)
        + _find_forbidden_blind_fields(candidate_atoms, "$.candidate_atoms")
        + _find_forbidden_blind_fields(candidate_operators, "$.candidate_operators")
        + _find_forbidden_blind_fields(operator_retrieval_audit, "$.operator_retrieval_audit")
    )
    if forbidden:
        raise ValueError("answer-bearing fields are forbidden in blind prompt input: " + ", ".join(forbidden))

    expected_ids = {f"K{index:02d}" for index in range(1, 20)}
    audit_ids = [
        row.get("operator_id") for row in operator_retrieval_audit
        if isinstance(row, dict) and isinstance(row.get("operator_id"), str)
    ]
    if (len(operator_retrieval_audit) != 19 or set(audit_ids) != expected_ids
            or len(audit_ids) != len(set(audit_ids))):
        raise ValueError("operator_retrieval_audit must cover K01-K19 exactly once")
    if any(not isinstance(row, dict) or not isinstance(row.get("eligible"), bool)
           for row in operator_retrieval_audit):
        raise ValueError("every host operator audit row requires an explicit boolean eligible value")

    eligible_ids = {
        row["operator_id"] for row in operator_retrieval_audit if row["eligible"] is True
    }
    operator_ids = [
        row.get("operator_id") for row in candidate_operators if isinstance(row, dict)
    ]
    if len(operator_ids) != len(candidate_operators) or len(operator_ids) != len(set(operator_ids)):
        raise ValueError("candidate_operators must contain unique operator_id objects")
    if set(operator_ids) != eligible_ids:
        raise ValueError("candidate_operators must exactly match host-audited eligible K operator IDs")

    atom_ids = [
        row.get("atom_id") for row in candidate_atoms if isinstance(row, dict)
    ]
    if len(atom_ids) != len(candidate_atoms) or len(atom_ids) != len(set(atom_ids)):
        raise ValueError("candidate_atoms must contain unique atom_id objects")
    if any(not isinstance(atom_id, str) or not atom_id or atom_id[0] not in {"D", "B", "Q"} for atom_id in atom_ids):
        raise ValueError("candidate_atoms must contain D/B/Q source atom IDs only")
    supplied_atom_ids = set(atom_ids)
    for operator in candidate_operators:
        missing_atoms = set(operator.get("source_atom_ids", [])) - supplied_atom_ids
        if missing_atoms:
            raise ValueError(f"retrieved operator {operator['operator_id']} is missing supporting source atoms: {sorted(missing_atoms)}")

    contract = build_executor_contract(
        engine_snapshot,
        candidate_atoms,
        candidate_operators,
        source_evidence_map=None,
        source_case_ledger=None,
    )
    protocol_path = Path(__file__).with_name("KNIFE_METHOD_EXECUTOR_PROTOCOL_v2.md")
    if not protocol_path.is_file():
        raise ValueError("KNIFE_METHOD_EXECUTOR_PROTOCOL_v2.md is missing beside the executor contract")
    method_protocol = protocol_path.read_text(encoding="utf-8")
    protocol_review = contract.get("protocol_applicability_review_contract", {})
    required_protocol_ids = protocol_review.get("required_protocol_ids", [])
    if not isinstance(required_protocol_ids, list) or not required_protocol_ids:
        raise ValueError("executor contract is missing required reusable protocol IDs")

    return {
        "prompt_version": "knife_full_executor_prompt_v1",
        "snapshot_id": engine_snapshot["snapshot_id"],
        "authority": "Engine owns facts, candidate identities and root-cause settlement; Knife only proposes and ranks diagnostic actions.",
        "engine_snapshot": deepcopy(engine_snapshot),
        "host_operator_retrieval_audit": deepcopy(operator_retrieval_audit),
        "retrieved_strategy_operators": deepcopy(candidate_operators),
        "supporting_source_atoms": deepcopy(candidate_atoms),
        "executor_contract": contract,
        "method_executor_protocol_text": method_protocol,
        "required_protocol_ids": list(required_protocol_ids),
        "required_protocol_review_count": len(required_protocol_ids),
        "protocol_required_checks": build_protocol_required_check_catalog(),
        "functional_element_roles": build_functional_element_role_catalog(),
        "response_requirements": {
            "format": "JSON object only; no free-form preamble",
            "runtime_handoff": {
                "required_response_shape": "Return a top-level strategy_reasoning object that can be passed unchanged as packet['strategy_reasoning'] to assemble_action_pool. A summary-only object containing case_id, first_action, protocol_reviews or scorecard fields is NOT a runtime response and must never be frozen as a completed executor output.",
                "required_strategy_reasoning_fields": [
                    "strategy_protocol_version=method_execution_v2",
                    "functional_path",
                    "information_requests",
                    "method_execution_trace",
                    "physical_backtrace_scan"
                ],
                "required_method_execution_trace_fields": [
                    "schema_version=method_execution_v2",
                    "retrieved_operators",
                    "applications",
                    "evaluated_operator_ids"
                ],
                "required_physical_backtrace_scan_fields": [
                    "dimension_assessments",
                    "failure_boundary",
                    "first_divergent_boundary_assessment",
                    "selected_action_mapping",
                    "state_transition_assessment",
                    "dynamic_dependency_assessment",
                    "load_path_assessment",
                    "energy_medium_assessment",
                    "co_activated_branch_assessment",
                    "protocol_applicability_assessment",
                    "concurrent_fault_assessment",
                    "coupled_motion_assessment",
                    "feedback_signal_integrity_assessment",
                    "shared_resource_assessment",
                    "partition_test_assessment",
                    "first_action_priority"
                ],
                "conditional_physical_scan_fields": {
                    "branch_chain_assessment": "Required when co_activated_branch_assessment.status is relevant or unknown.",
                    "medium_components": "Required when the Engine path contains multiple physical media or separate source/takeoff paths.",
                    "no_specialized_protocol_reason": "Required when all 48 specialized protocols are not_indicated."
                },
                "host_owned_fields_not_to_invent": [
                    "Engine fact registry and epistemic statuses",
                    "Engine mechanism IDs, candidate identities, candidate views and predictions",
                    "host atom/operator retrieval candidates and K01-K19 retrieval audit",
                    "host protocol_required_checks catalog",
                    "base actions, Engine state version and state sequence"
                ],
                "acceptance_rule": "If any required strategy_reasoning field or required nested physical-backtrace field is absent, the response is incomplete and must be rejected before selection. Do not replace the full runtime object with a prose summary or a reduced scorecard."
            },
            "separate_fields": [
                "retrieved_operators and primary_operator_id contain K01-K19 IDs only",
                "supporting_source_atom_ids contain D/B/Q IDs only",
                "operator applications/rejections are separate from source atom citations",
                "physical_backtrace_scan and protocol_applicability_assessment are explicit",
                "medium_components are separate for multiple media/source paths",
                "co_activated_branch_assessment and branch_chain_assessment are explicit when relevant/unknown",
                "information_requests contain one narrow first action and distinct result branches",
            ],
            "no_force_fit": "If no K operator is eligible, return an empty operator list with the required reason and continue physical causal reasoning.",
            "no_specialized_protocol_fallback": "If all 48 specialized protocols are not_indicated, include no_specialized_protocol_reason and continue general physical-backtrace/interface-localization reasoning; never force-fit a specialist protocol.",
            "protocol_to_action_coverage": "For every relevant/unknown protocol, classify every supplied protocol_required_checks.check_id exactly once as covered_by_request, deferred_to_later_round, not_applicable or unavailable. Each covered/deferred check must name an existing request_id; not_applicable/unavailable must give a case-grounded reason and basis_fact_ids. Do not omit a required check merely because it is not the first action.",
            "verbatim_coverage_evidence": "For covered_by_request/deferred_to_later_round, coverage_evidence must equal the exact host required_check string, and that exact string must be included in the cited request's question/action text. For not_applicable/unavailable, coverage_evidence must be empty.",
            "first_action_priority": "Emit first_action_priority with selected_request_id, covered_check_ids, separated_mechanism_ids and priority_reason. It must match selected_action_mapping, identify which required checks the first action actually performs, and name the Engine candidate mechanisms it separates.",
            "functional_element_inventory": "Classify every host functional_element_roles.role_id exactly once as observed, unknown or not_applicable. Include source/prime mover, medium, control element, distribution path, actuator/load, mechanical force/torque transmission, feedback sensor, signal/wiring/receiver, permissive/interlock, support/bearing/friction, environment/ingress and reference/configuration. Observed rows need Engine fact IDs; unknown rows need target_unknown, target_boundary and existing candidate request IDs; not_applicable rows need a case-grounded reason and basis facts. Do not omit mechanical couplings, rods/nuts/linkages, bearings, compressor/pump control valves or sensor-to-shaft couplings.",
            "candidate_mechanism_role_mapping": "Map every Engine mechanism ID exactly once to one or more host functional element role IDs. Each mapping needs a falsifiable prediction, a contrary observable and Engine basis fact IDs. Do not leave a candidate mechanism unanchored to a physical element.",
            "no_answer_claim": "Do not declare a root cause or treat any candidate as settled; return falsifiable predictions and next actions only.",
        },
    }


def render_knife_executor_prompt(
    engine_snapshot: dict[str, Any],
    candidate_atoms: list[dict[str, Any]],
    candidate_operators: list[dict[str, Any]],
    operator_retrieval_audit: list[dict[str, Any]],
) -> str:
    """Render the complete blind-safe prompt consumed by a reasoning model."""
    payload = build_knife_executor_prompt_payload(
        engine_snapshot, candidate_atoms, candidate_operators, operator_retrieval_audit
    )
    instructions = (
        "你是工业设备故障诊断 Knife 执行器。必须先读取完整 executor_contract 和 "
        "KNIFE_METHOD_EXECUTOR_PROTOCOL_v2，再读取 Engine snapshot。\n"
        "Engine facts、candidate IDs、predictions 和 host retrieval audit 是唯一当前案事实边界。\n"
        "K01-K19 是可执行策略算子；D/B/Q 是支持方法来源原子，二者不得混写。\n"
        "逐项完成全部 required_protocol_ids 的适用性审查；不得只列协议名称。\n"
        "必须重建物理因果链，审查介质状态/多介质路径和同时激活支路；不得强行套刀。\n"
        "只输出符合 response_requirements 的 JSON；不宣布根因，不改写 Engine 候选身份，不编造测点、数值、图纸、权限或现场结果。\n\n"
    )
    return instructions + json.dumps(payload, ensure_ascii=False, indent=2)


def build_protocol_required_check_catalog() -> dict[str, list[dict[str, str]]]:
    """Return stable IDs for every check in the 48 reusable protocol definitions."""
    contract = build_executor_contract(
        {"snapshot_id": "PROTOCOL-CHECK-CATALOG", "engine_fact_registry": []},
        [],
        [],
        source_evidence_map=None,
        source_case_ledger=None,
    )
    review_contract = contract.get("protocol_applicability_review_contract", {})
    protocol_ids = review_contract.get("required_protocol_ids", [])
    result: dict[str, list[dict[str, str]]] = {}
    for protocol_id in protocol_ids:
        definition = contract.get(f"{protocol_id}_protocol", {})
        checks = (
            definition.get("required_checks")
            or definition.get("functional_chain")
            or definition.get("decision_rules")
            or definition.get("decision_branches")
            or definition.get("action_rule")
            or definition.get("action_selection_rule")
            or definition.get("first_divergence_rule")
            or definition.get("first-divergence_rule")
            or definition.get("same_event_rule")
        )
        if isinstance(checks, str):
            checks = [checks]
        if not isinstance(checks, list) or not checks:
            raise ValueError(f"reusable protocol {protocol_id} has no required checks or functional chain")
        result[protocol_id] = [
            {
                "check_id": f"{protocol_id}::C{index:02d}",
                "required_check": str(check),
            }
            for index, check in enumerate(checks, start=1)
        ]
    if set(result) != set(protocol_ids) or len(result) != len(protocol_ids):
        raise ValueError("protocol required-check catalog must cover all required protocol IDs exactly once")
    return result


def build_functional_element_role_catalog() -> list[dict[str, str]]:
    """Host-owned physical element roles used to prevent incomplete causal-chain decomposition."""
    return [
        {"role_id": "source_prime_mover", "name": "Source / prime mover", "purpose": "Creates the energy, pressure, flow, torque or motion entering the path.", "examples": "electrical supply, transformer, motor, pump, compressor, hydraulic power unit"},
        {"role_id": "medium_energy_carrier", "name": "Medium / energy carrier", "purpose": "Carries energy or process material through the path.", "examples": "hydraulic oil, pneumatic air, coolant, process liquid, electrical power, refrigerant"},
        {"role_id": "control_element", "name": "Control element", "purpose": "Starts, stops, meters, switches or regulates the source/medium.", "examples": "solenoid coil, directional valve, inlet/unloader valve, contactor, relay, drive, regulator"},
        {"role_id": "distribution_transfer_path", "name": "Distribution / transfer path", "purpose": "Transfers energy, pressure, fluid or commands from source to target.", "examples": "hose, pipe, manifold, cable, bus, connector, terminal, filter, check valve"},
        {"role_id": "actuator_load", "name": "Actuator / load", "purpose": "Converts supplied energy into the required physical work.", "examples": "cylinder, spindle, axis motor, chuck, turret, drawbar, hydrostatic bearing"},
        {"role_id": "mechanical_force_torque_transmission", "name": "Mechanical force / torque transmission", "purpose": "Transfers actuator force or torque to the working element; includes interfaces between components.", "examples": "shaft, key, coupling, gear, rod, adjustment nut, drawbar, linkage, clamp interface"},
        {"role_id": "feedback_sensor", "name": "Feedback sensor", "purpose": "Measures physical position, speed, pressure, level, temperature or state.", "examples": "encoder, tachogenerator, zero switch, limit switch, pressure switch, level probe"},
        {"role_id": "signal_wiring_receiver", "name": "Signal wiring / receiver", "purpose": "Carries sensor/control signals to the interpreting device.", "examples": "shielded cable, connector, receiver chip, drive input, PLC input, I/O module, reference supply"},
        {"role_id": "permissive_interlock", "name": "Permissive / interlock", "purpose": "Allows or inhibits operation based on safety or process state.", "examples": "E-stop, servo enable, pressure permissive, door interlock, overtravel chain"},
        {"role_id": "support_bearing_friction", "name": "Support / bearing / friction", "purpose": "Supports rotation or motion and creates resistance, alignment or lubrication dependencies.", "examples": "motor bearing, guideway, lubrication point, bushing, slide, alignment, friction"},
        {"role_id": "environment_ingress_contamination", "name": "Environment / ingress / contamination", "purpose": "Introduces external conditions that degrade components or signals.", "examples": "oil mist, dust, water, coolant, condensation, heat, vibration, poor sealing"},
        {"role_id": "reference_configuration_parameters", "name": "Reference / configuration / parameters", "purpose": "Defines the expected coordinate, sequence, timing or configured identity of the physical path.", "examples": "home cam, zero offset, search direction, axis parameters, program/macro, retained settings"}
    ]
