# Engine 刀执行后证据判读接入与边界审计 v0.1

## 本轮目标

把既有的确定性证据判读器接入 Engine/Knife 事件流。重点不是新增候选或自动给根因，而是确保 Knife 回传的读数必须回溯到同一动作、计划回执、目标身份和账本原始记录，再由 Engine 按预登记的机理预测判读。

## 本轮实现

1. 在 `engine_evidence_adjudicator.py` 新增 `adjudicate_cycle_evidence`：
   - 仅接受宿主从封存 Engine 状态包加载的机理定义；
   - O 矩阵行必须对应本轮 reading_injected；
   - reading_injected 必须解析到唯一 ledger_append 和唯一 raw_observation；
   - action_id、action_plan_receipt_id、target_identity_snapshot 必须在注入事件与账本事件间一致；
   - 目标身份的 mechanism_id / registration_id / revision_id 必须与封存机理定义一致；
   - 对预登记 survival/death predicate 执行确定性比较；
   - 输出仅为“成立／证伪／待核”的 Engine 证据判读事件。
2. 在 `engine_knife_cycle_coordinator.py` 增加 `adjudicate_and_record_cycle_evidence`，将上述判读结果写入不可变事件流。
3. 增加正向与负向测试：正确来源绑定、目标 revision 不匹配、同一 reading_ref 重复出现、协调器实际调用判读器并持久化结果。

## 本轮验证

- GitHub Actions 完整回放与变异测试：395 项通过。
- 运行：https://github.com/jz1981-coder/1/actions/runs/47644955635
- 测试覆盖了判读函数与协调器接入，不代表真实现场测量或物理因果已验证。

## 明确未完成的关键边界

1. **尚未自动改变候选正式状态。** 单次“证伪”只是某条预登记死亡预测与一次有效观测匹配，不等于已满足 L0 所要求的完整 own-axis 证据、覆盖轴和正式死亡裁定。当前实现刻意不自动写 registration_transition。
2. **尚未完成跨轮证据累积。** 目前每条观测独立判读，没有把多次观测按时间窗、设备状态、触发条件、独立性与反证关系聚合成链级/节点级证据账本。
3. **尚未完成自动候选视图重建。** 本轮记录 observation-level judgement；尚未把这些判读安全地转换为候选行、完整矩阵和下一轮状态包。
4. **机理定义仍需来自可信封存状态包。** 当前调用接口由可信宿主传入定义；没有声称模型输出的任意定义已自动获得 Engine 权限。
5. **未验证现场真值、真实 Knife 模型适配器或生产宿主钩子。**

## 下一阶段的唯一主线

实现跨轮证据账本与 Engine 正式状态更新之间的受控桥接：按机理身份、revision、测量轴、时间窗与独立来源累积证据；只有达到明确的 own-axis 证伪门槛才允许走正式生命周期转换；“待核”必须保留；之后由 Engine 重建候选视图和状态包，Knife 只能消费新状态包制定下一项区分动作。

不得用候选分数代替证据状态，不得用同一读数重复计数，不得把方向吻合升级为根因确认。
