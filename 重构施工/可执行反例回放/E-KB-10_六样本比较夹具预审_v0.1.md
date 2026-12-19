# E-KB-10 六样本比较夹具预审 v0.1

## 0. 状态

- 状态：预审记录；不是可执行比较夹具，不接入回放器。
- 基线分支：`refactor/four-module-architecture`
- 基线提交：`1e042af1b6e7d17d911e01c33aae3985ab7b66ad`
- 输入：`identity_resolution_paired_cases_v0.5.json`、`identity_resolution_adversarial_lifecycle_v0.5.json`、`E-KB-10_通用逐维比较契约实施规格_v0.1.md`
- 所有 `fixture_oracle` 仅表示合成夹具作者预设，不是现场证据、生产 KB 证据或独立语义审查。

本轮先审查六个样本是否具备填写逐维比较声明的依据。发现原样本的部分预期结果与新规格门槛不一致，因此不把旧 `expected` 直接搬入新夹具。

## 1. 六样本预审结论

| 样本 | 原样本主张 | 当前预审处置 | 主要缺口 |
|---|---|---|---|
| P01 | 同一因果命题、不同术语 | `blocked_unknown` / comparison unresolved | 候选主体是“继电器线圈”，对照主体是“继电器线圈端电压”；旧证据只写“作用对象相同”，没有说明 component 与 state-variable 的主体角色关系，也没有结构/定义来源支撑该关系。不能仅凭文字相似或 oracle 结论 map_existing。 |
| P02 | 同一结果、不同上游致因 | `blocked_unknown` / related_or_composable pending | 候选必要过程是串联接点接触电阻升高；对照必要过程是上游电源输出瞬降。定义存在差异，但两者处于同一供电链路，可能是不同可独立机理，也可能构成上游—下游/可组合关系。旧样本没有 identity_boundary_resolution，不能直接 create_new。 |
| P03 | 同一机理、不同证据轴 | 暂定 `map_existing`，须由逐维声明复核 | 核心过程、结果边界和反事实方向可对应；候选与对照的 falsifiable_axis 不同。旧样本提供 observation-axis mapping，且声明其仅为观察轴。新夹具仍须逐维绑定两端定义版本，不能只引用旧等价证据。 |
| N05 | 补全原先隐含的工况前提 | `blocked_unknown` / operating_preconditions unresolved | 旧样本声称新增内容是隐含前提，但没有给出可定位的蕴含路径（原定义字段/语句 → 目标条件 → 支持依据）。缺少路径时不得把必要条件新增自动当成 refinement，也不得沿用旧 map_existing。 |
| P08 | 补全传动间隙换向冲击的成立前提 | `blocked_unknown` / operating_preconditions unresolved | paired v0.5 当前 expected 为 map_existing，但只用“补充内容仅显式化原命题隐含前提”的自由文本说明，没有显式蕴含路径。按新规格必须先 unresolved；这不是断言它一定是新机理，而是现有数据不足以证明原前提已蕴含。 |
| P11 | 不同词汇、同一结构过程 | `blocked_unknown` / causal_subject unresolved | “过滤器”与“滤网”结构位置等价是旧 oracle 断言；当前样本未提供可定位的设备结构/物料/拓扑来源。缺结构来源不得自动合并术语。 |

## 2. 必须先处理的旧样本冲突

### 2.1 P08 的旧 expected 不可直接继承

paired v0.5 的 P08 将身份结果预设为 `map_existing`，但新规格要求 `explicit_entailment` 必须有可定位蕴含路径。当前样本只有自然语言结论，没有路径字段。因此新比较夹具应把 P08 标为 unresolved，除非补齐路径；不能为了保持旧测试预期而降低新契约门槛。

### 2.2 N05 与 P08 不能混成一个样本

两者都涉及成立前提显式化，但来源对象和 revision 不同。N05 位于 adversarial lifecycle v0.5，P08 位于 paired cases v0.5。不得共用 claim revision、mechanism revision、证据 ID 或比较 ID。两者分别建立比较对象。

### 2.3 P02 的差异不等于身份边界已解决

“候选与对照必要过程不同”支持继续审查差异，但不能跳过 upstream/downstream 或 composable 关系判定。只有两端各自的必要因果命题、成立条件和反事实边界均可独立界定，并有依据支持，才可把关系升级为 distinct_mechanism_candidate。

## 3. 比较夹具建立前的最小数据修订要求

1. 每个样本明确提取 candidate 六字段投影与 compared identity 六字段投影，不从 claim 文本或证据 statement 推测补齐。
2. 每个投影绑定不可变 revision ID；同 revision ID 不得在夹具内映射不同六字段定义。
3. 每一对比较建立唯一 comparison_id，并登记六个维度，缺项/重复项均不接受。
4. 每个维度的 supporting evidence 必须绑定同一 candidate revision 与同一 mechanism definition revision；`fixture_oracle` 必须继续明确标注合成来源。
5. P01 必须补主体角色与关系说明；没有可靠来源时保持 unresolved。
6. P02 必须先给出关系类型与 identity_boundary_resolution；未解决时保持 related_or_composable/unresolved。
7. P03 必须明确 observation-axis mapping 只解释测量轴映射，不作为 create_new 证据。
8. N05、P08 必须补可定位的 explicit entailment path；补不出就保持 unresolved。
9. P11 必须补结构来源定位；补不出就保持 unresolved。
10. 计算两端六字段投影的 canonical JSON SHA-256 摘要后，再生成正式 pilot JSON；不接受手填/猜测摘要。

## 4. 本轮结论与下一道门槛

当前六样本中，P03 是唯一已有材料足以进入“暂定等价比较”草案的样本；其余五个样本至少存在一个尚未解决的身份边界或蕴含路径缺口。此结论是对现有夹具资料充分性的审查，不是物理机理裁决。

下一步应先补齐 P01/P02/N05/P08/P11 的比较依据，或明确将其保留为 unresolved 样本；随后再建立带 revision 绑定、逐维声明和可重算摘要的独立 pilot JSON。此阶段不修改 validator、不修改正式 L0/L1、不进行正式候选状态更新。
