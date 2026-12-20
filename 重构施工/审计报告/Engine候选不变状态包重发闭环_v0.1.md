# Engine 候选不变状态包重发闭环 v0.1

日期：2026-12-06  
分支：`engine-v08-openbook-build-01`  
性质：事件契约闭环与合成回归；不是生产语义引擎或现场诊断验收。

## 1. 本轮解决的问题

此前 Engine 已能完成单次证据判读和跨轮证据聚合，但“本轮没有达到候选正式状态变更条件”时，缺少一条明确、可审计的状态包重发路径。结果是 Knife 不能稳定地以最新矩阵和新证据为上下文继续下一轮。

## 2. 实现

在 `EngineKnifeCycleCoordinator` 增加 `reissue_unchanged_candidate_state_packet`。

该命令采取保守路径：
- 必须存在本轮唯一且匹配的 `full_matrix_snapshotted`。
- 每个本轮注入读数都必须有对应 O 矩阵审查和 Engine 判读；缺一项就拒绝重发。
- 必须解析到唯一的既有候选视图快照。
- 若本轮已有状态重评或状态包，不允许重复重发。
- 不伪造候选晋升、降级、死亡或分数变化。
- 通过 `state_re_evaluated` 明确记录“候选语义视图未变化”。
- `state_packet_reissued` 指向本轮新矩阵和既有候选视图快照。
- 完成 seal/backup 与 cycle audit，保留 ledger refs、matrix ref、packet ref、candidate snapshot ref。
- 新包携带确定性生成的 packet/state/re-evaluation 引用；相同输入得到相同引用。

这条路径让 Knife 可以继续使用新状态包，同时不把“没有足够证据改变候选”误写成“候选已经被排除”。

## 3. 回归验证

新增测试：
1. 完整 O 矩阵与 Engine 判读后，能够重发候选不变的新状态包；
2. 新状态包继续引用原候选视图，候选数量不变；
3. 全部事件通过 runtime trace 校验，事件哈希链完整；
4. 任一注入读数缺少 Engine 判读时，重发被拒绝，且不会写入 state packet。

GitHub Actions：
- Run ID：47647666437
- 完整回归：408 tests，全部通过
- 元宝 loader package 构建与上传：成功

## 4. 当前闭环边界

本轮打通的是“证据已判读、候选无需正式变更时”的安全重发路径。它不是完整根因推理器：
- 没有实现从原始现场读数自动推导新机理或修改候选定义；
- 没有实现由 Engine 自主计算的候选语义晋升/降级裁定器；
- 需要可信宿主调用本方法，并提供矩阵和候选视图引用；
- Knife 下一轮动作规划仍由独立 Knife 规划器负责；
- 状态包事件契约成功不代表宿主实际加载、调用或执行了新包；
- 不证明物理根因正确，也不证明 O 矩阵语义判断正确。

正式候选状态变化仍必须走 Engine 生命周期命令，并按独立证据、层级覆盖和正式状态转移契约执行。不能由此方法绕过生命周期权限。

## 5. 仓库与发布状态

- PR #2 保持 Draft、开放、未合并。
- `main` 未修改。
- 本轮没有修改 L0/L1/刀法装载规则。
- CI ZIP 是现有 Yuanbao loader package；不是本轮 Python 运行时代码包，也不代表 loader rules 更新。
