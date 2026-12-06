# Knife 预测推导运行时接口包 v0.1

## 包含内容

- engine_knife_handoff.py：从可信登记库构建 Engine → Knife 候选输入。
- knife_prediction_derivation.py：校验 Knife 自主推导的操作性预测。
- knife_discrimination_analysis.py：按共同物理测量条件比较预测差异。\n- knife_joint_candidate_analysis.py：要求联合候选逐成员预测，并独立说明成员间因果连接、顺序/耦合和单成员不足。
- knife_candidate_gap_review.py：逐项审查 Engine 输入的症状事实覆盖；存在部分/未解释事实时要求退回 Engine，不创建新候选。\n- knife_joint_candidate_analysis.py：对 jointly_required 候选逐成员检查因果连接、交互顺序、联合结果和单成员不足，不改变 AND 关系或候选状态。\n- knife_plan_contract.py：把预测绑定到 G0–G7 计划，实施安全与权限结构门。
- knife_runtime_adapter.py：校验完整流水线后提交 Knife 计划。\n- knife_reasoning_orchestrator.py：构建限字段推理请求，调用宿主注入的 Knife 模型后端，再验证并记录计划。

## 使用边界

这是 Python 接口与结构校验包，不是可直接独立运行的完整故障诊断 Agent，也不是 Yuanbao 的 SOUL/05/06 装载规则包。实际接入需要宿主提供：

1. 可信 formal_registration_store 实例；
2. 对每个正式判读轴返回真实来源引用的可信 resolve_axis_source；
3. 按机理身份返回可信知识引用白名单的 resolve_knowledge_refs；
4. Engine 冻结状态包与候选快照；
5. Knife 模型/Agent 执行器，负责真正的物理因果推导并提交结构化 predictions；
6. 经资格、隔离、仪器和现场规程约束的动作执行系统；
7. Engine-owned 证据裁定器。

本包只能验证结构、身份、引用和权限边界。它不能证明模型推导物理正确、来源真实、现场安全或设备根因已确定。缺少信息时 fail-closed。

## 接入顺序

1. Engine 调用 build_engine_knife_handoff。
2. Knife 读取 handoff，自主推导预测并提交结构化预测记录。
3. Knife 先提交逐项症状覆盖审查；存在覆盖缺口时退回 Engine 补充/修订候选，不得由 Knife 自行新增候选。\n4. EngineKnifeCycleCoordinator.submit_knife_prediction_plan 校验并记录计划；计划必须明确声明 discrimination_mode（distinguish_candidates 或 single_candidate_validation）及相应 axis keys。
4. 执行后由 Knife Ledger 记录原始事实。
5. Engine 读取账本事实，按自己的正式判读轴独立裁定。

不得让 Knife 写入候选状态、登记生命周期、成立/证伪/死亡结论；不得让 Engine 代替 Knife 生成现场操作性预测。
\n\n## 模型执行边界\n\n本包提供的是宿主注入式 reasoning_backend 接口，不包含模型权重、模型 API 凭据或独立推理服务。自动化测试使用 mock backend，只验证请求边界、输出校验、fail-closed 和事件记录；不代表真实模型已运行或物理推理正确。推理请求采用白名单字段，不转发 answer_key 等未授权字段。\n\n联合候选规则：每个 jointly_required 成员必须有自己的 Knife prediction；Knife 还必须提供明确的成员因果连接、作用顺序/耦合、共同前提、联合预期结果，以及单成员不足以解释联合现象的理由。该分析只属 Knife 规划解释，不创建或修改 Engine 联合候选，也不证明物理正确。\n