# E-KB-10 v0.2 独立 Mutation Tests 首轮结果

## 1. 本轮新增

- `重构施工/可执行反例回放/validate_v0_2.py`：独立结构 validator。
- `重构施工/可执行反例回放/test_validate_v0_2.py`：独立 mutation tests。
- `.github/workflows/e-kb10-v02-mutation.yml`：专用 CI 工作流。

该 validator 仅验证结构、revision 审查绑定、coverage 引用闭合、样本内证据引用隔离和 fail-closed 结论门槛。它不判断自然语言蕴含、物理机理真实性或现场事实。

## 2. 首轮测试失败与修正

首次 CI 执行时，15 项测试中 14 项通过，基准夹具测试失败。失败原因是 validator 将 contract_version 写成了 `e-kb-10-dim-comparison/0.2`，而 v0.2 fixture 的真实版本标识是 `e-kb-10-dimensional-comparison-v0.2`。

这是 validator 与 fixture 的版本常量不一致，不是夹具数据错误。已修正 validator 常量，并重新运行 CI。

## 3. 修正后 CI 结果

- 专用 v0.2 workflow：Run ID `47054327230`，success。
- Mutation tests：15 项，全部通过。
- CLI 基准夹具检查：`STRUCTURE_OK: 5 synthetic cases`。
- CLI 明确输出：未验证自然语言蕴含、物理机理或现场真实性。
- 原 Contract replay workflow：Run ID `47054327175`，success；旧合同测试共运行 123 项，未因本轮新增文件而回归失败。

15 项测试覆盖：
1. 五样本基准夹具结构有效；
2. 六维重复/遗漏；
3. 候选 revision 过期；
4. 对照定义 revision 过期；
5. digest 格式错误；
6. coverage comparison_id 错配；
7. coverage mechanism_id 错配；
8. 上下游/可组合关系被提升为等价；
9. unresolved 主体关系被提升为等价；
10. 候选与对照结构化定义完全相同却保留 distinct；
11. necessary_condition_added 被当成等价；
12. refinement 缺少 refinement_type；
13. explicit_entailment 缺少路径和证据；
14. 跨样本证据引用；
15. comparison_id 重复。

## 4. 尚未覆盖的漏洞与边界

1. digest 仍是示意值，当前 digest_mode 明确为 `illustrative_not_runtime_authoritative`。没有实现由精确 revision projection 重算摘要，因此不能声称“定义变更后旧 digest 一定失效”。
2. 目前 revision 失效测试通过改变当前 revision、保留旧审查绑定来检测；若 revision、审查声明、摘要同时被恶意同步改写，尚无可信不可变事件/签名机制证明其历史来源。
3. 当前 validator 以合成样本 ID 前缀隔离 evidence refs，是 fixture 级约束，不等同生产证据库的全局身份/权限隔离。
4. 尚未实现 A 身份比较声明完整串给 B 身份的事件级 replay 测试。
5. 第六轮 P01“无关定义替换仍沿用旧正向证据”和 P02“候选/对照相同仍保留 distinct”尚未在生产通用回放器中修复。P02 的结构化定义完全相同反例已在独立 v0.2 validator 中拒绝；P01 的语义无关性不能由字符串或结构 validator 判定。
6. 旧通用 validator 未被替换或接入 v0.2；本轮通过不代表旧回放器漏洞消失。

## 5. 阶段结论

v0.2 已有独立 schema、五个合成设计样本、独立结构 validator、15 项 mutation tests 和专用 CI。首轮结构测试通过。

这只证明所列结构反例在当前 validator 中被拒绝，且五个合成样本满足当前结构契约。它不证明任何真实 KB 定义、现场机理或设备故障结论成立。PR 保持 Draft；不合并 main；生产 L0/L1 未修改。
