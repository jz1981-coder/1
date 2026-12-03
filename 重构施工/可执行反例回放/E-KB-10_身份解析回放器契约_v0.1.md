# E-KB-10 身份解析回放器契约 v0.1

## 1. 定位与边界

本文件把 E-KB-10 v0.5 基础成对夹具、反向/生命周期夹具及第五轮独立语义复审结论，转换为回放器应执行的可判定断言。

本契约是**夹具回放校验规范**，不是生产身份解析算法、不是物理机理裁决器，也不是 L0/L1 正式规则修订。回放器只检查输入对象的结构、引用、版本、状态门槛、事件顺序和并发留痕；不得根据自然语言自行判断两个机理在物理上是否等价或不同。

实现状态更新：`identity_resolution_replay.py` 已按本契约实现四层状态、引用/版本、证据闭环与生命周期检查；逐维比较 pilot 和 N12 特殊分支已接入并通过回归。该实现仅证明夹具回放结构契约，不证明物理机理真伪，也不等于生产引擎已接线。

## 2. 输入与版本

必需输入：
- `identity_resolution_paired_cases_v0.5.json`
- `identity_resolution_adversarial_lifecycle_v0.5.json`

输入必须是 JSON 对象，`schema_version`必须为`0.5`，集合ID非空，样本ID在各自集合内唯一。未知版本、重复样本ID、必需顶层集合缺失或类型错误均失败关闭。

基础集预期12组；反向集预期13组；生命周期集预期8组。数量是本版本夹具完整性检查，不得被解释为生产覆盖率。

契约实现应保留来源文件与样本ID，所有错误必须可定位到文件、case_id、字段路径；不得只返回笼统的“校验失败”。

## 3. 四层状态对象

每个适用样本必须分别校验：
1. `claim_admissibility`
2. `case_evidence_assessment`
3. `identity_resolution`
4. `formal_registration`

每层对象必须有合法`status`、非空`reason`、数组型`evidence_refs`。枚举以夹具`state_schema`为准，不得将一层状态推导成另一层状态。

硬断言：
- `claim_admissibility != admissible`时，不得执行身份比较，不得形成`map_existing`或`create_new`，不得声称覆盖完成。
- `needs_definition`或`observation_only`不得有实际对照身份、比较证据或身份解析结论；明确的`not_applicable`例外按样本定义处理。
- `admissible`不代表本案证据支持机理。
- `case_evidence_assessment = insufficient/contradicted/mixed`不得自动改变定义资格，也不得自动创建本案registration。
- 身份解析结果与正式登记分离；身份`create_new`不等于`formal_registration.created`。
- `expected`中的四层状态必须与四层实际对象逐项一致。

失败例：把`admissible`直接当作`supported`；把`map_existing`自动改成`reused_existing`；把`create_new`自动改成`created`。

## 4. 候选定义与对照身份定义

### 4.1 结构化定义投影

可参与身份比较的候选主张与每个实际对照身份，必须具有完整定义投影，至少包含：
- `causal_subject`
- `causal_process`
- `operating_preconditions`
- `result_boundary`
- `falsifiable_axis`
- `counterfactual_prediction`

字符串字段必须为非空字符串；前提和可证伪轴必须为非空数组，数组元素必须为非空字符串。不得用`candidate_claim`、`existing_claim`、`claim_summary`等自由文本替代定义投影。

每个候选绑定稳定的`claim_id + claim_revision_id`。每个实际对照身份绑定稳定的`mechanism_id + mechanism_definition_revision_id`及完整定义投影。revision引用必须能在该样本定义对象中解析到唯一对象。

### 4.2 观察项例外

P05、P12、N07、N11等明确的观察项、待定义项或延迟比较项，不得为了满足结构校验而伪造机理定义或身份比较。回放器必须依据明确的样本分类/状态判断例外，不得仅因字段缺失就推断它是观察项。

## 5. 证据对象与绑定

每个证据对象必须有唯一非空`evidence_ref`、合法`evidence_kind`、非空`statement`、`provenance`、`claim_ref`、`compared_endpoints`和`mechanism_definition_revision_refs`；按样本类型允许的无对照身份例外除外。

### 5.1 候选绑定

证据的`claim_ref`必须与样本候选的`claim_id`和`claim_revision_id`完全相同；端点中必须精确出现该候选revision。不得绑定到同一claim的旧revision或其他样本revision。

### 5.2 对照身份绑定

每个实际比较对象必须同时满足：
- `compared_endpoints`中有且仅有对应的稳定身份端点`identity:<mechanism_id>`；
- `mechanism_definition_revision_refs`中有该身份对应的精确定义revision；
- 对照定义投影中存在同一`mechanism_id`和revision；
- 样本`coverage.compared_identity_refs`中包含该身份。

覆盖清单、证据端点身份集合、定义版本引用集合必须逐项一致。不能多引未比较身份，也不能漏引实际比较身份。禁止`comparison:`自由文本、未解析身份占位符或仅靠`claim_summary`表达对照对象。

### 5.3 无实际对照对象的例外

- N08零命中：`compared_identity_refs=[]`，不得伪造身份端点或定义revision；搜索尝试与实际比较必须分开记录。
- P10/N06等blocked_unknown：若没有实际比较身份，证据只能绑定候选revision，并必须引用明确的未解决关系或覆盖缺口对象。
- N07观察项、N11待定义项：不允许进入身份比较。

### 5.4 来源边界

`fixture_oracle`只能作为合成测试预设。任何fixture_oracle证据不得标记为现场证据、生产KB召回或实际运行观测。

## 6. 身份结果断言

### 6.1 map_existing

必须同时满足：
- 候选为admissible；
- 至少存在一个实际比较身份；
- 至少存在结构化正向`causal_equivalence`证据；
- 等价证据绑定精确候选revision和实际对照身份definition revision；
- 最终`identity_resolution.evidence_refs`引用该正向等价证据；
- 目标`identity_target`指向被比较的身份。

只因结果现象相同、名称相似、设备型号相同或案例标题相似，不得通过。

### 6.2 create_new

必须同时满足：
- 候选为admissible；
- 至少存在实际比较身份；
- 至少存在结构化`positive_distinction`证据；
- 差异证据说明必要因果主体/位置/过程/成立前提中的机理差异，并绑定候选revision和实际对照身份definition revision；
- 有明确覆盖证据，覆盖范围状态为样本允许的完整声明范围；
- 最终`identity_resolution.evidence_refs`同时引用正向差异证据和覆盖证据；
- 证据端点、版本引用和覆盖身份清单一致。

仅排除等价、仅零命中、仅目录缺失、仅观测轴不同，均不得支持create_new。

### 6.3 blocked_unknown

必须有具体的未解决关系、未完成覆盖、缺失比较对象或其他可定位限制，并在证据中留痕。不得创建或映射正式身份。零命中只表示本次检索范围未返回结果，不等于身份不同。

### 6.4 observation_axis_mapping

`observation_axis_mapping`和`measurement_axis_difference`只描述观测/测量轴，不是机理正向差异。它们不得进入`positive_distinction_evidence`，不得单独支持create_new。

## 7. 覆盖范围

覆盖对象至少检查：
- `scope_id`、`catalog_version`非空；
- `declared_scope`、`search_paths`、`coverage_basis`为明确数组；
- `compared_identity_refs`与实际比较身份一致；
- 被排除身份必须有原因；未解决身份必须保留限制；
- `coverage_status`与最终身份状态相容；
- `zero_hit=true`时实际比较身份必须为空；
- 覆盖结论必须明确限定在夹具声明的合成目录范围。

覆盖证据自身也必须绑定候选revision和它实际覆盖的对照身份定义revision。N12B不得把目录中不存在的磁脱扣身份放入差异证据端点或版本引用；目录缺失只能留在目录状态/覆盖限制。

## 8. 生命周期 L01–L08

### L01 / L02：补证与历史决策

- `event_records`与`event_sequence`逐项对应，顺序、数量和事件类型一致。
- 每个事件有唯一`event_id`、非空`decision_id`、`claim_revision_id`、`evidence_refs`、`mechanism_definition_revision_refs`。
- 事件引用的证据必须存在；证据绑定对应claim revision及适用的对照身份定义revision。
- 初始`blocked_unknown`必须作为不可变历史决策保留；补证后追加新关系判断和新决策，不得改写旧事件。
- L01补证只增加证据、定义投影不变时，沿用同一claim revision；case evidence仍为insufficient，身份映射不自动创建registration。
- L02若定义投影发生变化，必须创建新claim revision；新身份裁决引用新revision，不得继承旧revision的身份结论。

### L03：幂等与服务端重算

- 规范化范围仅包括完整定义投影六字段，不包括证据附件。
- 规范化规则：UTF-8 JSON、对象键按字典序排序、字符串Unicode NFC、数组顺序保留、不裁剪字符串、不做语义改写。
- 比较必须由回放器按规范化完整投影重算；调用方`content_digest`不具权威性，不得用于判定内容相同。
- 同revision同投影可幂等复用；同revision不同投影必须冲突，即使调用方摘要相同或伪造也不能通过。
- 夹具中摘要为空或标记为非权威时，不得因此跳过投影比较。

### L04：并发身份解析

- A/B必须有独立claim、claim revision、request ID和decision ID。
- 正常路径以命名空间串行化为线性化点；后执行请求必须读取最新目录并重新做语义比较。
- A最终create_new必须引用正向差异证据和覆盖证据。
- B最终map_existing必须引用B自身revision与A胜出身份definition revision之间的正向等价证据。
- 事件、证据、裁决、提交结果必须关联同一request ID；事件还需绑定对应claim revision与decision ID。
- 正常串行化路径与唯一键冲突后的异常恢复路径必须分开表示。不能把唯一键冲突当成正常路径的必要前提。
- 最终必须只有一个canonical新身份；后执行的等价请求映射到胜出身份。不得仅凭数据库唯一键成功就判定语义等价。

### L05 / L06 / L08：registration边界与冲突

- L05已有同案活动registration时，按样本预期复用，不得新建第二个活动registration。
- L06旧registration已终态时，可为同一mechanism创建新的registration_id；新实例从pending开始，不继承旧状态/分数。
- L08多个活动registration或状态快照不一致时必须阻塞复用并报告冲突，不得任选一个。

### L07：定义版本变化

- 完整定义投影发生变化必须产生新claim revision。
- 新revision必须重新进行身份审查；旧revision的map/create结论不得自动继承。
- 仅证据附件变化而定义投影不变，不得无故生成新revision。

## 9. 失败关闭与错误分类

至少区分：
- schema_error：字段缺失、类型/枚举错误；
- identity_binding_error：claim/identity/revision端点不一致；
- evidence_reference_error：证据引用不存在、重复或不适用；
- coverage_error：覆盖身份集合、证据端点和版本集合不一致；
- state_transition_error：四层状态越权或expected不一致；
- lifecycle_error：事件顺序、decision/evidence绑定或历史不可变性失败；
- idempotency_error：调用方摘要被信任或同revision异投影未冲突；
- concurrency_error：请求/裁决/证据/提交链断裂或正常串行路径不成立。

错误必须报告样本ID和JSON字段路径。不得把“无法解析”静默降级为“无比较对象”，不得自动补造revision、evidence_ref或request_id。

## 10. 测试矩阵（实现时必须有正反例）

| 契约域 | 正例 | 必须拒绝的反例 |
|---|---|---|
| 四层状态 | 四层合法且expected一致 | admissible冒充supported；identity resolution自动创建registration |
| 定义投影 | 完整候选与对照定义 | 自由文本替代定义；缺必要字段 |
| 引用闭合 | claim revision、身份端点、定义revision、coverage一致 | 漏引、多引、旧revision、comparison自由文本 |
| map_existing | 正向因果等价证据闭合 | 只凭结果/术语相似映射 |
| create_new | 正向机理差异+完整声明范围覆盖 | 只凭排除等价、零命中、目录缺失或测量轴差异 |
| blocked_unknown | 未解决关系/覆盖缺口明确 | 无理由阻塞；零命中转create_new |
| 观察轴 | observation_axis_mapping单独留存 | 将其作为positive_distinction |
| L01/L02 | 追加事件、历史blocked保留 | 覆盖旧决策；事件缺证据/decision/revision |
| L03 | 服务端投影比较 | 信任调用方摘要；同revision异投影通过 |
| L04 | 串行A创建、B重比后映射 | 只靠唯一键冲突；A/B证据链断裂 |
| L05/L06/L08 | 活动复用、终态新建、冲突阻塞 | 多活动实例任选其一；新实例继承旧状态 |
| L07 | 定义变更新revision | 旧身份结论自动继承 |

## 11. 明确不属于本契约的断言

本契约不判定：
- 物理机理是否真实、证据陈述是否符合现场；
- 生产KB目录是否完整、检索召回是否正确；
- L0/L1钩子是否在模型运行时真实触发；
- 生产数据库事务隔离、分布式锁、SHA-256实现是否正确；
- 本案registration是否符合L0正式登记规则；
- 候选聚合视图行数值或D1–D7语义。

这些事项不得因本夹具回放通过而宣称已解决。

## 12. 接入顺序

1. 先实现纯函数级夹具校验器，不改现有生产状态语义。
2. 分别加载两份v0.5夹具，输出按case定位的断言错误。
3. 为每个硬断言增加正反例单元测试。
4. 将夹具回放接入现有unittest发现路径。
5. 运行全量测试并核对原有53项测试不回退。
6. 单独审计新测试是否只验证契约，不把fixture oracle当生产证据。
7. 只有上述步骤完成且独立审查通过，才报告“E-KB-10回放器契约接入通过”。

当前文件仅完成契约定义；代码、测试、CI均尚未因此改变。
