# Engine 阶段验证契约 v0.1

## 验证等级
- V1：结构确定性（JSON、字段、唯一标识、固定清单覆盖、数量与状态枚举）。
- V2：来源可回指（宿主捕获的输入摘录、不可变工件库中的证据引用、固定规则版本）。
- V3：语义与物理真实性（设备结构理解、因果关系、机理真假、排除是否成立）。

本模块只覆盖 V1 与有限 V2。V1/V2 通过不等于 V3 通过；证据引用存在不等于证据支持陈述；模型写 no_hit 或 ruled_out 不等于方向真实排除。

## 九阶段可验证契约
1. input_normalization：每条事实有唯一 fact_id、原文 raw_quote、normalized_fact、source_ref；raw_quote 必须逐字出现在宿主捕获的输入字节中。
2. five_step_model_rebuild：精确覆盖五个子项：equipment_boundary、energy_and_material_flow、control_and_signal、mechanical_and_process_structure、symptom_and_timeline；每项有陈述和证据引用。
3. direction_scan_pass_1：宿主固定的 14 张方向卡逐张覆盖，形成方向级结果。
4. direction_scan_pass_2：只覆盖第一遍结果为 hit/pending 的全部候选方向（包括低置信方向）；必须由宿主上下文提供已验证的第一遍结果，第二遍候选集合须与之完全一致。不得要求第二遍重扫全部 14 张卡，也不得把卡内原文片段拆成固定元件/场景词条逐项匹配。第二遍记录本案相关场景/因果/结构审查依据；本契约只校验范围、字段和引用，不判断语义是否正确。
5. morphology_scan：覆盖宿主固定的 L0 形态钩子清单。
6. sg_scan：覆盖宿主固定的 S-G 清单；本模块不判断触发语义真伪。
7. structure_coverage：九类位置全部覆盖；五条链每条覆盖 source/middle/receiver/symptom_exit 四段。
8. stop_condition_review：覆盖宿主固定的 L0/L1 STOP 规则清单。
9. candidate_route_accounting：路线唯一、有 basis_ref/evidence_refs；ruled_out 必须有 falsification_refs；blocked 不得伪装成 ruled_out。

## 宿主信任边界
- direction_cards、morphology_hook_ids、sg_ids、stop_rule_ids、chain_ids、rule_refs 必须由宿主从固定版本规则资产提取并固定哈希，不能由被验证模型提交。方向卡原文片段索引不得被当作逐项匹配词库；方向卡是方向闭集与诊断视角。
- artifact_exists 必须查询宿主控制的不可变工件库，不能只判断引用字符串非空。
- 当前实现尚未自动从 L0/L1 提取清单，也未核对证据内容是否真正支持陈述。
- 测试使用合成清单与虚拟工件，只证明结构反例会被拒绝。
- 物理/因果语义仍需独立证据审查与跨设备盲测。
