# E-KB-10 逐维语义比较契约设计 v0.2

## 0. 状态与边界
本文件是设计提案，尚未接入回放器，尚未改变 v0.5 夹具、生产 L0/L1、引擎说明书或正式身份状态。承接 v0.1 设计与九样本反向验证报告；v0.2 作为后续 schema/夹具设计依据，v0.1 保留为历史记录。

核心原则：字段差异不等于机理差异；字段相似不等于机理等价；定义不同、机理不同、应创建新 canonical identity 是三个不同判断；不同机理可并存或组成上下游/整体部分复合链。回放器只校验声明结构、引用、版本绑定和决策门槛，不裁判语义真伪或现场机理真假。

## 1. 比较对象与版本绑定
每条比较声明必须绑定：
- comparison_id
- candidate_claim_id / candidate_claim_revision_id / candidate_projection_digest
- compared_mechanism_id / compared_mechanism_definition_revision_id / compared_projection_digest
- subject_assessment
- dimension_assessments
- causal_relation_assessment
- comparison_outcome
- comparison_contract_version

两端 digest 必须由回放器/服务端从精确 revision 的规范定义投影重算，不接受调用方摘要为权威。任一端 revision 或定义内容变化，旧比较声明失效。

六个定义维度继续保留：causal_subject、causal_process、operating_preconditions、result_boundary、falsifiable_axis、counterfactual_prediction。主体语义评估是附加对象，不覆盖原始定义字段。

## 2. 主体语义评估
P01 显示“继电器线圈”与“继电器线圈端电压”不是同义词：前者是物理部件，后者是状态变量；但二者可能描述同一条欠压导致释放的因果链。因此不能仅凭主体字符串相同/不同判等价或差异。

subject_assessment 至少包括：
- candidate_subject_text / compared_subject_text
- candidate_subject_role / compared_subject_role
- candidate_subject_entity_ref / compared_subject_entity_ref（只有可靠结构来源时填写）
- subject_relation
- rationale / supporting_evidence_refs / reviewer_or_method
- reviewed_candidate_revision_id / reviewed_mechanism_definition_revision_id

主体角色枚举：physical_component、state_variable、interface_or_connection、control_agent、physical_process、assembly_or_system、unknown。

主体关系枚举：same_entity、component_of、state_of、interface_of、functionally_related、distinct_entity、unresolved。

角色和关系只规范声明格式，不自动证明实体关系。不得仅凭名称相似、词典映射或模型联想自动建立实体引用。component_of/state_of/interface_of 不自动等于同一身份，也不自动等于不同机理；必须继续比较必要因果过程、前提与反事实预言。主体关系 unresolved 时阻止最终 map/create。

## 3. 六维关系与 refinement 子类型
每个维度 relation 仅可取 equivalent、refinement、observational_only、materially_distinct、unresolved。每个对象必须包含 dimension、relation、rationale、supporting_evidence_refs、reviewer_or_method、reviewed_candidate_revision_id、reviewed_mechanism_definition_revision_id。

refinement 必须另带 refinement_type：
- explicit_entailment：新增条件已由定义其他部分明确蕴含；
- scope_narrowing：适用范围收窄，但必要因果过程和身份边界不变；
- necessary_condition_added：增加此前未被定义蕴含的必要条件；
- condition_conflict：两端条件冲突。

约束：
- explicit_entailment 必须写明“哪个字段/语句蕴含哪个条件”的路径与依据；validator 只检查路径、引用、版本闭合，不判断自然语言蕴含。
- scope_narrowing 必须说明收窄前后范围及为何仍属同一身份；还须符合身份粒度策略。
- necessary_condition_added 不得作为普通 refinement 自动通过 map_existing，默认 unresolved，待独立审查决定补定义、拆分或重定义。
- condition_conflict 不得支持 map_existing。
- 不得因 causal_subject 名称含有某对象，就推断 operating_preconditions 已蕴含该对象存在。

P08 专项：候选主体“传动环节间隙”不自动蕴含前提“传动链存在间隙”。没有明确蕴含路径时必须 unresolved；不能由校验器猜测。

## 4. 观察轴与反事实预言分离
falsifiable_axis 是检验路径，不是机理本身。测量位置、传感器、测量量或时序表达不同，可标 observational_only；但观察轴不同不能单独证明因果等价，也不能支持 create_new。观察轴映射必须说明两个观测量如何对应同一潜在因果过程，并提供依据。

counterfactual_prediction 必须结构化：
- intervention_target
- intervention
- held_conditions
- predicted_change
- causal_link_targeted
- supporting_evidence_refs
- reviewer_or_method

反事实对象描述的是定义所作的预测，不是现场验证结果。P09 例如需明确“修正控制时序”这一干预、固定“机械间隙仍存在”等条件，以及冲击是否消失的预测；对照机理须有自己的反事实，不能复用候选预言。validator 只检查结构与绑定，不裁判物理规律。

## 5. 比较级结论与因果关系
六维比较不能直接一对一映射身份决策。comparison_outcome 必须取：
- equivalent_for_identity
- distinct_mechanism_candidate
- related_or_composable
- unresolved

related_or_composable 不是“相同”，而是表示可能存在上游—下游、整体—部分、组成环节、可并存或可组合关系；它不能自动 map，也不能自动 create，必须先澄清候选是否为复合主张及身份粒度。

causal_relation_assessment 至少包含：
- relation_type：same_causal_identity / independent / upstream_downstream / part_whole / composable / coexisting / mutually_exclusive_under_stated_conditions / unresolved
- `same_causal_identity` 仅用于比较结论为 `equivalent_for_identity` 的两端；不得与 `distinct_mechanism_candidate` 或 `related_or_composable` 并用。它表达身份比较结论，不替代六维逐项证据。
- direction（适用时）
- shared_result_boundary
- combination_description
- why_not_same_identity
- why_not_automatically_separate_identity
- supporting_evidence_refs
- reviewer_or_method

没有证据不得假定 independent。mutually_exclusive 必须写明条件范围和依据；不能因夹具将两者列为对照项，就认定现场互斥。存在因果联系不等于身份相同；定义不同也不等于现场互斥。

## 6. map_existing 门槛
仅当以下条件全部满足，才允许进入正式 map_existing 决策：
1. 六维均已评估且无 unresolved。
2. 主体关系已解释；不同语义层级已证明不改变必要因果身份边界。
3. causal_subject、causal_process、result_boundary、counterfactual_prediction 为 equivalent 或经允许的 refinement。
4. operating_preconditions 不存在未解决的必要条件增加或冲突。
5. falsifiable_axis 可 observational_only，但必须另有因果核心比较。
6. comparison_outcome=equivalent_for_identity。
7. causal_relation_assessment 不是 related_or_composable 或 unresolved；如有上下游/组成关系，先澄清复合主张和身份粒度。
8. 两端 revision、digest、证据端点与当前对象完全一致。
9. 决策只引用精确 comparison_id，不再仅凭自由文本 statement 通过。

任一条件不满足，保持 under_review/blocked，不由校验器猜测映射。

## 7. create_new 门槛
仅当以下条件全部满足，才允许进入正式 create_new 决策：
1. 声明覆盖范围内每个相关既有身份均已比较；未比较、未解决或排除项须列明原因。
2. 六维无 unresolved。
3. 至少一个必要因果核心维度 materially_distinct，并有正向依据。核心为 causal_subject、causal_process、operating_preconditions、counterfactual_prediction；主体角色/实体差异本身不够。
4. 明确说明必要过程、成立条件或反事实干预结果如何不同。
5. comparison_outcome=distinct_mechanism_candidate。
6. 因果关系审查说明它不是同一机理的不同观察层、上下游或组成部分的简单改写；若 related_or_composable，不得直接 create，先拆分或明确身份粒度。
7. result_boundary 相同不排除不同机理；不同机理可解释同一结果。
8. 不得把字段不同直接当作独立机理证据。
9. coverage 与同一批 comparison_id、身份集合及定义 revision 闭合；不得外推为生产 KB 全量查重。
10. 两端 revision/digest 与当前对象一致。

create_new 仅表示身份解析层允许提出新 canonical identity，不表示本案机理成立、不表示现场其他机理不存在，也不自动创建 registration。

## 8. 九个样本在 v0.2 下的处理
| 样本 | 原意图 | v0.2 处理 |
|---|---|---|
| P01 | map_existing | 暂缓；显式审查 physical_component 与 state_variable 的角色关系 |
| P03 | map_existing | 条件性可映射；确认“吸合状态”蕴含“吸合保持状态”，观察轴差异单独记录 |
| P08 | map_existing | unresolved；需要间隙存在的定义蕴含路径，否则补定义 |
| P11 | map_existing | unresolved；需要设备结构来源确认过滤器与滤网实体/上下位关系 |
| P02 | create_new | 保留差异正例；补审接点与电源输出级可能的上下游/复合关系 |
| P04 | create_new | 保留差异正例；端子与绕组位置/过程不同，可并存 |
| P06 | create_new | 保留差异正例；补审逻辑命令与物理使能链的反馈/上下游关系 |
| P07 | create_new | 保留差异正例；确认双脱扣机构结构，子机构可并存 |
| P09 | create_new | 保留差异正例；控制时序与机械间隙可共同作用，不因可并存而合并 |

以上仅为设计审查，不是生产身份裁决或现场机理成立判定。

## 9. 校验边界
可机械校验：schema/枚举/字段完整性、comparison_id 唯一性、revision 引用、digest 重算、六维完整性、refinement 子类型组合、蕴含路径字段和引用闭合、反事实结构、比较/证据/coverage/决策引用闭合、map/create 门槛、related_or_composable/unresolved fail-closed、旧 revision/digest 复用、跨身份串证。

必须独立语义审查：术语是否同一实体、主体层级关系、前提是否真正蕴含、因果过程是否相同、差异是否改变必要因果链、上下游/整体部分/可组合关系、反事实是否符合物理规律、候选是否为复合主张。

需要真实 KB/运行时/现场来源：生产 KB 完整性、设备拓扑与部件结构、服务端摘要/不可变 revision/事务/唯一性是否生效、模型是否执行 L0/L1 钩子、现场机理是否成立。

结构回放通过不得表述为语义审查、生产运行或现场验证通过。

## 10. 必须新增的 mutation 与边界测试
必须拒绝：
- P01 主体角色不同却无依据直接标 equivalent；
- P01 仅因主体字符串不同就标 materially_distinct；
- P08 无蕴含路径却标 explicit_entailment；
- necessary_condition_added 被当普通 refinement 放行；
- P11 无结构来源却自动归一 filter/screen；
- 只改变 falsifiable_axis、型号、术语、测量位置就 create_new；
- related_or_composable 直接进入 map/create；
- unresolved 被静默当 equivalent/materially_distinct；
- 上下游链被误判互斥，或仅因有因果联系就合并身份；
- 任一端 revision/digest 变化后复用旧比较声明；
- A 身份证据串给 B 身份；
- coverage 集合与 comparison_id 集合不一致。

必须保留：
- P03 观察轴不同但因果过程相同的合法边界；
- P02/P04/P06/P07/P09 不同必要因果过程解释同一结果；
- P09 控制时序与机械间隙可并存；
- related_or_composable 可触发复合主张拆分，而不是强制 map/create；
- 证据不足时 unresolved 是正确结果，不是测试失败。

## 11. 实施顺序
1. 先独立评审 v0.2，不改生产规则或旧 v0.5 夹具。
2. 建立独立 v0.2 schema 和小型合成比较夹具。
3. 先实现结构闭合、revision/digest 绑定、枚举与 fail-closed 门槛。
4. P01/P08/P11 建立 unresolved/需补证样本，不伪造同义或蕴含关系。
5. P02/P04/P06/P07/P09 增加 related_or_composable/coexistence 反例。
6. 反转第六轮 exploit：无关定义替换、候选/对照完全相同必须拒绝。
7. 在独立夹具验证稳定前，不迁移 N 类及 L01/L02 生命周期样本。
8. 独立审查测试覆盖后再决定是否迁移旧夹具。
9. CI 通过后仍回读 SHA、日志与 PR 状态；PR 保持 Draft，不合并。

## 12. 本版不能证明的事项
本契约不能证明语义审查必然正确、真实设备结构/物理边界正确、生产 KB 完整、生产服务端正确执行摘要和事务、模型真实执行 L0/L1 钩子或现场哪个机理成立。它只提供更严格的身份比较声明结构与决策约束。
