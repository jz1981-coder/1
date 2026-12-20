# Engine 全阶段协调器与网关集成审计 v0.1

日期：2026-12-06  
分支：\`engine-v08-openbook-build-01\`  
范围：将 RuntimeExecutionGateway 与 EngineBuildCoordinator 的 16 阶段执行推进封装为单一宿主入口；不替换 L0/L1 规则，不实现 Engine 语义模型。

## 1. 实施内容

新增 \`EngineBuildCoordinator.run_build_pipeline(...)\`，把原先由调用方逐阶段手工循环的执行方式封装为有序宿主流程：

1. 按 \`REQUIRED_BUILD_STEPS\` 顺序推进 16 个阶段；
2. 每个模型阶段执行前，调用宿主提供的 \`task_input_provider(stage_id, verified_outputs, verified_output_refs)\`；
3. 提供器接收前序合同验证输出与引用的深拷贝，不能通过修改传入对象污染网关的可信上下文；
4. 模型后端只接收模型拥有的阶段，不能执行 \`formal_registration\`；
5. 正式登记由宿主登记库处理，登记输出再作为正式阶段回执；
6. 任一阶段合同拒绝时立即抛出 \`EngineStageRejected\`，后续阶段不再推进；
7. 全部阶段结构/来源合同完成后，候选视图提交仍须由显式的宿主 \`candidate_view_builder\` 完成；
8. 未提交 D1-D7 候选视图时，结果明确标记 \`candidate_view_pending\`，Knife handoff 保持阻断。

同时，模型阶段请求中的 \`prior_contract_outputs\` 与 \`host_contract_output_refs\` 改为深拷贝，避免后端对嵌套对象的原地修改反向污染网关状态。

## 2. 状态语义

完整流程返回：
- \`build_status=structural_pipeline_complete\`
- \`semantic_status=not_assessed\`
- \`candidate_view_status=candidate_view_pending\`（未提供视图构建器时）
- \`knife_handoff_status=blocked_until_candidate_view_commit\`

这里的“完成”仅指 16 个阶段均按顺序执行且通过当前合同验证。它不代表模型推理正确、根因已收敛、候选已完成 D1-D7 正式视图提交或 Knife 已获准运行。结构合同验证器不得被当作语义真值裁判。

## 3. 回归验证

新增完整 16 阶段协调回归，验证：
- 15 个模型阶段严格按顺序调用；
- \`formal_registration\` 不进入模型后端，也不调用任务输入提供器；
- 空/阻断身份结果仍生成显式正式登记阶段回执；
- 提供器收到前序输出的深拷贝，即使清空副本，后续模型请求仍能读取原始可信前序输出；
- 16 阶段全部合同完成后，Knife 仍因 D1-D7 候选视图未提交而保持阻断；
- 返回状态显式为结构流程完成、语义未评估。

最新全量 Push CI：\`47662566735\`，成功；PR CI：\`47662571875\`，成功。全量测试：**509 tests passed**。Knife 与 Engine 独立运行时 ZIP 解压导入检查均通过；装载包发布 job 成功。

## 4. 仍未验证

- 目标 WorkBuddy/Yuanbao 宿主是否实际调用此入口；
- 真实 Engine 模型是否能在无答案泄漏条件下完成 16 阶段推理；
- 宿主提供的 task-input provider 是否严格执行盲测材料释放策略；
- D1-D7 候选视图构建器是否能从真实 G1-G8 池正确投影；
- Knife 是否能根据真实候选与现场回执逐步区分机理；
- 真实设备测量、维修动作和修复验收。

CI 中的协调器回归使用合成后端与合成验证器，只证明调用顺序、宿主权限边界、上下文隔离和失败停止合同，不构成语义诊断能力验证。

## 5. 仓库边界

\`main\` 未修改；PR #2 保持 Draft / open / unmerged。L0、L1、05、06 正式规则正文未修改。Engine 仍拥有候选生命周期与正式证据裁定；Knife 不创建或裁定 Engine 候选。
