# Engine↔Knife 诊断循环事件契约缺口审计 v0.1

> 审计对象：分支 `engine-v08-openbook-build-01` 中的接口说明、运行事件校验器、事件存储和现有测试。
> 审计性质：静态源代码审查；没有运行真实设备、模型服务或手机端宿主运行时。
> 结论不应外推为整个 Engine 物理推理能力已失效；本报告只确认诊断循环执行契约尚未接通。

## 1. 结论

**发现一项确定的事件契约断裂：状态接口 v0.2 已规定循环轮七步事件，但当前运行事件校验器没有注册这七种事件。**

状态接口 v0.2 §14.8 明确规定七步顺序：

1. `reading_injected`
2. `reading_effectiveness_reviewed`
3. `dual_layer_reordered`
4. `full_matrix_snapshotted`
5. `state_packet_reissued`
6. `seal_and_backup_reviewed`
7. `cycle_audit_completed`

但 `runtime_trace.py` 的 `ENGINE_EVENTS` / `REQUIRED` 字典未包含这些事件；校验函数对不在 `REQUIRED` 中的 `event_type` 会记录 unknown event 并跳过后续处理。与此同时，`SQLiteRuntimeEventStore.append_batch()` 在提交事务前会调用 `validate_runtime_events()`，所以这七种事件无法通过当前运行事件存储的校验。

结果：目前能记录基本的 Knife plan / execution report / ledger append 事件和候选视图事件，但还不能按接口 v0.2 的七步顺序持久化一轮读数回流、证据效力审查、双层结算、全矩阵封存与状态包重发。

## 2. 源码证据

| 对象 | Blob SHA | 直接观察 |
|---|---|---|
| `06_引擎状态包与事件接口_v0.2.md` | `823414b85b07cd001f3bab52da883e8b1e88aea9` | §8.1–8.2 规定引擎交刀包与刀计划回执；§9 规定刀账本追加事实；§10 规定事实/候选状态事件；§14.8 行为规定读数注入/O矩阵和七步循环事件 |
| `runtime_trace.py` | `a4c19d143f7fc68bfe55ad03e94c9328d6170e1c` | `ENGINE_EVENTS` 仅登记身份/候选/知识等事件；`KNIFE_EVENTS` 为 `knife_plan`、`knife_execution_report`；`LEDGER_EVENTS` 为 `ledger_append`；`REQUIRED` 无七步循环事件 |
| `runtime_event_store.py` | `2a40d7e1ec08acacc29563172306b798a2e6e305` | `append_batch` 在写入 SQLite 前对候选事件流调用 `validate_runtime_events`；事件 append-only、哈希链、幂等存储能力存在 |
| `runtime_execution_gateway.py` | `2393ac3c5c4cfb98814e6648df7fe005062494ea` | 具有阶段捕获、验签、清单生成、候选最终化门；未提供 Knife 执行回执注入、O 矩阵结算或诊断循环重发状态包方法 |
| `test_engine_execution_contract.py` | `b26cb7c8bc3dc65bd0332d12bc2a4ab17ca55605` | `test_cycle_order_and_event_honesty` 只检查七个事件名是否出现在状态接口文本中；未调用事件校验器验证它们能否入账 |
| `test_runtime_event_store.py` | `e0ab9644f8de3b0aaad766cf9f4b313e34510f87` | 测试注册事件、重评估+候选快照、幂等/重启/篡改；无七步诊断循环事件的正反例 |
| `README.md` | `fa3e9f9db39fa6677219a6c057192a979ae5721c` | 明确声明此回放器是契约校验器和人工夹具，不是生产 Engine / 生产运行时连接器 |

## 3. 当前已具备与未具备的能力

### 已具备的结构层能力

- Knife 计划、执行回报与账本追加的基本事件类型。
- 动作 ID、目标身份三键快照一致性和计划先于执行/账本的校验。
- 账本追加事实的 SQLite append-only、幂等批次、哈希链和重启校验。
- `state_re_evaluated` 与候选视图快照的结构绑定和 D1–D7 视图生命周期检查。
- 阶段输出捕获、HMAC 回执和候选最终化前 fail-closed 门。

### 未具备的诊断循环能力

- 将 `ledger_event_id` 的原始执行读数注入 Engine 的标准化动作。
- 对每条读数建立独立 O 矩阵行并审查测量仪器/测点/时机、触发窗口、可比性、拓扑与算术一致性。
- 按先链级、后节点级的顺序完成双层账结算并把结算输入/结果持久化。
- 将结算后完整矩阵、死亡行和死因与当前序列一并快照。
- 生成新状态包引用并交还 Knife，使下一把刀基于新状态重规划。
- 对七步循环顺序、读数覆盖、账本引用、身份快照与候选视图变化做事件级回归测试。

## 4. 另一个测试缺陷：静态字符串检查替代运行契约检查

目前 `test_cycle_order_and_event_honesty` 通过检查接口 Markdown 中出现七个事件名来证明“文档已写明顺序”。它没有把这些事件传给 `validate_runtime_events`，也没有尝试写入 `SQLiteRuntimeEventStore`。

这项测试只能证明接口文件里存在这些文字，不能证明实现允许事件落盘、正确排序或正确引用来源。测试名容易使读者误以为循环顺序已被代码接线，必须补上真正的事件轨迹正反例。

## 5. 需保持的权限边界

1. Knife 只产出 `action_plan_receipts`，不得改变正式机理状态。
2. 现场执行结果只进入 `knife_execution_report` 与 `ledger_append`；计划不能伪装成事实。
3. Engine 消费账本事实，进行读数有效性/适用性判断和机理结算。
4. 只有 Engine 可发出正式状态变化、候选视图重建和新状态包。
5. 每条读数必须保留测点、仪器、时间、状态、触发窗口、来源和限制；案例作者的“正常”或动作本身不能自动证伪机理。
6. 只有结构/引用契约验证通过，不等于物理因果语义已被验证；当前回放器 README 的边界声明继续有效。

## 6. 修复顺序

### A. 先补事件契约与顺序验证
- 在事件校验器中正式注册七步循环事件。
- 明确每步 payload 的最小字段与引用关系。
- 校验一个 cycle_id 内的事件顺序；读数注入与读数效力审查逐条匹配。
- 校验执行读数的来源必须回指同动作的刀账本；若不是执行读数，必须明确来源类型，不能伪装为现场动作读数。
- 校验候选视图有变化时重建快照，没变化时不制造新快照。
- 增加完整正向轨迹与越序、漏审、读数伪造、目标身份错绑、无变化却新建快照等负向轨迹。

### B. 再做 Engine↔Knife 回合协调器
在事件契约通过后，才增加一个不负责物理判断的 host orchestrator：
1. 冻结 Engine 状态包；
2. 接收并保存 Knife 计划；
3. 接收执行报告，追加账本事实；
4. 将 ledger 引用注入 Engine 的读数审查接口；
5. 由独立 Engine adjudicator 返回证据效力和状态变更候选；
6. 通过现有身份/候选契约校验后追加状态事件和必要的新候选快照；
7. 生成新状态包引用；
8. 将新状态包交给 Knife 规划下一步。

协调器不得替代 Engine 判因，也不得将 Knife 提交的状态建议直接升为正式状态。

### C. 最后接真实运行时
- 把真实模型/Agent I/O、状态包、刀计划、现场回执和引擎裁决接入宿主捕获边界。
- 以目标端原始证据确认真实执行；没有证据时保持 unverified。
- 单元测试/合成轨迹只能标记为 contract verified，不可声称 production/semantic verified。

## 7. 当前处理决定

本审计确认接口—校验器不一致为确定缺陷。下一步应先实现 A：事件 payload 与顺序校验，附上正反例；不能仅靠在 README 或测试 Markdown 中出现事件名称就算完成。

本报告没有修改 L0/L1/Knife 诊断正文，没有更改主分支，没有宣布生产运行时接通。
