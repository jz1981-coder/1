# E-KB-10｜D1–D7 正式裁决与实施规格 v1.1

- 仓库：jz1981-coder/1
- 分支：refactor/four-module-architecture
- 裁决基线：146046765dd63d9baf545a401b740b80aca38fb7
- 对照 L0：2-L0_v2.45AF_固有分岔与结算对账.txt（文件头 v2.44_L0；分支施工副本）
- 对照 L0 blob：835173790db0417cd397e6aad94d65824ef89238
- 对照状态包：重构施工/引擎状态包与事件接口_v0.1.md
- 对照回放器：重构施工/可执行反例回放/runtime_trace.py
- 本文性质：**本次重构的 D1–D7 统一裁决与实施规格**。用户已指令一次性完成剩余事项；因此本文将前版建议转为本分支施工决定。本文不是已合并的生产发布件，也不证明手机端运行时已部署。

## 0. 总裁决

本版一次性决定 D1–D7，不再保留五类悬而未决的施工选择：

1. D1：候选行是完整解释假设；多机理同列仅允许通过验证的共同必要 AND 组合。
2. D2：拆分后父 registration 进入 superseded；子机理新建身份并独立进入候选生成，重新形成展示视图。
3. D3：死亡只终结目标 registration；共同必要 AND 候选行有任一必要成员死亡时整条解释假设退出当前视图，幸存机理不连坐。
4. D4：canonical 当前 registration 按“唯一有效实例复用；无有效实例则新建 pending；多个有效实例则阻断”执行。alias registration 永不借用。
5. D5：不设置跨快照永久展示行身份，不建立 row_lineage；每个新快照重新分配 view_row_id，历史以不可变快照链和语义差异追溯。
6. D6：候选行自己的解释假设持有置信分；成员机理分数不参与候选行分数的组合。Σ 唯一累加主候选行分数。
7. D7：每轮重推单独留痕；以排除元数据后的语义视图投影判断是否重建。无变化不建新快照，变化必须建新快照。

这些决定维持 L0 已有的 |C|≤5、绝对置信分累积 0.90、单行置信值上限 1.0、未检验≤0.5、S6 三分支、机理表不进入 |C|/Σ/S6/排名。没有新增 S6 分支，没有将机理表计入候选席位，也没有恢复旧 W/链系数/概率公式。

## 1. D1｜候选展示行的聚合判据

### 1.1 候选行的语义对象

主候选区一行代表一个可完整陈述、可证伪的**本案解释假设**，而不是一个 mechanism_id 的别名，也不是若干机理名称的压缩列表。

- 解释假设说明它如何解释本案症状/现象束及其完整因果路径。
- 机理表成员仍各自保有 mechanism_id、registration_id、revision_id、成立前提、独立判读轴、存活/死刑/疤痕句和状态。
- 展示行不改变成员身份，不改变逐机理证据结算。
- 候选行分数归属于该行完整解释假设，不归属于 view_row_id 的永久身份，也不等于成员分数之和。

### 1.2 允许的成员关系

展示行只有两种合法 composition_type：

**single_mechanism**
- 该行恰有一个当前有效成员。
- 解释假设必须与该成员的因果主张范围一致，不得借展示行文字把另一条机理藏在里面。

**jointly_required**
- 至少两个不同 mechanism_id，且每个成员各有当前有效 registration/revision。
- 成员关系是 AND：对该完整解释假设而言，每个成员都提供不可省略的因果贡献；去掉任一成员，当前完整解释命题就不再成立。
- 必须给出共同解释命题、逐成员因果角色、独立判读轴、必要性依据、可复核的因果连接/依赖关系和覆盖完整症状的依据。
- 各成员仍能被独立证伪、独立更新状态；任何成员的证据不得自动结算其他成员。
- 所有成员必须指向同一个完整解释命题，不能把互相竞争的替代原因塞进同一行。

### 1.3 明确禁止聚合的情形

以下任一情况出现时，不得使用 jointly_required：

1. 两条机理是 OR/替代解释：任一项单独成立即可解释全部症状。
2. 两个条目只是同一机理在不同测点、支路观察位置或影响结果上的表述，没有两个独立因果过程。
3. 只有共同症状、报警码、部件/位置、方向、同一 chain_id、名称相似或 KB 词面相似作为理由。
4. 仅证明上下游、同一设备或物理相关，却没有证明成员在同一个完整解释假设中各自不可省略。
5. 任一成员缺少独立因果角色、独立判读轴、可证伪条件或必要性依据。
6. 成员组合会抹掉 L0 明确要求独立的机理对。

P1（公共 DC 母线按 A/B 两支路测点拆成 M-A/M-B）不具备两条独立机理身份，仍是身份粒度循环；不得作为正向聚合样本。它说明不同观测位置不能自行创造两个 mechanism_id。

chain_id 只作上下游关系索引，不能单独授权聚合。真实因果链可作为 jointly_required 的因果连接依据，但必须逐成员说明必要性；仅有 chain_id 不够。

### 1.4 聚合资格与执行权限

- 引擎必须显式给出 jointly_required 关系及其证据依据；不得由词面相似、嵌入相似度或共同标签自动聚合。
- 正向聚合是一项有实质影响的引擎身份/解释决定，不由回放器替代物理判断。
- 本规格提供一组结构性正例夹具，用于验证该关系的字段与约束；它不是现实设备案例实证，也不声称真实引擎已自动发现合格正样本。
- 无法证明时使用 single_mechanism 逐条呈现；不得为了压入五行而聚合。
- 主候选区仍最多五行；超出可呈现容量时必须保留完整机理表和候选/扩展候补可追溯记录，并标记 candidate_capacity_conflict。该标记是生成/结算完整性阻断，不是 S6 第四分支，也不能被解释为预算耗尽或无可用动作。

## 2. D2｜拆分后的视图和计分

1. 每个可独立证伪的子命题建立新的 mechanism_id、registration_id 和 revision_id。
2. 父 registration 保留完整历史，标记 superseded（已拆分/被替代），不得删除或改写；superseded 不等于 dead，不生成机理死亡证据。
3. 父项证据不自动复制给子项。每条证据必须重新核对物理量、触发窗、作业状态、测点和覆盖范围后，才可能映射到子项。
4. 子项独立进入当前机理空间，再由引擎重新生成候选解释假设。
5. 原候选行不在当前快照中原地变形。若多个子项仍共同构成同一完整解释，必须重新满足 D1 jointly_required 条件；否则分开生成解释行。
6. 所有新候选行按当前完整解释假设重新分配 c₀ 并按本轮有效证据计算当前值；不得复制/拆分父行分数。
7. 父展示快照保留历史；新快照重新分配 view_row_id，不建立行 ID 谱系。

## 3. D3｜死亡后的视图和计分

1. 死亡只作用于目标 registration_id；不永久封死 mechanism_id，也不自动终结同一行其他机理。
2. single_mechanism 行的唯一成员死亡，该行退出当前候选视图。
3. jointly_required 行任一必要成员死亡，完整 AND 解释假设不再成立；整行退出当前候选视图。其余成员保持自身当前状态，不连坐死亡。
4. 幸存成员只有在本轮重新构成一个能够解释完整症状的解释假设，且满足 D1 时，才可进入新的当前展示行；不能仅删去死亡成员并原样保留旧解释行。
5. 全部成员死亡时不生成空的 inactive 候选行；历史由旧快照和机理事件保留。
6. 同一 mechanism_id 重新登记必须创建新 registration_id/new revision，从 pending 开始，不复活旧 registration，不继承旧分数、席位、状态或证据效力。
7. 死亡、拆分或重新登记导致展示内容变化时，按 D7 比较语义投影；变化才创建新快照，当前行重新计分。

## 4. D4｜canonical 当前 registration 选择算法

合并准入条件仍是 L0 原有规则：同一物理因果命题、成立前提和判读轴等价；若仍含不同可独立证伪因果命题，不得合并。

在合法 merge_event 中，canonical_mechanism_id 必须是最终规范身份。canonical_registration_id 按下列算法唯一确定：

**步骤 A：检查 canonical 身份当前实例。**
- 查询该案件内所有 mechanism_id 等于 canonical_mechanism_id 的 registration。
- “有效实例”定义为当前非终态且 revision 与身份三键一致的 registration。
- registration_state 为 dead/superseded 等终态不计为有效实例。

**步骤 B：唯一有效实例复用。**
- 若恰有一个有效实例，canonical_registration_id 必须指向该实例。
- strategy = reuse_unique_active_canonical。
- 不因 alias 源状态/分数而改写 canonical 实例。

**步骤 C：没有有效实例时新建。**
- 若有效实例数为零，不论 canonical 身份此前没有 registration，还是仅有终态历史实例，都必须创建全新的 canonical registration_id 和 revision_id，初始状态 pending。
- strategy = new_pending_canonical。
- 必须给出 registration_reason（first_registration 或 prior_canonical_instance_terminal）；不得复制任何 alias/旧 canonical 的状态、分数或席位。
- 新 registration 必须在 merge_event 前先正式登记，merge_event 引用其 ID。

**步骤 D：多实例冲突阻断。**
- 若有效 canonical registration 数量大于一，merge_event 不得完成。
- 不得选最新、最高分、任一 source 或多数票；不得在回放器中择一。
- 先修复同一 mechanism_id 多个有效登记并存的上游状态，再重新提交 merge_event。

**alias 规则：**
- alias registration 永远不能作为 canonical_registration_id；不得改写 alias 的 mechanism_id 来伪造三键一致。
- alias 的身份、registration、revision、动作和证据历史完整保留；alias 不作为当前活跃成员。
- alias 来源证据只有逐条核验适用性后，才可成为 canonical 当前判读的输入；不复制状态、死亡结论或分数。
- canonical 必须是最终根身份，不得指向已有 alias。多次合并时必须把既有 alias 展平为最终 canonical 的一组映射；禁止循环和多 canonical 分叉。
- 若 canonical 当前 registration 无法确定，合并身份不能进入当前 active 候选视图；不借用 alias。

该算法是本次重构新增的确定性规则，已由本规格裁决，不再留作“方案 A/B”待选。

## 5. D5｜展示行身份和历史

1. view_row_id 是单个候选视图快照内的局部 ID，不是机制身份、候选永久身份或稳定业务 ID。
2. 每次创建新候选视图快照，所有当前展示行都分配全新的 view_row_id；不得跨快照复用旧 ID。
3. 不建立 candidate_id、view_group_id 或 row_lineage 持久化对象。
4. 历史关联仅通过 snapshot_id、previous_snapshot_id、旧快照全文及机理身份事件追溯。
5. 不允许通过展示行谱系迁移成员、证据、分数、状态或动作目标。
6. view_row_id 不参加 D7 的语义变化比较；仅 ID 变化不构成新快照理由。

## 6. D6｜候选行分数与 Σ 的唯一语义

### 6.1 分数所有权

- confidence_value 属于候选行所表达的完整解释假设（candidate_hypothesis），不是 view_row_id 永久身份，也不是 member_mechanism 的分数。
- c₀ 仍按 L0 既有规则逐行生成：本案形态钩子、机理相似度和先验强度；每行有本案专属分配依据。
- 当前置信值仍按 L0 已有证据回填规则更新；候选行必须有自己的完整解释命题、预测和证据适用性说明。
- 机理成员的独立状态/证据结算不改变其余成员状态。成员级评估值如被内部记录，只能服务各自机理，不作为候选行分数的加数。
- 成员读数只有在其同时直接覆盖候选行解释假设的可证伪预测时，才可按 L0 既有回填规则影响该候选行；仅支持某一个成员机理的读数不自动提高整条共同解释假设的分数。
- 候选行分数不得通过求和、平均、最大值、最小值、概率并集/乘积、chain_id 系数或成员数量换算得出。

### 6.2 重建后计分

- 建案轮每个候选解释假设独立分配 c₀。
- 循环轮按当前完整解释假设与本轮全部有效证据重新评估；不得继承历史展示行分数。
- D2 split、D3 death/re-registration、D4 merge 造成成员集合或解释命题变化时，候选行重新生成并重新计分。
- 若解释命题和成员集合未改变，只因重推而产生新评分，D7 语义投影包含分数，因此必须产生新快照。
- 频次先验仍为独立保留席位，不并入候选分数/Σ；机理表不计入 |C|/Σ/S6/排名。

### 6.3 Σ 和 S6

- Σ = 当前主候选区所有候选行 confidence_value 的逐项和，每行只计一次。
- 不论一行有一个还是多个机理成员，均只加该行自己的解释假设分数；不得再加成员分数。
- candidate_count = 主候选行数，必须与实际 rows 数量一致，且 ≤5。
- 每行分数必须为合法数值、0–1、具有本案计算依据。缺分数、重复解释命题、无效成员映射或 D1 组成条件不成立，属于候选生成/结算不合格；不得落 S6 判定。
- 只要每个候选行都具备合法分数，Σ 即可按上述规则唯一复算；不再存在“多成员行天然没有 Σ 算法”的缺口。
- S6 三分支保持原文，不增加第四出口，不把规则缺失等同预算耗尽或无可用动作。

## 7. D7｜每轮重推和视图重建

每次完整诊断状态重推都追加一个 state_re_evaluated 事件，至少含：
- re_evaluation_id、cycle_id；
- diagnostic_state_ref；
- base_snapshot_id（本次比较所基于的最新快照；首轮为 null）；
- evaluation_reason；
- semantic_view_projection；
- evaluation_result（changed/unchanged）。

semantic_view_projection 由当前实际候选 rows 规范化生成，排除：
- snapshot_id、previous_snapshot_id、view_row_id；
- event_id、sequence、occurred_at、生成时间和日志顺序；
- source_state_ref、re_evaluation_id 等纯追溯元数据。

必须纳入：
- row_no/排序；
- explanation_claim、composition_type、成员身份三键/revision/state；
- 每个成员的因果角色、必要性依据和获批组合依据；
- confidence_value、score_owner、score_basis_refs；
- alias/canonical 有效映射；
- display_payload 中的全部实际可见内容。

重建规则：
1. 首个 state_re_evaluated 必须产生根 candidate_view_snapshot_created。
2. semantic_view_projection 与最新快照一致时，evaluation_result=unchanged，不能创建新候选视图快照。
3. semantic_view_projection 与最新快照不一致时，evaluation_result=changed，必须紧随其后创建一个 candidate_view_rebuilt，且其 rows 投影必须与重推投影一致。
4. candidate_view_rebuilt 必须引用最新 previous_snapshot_id，不能分叉历史。
5. 新快照内所有 view_row_id 均重新分配；ID 本身不参与投影比较。
6. 每轮重推与视图是否变化分别留痕；没有新视图快照不等于没有执行重推。
7. 回放器校验的是事件完整性和语义投影一致性，不验证物理机理真伪，也不能代替引擎判断。

## 8. 规范事件字段

### state_re_evaluated（actor=engine）
必填：re_evaluation_id、cycle_id、diagnostic_state_ref、base_snapshot_id、evaluation_reason、semantic_view_projection、evaluation_result。

### candidate_view_snapshot_created / candidate_view_rebuilt（actor=engine）
必填：snapshot_id、previous_snapshot_id、re_evaluation_id、rebuild_reason、source_state_ref、rows、candidate_count、sigma。

### candidate row 必填字段
view_row_id、row_no、row_status、explanation_claim、composition_type、member_registrations、confidence_value、score_owner、score_basis_refs、score_inherited。

single_mechanism 要求恰好一个成员。

jointly_required 另需：
- joint_explanation.joint_relation = AND；
- full_symptom_coverage = true；
- every_member_necessary = true；
- independently_falsifiable = true；
- alternatives_separated = true；
- not_multisite_same_mechanism = true；
- causal_links 非空且每条有 from_mechanism_id、to_mechanism_id、causal_basis_ref；
- 每个成员有 causal_role、necessity_basis_ref、falsification_axis_ref。

### mechanism_merge（actor=engine）
新增必填：canonical_registration_id、canonical_registration_strategy、canonical_registration_reason。策略只允许 reuse_unique_active_canonical 或 new_pending_canonical。原有物理等价、成立前提等价、判读轴等价、证据适用性复核和历史保留字段继续必填。

## 9. 本轮代码实施范围

允许且应实施：
- 状态包 schema 加入 candidate row 解释命题/组合类型/候选分数/Σ 和 state_re_evaluated；
- 回放器检查 D1 结构条件、D4 canonical registration 策略、D5 全新 row ID、D6 row-score Σ、D7 语义投影及重推/快照事件一致性；
- 加入正向 jointly_required 结构夹具、P1 多测点负例、OR 替代原因负例、split/death/re-registration、canonical 复用/新建/多实例阻断、Σ 重算、ID-only no-rebuild 和真实视图变化 rebuild 测试。

不得声称：
- 这些单元测试证明真实设备因果判断；
- 这些测试证明手机端生产引擎已经部署；
- 通过回放器等于通过独立盲测；
- 当前分支的改动已是 main 上的生产规则。

**裁决状态：D1–D7 的设计选择已在本规格内全部确定。实施完成状态以代码、测试和 CI 的实际结果为准；生产发布仍由 PR 合并/部署流程决定。**


## 10. 最终实施验收记录（2026-12-04）

当前分支代码/测试验收基线：`547fd79676e458fe1686b5a8adaebf5e1c579e6f`。最终文档同步后分支 HEAD：`676e64644aa19a9c33c0496d4c1bc44dd9856118`。

GitHub Actions 对最终分支 HEAD 的结果：
- Contract replay：success；run `47244231526`；197 tests，12 skipped（按现有 workflow 对独立依赖测试的安排）。
- E-KB-10 v0.2 mutation tests：success；run `47244231442`；197 tests，0 skipped。

本轮曾有较早提交因一条候选视图历史测试的诊断文本断言不匹配而失败；该断言已修正，最终 HEAD 对应的上述两条 workflow 均为 success。

验收范围仅包括仓库内契约回放和 mutation tests。测试不能证明候选假设的物理因果真实性、手机端词表/钩子实际加载触发、生产诊断引擎部署，或独立盲测通过。PR 仍保持 Draft，尚未合并，因此本规格仍是分支施工规则。
