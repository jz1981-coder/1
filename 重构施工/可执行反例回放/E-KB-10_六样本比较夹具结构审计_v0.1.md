# E-KB-10 六样本比较夹具结构审计 v0.1

## 1. 审计对象与边界

- 夹具：`fixtures/e_kb10_dimensional_comparison_pilot_v0.1.json`
- 契约：`E-KB-10_通用逐维比较契约实施规格_v0.1.md`
- 输入样本：paired cases v0.5 的 P01/P02/P03/P08/P11，以及 adversarial lifecycle v0.5 的 N05。
- 基线分支：`refactor/four-module-architecture`
- 本记录只审查 JSON 结构、revision 绑定、证据引用和决策闭合；不判断自然语言机理结论是否真实。

## 2. 结构核验

已对 GitHub 回读的 JSON 执行解析和结构检查：

- 六个样本均可解析。
- 每个样本恰有一个 comparison assessment。
- 六个规定维度各出现且仅出现一次。
- candidate claim revision 与比较声明绑定一致。
- compared mechanism definition revision 与比较声明绑定一致。
- 每条非空 supporting_evidence_ref 均能在该样本 evidence_register 找到。
- coverage.comparison_ids 与 identity_resolution.comparison_ids 一致。
- `equivalent_for_identity` 只与 `same_causal_identity` + `map_existing` 配对。
- 未发现上述结构检查错误。

上述检查是本轮临时结构核验，不是正式 validator 运行，也不等于契约实现完成。

## 3. 六样本当前状态

| 样本 | 比较结果 | 因果关系 | 身份处置 | 说明 |
|---|---|---|---|---|
| P01 | unresolved | unresolved | blocked_unknown | 主体角色/实体关系缺少结构来源；不靠字符串相似判等价 |
| P02 | unresolved | unresolved | blocked_unknown | 定义层有差异，但上下游/可组合只是待查假设，身份边界未解决 |
| P03 | equivalent_for_identity | same_causal_identity | map_existing（仅合成预设） | 六维均有合成审查声明；观察轴差异只标记 observational_only |
| N05 | unresolved | unresolved | blocked_unknown | operating_preconditions 缺少可定位的 explicit entailment path |
| P08 | unresolved | unresolved | blocked_unknown | 必要前提无蕴含路径；观察轴映射未确认；反事实表述仍有差异 |
| P11 | unresolved | unresolved | blocked_unknown | “过滤器/滤网”的实体及结构位置等价缺少设备结构来源 |

## 4. 本轮主动修正

1. P02 不再把可能的 upstream/downstream 或 composable 关系写成已确认关系。当前 relation_type 与 comparison_outcome 均为 unresolved，保留待查关系假设，阻断 map/create。
2. P08 的 falsifiable_axis 不再标成 equivalent。原理由本身说明映射尚待确认，因此改为 unresolved，并移除相应支持证据引用。
3. P03 的 map_existing 仅作为 synthetic fixture oracle 的结构示例；不是独立语义审查、现场事实或生产身份裁决。

## 5. 摘要与验证限制

- 六字段 projection digest 使用 `sha256_canonical_json_v1` 计算，绑定在比较两端 revision 引用上。
- 本轮回读检查确认摘要字段存在且两端 revision 引用闭合；正式 validator 尚未接入，尚未由回放器独立重算摘要。
- 本轮未运行现有 validator，也未运行 CI；不把 JSON 解析成功或临时结构检查称为回放器通过。
- fixture_oracle 是合成预设，不是证据真实性或审核者身份认证。
- 不修改 validator、正式 L0/L1、仓库配置；不创建正式 registration。

## 6. 下一道门槛

先独立复核 P03 六维合成等价判断，尤其是 operating_preconditions 与 counterfactual_prediction；随后才设计 validator 接口与 mutation tests。P01/P02/N05/P08/P11 在补齐相应来源前继续保持 blocked_unknown。
