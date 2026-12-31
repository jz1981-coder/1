# Engine 准入契约与跨接口状态回归 v0.2

日期：2026-12-06  
分支：`engine-v08-openbook-build-01`  
性质：离线契约实现与案例复盘记录，不是生产引擎验收。

## 1. 本轮起点

上一轮 C474（海科特 HEC630 安全门锁紧报警）答案隔离推演覆盖了机械锁止、执行器供电/控制、传感反馈与 PLC 联锁等方向。答案表揭示的原因是 PLC 输出模块不能实际驱动锁紧线圈。

暴露的问题不是缺少一个 PLC 关键词，而是缺少强制区分下列状态的结构化接口对账：

物理状态 → 传感器反馈 → PLC 输入 → PLC 逻辑输出命令 → 输出模块端子实际电气状态 → 执行器动作 → 物理效果。

## 2. 跨接口状态检查

在 `five_step_model_rebuild.state_transition_model` 中新增：

- `interface_review_scope`
- `state_interface_checks`
- 接口类别闭集：physical_to_sensor_feedback、sensor_to_plc_input、plc_logic_to_output_command、output_module_to_terminal、terminal_to_actuator、actuator_to_physical_effect、power_source_to_load、interlock_chain、other。
- 一致性状态：consistent、inconsistent、unknown、not_applicable。

契约要求：已判定一致/不一致必须绑定可解析证据；unknown 必须列明所需证据；not_applicable 必须说明理由；端点必须引用已声明状态节点。

**边界**：这是字段、引用和状态边界校验，不会自动判定接口物理状态是否一致。PLC 输出映像位不能代替端子实际电压/电流，端子电气状态也不能代替执行器实际动作。

## 3. 新增 claim_admissibility 阶段契约

此前 Engine 完整性清单已有 `claim_admissibility`，但阶段验证器没有确定性契约，导致其 fail-closed。现在增加该阶段的结构/引用契约，并保持它与 E7 事实效力评估、E8 身份解析、正式登记相互独立。

### 输入依赖

只接受同一网关运行中已由宿主捕获并通过契约验证的 `mechanism_claim_definition` 输出及其 artifact ref。调用者自带的 prior outputs/ref 不得替代。

### 逐条审查闭集

每个 claim revision 必须逐项审查九个准入维度：

1. causal_subject
2. causal_process
3. operating_preconditions
4. result_boundary
5. falsifiable_axis
6. counterfactual_prediction
7. single_mechanism_atomicity
8. generation_basis
9. source_provenance

每项结果只允许 pass / fail / unknown，并要求理由。pass/fail 需要可解析证据引用；unknown 需要明确的 needed_information。每个 claim 必须恰好覆盖九项，不能漏项或重复。

状态由审查结果约束：
- 全部 pass → admissible
- 至少一个 unknown 且无 fail → needs_definition
- 至少一个 fail → rejected_definition

### 下游门控

`mechanism_evidence_assessment` 现在必须引用宿主验证过的准入阶段输出，并且只接受 `admissible_claim_ids` 中的 claim。needs_definition/rejected_definition 不得混入 E7 事实效力评估。空集合必须明确说明原因。

## 4. 新增回归

- 准入九项完整覆盖通过；
- 缺少一个准入维度失败；
- claim_revision_id 与宿主 claim 定义不一致失败；
- unknown 结果却声明 admissible 失败；
- E7 评估必须绑定准入阶段输出；
- 非准入 claim 不进入 E7 的可评估集合；
- 原有来源引用、claim 定义和 E7 证据结构检查继续执行。

## 5. 验证结果

代码/测试提交：
- 准入契约实现：`48c3e930cbf65a126018f507124282a55a07b335`
- 准入与 E7 门控回归：`9ad029880d46d5dca9df1cfb1bfc4af14dfd9b54`

GitHub Actions：
- Push workflow [47631148382](https://github.com/jz1981-coder/1/actions/runs/47631148382)：success
- Pull-request workflow [47631151137](https://github.com/jz1981-coder/1/actions/runs/47631151137)：success

本次 CI 的完整 replay/mutation suite、Yuanbao loader package 构建及 dimensional comparison fixture 校验均成功。这里不把 workflow 成功扩大解释为物理诊断语义通过。

## 6. 尚未完成与下一顺序

仍未完成且必须继续 fail-closed：
1. `identity_resolution` 的生产运行阶段契约/宿主登记查询适配；
2. `formal_registration` 的真实注册存储适配与不可变事件回执；
3. `candidate_pool_generation` 的 G1–G8 逐行凭证校验；
4. `candidate_pool_state_update` 的状态变更/γ 回填闭环；
5. 独立语义验证器与真实运行资产接入；
6. KB JSONL 证据格式定型、A 召回完整性/B 机理迁移/C 未知案例盲测；
7. 元宝目标端真实装载/触发/返回证据；
8. 全链路验收。

目前仍没有生产 `runtime_engine_pipeline.py`，没有生产 registration DB/provider，也没有独立语义验证器。合同测试通过只证明宿主能拒绝结构缺口和来源错配，不证明模型真实完成了九项审查或物理因果命题为真。

`main` 不变；PR #2 保持 Draft、未合并。
