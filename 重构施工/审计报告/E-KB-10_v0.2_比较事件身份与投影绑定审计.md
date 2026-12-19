# E-KB-10 v0.2 比较事件身份与投影绑定审计

## 1. 本轮目的

补足 v0.2 首轮 mutation tests 后的两个缺口：
- 比较事件是否属于当前对照身份，而不是从其他身份移植而来；
- 比较事件是否绑定当前 candidate / compared mechanism 的精确 revision 与定义投影内容。

本轮只处理独立 v0.2 合成设计夹具与结构校验器，不修改旧 v0.5 回放器、生产 L0/L1、引擎说明书或正式身份状态。

## 2. 新增的数据绑定

五个合成案例现在都包含 `comparison_event`，字段包括：
- event_id / event_type；
- owner_identity_id；
- comparison_id；
- candidate_claim_id / candidate_claim_revision_id；
- candidate_projection_digest / candidate_projection_snapshot；
- compared_mechanism_id / compared_mechanism_definition_revision_id；
- compared_projection_digest / compared_projection_snapshot；
- event_status（明确标记为 synthetic_untrusted_event_fixture）。

validator 逐字段核对事件与当前案例的身份、比较 ID、候选 ID、双方 revision、双方 digest 字符串及完整定义投影快照。Schema 同时要求事件对象完整且字段不多不少。

## 3. 新增 mutation tests

新增 6 项：
1. 将 S01 的比较事件整体移植给 S02，必须拒绝；
2. 只替换当前 owner identity，沿用旧事件，必须拒绝；
3. candidate revision 改变但沿用旧事件，必须拒绝；
4. candidate 定义投影改变但沿用旧快照/digest，必须拒绝；
5. compared mechanism 定义投影改变但沿用旧事件，必须拒绝；
6. 单独篡改事件 digest，必须拒绝。

v0.2 mutation suite 从 15 项增加到 21 项。

## 4. CI 结果

- 专用 v0.2 workflow：Run ID `47055039622`，success。
- v0.2 mutation tests：21 项，全部通过。
- CLI 基准检查：`STRUCTURE_OK: 5 synthetic cases`。
- 原 Contract replay workflow：Run ID `47055039527`，success。
- 原 Contract replay 共运行 129 项，全部通过。

测试日志已回读核验，不是仅依据 workflow 状态推断。

## 5. 不能过度解释的边界

1. 当前 fixture 的 `projection_digest` 仍是示意值；`digest_mode` 仍为 `illustrative_not_runtime_authoritative`。本轮只验证事件中 digest 字符串与当前记录一致，并比较事件快照与当前投影的结构相等；没有执行 SHA-256 重算。
2. comparison_event 明确是合成且不可信的测试记录，不是具备签名、可信时间戳或不可变存储保证的生产事件。
3. 如果攻击者同时改写当前定义、事件快照、revision、digest 和所有引用，纯 JSON 结构校验无法证明历史未被篡改。要获得该保证，需要由受信任事件存储、不可变提交链或签名/哈希链提供外部真实性。
4. 本轮没有实现完整跨身份事件流 replay，也没有解决 P01 的语义无关性判断。结构校验无法判断“液压执行器机理”与“继电器线圈欠压释放”在物理语义上是否无关。
5. 本轮没有接入旧通用 validator；第六轮旧回放器漏洞仍然存在，除非后续独立修复并验证。

## 6. 阶段结论

当前 v0.2 合成测试已能拒绝比较事件跨案例移植、owner identity 不匹配、revision 过期、定义快照漂移及事件 digest 字符串不一致等局部破坏。

这证明的是合成数据上的结构绑定检查有效，不是生产事件不可篡改性、物理语义真实性或现场机理验证。PR 保持 Draft；不合并 main。
