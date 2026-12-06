# Knife 预测推导运行时接口包 v0.1

## 包含内容

- engine_knife_handoff.py：从可信登记库构建 Engine → Knife 候选和症状输入。
- knife_prediction_derivation.py：校验 Knife 独立推导的操作性预测、身份版本、正式轴来源和可信知识引用。
- knife_discrimination_analysis.py：按共同物理测量条件比较候选预测差异。
- knife_candidate_gap_review.py：逐项审查症状事实覆盖；存在部分/未解释事实时退回 Engine，不创建新候选。
- knife_joint_candidate_analysis.py：逐成员检查 jointly_required 候选的因果连接、交互顺序、联合结果和单成员不足。
- knife_plan_contract.py：将预测绑定到 G0–G7 计划，检查区分模式、身份、安全门和结果分支。
- knife_runtime_adapter.py：校验覆盖、预测、差异、联合关系和计划后才记录 Knife 计划。
- knife_reasoning_orchestrator.py：构建限字段请求，调用宿主注入的 Knife 推理后端，验证响应并提交计划。

## 使用边界

这是 Python 接口与结构校验包，不是可独立运行的完整故障诊断 Agent，也不是 Yuanbao 的 SOUL/05/06 正式装载规则包。实际接入需要宿主提供：

1. 可信 formal_registration_store 实例；
2. 对每个正式判读轴返回真实来源引用的可信 resolve_axis_source；
3. 按机理身份返回可信知识引用白名单的 resolve_knowledge_refs；
4. Engine 冻结状态包、候选快照和完整症状事实；
5. Knife 模型/Agent 执行器，通过 reasoning_backend 回调完成真正的物理因果推导；
6. 经资格、隔离、仪器校准和现场规程约束的动作执行系统；
7. Engine-owned 证据裁定器。

本包只能验证结构、身份、引用和权限边界。它不能证明模型推导物理正确、来源真实、现场安全或设备根因已确定。缺少信息时 fail-closed。

## 接入顺序

1. Engine 调用 build_engine_knife_handoff，生成可信候选、正式判读轴来源、知识引用白名单和症状事实。
2. knife_reasoning_orchestrator 调用宿主注入的 reasoning_backend；模型只能看到 allowlist 中的上下文，不会收到任意 handoff 字段或隐藏答案字段。
3. Knife 对每个候选成员独立推导预测；对 jointly_required 候选补充联合因果关系分析。
4. Knife 逐项提交症状覆盖审查。存在覆盖缺口时退回 Engine 补充/修订候选，Knife 不得自行新增候选。
5. 只有覆盖完整、预测有效、差异可比且 G0 安全门通过时，才提交一把原子计划。
6. 执行后由 Knife Ledger 记录原始事实。
7. Engine 读取账本事实，按自己的正式判读轴独立裁定成立、证伪或待核。

## 重要边界

- Engine 不替 Knife 生成现场操作性预测。
- Knife 不创建/修改/删除正式候选，不改变 jointly_required 的 AND 关系，不裁定候选生死。
- 预测合同结构完整不等于物理正确；结构化预测差异不等于真实可观测差异。
- 安全门通过只是计划字段校验，不是现场安全证明。
- Knife 计划和账本原始观察都不是 Engine 证据裁定。
