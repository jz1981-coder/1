# E-KB-10｜双层状态机反例审查与事件契约设计准备 v0.1

## 1. 审查对象与边界

审查对象：
- `E-KB-10_机理主张与正式身份双层状态机设计_v0.1.md`
- `E-KB-10_关系未知状态语义裁决准备_v0.1.md`
- 当前回放器 `runtime_trace.py`、`test_contract_replay.py`、`README.md` 的结构能力边界。

本轮只做语义反例审查与事件契约准备：
- 不修改生产 L0/L1；
- 不修改回放器代码、测试或 CI；
- 不批准 D1-A/D1-B；
- 不创建真实案件身份；
- 不把提案变成现行规则。

基线分支：`refactor/four-module-architecture`  
基线 HEAD：`1bde060821a3825016fa0c5121b88f61ebe27759`

## 2. 总体结论

双层状态机方向成立，但 v0.1 尚不能直接转成代码。审查发现 **3项必须先修正的语义问题、4项必须补足的事件/流程约束**。

最重要的修正：

**Claim qualification 应审查“这是不是一条定义充分、可检验、可证伪的因果主张”，而不是审查“它是否已被当前证据证明为真”。**

否则，主张资格门会与本案机理成立状态、registration证据结算混为一谈。一个定义清楚、可证伪、但当前证据反对它的机理主张，仍然可能是一个合格的待审主张；它应在证据/registration层被降级或否定，而不是因为不符合当前事实就被认定为“主张定义不合格”。

## 3. 必须修正的语义问题

### F1｜Claim qualification 混入了主张真实性判断风险

v0.1 的资格条件包含“证据是否适用”“支持与反向证据是否正确适用于该主张”，状态又包含 rejected。若没有严格限定，容易把两件事混在一起：

- **主张可审查性/定义充分性**：因果定义、前提、边界、预测、证伪条件是否明确；
- **主张在本案是否成立**：当前证据是否支持、反对或尚不能判定该因果主张。

建议拆成：
1. `claim_admissibility`：draft / submitted / under_review / admissible / needs_definition / withdrawn / superseded；
2. `case_evidence_assessment`：supported / contradicted / mixed / insufficient / not_assessed。

其中 admissible 只表示主张可进入身份解析；不代表真实，不代表本案成立，也不代表获得正式 registration。证据评价仍由本案正式诊断状态体系管理。

“rejected”需拆义：
- 定义不成立/逻辑矛盾：可作为 claim admissibility 的拒绝结果；
- 现场证据反证：应记录为 case_evidence_assessment=contradicted，不得把一个定义清楚的主张从身份审查中抹去；
- 与既有身份等价或独立未明：属于 identity resolution，不是 claim rejected。

### F2｜Identity resolution 的 distinct 不能只靠“排除等价”

v0.1 已指出“非等价不等于独立”，但 create_new 的可执行门槛仍需更严格。

至少要同时满足：
1. 新 claim 自身有明确、可区分的因果主张；
2. 与已覆盖的相关既有身份存在正向差异证据；
3. 差异不只是名称、元件标签、观察字段、证据轴或 chain_id 不同；
4. 有不同成立条件、因果路径/作用环节或可区分反事实预言中的实质依据；
5. 相关身份比对覆盖范围足以支持“在已审查范围内未发现等价身份”；
6. 未解决的关键关系不会改变身份创建结论。

如果只证明“不是A”，而B/C/D等相关身份尚未审查，结论仍应 blocked_unknown，不得 create_new。

### F3｜“身份解析完成”必须带比较范围，不可用空泛的全局完成状态

不能声称对整个 KB/全部历史身份完成比较，除非系统确实有可核验的完整索引与覆盖证明。

建议每次 identity resolution decision 都绑定：
- `comparison_scope`：本次应比较的身份域/设备结构域/知识版本；
- `compared_identity_refs`：实际逐项比较的正式身份；
- `excluded_identity_refs` + `exclusion_reason`：为何某些身份不适用；
- `coverage_basis`：比对集合来源、版本、过滤条件、召回策略；
- `unresolved_identity_refs`：仍有未知关系的对象；
- `decision_limitations`：本次结论不能覆盖的范围。

“检索结果为零”只能证明某个检索范围未返回结果，不能证明该身份在知识库中不存在。

## 4. 四项事件/流程约束缺口

### G1｜资格审查和身份解析都必须是可追溯决策，不是仅改状态

每次状态转换应追加一条决策事件，引用：
- 被审查对象及不可变版本；
- 前态、后态；
- 决策主体/模块；
- 判据版本；
- 支持依据与反向依据；
- 未解决事项；
- 时间与事件顺序；
- 如为重审，指向前一决策事件。

禁止原地覆盖历史决定。新证据导致重审，应创建新的审查事件/决策版本。

### G2｜关系记录变化与 claim revision 必须有明确绑定

关系记录应绑定具体端点版本。若 claim revision 发生变化：
- 旧关系判断不得自动继承到新版本；
- 对旧版本的判断仍保留；
- 新版本与其他 claim/identity 的关系应重新评估；
- 可通过 supersedes/reopens 事件建立显式关系。

不能因为 claim 内容改动很小就默认为旧身份解析继续有效。

### G3｜阻塞状态必须有重审触发条件，防止永久滞留

`blocked_unknown` 不是终态，但不能只写“以后有新证据再看”。

每条阻塞至少记录：
- 缺少的区分证据/未覆盖身份；
- 哪类新观察或知识版本变化可解除阻塞；
- 触发责任（引擎在何种事件后重新评估）；
- 是否存在时限/轮次复核策略（若无，不得伪造时限）；
- 当前是否仍在本案活动范围。

未触发重审不等于 unknown 已解决；不能按超时自动 create_new 或 map_existing。

### G4｜Claim 与正式身份之间必须是显式映射关系

建议单独事件记录：
- claim revision；
- resolution decision；
- mapping type（maps_to_existing / creates_new_identity）；
- mechanism_id；
- mapping scope；
- effective time；
- provenance。

必须防止：
- 一个 claim revision 静默映射多个 mechanism_id；
- 一个 claim 只因文本改写就重复建号；
- 多个 claim 被合并到同一身份却没有等价性依据；
- mechanism_id 创建后缺少来源 claim 和资格决策引用。

## 5. 双层状态机修订建议

### 5.1 主张定义资格（Claim admissibility）

建议状态：
- `draft`：尚未提交；
- `submitted`：已提交审查；
- `under_review`：审查中；
- `needs_definition`：因果边界、前提、预测或证伪条件不足；
- `admissible`：定义充分，可进入身份解析；
- `rejected_definition`：定义内部矛盾、不可检验或无法形成因果主张；
- `withdrawn`：撤回；
- `superseded`：被新版本/新主张替代。

`admissible` 不表示事实成立。

### 5.2 本案证据评价（独立于资格状态）

建议作为 evidence assessment，而不是 claim admissibility 状态：
- `not_assessed`
- `insufficient`
- `supported`
- `contradicted`
- `mixed)

它可随证据变化追加更新，但不改变 claim 定义版本本身。具体与现有 registration 状态和证据结算如何映射，需核对 L0 后再裁决，不能在本稿越权重定义。

### 5.3 身份解析（Identity resolution）

建议保留：
- `not_started`
- `under_review`
- `blocked_unknown`
- `map_existing`
- `create_new`
- `closed_no_identity`

仅 `admissible` claim 可以进入身份解析。若 case evidence assessment=contradicted，仍可进行身份定义比较，但不得因此创建当前案件的 active registration；是否允许创建全局机制定义身份，必须由全局 KB 身份治理规则另行决定。

## 6. 建议事件契约（提案，非现行白名单）

以下是未来事件模型建议，事件名可在实现前统一：

| 事件 | 作用 | 必要引用/约束 |
|---|---|---|
| `mechanism_claim_created` | 创建主张 | claim_id、claim_revision_id、causal_claim、scope、source refs |
| `mechanism_claim_revision_created` | 创建不可变新版本 | claim_id、新旧 revision、change_reason、diff/ref |
| `claim_admissibility_reviewed` | 资格审查决策 | claim revision、prior/new status、criteria version、rationale、evidence refs |
| `claim_evidence_assessed` | 更新本案证据评价 | claim revision、assessment、support/counter refs、scope |
| `identity_resolution_started` | 开始身份比对 | claim revision、comparison_scope、coverage basis |
| `identity_relation_recorded` | 记录与某身份/主张关系 | typed endpoints、relation_question、determination、lifecycle |
| `identity_resolution_decided` | 输出身份解析结果 | claim revision、result、compared refs、unresolved refs、limitations |
| `mechanism_identity_created_from_claim` | 正式创建新身份 | mechanism_id、claim revision、qualification decision、identity decision |
| `mechanism_claim_mapped_to_identity` | claim 映射既有身份 | claim revision、mechanism_id、equivalence basis、scope |
| `identity_resolution_reopened` | 新证据/新知识触发重审 | prior decision、trigger ref、new scope/evidence |
| `mechanism_claim_withdrawn` | 撤回主张 | claim revision、reason |
| `mechanism_claim_superseded` | 旧主张版本退出活动状态 | old/new claim revision、reason |

事件白名单与字段名最终必须服从现有 runtime_trace 风格，以上只作为语义事件目录，不代表已写入代码。

## 7. 核心不变量（未来回放器应验证）

1. 所有事件按序追加，决策历史不可覆盖。
2. claim_revision_id 全局唯一且不可变；新版本必须引用旧版本和变更原因。
3. admissibility 决策必须引用具体 claim revision 和判据版本。
4. 非 admissible claim 不得进入 identity resolution。
5. admissible 仅表示可审查，不表示本案机理成立。
6. identity resolution 必须记录比较范围与实际比较对象。
7. 仍有会改变结论的 unresolved identity 时，不得 create_new。
8. “不等价”不能单独触发 create_new；必须有正向独立性依据。
9. 检索零命中不能单独证明 distinct。
10. blocked_unknown 必须保留缺失区分项和重审触发条件。
11. 未发生有效新证据/范围变化，不得把 blocked_unknown 自动改成 map_existing 或 create_new。
12. 一个 claim revision 最多映射一个正式 mechanism_id；若为复合主张，应先拆分为多个 claim。
13. 新 mechanism_id 必须回指来源 claim revision 与两道门的决策记录。
14. map_existing 不得创建重复 mechanism_id。
15. identity mapping 不自动创建 active registration；registration 仍服从本案证据和 L0 状态规则。
16. contradicted 的本案 claim 不得因此被删除或从审计历史中消失。
17. claim revision 更新后，旧版本关系判断不得自动套用新版本。
18. split/merge 必须走独立身份谱系契约，不能由 claim mapping 事件暗中代替。

## 8. 反例矩阵补强

在原 Q1–Q14 基础上，新增：

| 编号 | 反例 | 预期 |
|---|---|---|
| Q15 | 因现场反证而把定义清楚的 claim 标为资格不合格 | 拒绝；应分开定义资格与本案证据评价 |
| Q16 | identity resolution 只比较一个近似身份，遗漏相关身份 | 不得 create_new |
| Q17 | KB 检索零命中即创建新 mechanism_id | 拒绝 |
| Q18 | claim revision 改变因果边界，却继承旧版等价结论 | 拒绝，要求重新解析 |
| Q19 | blocked_unknown 没有 missing discriminator / review trigger | 拒绝不完整阻塞记录 |
| Q20 | blocked_unknown 因超时自动变成 distinct | 拒绝 |
| Q21 | 同一 claim revision 映射两个 mechanism_id | 拒绝 |
| Q22 | 新 mechanism_id 没有来源 claim 和资格/解析决策引用 | 拒绝 |
| Q23 | claim 映射已有 mechanism_id 后自动创建 active registration | 拒绝，需独立 registration 决策 |
| Q24 | case evidence contradicted 导致 claim 历史被删除 | 拒绝 |
| Q25 | 多个 claim 映射同一 mechanism_id，但无等价依据 | 拒绝 |
| Q26 | 未解决的身份冲突被选择性排除后仍判 create_new | 拒绝 |

## 9. 当前回放器能力边界

当前回放器已覆盖既有 registration/机制状态、split/merge 事件和候选视图快照的结构约束；但本轮新增的 claim/admissibility/identity-resolution 事件体系尚未实现。

因此：
- 现有 53 项测试不能证明双层状态机成立；
- 不能把已有 split/merge 事件测试解释为新 claim 生命周期已受控；
- 本轮不增加测试数量、不运行或宣称新 CI 结果；
- 后续必须先裁决字段和事件语义，再分批增加正反例；
- 回放器只校验可形式化的流程、引用、状态与覆盖留痕，不自动裁判物理因果真假。

## 10. 下一轮应先裁决的事项

**C1｜资格与真实性分离**  
将 claim admissibility 与本案 evidence assessment 拆开；admissible 不代表成立。

**C2｜身份新建正向门槛**  
create_new 必须具备正向独立性证据、比较范围和覆盖说明；不能只靠排除等价或零命中。

**C3｜关系未知防滞留**  
blocked_unknown 必须记录缺失区分项、重审触发条件与责任；不能超时自动转态。

**C4｜版本绑定**  
关系判断、资格决定、身份解析必须绑定具体 claim_revision_id；新版本不继承旧版结论。

**C5｜映射与登记分离**  
claim 映射 mechanism_id 不自动创建本案 registration；新身份必须有完整来源链。

## 11. 当前结论

双层状态机总体方向可保留，但必须修正为：

- **主张定义资格**：判断是否是一条足够清楚、可检验、可证伪的因果主张；
- **本案证据评价**：判断当前证据支持、反对、混合或不足；
- **身份解析**：判断该合格主张映射已有身份、创建新身份，还是关系未知；
- **正式登记**：独立服从现有本案 registration 与 L0 状态规则。

这是三个判断层加一个正式登记步骤，不是把“资格通过”当作机理成立。

本稿是待裁决设计准备，不是生产规则。未批准前不施工回放器代码或修改 L0/L1。
