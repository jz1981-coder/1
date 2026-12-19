"""Build the model-side Knife reasoning task from an Engine snapshot.

This module does not infer physical facts or create Engine candidates. It makes the
method-execution sequence explicit at the point where retrieved experience is handed
to the reasoning model; provenance validation remains in the deterministic kernel.
"""
from __future__ import annotations

from copy import deepcopy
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
        "required_reasoning_sequence": [
            {
                "step": "R0_CASE_RECONSTRUCTION",
                "instruction": "先消费全部已给事实、记录和维修结果，重建故障时间线；分开observed、inferred、unknown、contradicted。不得先选刀。"
            },
            {
                "step": "R1_PHYSICAL_CAUSAL_MODEL",
                "instruction": "从症状反推实际异常的物理变量，再问正常情况下是什么约束/过程维持该变量；沿因果链向上游和横向依赖追因，同时检查负载、反馈、环境和测量链。不要停在坏件/报警/部件类别。"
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
        "physical_backtrace_scan": {
            "instruction": "逐项判定下列因果条件与本案的关系；每项标为 relevant / not_relevant / unknown，并给出依据。不是要求全部检查，更不是要求全部出刀；不得无依据将not_relevant当成已排除。",
            "dimensions": list(PHYSICAL_BACKTRACE_DIMENSIONS)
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
            "case_timeline",
            "minimum_functional_path",
            "physical_causal_chain",
            "physical_backtrace_scan",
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
            "忽略维修、换件、改线、调整和参数变化的时间顺序",
            "把静态正常当成动态/热态正常",
            "把多个症状强行合并为单一共因，或把复合故障压成单一机理",
            "因为某个动作熟悉/低成本就选它，而不比较区分力",
            "把模型推断、算子召回或动作执行计划伪装成现场事实"
        ],
        "output_rule": "内部完成全部中间产物；给现场只输出一把刀、为何现在选它、不同结果如何改变路径、安全/资格边界及需要回报的原始事实。"
    }
