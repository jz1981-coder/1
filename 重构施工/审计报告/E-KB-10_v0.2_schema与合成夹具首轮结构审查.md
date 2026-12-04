# E-KB-10 v0.2 Schema 与合成夹具首轮结构审查

## 1. 审查对象

- Schema：`重构施工/可执行反例回放/schemas/e_kb_10_dimensional_comparison_v0.2.schema.json`
- Fixture：`重构施工/可执行反例回放/fixtures/e_kb_10_dimensional_comparison_v0.2.json`
- 设计基线：`重构施工/可执行反例回放/E-KB-10_逐维语义比较契约设计_v0.2.md`

本轮只审查独立 v0.2 schema 与合成夹具的数据结构、引用闭合和边界表达；不修改旧 v0.5 回放器，不迁移生产样本，不改变 L0/L1、引擎说明书或正式身份状态。

## 2. 本轮发现并修正

原 schema 对 `dimension_assessments` 规定了数组长度必须为 6，但没有保证六个维度各出现且仅出现一次。因此，重复某一维、遗漏另一维的六项数组可能通过长度约束。

已在 schema 中增加六组 `contains + minContains=1 + maxContains=1` 约束，分别锁定：
- causal_subject
- causal_process
- operating_preconditions
- result_boundary
- falsifiable_axis
- counterfactual_prediction

另增加父级约束：只要任一维度声明 `necessary_condition_added` 或 `condition_conflict`，比较结论就不得为 `equivalent_for_identity`。这是身份比较门槛的结构约束，不声称校验器能判断必要条件是否真的新增或冲突。

## 3. 五个合成样本回读结果

| 样本 | 场景 | 声明结论 | 因果关系 | 首轮检查 |
|---|---|---|---|---|
| S01 | 真正等价 | equivalent_for_identity | same_causal_identity | 六维各一次；revision 绑定闭合；coverage 指向本比较 |
| S02 | 必要因果过程不同 | distinct_mechanism_candidate | coexisting | 六维各一次；revision 绑定闭合；coverage 指向本比较 |
| S03 | 主体角色不同、因果链可能相同 | unresolved | unresolved | 不因主体角色差异自动等价或拆分 |
| S04 | 上下游／可组合 | related_or_composable | upstream_downstream | 不允许自动 map/create |
| S05 | 定义证据不足 | unresolved | unresolved | 不将缺失定义或蕴含依据静默补成等价 |

五个样本均有且仅有六个规定维度；主体审查和六维评估所绑定的候选 revision、对照定义 revision 与各自对象一致；每个样本的 coverage comparison_id 与本条 comparison_id 一致，对照身份集合也与本条 compared_mechanism 一致。

## 4. 仍未由本轮证明的事项

1. 尚未在 CI 中运行正式 JSON Schema validator；本轮回读检查是 JSON 可解析与针对关键闭合关系的结构检查，不得写成 schema 全量验证通过。
2. 尚未实现 digest 从精确 revision 投影重算。fixture 中的 64 位摘要是示意值，schema 明确将 digest 标为 illustrative_not_runtime_authoritative。
3. JSON Schema 本身不能通用地保证 coverage 集合与整个决策事件的动态比较集合相等；需要独立 validator / mutation tests。
4. JSON Schema 不能判断六维数组之外是否存在语义重复、证据 statement 是否真的支持该定义、P08 是否被原定义蕴含、P01 主体关系是否真实。
5. 尚未完成第六轮两项 exploit 的反转测试；本轮没有修改旧回放器代码，也没有宣称其漏洞已修复。
6. 尚未完成 revision/digest 变更后旧比较失效、跨身份串证、related/unresolved fail-closed 等独立 mutation suite。

## 5. 下一阶段

建立独立 v0.2 mutation tests，至少覆盖：
- 六维重复与遗漏；
- 必要条件新增/条件冲突不得伪装成普通 refinement 或等价；
- revision/digest 改变后旧比较失效；
- coverage 与 comparison_id / mechanism_id 集合不闭合；
- related_or_composable 与 unresolved 阻断 map/create；
- 候选与对照定义相同却保留 distinct 结论；
- 对照定义被替换却继续复用旧比较；
- A 身份证据或比较声明串给 B 身份。

语义判断仍须作为独立人工审查输入，不伪装成结构 validator 自动证明的事实。CI 通过只代表这些结构反例被测试，不代表物理机理、生产 KB 或现场成立。
