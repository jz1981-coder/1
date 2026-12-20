# E-KB-10｜C1–C5现行规则对照审查与语义裁决准备 v0.1

## 1. 审查范围与基线

本轮对照读取：
- `2-L0_v2.45AF_固有分岔与结算对账.txt`，身份键定义段（GitHub文件行 337–348，正文对应段首句“〔四模块重构·机理身份生命周期归引擎·身份键分层补全〕”）；
- `3-L1_v2.44_AF同步注.txt`；
- `4-引擎使用说明书_v32_AF同步.txt`；
- E-KB-10双层状态机反例审查与事件契约设计准备 v0.1；
- E-KB-10机理主张与正式身份双层状态机设计 v0.1。

分支：`refactor/four-module-architecture`  
审查基线 HEAD：`7f1442ea98c45f7393a03409dd0a3e4857c7dc0b`

本轮只做现行规则对照和语义裁决准备，不修改 L0/L1、说明书、回放器代码、测试或 CI。

## 2. 核心核验结果

### 2.1 revision_id 的归属已经明确

L0身份键分层补全段明确规定：

- `mechanism_id`：机理定义身份；
- `registration_id`：本案登记实例身份；
- `revision_id`：登记实例的不可变版本身份；
- `row_no`：当轮显示位置，不是身份键。

其中 revision_id 的变化触发条件包括判读轴、成立前提、证据适用性、状态或关键内容变化；必须保留变更依据，不得静默覆盖旧版本。

因此：
- 不应把 `claim_revision_id` 塞进或复用现有 `revision_id`；
- `claim_revision_id` 应属于临时机制主张对象，表达主张文本/因果边界版本；
- `revision_id` 继续属于正式本案 registration 的不可变版本；
- claim revision 变化不自动等于 registration revision 变化；只有当正式登记实例的判读轴、成立前提、证据适用性、状态或关键内容发生相应变化时，才按 L0 规则生成新的 registration revision。

**结论：C4 的对象分离有现行规则直接依据，可保留；但新增 claim_revision_id 的具体格式、唯一性域和事件引用规范仍需设计。**

### 2.2 mechanism_id 的跨案件语义：定义身份稳定，全球注册治理未写全

L0规定 mechanism_id 标识独立因果主张、成立前提和可证伪判读轴；同一机理命题跨轮复核、状态变化或同案重新登记时保持不变。它不是某次故障事件、某台设备实物序号或本案行号。

L0又规定 registration_id 是“本案登记实例身份”，每一条机理进入某一案件搜索空间时由引擎新建，案件内唯一且不可复用。

由此可确定：
- mechanism_id 的语义层级高于单次故障事件和本案 registration；
- 同一物理机理在同案死亡后重新登记，应沿用 mechanism_id、创建新 registration_id；
- mechanism_id 不是 registration_id 的别名，也不能按案件行号生成。

但现有文本**没有完整定义跨案件全局身份注册表的治理机制**，例如：
- 新案件如何查重已有 mechanism_id；
- 哪个资产/索引是跨案身份目录的唯一真源；
- 并发新建时如何避免两个案件对同一机理重复创建不同 mechanism_id；
- 不同设备型号/结构域之间的身份命名空间和等价边界如何治理。

L1没有补充 mechanism_id / registration_id / revision_id 的对象定义；说明书只要求状态包携带稳定 mechanism_id 和相关身份关系，没有另立跨案注册机制。

**结论：不能简单裁决为“机制ID已经明确全局复用”。现行语义支持稳定机理定义身份，但跨案件唯一性治理尚未被完整规定。** 新事件契约必须把“跨案身份检索覆盖/并发唯一性”列为显式缺口，不得声称已经具备全球唯一性保证。

### 2.3 registration_id 的创建边界

L0已经明确：
- 每一条机理进入某一案件搜索空间时，由引擎新建 registration_id；
- registration_id 在案件内唯一且不可复用；
- 同一 mechanism_id 在同案死亡后重新登记，必须创建新 registration_id；
- 旧登记实例保留终态，新实例不继承旧分数、席位或生死状态；
- 证据、动作必须绑定执行时三键快照；
- 迟到回报先归属执行时快照，再由引擎独立判断对当前 revision 的适用性。

这支持“正式身份解析”和“本案登记”分开处理。但有一个边界还需精确定义：同一案件中，同一 mechanism_id 已有活动 registration 时，claim 再次映射到该身份，应引用既有活动 registration，而不是重复创建；若旧 registration 已终态，则按 L0 规则创建新 registration。

**结论：C5 的“映射身份不自动新建 registration”正确；登记步骤应先查本案同一 mechanism_id 的活动 registration，再决定复用引用还是按重新登记规则创建新实例。** 此查找/幂等规则需要在事件契约中明确。

## 3. C1–C5逐项对照

### C1｜主张定义资格与本案真实性分离

现行 L0 已把机理定义身份、registration状态、证据适用性和机理结算状态分层；并要求证据对具体判读轴和触发窗适用，方向排除不能连坐未覆盖机理。

但 L0尚未定义独立的 `mechanism_claim` 对象，也没有 `claim_admissibility` 状态机。因此 C1 是对现有分层原则的进一步形式化，不是已经存在的生产对象。

建议语义：
- admissibility 只判断因果主张是否足够明确、边界充分、可检验、可证伪；
- case evidence assessment 判断本案证据支持、反对、混合或不足；
- admissible 不代表真实、不代表本案成立、不代表正式登记；
- 现场反证不能把一个定义充分的 claim 改写成“定义不合格”；应在本案证据评价/registration结算层处理。

**裁决准备：C1可原则保留，但必须注明是新增的临时主张治理层，不能宣称是现行L0已有状态机。**

### C2｜create_new 的正向独立性门槛与身份比对覆盖

现行 L0 对身份定义已有正向语义：独立因果主张、成立前提、可证伪判读轴；实质改变才不得沿用旧 ID。合并则要求证明同一物理因果命题、成立前提与判读轴等价，名称相似、同一部件、同一方向或共同症状不构成合并依据。拆分要求子命题可独立证伪。

这为正向区分提供了基础，但未规定新 claim 与整个相关身份域比较时的覆盖证明字段。

必须区分：
1. **已比较且有正向差异依据**：因果路径/成立条件/可证伪预言等实质不同，可支持 distinct；
2. **只检索零命中**：只能说明该检索路径未返回结果；
3. **比较范围不完整或召回覆盖未知**：不能支持“全域独立”。

建议 create_new 至少记录：
- 比较范围及身份目录/KB版本；
- 实际比较的身份集合；
- 未比较/排除对象及理由；
- 检索路径、规范化/同义归并方式；
- 正向独立性证据；
- 未覆盖范围与结论限制；
- 是否存在足以改变身份结论的 unresolved relation。

**裁决准备：C2可保留为新身份创建的加强门槛；但覆盖证明必须诚实限定到可核验的比较范围，不得把“全局完整覆盖”当作默认事实。**

### C3｜blocked_unknown 的防滞留机制

现行 L0承认未覆盖属性保持未决，关系未知准备稿也将 unknown 作为独立待核关系；但现有身份生命周期条文没有定义 claim-level blocked_unknown 的责任人、触发事件和复审记录。

建议每条 blocked_unknown 至少包含：
- 阻塞的关系问题和具体端点版本；
- 缺少的区分证据/未覆盖身份；
- 哪类新证据、身份目录更新或范围变化会触发重审；
- 触发事件引用和下一次复审责任；
- 当前是否仍处于本案活动范围；
- 最近一次审查事件与结论限制。

不建议凭空设固定天数或轮次数。若没有正式治理时限，就明确“无自动超时转态”；可由新证据、知识目录版本变化、相关身份新增、claim revision变化或人工复核请求触发重新评估。

**裁决准备：C3可保留，但必须将“防永久滞留”落实为可触发的复审机制，而不是强行给 unknown 设置自动期限。**

### C4｜claim_revision_id 与 revision_id 分离

L0已明确 revision_id 属于 registration。它不应被扩展解释为 claim 的版本键。

建议：
- `mechanism_claim_id`：临时主张稳定标识；
- `claim_revision_id`：该主张内容的不可变版本；
- `mechanism_id`：正式机理定义身份；
- `registration_id`：本案登记实例；
- `revision_id`：本案登记实例的不可变版本。

关系判断、资格审查和身份解析决策都必须绑定具体 claim_revision_id。新 claim revision 不自动继承旧版 qualification、identity resolution 或 relation determination；必须按变更范围重新评估。

**裁决准备：C4可以明确通过对象分离原则；实现前仍需确定 claim_revision_id 的唯一性域、父子修订关系和事件幂等键。**

### C5｜身份映射与本案登记分离

现行 L0明确 registration 是机理进入本案搜索空间的登记实例；正式身份与本案状态分开。故 claim 映射到既有 mechanism_id，不等于必须创建新 mechanism_id，也不应自动创建新的活动 registration。

建议登记决策：
1. identity resolution 得出 map_existing；
2. 查询本案是否已有该 mechanism_id 的活动 registration；
3. 若有，引用既有 registration，不重复建号；
4. 若无且该机理进入本案搜索空间，按 L0 创建新的 registration_id；
5. 若同一 mechanism_id 的旧 registration 已终态，按 L0 创建新 registration_id，旧实例保留终态；
6. 证据适用性、分数和状态不得从旧 registration 自动继承。

对于 create_new：
1. 先按资格与身份解析门槛创建 mechanism_id；
2. 只有机理进入本案搜索空间时再创建 registration_id；
3. registration 与候选视图仍服从 L0 既有规则。

**裁决准备：C5原则可保留；需要补上本案活动 registration 查重/幂等规则。**

## 4. 对现行文本的冲突与空白清单

| 项目 | 现状 | 处理 |
|---|---|---|
| revision_id归属 | L0明确为registration版本 | 保持，不改义 |
| claim_revision_id | L0未定义 | 新增临时claim对象专属键 |
| mechanism_id跨案身份目录 | 稳定定义身份已写；全局目录治理不完整 | 不得宣称全局唯一已实现 |
| registration_id | 本案实例、案件内唯一且不可复用 | 保持 |
| 同案活动registration重复映射 | 幂等查重规则未写细 | 事件契约补充 |
| claim资格与现场真实性 | 现有分层原则可支持，claim状态机未定义 | 作为新增治理层设计 |
| KB身份比较覆盖 | 有知识/结构检索规则，但缺少身份比较覆盖回执 | 增加范围与限制字段 |
| blocked_unknown复审 | 未规定具体触发责任 | 增加触发事件与复审责任，不设臆造超时 |
| 回放器 | 现有53项测试未覆盖新claim事件 | 语义裁决后再施工 |

## 5. 建议的下一版事件链（仅语义顺序）

1. `mechanism_claim_created`
2. `mechanism_claim_revision_created`（如有修订）
3. `claim_admissibility_reviewed`
4. `claim_evidence_assessed`（本案证据评价，独立于admissibility）
5. `identity_resolution_started`（绑定comparison_scope与KB/身份目录版本）
6. `identity_relation_recorded`（逐个记录等价/独立/未知关系及端点版本）
7. `identity_resolution_decided`（绑定比较覆盖、正向依据、未覆盖范围）
8. `mechanism_identity_created_from_claim` 或 `mechanism_claim_mapped_to_identity`
9. `case_registration_reused` 或 `registration_created_from_identity`
10. 后续正式registration状态变化仍沿用现行事件及revision规则。

若新证据、KB身份目录更新或claim revision变化影响原判断，追加 `identity_resolution_reopened`，不得覆盖旧决定。

以上事件名仍为设计建议，不是当前回放器白名单。

## 6. 本轮建议裁决摘要

- **C1：原则通过准备**——定义资格与本案真实性分离；admissible不等于成立。
- **C2：原则通过准备，覆盖机制待细化**——create_new必须有正向独立性依据和有边界的身份比较覆盖记录。
- **C3：原则通过准备，触发责任待细化**——unknown保留，事件触发复审，不自动超时转态。
- **C4：对象分离通过**——claim_revision_id与registration revision_id分开；后者保持L0现义。
- **C5：原则通过准备，幂等规则待细化**——身份映射不自动新建registration；先查本案活动实例，终态重登按L0创建新实例。

“通过准备”仅表示与现有L0原则不冲突、可进入正式裁决，不表示用户已批准，也不表示生产规则已修改。

## 7. 下一步施工前置条件

进入回放器施工前，还需完成：

1. 明确 mechanism_id 跨案件身份目录的真实边界：是否有共享KB/身份登记表作为唯一真源；若没有，身份解析只能声明比较了哪些可见身份，不得宣称全局查重。
2. 给出 create_new 与 map_existing 的成对正反样本，覆盖同义表达、结构同构、成立条件差异、单纯观察差异、不同证据轴但同一机理等情况。
3. 明确同案活动 registration 的唯一性约束和事件幂等键。
4. 明确 blocked_unknown 的重审触发事件类型和责任归属。
5. 将claim对象事件与现有 registration/mechanism 事件建立映射表，避免回放器重复实现或冲突。

完成这些前置项后，才将事件契约转成回放器正反例；本轮不改代码或CI。

## 8. 最终结论

现行 L0 已经给出了稳定机理身份、本案登记实例和登记版本三者的明确分层。尤其 `revision_id` 已明确属于 registration，不存在把它解释成 claim revision 的空间。

双层状态机可以在不破坏现有三键的前提下继续设计，但需要在其前面增加临时 claim 版本层，并把本案证据评价与主张定义资格分开。真正尚未解决的重点不是三键定义，而是跨案件身份目录的覆盖治理、blocked_unknown复审触发、同案registration幂等，以及新身份创建的正向独立性证明。

本报告为审查与裁决准备稿，不是生产规范；未批准前不修改 L0/L1、说明书或回放器。
