# 可执行反例回放 v0.1

## 目的

将四模块接口中的三个高风险场景转成可执行的独立契约检查：

1. 方向级排除不得连坐杀死未覆盖机理；
2. 死亡后的同机理重新登记必须使用新 registration_id，旧实例保持终态，新实例从待核开始且不继承旧分数/状态；
3. BZ-R2 初筛暂排必须通过仪器／测点／时机三问及判读轴／触发窗相交；暂排不改变死亡行、Σ、候选数或 S6；捞回必须有触发原因并生成新 revision_id。

## 运行

在仓库根目录执行：

    python -m unittest discover -s "重构施工/可执行反例回放" -p "test_*.py" -v

仅依赖 Python 标准库。

## 当前测试边界（必须诚实保留）

本目录当前实现的是独立契约判定器 + 正反例轨迹夹具，不是生产引擎适配器，也不是生产引擎运行时测试。它证明判定器能接受合规轨迹、拒绝若干明确违规轨迹；不能证明生产引擎会输出合规轨迹。

下一阶段必须将真实引擎／Agent 的原始事件轨迹接入同一判定器，并保留输入快照、输出、刀状态包、刀计划、刀账本、引擎结算和运行环境。禁止让生成器看到预期答案；判定器独立于被测模型运行。

## 轨迹事件最小格式

事件是 JSON 对象数组，按实际发生顺序记录。当前支持：

- registration_created
- registration_transition
- mechanism_transition
- temp_exclusion
- recall
- knife_verdict（判定器应拒绝）
- ledger_diagnostic_write（判定器应拒绝）

字段定义与正反例见 test_contract_replay.py。未知事件类型默认失败，避免静默放行。


## 第二阶段：运行时事件接入边界

新增 \`runtime_trace.py\` 作为严格事件信封校验器。它目前接受**规范化事件**，不是某个具体生产引擎的连接器。每条 JSONL 事件必须包含：

- \`event_id\`：全局唯一事件 ID；
- \`sequence\`：单条轨迹内严格递增序号；
- \`occurred_at\`：带时区的 ISO-8601 时间；
- \`actor_module\`：engine / knife / knife_ledger / l1 / runtime_adapter；
- \`event_type\` 与 \`payload\`；
- 对机理状态相关事件，提供完整 M/G/R \`identity_snapshot\`；
- 刀计划、执行回报和刀账本追加，必须保留 \`target_identity_snapshot\`。

权限规则：引擎独占诊断状态事件；刀只能发动作计划和执行回报；刀账本只能发执行事实追加。未知事件类型默认拒绝。

本地校验入口：

    python -c "from runtime_trace import validate_jsonl; print(validate_jsonl('path/to/trace.jsonl'))"

**重要限制：**当前仓库没有生产引擎可执行入口，因此尚无真实事件源、生产适配器或真实运行轨迹。此模块只固定接入协议并检查人工构造的规范事件。真实接入必须由实际运行环境实现映射，不能把人工夹具称为生产轨迹。
