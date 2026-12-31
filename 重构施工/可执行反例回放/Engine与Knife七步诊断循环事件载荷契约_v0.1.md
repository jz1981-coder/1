# Engine↔Knife 七步诊断循环事件载荷契约 v0.1

> 状态：回放器事件契约补充，不是生产 Engine 规范，不修改 L0/L1/Knife 权威正文。
> 依据：`06_引擎状态包与事件接口_v0.2.md` §8–§10、§14.8。
> 目的：使七步诊断循环事件可被 `runtime_trace.py` 和 `SQLiteRuntimeEventStore` 验证并持久化。

## 1. 事件所有权与顺序

七种事件均由 `engine` 发出；Knife 仅发出动作计划和执行回报，账本仅发出执行事实。

| 顺序 | 事件 | 所有者 | 作用 |
|---|---|---|---|
| 1 | `reading_injected` | engine | 把一项已记录的 Knife 执行读数引用注入本轮 |
| 2 | `reading_effectiveness_reviewed` | engine | 为这项读数逐机理形成 O 矩阵判读 |
| 3 | `dual_layer_reordered` | engine | 先记录链级账，再记录节点级账 |
| 4 | `full_matrix_snapshotted` | engine | 保存完整矩阵、死亡行/死因与当前序列 |
| 5 | `state_packet_reissued` | engine | 基于本轮重评估重发状态包供 Knife 下一轮规划 |
| 6 | `seal_and_backup_reviewed` | engine | 记录封条、备份和复议检测手段审查 |
| 7 | `cycle_audit_completed` | engine | 检查本轮账本/状态引用完整性与诚实边界 |

所有事件均须含非空 `cycle_id`。刀计划回执、执行报告和账本须绑定相同的 `action_plan_receipt_id`；Knife 计划与刀账本不得提交引擎专属的候选状态/死活裁决字段。同一 cycle 内可先注入多条读数，再逐条完成效力审查；第一条效力审查开始后，不得再向该 cycle 注入新读数。未完成的 cycle 前缀允许逐批追加，但不得越过未完成的前置步骤。

## 2. 最小 payload

### 2.1 `reading_injected`

必填：
- `cycle_id`、`reading_event_id`、`reading_ref`
- `source_type`、`ledger_event_id`
- `action_id`、`action_plan_receipt_id`、`target_identity_snapshot`（必须含三键 mechanism/registration/revision）
- `reported_by`、`reported_at`、`observed_at`

v0.1 的执行读数来源仅接受 `source_type="knife_ledger"`。此时 `ledger_event_id` 必须指向先前的 `ledger_append` 事件；刀计划、执行回报、账本和读数注入必须共享同一个 `action_id`、`action_plan_receipt_id` 和目标三键，且 `reading_ref` 必须存在于该账本的 `raw_observations` 中。

该限制只适用于“刀执行后回流”的循环事件；初始症状、既有机器日志和非动作来源信息仍应按状态接口中的权威事实来源记录，不应伪装成 Knife 账本读数。未来如需把非账本来源纳入循环，必须增加单独、可验证的来源类型合同，不得绕过本规则。

### 2.2 `reading_effectiveness_reviewed`

必填：`cycle_id`、`reading_event_id`、`reading_ref`、非空数组 `o_matrix_rows`。

每行必填字段：
- `reading_ref`、`mechanism_ref`
- `expected_under_mechanism`、`observed_raw_ref`
- `effectiveness_grade`
- `instrument`、`measurement_point`、`timing`、`device_state`
- `trigger_window_match`、`comparability`
- `topology_check_ref`、`arithmetic_consistency_ref`
- `exclusion_eligibility`（显式布尔值）
- `limitations`（文本数组）

缺少的信息必须明确写 `unknown` 或 `not_applicable`，不得留空。每条读数必须恰好被审查一次；本校验器只检查字段和读数身份对应，不判断效力等级、物理测量或是否有权证伪。

### 2.3 `dual_layer_reordered`

必填：`cycle_id`、`chain_ledger_ref`、`node_ledger_ref`、`review_order`。

`review_order` 必须为 `["chain","node"]`。所有已注入读数必须先完成逐条效力审查。

### 2.4 `full_matrix_snapshotted`

必填：
- `cycle_id`、`matrix_snapshot_ref`
- `chain_ledger_ref`、`node_ledger_ref`（必须与上一步一致）
- `death_row_refs`、`death_cause_refs`（允许空数组，但必须显式出现）
- `current_sequence_ref`
- `candidate_count`（非负整数）、`sigma`（数值）

本事件是完整矩阵的不可变快照引用；不得用候选展示表替代完整机理矩阵。

### 2.5 `state_packet_reissued`

必填：
- `cycle_id`
- `previous_state_packet_ref`、`state_packet_ref`（新旧引用必须不同）
- `matrix_snapshot_ref`（必须引用本轮完整矩阵）
- `candidate_view_snapshot_ref`
- `candidate_view_changed`（布尔值）

本事件之前必须存在同一 `cycle_id` 的 `state_re_evaluated`：
- 若重评估为 `changed`，`candidate_view_changed=true`，并引用该重评估紧随产生的新候选快照；
- 若重评估为 `unchanged`，`candidate_view_changed=false`，并继续引用重评估的 `base_snapshot_id`，不得制造新快照。

候选快照自身的完整语义/成员/生命周期契约仍由 `candidate_view_contract.py` 审查。

### 2.6 `seal_and_backup_reviewed`

必填：`cycle_id`、`seal_ref`、`backup_ref`、`reconsideration_refs`（文本数组，可空）、`review_status`。

必须发生在状态包重发之后。

### 2.7 `cycle_audit_completed`

必填：`cycle_id`、`audit_ref`、`ledger_event_refs`、`state_event_refs`、`cycle_status`、`limitations`。

- `ledger_event_refs` 必须包含本轮所有读数实际引用的账本事件。
- `state_event_refs` 必须包含本轮矩阵快照、状态包及候选视图快照引用。
- 本事件必须为本轮最后一个循环事件；完成后不得再追加同一 `cycle_id` 的事件。

## 3. 增补校验

`runtime_trace.py` 现会检查：
1. 事件是否注册、由正确模块发出并具有必填字段；
2. cycle 前缀顺序与每轮唯一终结；
3. 所有注入读数均有唯一且先前存在的刀账本来源，动作 ID、目标三键和原始 `reading_ref` 一致；
4. 每条读数均有一次 O 矩阵审查，每行保留 §14.8 的证据判读轴；
5. 链账先于节点账；
6. 完整矩阵承接相同链/节点账；
7. 状态包重发关联本轮矩阵及同轮引擎重评估结果；
8. 轮末审计完整引用本轮账本、矩阵、状态包和候选快照。

事件存储允许不完整但顺序有效的 cycle 前缀分批追加；只有完整七步才形成闭合轮次。任何结构/引用校验失败都会阻断该批次提交。

## 4. 不验证的事项

本契约不证明：
- 刀计划本身物理上最优或实际被执行；
- 读数来源未伪造、仪表校准有效、工况真实；
- O 矩阵的机制预期和解释正确；
- 机理成立/证伪/待核结论物理正确；
- 模型执行了真正的 Engine 语义重评估；
- 手机端钩子已加载/触发/返回；
- 生产服务、宿主捕获、设备控制或现场安全已验证。

## 5. 宿主协调器脚手架

`engine_knife_cycle_coordinator.py` 提供以下结构化交接：
1. 追加 Knife `knife_plan`、`knife_execution_report` 与 `ledger_append`，保留同一动作计划回执 ID；
2. 将账本读数包装为 Engine 所有的 `reading_injected` 事件；
3. 将完整事件快照交给宿主注入的 Engine-owned `engine_cycle_executor`；
4. 只接受七步循环允许的 Engine 事件，并要求状态包重发延续传入的上一版状态包；
5. 通过 SQLite 事件存储校验并原子追加 Engine 循环事件；
6. 返回新状态包引用及结构/语义状态区分。

缺少 Engine 回调时，协调器在读数注入前停止；回调异常或返回无效/不完整事件时，不提交 Engine 循环结果。协调器不会自己推断证据效力或改变候选状态。

目前测试使用合成 Engine 回调，仅证明宿主编排接口与事件结构可工作；**真实 Engine-owned adjudicator、模型/Agent 适配器、现场作业回执和下一轮 Knife 实际调用仍未接入**。因此当前状态是**七步事件结构契约已增加，宿主协调器脚手架已实现，生产诊断闭环仍未完成**。
