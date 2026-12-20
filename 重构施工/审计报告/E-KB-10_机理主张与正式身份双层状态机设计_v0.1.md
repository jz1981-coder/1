# E-KB-10｜机理主张与正式身份双层状态机设计 v0.1

## 1. 目的与边界

承接：
- `E-KB-10_机理身份资格契约审查_v0.1.md`
- `E-KB-10_关系未知状态语义裁决准备_v0.1.md`

本稿设计从临时机理主张到正式 mechanism_id 的生命周期，并明确其与关系待核记录、registration 三键、split/merge 和候选视图的边界。

本轮只做语义与状态机设计：
- 不修改生产 L0/L1；
- 不修改 runtime_trace.py、测试或 CI；
- 不批准 D1-A/D1-B；
- 不创建真实案件身份；
- 不把本稿建议视为现行规则。

基线分支：`refactor/four-module-architecture`  
设计基线 HEAD：`8e27c7a8c2fd9794b2ddf9fd45bd1275600f24fe`

## 2. 首要设计结论：必须分成两个状态机

不能用一个 `claim_status` 同时表达“机理主张本身是否成立得足以定义”与“它是否有资格获得一个新的正式身份”。

建议拆成两个正交阶段：

1. **Claim qualification（主张资格）**：这条因果主张是否定义清楚、证据适用、可检验、可证伪？
2. **Identity resolution（身份解析）**：该合格主张与已有正式机理身份的关系是等价、独立，还是未知？

原因：
- 一条主张可能足够清楚、可检验，但与既有身份是否重复仍未知；
- 一条主张可能与现有身份明显不同，但自身因果定义仍不完整；
- “主张合格”不等于“必须创建新 mechanism_id”；
- “未证明与旧身份等价”不等于“已证明独立，可以新建身份”。

**因此，正式 mechanism_id 创建必须同时通过主张资格门和身份解析门。**

## 3. 对象与身份键

### 3.1 Observation

独立记录观察事实。一个 observation 可被多个 evidence axis / claim 引用；观察数量不决定机理身份数量。

### 3.2 Evidence axis

记录判读目标、支持观察、反向观察、适用范围和证伪条件。一个 claim 可关联多个证据轴；证据轴数量不决定身份数量。

### 3.3 Mechanism claim

临时因果主张对象：
- `mechanism_claim_id`：主张稳定标识；
- `claim_revision_id`：主张内容的不可变版本标识；
- `causal_claim`、`preconditions`、`causal_path_or_boundary`；
- `predicted_observations`、`falsification_conditions`；
- `evidence_axis_ids`；
- `qualification_decision_ref`；
- `identity_resolution_ref`。

Claim ID 不等于 mechanism_id。主张修订不得原地覆盖旧版本。

### 3.4 正式机理身份与本案登记

沿用既有身份体系：
- `mechanism_id`：稳定的机理定义身份；
- `registration_id`：该机理在本案中的登记实例；
- `revision_id`：沿用现有系统定义的不可变版本键；
- `row_no`：仅展示位置。

本稿不擅自改变现有 revision_id 的归属规则；后续实现前须确认它绑定的是 registration revision 还是机制定义 revision，避免与新增 claim_revision_id 冲突。

## 4. 状态机 A：Claim qualification

建议状态：

| 状态 | 含义 | 是否可提交身份解析 |
|---|---|---|
| `draft` | 主张草拟中，字段可能不完整 | 否 |
| `submitted` | 已提交资格审查 | 否，等待审查事件 |
| `under_review` | 正在核验因果定义与证据适用性 | 否 |
| `needs_evidence` | 主张可理解，但关键前提/证据/区分条件不足 | 否 |
| `qualified` | 主张定义达到可检验、可证伪、证据适用的门槛 | 是 |
| `rejected` | 当前版本的因果主张被明确反证或逻辑上不成立 | 否 |
| `withdrawn` | 提出者撤回，需记录原因 | 否 |
| `superseded` | 被后续 claim revision 或新 claim 替代 | 否 |

### 4.1 允许的主要转换

- draft → submitted
- submitted → under_review
- under_review → qualified
- under_review → needs_evidence
- under_review → rejected
- needs_evidence → submitted（补充证据后重新审查，生成新审查记录）
- draft/submitted/needs_evidence → withdrawn
- 任何非终态旧版本 → superseded（必须指向替代版本/主张）

不允许：
- draft → qualified（跳过审查）；
- needs_evidence → qualified（没有新审查记录）；
- rejected → qualified（原地翻转；必须创建新 claim revision 或新 claim 并重新审查）；
- superseded → 任意活动状态；
- withdrawn → 任意活动状态。

### 4.2 资格审查至少回答

1. 因果主张是否明确，而非现象改写？
2. 成立前提是否可说明？
3. 因果路径或边界是否足以区分主张范围？
4. 预测观察是否可检查？
5. 反证条件是否明确？
6. 支持与反向证据是否正确适用于该主张？
7. 是否将 observation/evidence axis/chain_id/字段差异误作独立机理？
8. 是否明确记录关键未知与适用范围？

资格审查不是“已经证明现场真因”。`qualified` 仅表示该主张达到进入身份解析的定义与证据门槛，不代表 registration 已成立或机理已被现场证实。

## 5. 状态机 B：Identity resolution

只有 claim qualification=`qualified` 才能进入身份解析。

建议状态：

| 状态 | 含义 | 是否可创建新 mechanism_id |
|---|---|---|
| `not_started` | 尚未进行身份比对 | 否 |
| `under_review` | 正在与已有正式身份/合格主张比对 | 否 |
| `blocked_unknown` | 与一个或多个既有主张的关系未知，无法判定新身份资格 | 否 |
| `map_existing` | 证明与某个既有 mechanism_id 定义等价 | 不创建新 ID；映射既有 ID |
| `create_new` | 已证明与相关既有身份独立，且自身满足独立身份资格 | 允许创建一个新 ID |
| `closed_no_identity` | 主张不再寻求正式身份，或已被撤回/替代 | 否 |

### 5.1 身份解析的三个核心结果

- **Equivalent**：主张与既有机理定义等价，映射到既有 mechanism_id；不得因名称、来源、表达不同重复建号。
- **Distinct**：具有不同因果主张及足够独立的成立条件/判读轴/反事实区分，允许创建新的 mechanism_id。
- **Unknown**：独立性与等价性均未得到证明，保持 `blocked_unknown`；不得创建新 ID，也不得强制映射旧 ID。

身份解析结论必须注明比对范围与被比较的既有身份集合。仅仅“没有找到相似身份”不能自动等同于已证明 distinct；必须记录实际比较范围、检索/审查覆盖及独立性论据。

### 5.2 多个既有身份的情况

如果 claim 与身份 A 等价，但与身份 B 的关系未知：
- 可以记录与 A 的等价映射候选；
- 不得忽略 B 的冲突或未知关系；
- 是否允许映射 A，需确认 B 是否属于同一身份定义域、是否构成身份冲突；
- 若冲突会影响身份唯一性，则整体保持 blocked_unknown，不能选择性跳过不利比较。

如果 claim 与多个既有身份均等价：
- 不能直接把它映射到任意一个；
- 需要先处理既有身份之间的等价冲突/merge资格；
- canonical 选择必须服从现有 merge 规则，不能由 claim 解析顺手决定。

## 6. 双层状态的组合规则

| Claim qualification | Identity resolution | 允许动作 |
|---|---|---|
| draft/submitted/under_review | not_started | 仅整理/审查主张 |
| needs_evidence | not_started | 补证，不得登记正式机理 |
| rejected/withdrawn/superseded | closed_no_identity | 保留历史，不得创建身份 |
| qualified | under_review | 进行身份解析 |
| qualified | blocked_unknown | 保留合格 claim 与关系待核；不得新建/合并正式身份 |
| qualified | map_existing | 绑定既有 mechanism_id；再按本案条件决定是否创建 registration |
| qualified | create_new | 创建新的 mechanism_id；之后才允许创建 registration |

特别说明：
- `qualified + blocked_unknown` 是合法且重要的中间态，不是失败或异常。
- 该状态不能进入正式候选机理行，不能计入正式机理数量、Σ或分数。
- 但 claim、观察、证据轴与待核关系记录必须可审计、可继续补证。
- 不能因为暂时不能进入正式候选表，就丢弃该主张或观察。

## 7. 正式身份生成与 registration 的先后

建议顺序：

1. 创建 observation / evidence axis；
2. 创建 mechanism claim；
3. 完成 claim qualification；
4. 完成 identity resolution；
5. 若结果为 create_new，创建 mechanism_id；
6. 在本案中正式登记时创建 registration_id；
7. 按现有规则建立 revision_id 和状态版本；
8. 满足候选视图条件后，才可进入 candidate view snapshot。

若结果为 map_existing：
- 不创建新 mechanism_id；
- 若该机理在当前案件尚无 registration，按既有规则创建本案 registration；
- 若已有 registration，按现有登记与修订规则处理，不得重复登记同一案件同一机理。

Claim qualification 与 identity resolution 不应直接替代 registration 的证据状态。身份获得资格不等于现场机理成立，registration 仍需独立接受证据更新、状态迁移与终态结算。

## 8. split / merge 与双层状态机

### 8.1 Split

Split 是正式身份谱系事件，不是 claim 关系未知的默认出口。

允许前提建议：
- 有新证据或重新分析，支持原身份定义中包含两个可区分的因果机理；
- 子 claim 分别通过 claim qualification；
- 子 claim 之间及其与其他现有身份的 identity resolution 支持 distinct；
- 明确父身份与子身份的谱系；
- 子身份创建后，按现有规则分别创建/迁移 registration；
- 不自动复制父项旧分数、旧证据结算或终态。

Split 后：
- 父 mechanism_id 保留历史；
- 子 mechanism_id 新建；
- 旧 registration 不被静默覆盖；
- 证据适用性必须逐项复核。

### 8.2 Merge

Merge 是正式身份等价处理，不是展示压缩。

允许前提建议：
- 两个既有 mechanism_id 的定义被证明等价；
- 证据适用性逐项复核；
- canonical 选择依据明确；
- alias 映射与历史谱系完整；
- registration 状态与证据结算不因身份合并而被自动合并或覆盖。

Merge 不得由以下理由触发：
- 关系未知；
- 尚未证明独立；
- 同一 chain_id；
- 同一设备/时间窗/厂区/周报；
- 展示行容量或视觉简化。

## 9. 与“关系待核记录”的联动

关系记录继续使用正交维度：
- relation_question；
- determination；
- record_lifecycle。

关系记录可以约束 identity resolution，但不直接触发身份动作。

例如：
- `independent_causes = undetermined/open` 可使身份解析保持 blocked_unknown；
- `same_mechanism_definition = affirmed/resolved` 可作为 map_existing 的支持依据，但仍需完成资格审查和适用范围核验；
- `same_mechanism_definition = denied/resolved` 可支持 distinct 论证的一部分，但“非等价”不自动证明独立因果身份，仍需正向独立性证据。

## 10. 引擎、回放器、刀、账本、L1 的职责

- **引擎**：创建并维护 claim、资格审查、身份解析、正式 mechanism_id 和 registration；对正式诊断状态负责。
- **回放器**：校验状态转换、事件顺序、必需字段、引用完整性、禁止跳步、身份创建门槛、split/merge 前置条件与历史不可覆盖。回放器不判断现场物理机理真假。
- **刀**：提出候选因果解释、证据需求、反事实区分计划；不得直接创建正式 mechanism_id 或更改正式身份解析状态。
- **刀账本**：记录实际执行、条件、观察和偏差；不更新 claim 资格或正式身份状态。
- **L1**：提供结构知识、机理、判据与案例；不直接生成本案正式身份。

## 11. 回放器未来必须覆盖的关键反例

| 编号 | 输入/事件序列 | 预期 |
|---|---|---|
| Q1 | 多 observation → 一个 claim → 多 evidence axis | 不因观察/轴数量创建多个身份 |
| Q2 | claim 未通过 qualification，直接 identity resolution | 拒绝 |
| Q3 | qualified claim + identity relation unknown | blocked_unknown，不建新 ID |
| Q4 | qualified claim + 等价证据 | map_existing，不重复建号 |
| Q5 | qualified claim + 正向独立性证据 | create_new，之后才能 registration |
| Q6 | 同 chain_id 但两个独立致因 claim | 不强制合并 |
| Q7 | 只有“不等价”证据，没有正向独立性证据 | 不允许直接 create_new |
| Q8 | needs_evidence 后补证 | 新审查记录后才可 qualified |
| Q9 | rejected claim 原地翻转 qualified | 拒绝；须新 revision/claim 和新审查 |
| Q10 | draft/blocked_unknown claim 进入候选视图 | 拒绝 |
| Q11 | claim 与多个既有身份冲突 | 不得选择性忽略未知关系 |
| Q12 | split/merge 缺资格审查或关系依据 | 拒绝 |
| Q13 | split 后父身份旧证据/分数被自动复制到子身份 | 拒绝 |
| Q14 | merge 后 alias 与 canonical 同时活跃计数 | 拒绝 |

## 12. T01、T05、T06 的一致性回归

### T01/F1

- E2/E3 保留为不同 observation；
- 不把它们直接提升为两个独立 claim；
- M-SAMPLE 作为一个待核因果主张接受资格审查；
- E2/E3 的直接因果联系和共同底层过程分别保持 unknown；
- M-TIME 与 M-SAMPLE 分别依据自身因果主张与判读轴进行资格审查；
- 不得以 E2/E3 关系未知为由，抹掉 M-TIME/M-SAMPLE 已有的独立判读维度。

### T05/N4、T06/N5

- 一个机理产生多个表象时，可建立多个 observation/evidence axis；
- 不因表象数量增加 mechanism_id；
- 内部精确部件未知不等于机理主张完全不可定义；
- 但若因果主张边界仍不足，则 claim 应 needs_evidence，而不是伪装为 qualified。

## 13. 风险与尚未裁决事项

1. 现有 `revision_id` 的归属语义必须先核清，不能与新增 `claim_revision_id` 混用。
2. “正向独立性证据”的最低充分条件仍需通过成对样本定义，不能只用文字口号。
3. 对大型 KB 的身份比对覆盖如何留痕，需避免“未检索到相似项”被误作 distinct。
4. claim qualification 是否允许多个引擎审查角色/审查轮次，及冲突意见如何处理，尚未设计。
5. 一个 claim 能否映射多个 mechanism_id，原则上应禁止；若主张本身复合，应先拆成多个 claim，再分别审查。
6. mechanism_id 定义是否跨案件全局复用，仍须服从既有系统设计，不在本稿擅自扩大。
7. relation record 与 claim revision 绑定后，claim 修订是否自动使旧关系记录 superseded，需在事件契约中明确。

## 14. 本轮建议裁决项

**S1｜双门机制**  
批准 claim qualification 与 identity resolution 分离；两门都通过才可创建新 mechanism_id。

**S2｜合格但关系未知**  
批准 `qualified + blocked_unknown` 作为合法中间态；保留主张但不生成正式身份、不进入候选计数/结算。

**S3｜身份解析三结果**  
批准 equivalent → map_existing；distinct → create_new；unknown → blocked_unknown。非等价不自动等于独立。

**S4｜先身份后登记**  
批准 mechanism_id 生成后，才创建本案 registration；候选视图只接收正式有效 registration。

**S5｜split/merge 门槛**  
批准 split/merge 必须由新资格审查与关系依据支持，不能由 unknown、chain_id 或展示需要触发。

## 15. 当前结论

建议采用**主张资格与身份解析双门状态机**，而不是单一状态字段或“资格通过即创建 mechanism_id”的简单流程。

最重要的保护是：

- 主张本身清楚，不代表它一定是一个新身份；
- 与旧身份不等价，不代表已经证明独立；
- 关系未知时保留合格 claim，但不生成新的正式身份；
- 正式身份生成后，registration 和候选状态仍需独立管理；
- 回放器校验流程与事件约束，不代替引擎做物理语义裁判。

本稿待裁决；未批准前不施工代码或修改生产 L0/L1。
