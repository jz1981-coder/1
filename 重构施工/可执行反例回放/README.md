# 可执行反例回放 v0.2（运行事件契约层）

## 目的与边界

本目录提供两层独立校验：

1. **语义契约判定器**：方向排除、机理重新登记、暂排/捞回及刀权限边界。
2. **运行事件信封校验器**：事件来源、身份、时间、序号、动作链关联、KB 检索与机理迁移链。
3. **诊断循环事件校验**：Knife 执行账本读数回流后，按七步校验读数注入、O 矩阵、链/节点双层结算、完整矩阵、状态包重发、封存与轮次审计。
4. **Engine↔Knife 宿主协调器脚手架**：接收计划/执行报告/账本，向注入的 Engine 裁决回调传递账本事实，并验证/持久化其七步循环结果。

它们是独立契约判定器和人工构造的正反例轨迹夹具，**不是生产引擎、生产检索器、生产 L1 或生产运行时连接器**。CI 通过只证明夹具覆盖的契约规则可执行，不证明生产引擎会产生合规轨迹，也不证明 KB 召回或迁移能力有效。结构/引用契约通过只记为 contract_status=verified；除非另有独立语义验证器明确返回 semantic_verified=true，否则 semantic_status 必须为 not_assessed，不能据此把阶段标记为 completed。

语义轨迹判定逻辑位于 `semantic_contract.py`，由 `runtime_trace.py` 调用；`test_contract_replay.py` 仅承载测试夹具与断言，不再作为运行时校验器的代码依赖。

## Knife 预测推导、候选差异分析与计划提交

新建的 Knife-owned 路径为：

0. engine_knife_handoff.py：Engine 侧从可信登记库核验当前 registration、revision、定义投影和登记来源；并要求宿主为每条正式判读轴、每个机理的知识依据提供可信 resolver。
1. knife_prediction_derivation.py：Knife 独立提交操作性预测；校验身份版本、正式判读轴来源、知识引用白名单、工况前提、正向/反事实结构化结果和覆盖要求。
2. knife_discrimination_analysis.py：只在相同轴语义、测点、物理量、工况、触发窗口、覆盖和测量方法下比较结构化物理结果；自然语言不同不算物理区分。
3. knife_candidate_gap_review.py：逐项核对 Engine 输入的症状事实是否被候选覆盖；部分/未解释/未知项要求退回 Engine，不允许 Knife 创建候选。
4. knife_joint_candidate_analysis.py：对 jointly_required 候选逐成员检查因果连接、交互顺序、联合结果和单成员不足；不允许 Knife 改写 AND 关系。
5. knife_plan_contract.py：把预测绑定到现有 G0–G7 计划，要求安全门通过、身份一致、区分模式和结果分支完整，不允许写 Engine 候选状态。
6. knife_runtime_adapter.py 与协调器 submit_knife_prediction_plan：先校验症状覆盖、成员联合关系、预测、差异和计划；任一关键项失败时不记录计划。
7. knife_reasoning_orchestrator.py：只向宿主注入的模型后端发送 allowlist 上下文，要求严格结构化响应；模型可以返回 blocked_no_plan，不强迫生成现场动作。

旧 candidate_discrimination_matrix.py 和协调器 project_candidate_discrimination_matrix 仅保留历史兼容，标记为 legacy；不得作为新 Knife 规划的预测来源。旧 registered_predictions 字段不会被新 Knife 路径读取或迁移。

这些模块验证结构、身份、来源引用和权限边界；它们不证明模型推导的物理因果正确，不证明来源真实可用，不执行现场动作，也不替 Engine 判定成立/证伪/待核。缺失正式判读轴来源、知识引用、测点、工况或安全条件时必须阻断，不得生成猜测值。

## Engine↔Knife 诊断循环协调器

`engine_knife_cycle_coordinator.py` 是宿主侧协调器脚手架，不是 Engine 推理器。它追加 Knife 计划、执行报告和账本事实；随后只有在宿主显式注入 Engine 所有的 `engine_cycle_executor` 回调后，才会把账本读数注入循环并接受 Engine 事件。缺少回调时 fail-closed，不产生读数注入或候选状态变化。回调失败或其返回的 Engine 事件不符合契约时，不提交 Engine 循环事件；已持久化的事实/读数前缀保留供审计。成功输出中的 `cycle_status=structurally_committed` 只代表事件结构闭合，`semantic_status=not_verified_by_coordinator` 明确表示协调器没有验证根因判断。

协调器测试使用合成 Engine 回调，验证编排、引用和权限边界，不表示真实 Engine adjudicator 已接入。当前没有生产模型/Agent 适配器、真实 Engine 证据裁决器或目标设备反馈接入。

## 运行

在仓库根目录执行：

    python -m unittest discover -s "重构施工/可执行反例回放" -p "test_*.py" -v

回放器测试依赖 Python 标准库；v0.2 schema 校验另由 workflow 安装 JSON Schema 验证器，外部信任锚测试由专用 workflow 安装 Ed25519 验证依赖。两个 workflow 都运行完整的 `unittest discover`。测试数量会随施工分支提交变化，因此本文件不固定写入历史测试总数；具体通过/跳过数量以对应 commit 的 GitHub Actions 日志为准。CI 只证明当前合成夹具与已编码契约断言通过，不等于生产引擎测试。

## 事件信封通用字段

每条 JSONL 事件必须包含：

- `event_id`：全轨迹唯一非空 ID；
- `sequence`：严格递增正整数；
- `occurred_at`：带时区的 ISO-8601 时间；
- `actor_module`：`engine` / `knife` / `knife_ledger` / `l1` / `runtime_adapter`；
- `event_type` 与对象型 `payload`。

未知事件、未知 actor、缺失必填字段、无效时间戳、重复 ID、权限错配均默认失败。缺失值不得以零值、空字符串或默认状态静默补齐。

## 明确的事件权限

| actor_module | 允许事件 |
|---|---|
| engine | registration_created / registration_transition / mechanism_transition / direction_excluded / temp_exclusion / recall / kb_query_started / migration_assessed / counterexample_checked / migration_decision / mechanism_split / mechanism_merge / candidate_view_snapshot_created / candidate_view_rebuilt / state_re_evaluated / knowledge_receipt_recorded / hook_receipt_recorded / reading_injected / reading_effectiveness_reviewed / dual_layer_reordered / full_matrix_snapshotted / state_packet_reissued / seal_and_backup_reviewed / cycle_audit_completed |
| knife | knife_plan / knife_execution_report |
| knife_ledger | ledger_append |
| l1 | kb_recall_completed |
| runtime_adapter | source_snapshot_captured |

L1 的召回事件只记录知识资源返回，不得登记、排序或结算本案机理。runtime_adapter 只记录输入来源快照，不拥有诊断状态。

## 动作身份与时间版本规则

机理状态事件必须携带完整的 `identity_snapshot`（mechanism_id、registration_id、revision_id），并与事件 payload 中出现的身份字段一致。

动作计划、执行回报、账本追加必须使用同一个 `action_id`，且各自的 `target_identity_snapshot` 三键完全一致。顺序必须为：

    knife_plan -> knife_execution_report -> ledger_append

执行回报与账本追加绑定**动作计划时的身份快照**。即使执行期间引擎产生了新 revision，也不得把迟到回报改绑到新版本。计划发出时，目标 registration 必须已存在，mechanism_id 必须匹配，revision_id 必须是当时有效版本。回放器检查的是计划时版本及动作链一致性，不把迟到事实自动覆盖到当前版本。

## KB 检索与机理迁移事件

最小完整链：

    kb_query_started (engine)
      -> kb_recall_completed (l1)
      -> migration_assessed (engine)
      -> counterexample_checked (engine)
      -> migration_decision (engine)

核心字段：

- 查询：query_id、原始 query、raw_symptoms、device_model、device_structure、kb_version、input_snapshot_id；
- 召回：query_id、kb_version、hits（每条含 case_id、rank、numeric score）、normalization_map；
- 迁移审查：migration_id、结构对应、适用条件核验、当前条件差异、因果依据、migration_level、registration_basis；
- 反例核验：反例清单、核验结果、理由；
- 最终决策：outcome、formal_registration、evidence_refs。

迁移等级与决策必须一致：

| migration_level | outcome | formal_registration |
|---|---|---|
| full | accepted_full | true（且反例核验必须 passed） |
| degraded | accepted_degraded | false |
| rejected | rejected | false |

完整迁移必须具备结构对应、适用条件、条件差异、因果依据、反例通过和正式登记依据。降级只能作为提示，不得进入正式机理登记。拒绝迁移必须留下明确结果。每个 migration_id 必须有反例核验和最终决策；不允许缺失证据时默认通过。

## 知识读取与手机端钩子回执

当前增加两个由 engine 归档的领域事件：

- `knowledge_receipt_recorded`：记录实际读取的 L1/内部 KB/库内结构资产、读取范围与摘要、适用性、知识主张、盲区、安全/测量限制、L0 §0.8 引用验证四值及 T1–T4 时点、引擎处置和是否改变机理/候选。只有 `retrieval_status=retrieved` 才允许提供非空 read_scope、内容摘要和 knowledge_claims；未触发、未找到、不可用和读取失败均须明确留因，不得伪装成已读取。外部网页仍归 external_research。
- `hook_receipt_recorded`：把目标端可观察的钩子声明、装载、触发、返回、独立验证五阶段作为一个不可变回执归档。每阶段各自带状态、证据引用和限制；上游未核/不可观察时，后续阶段不得声称成功。没有 target runtime 证据时，loaded/fired/returned/verified 必须标为 unverified 或 unavailable 并写明限制。

状态含义严格分开：`declared` 只证明文件有定义；`loaded` 需要目标端装载证据；`fired` 需要实际匹配输入；`returned` 需要可回指的输出；`verified` 需要独立比对证据。fired=`not_triggered` 是已观察但本次未命中，不是触发成功；其 returned/verified 必须 not_applicable。通过钩子返回的知识回执必须引用 hook_receipt_id；若引擎要吸收该内容为机理知识，还必须要求钩子输出已独立验证。

两类事件的 actor 均为 engine，因为它们是引擎归档的领域回执；`source_provenance` / `evidence_refs` 必须保留真正的目标端证据来源。回放器只检查回执结构与跨记录引用，不会替元宝读取隐藏运行状态，也不会证明手机端真实发生了加载或触发。 模型在对话中自称“已命中/已触发”只证明这段文字被输出，不构成隐藏 hook 执行证据；没有目标端回执或可核验的触发/返回记录时，相关阶段必须保持 unverified。

## D1–D7 候选视图事件

当前 `candidate_view_contract.py` 与 `runtime_trace.py` 已把 D1–D7 接入回放链。每轮重推用 `state_re_evaluated` 记录语义投影；若投影变化，必须紧接着追加 `candidate_view_snapshot_created` 或 `candidate_view_rebuilt`，若未变化则不得生成新快照。候选行 payload 校验解释结构、成员登记身份、成员状态、候选分数归属、`candidate_count` 与 `sigma`；拆分、死亡和合并事件会与候选视图生命周期联查。

回放器校验的是**导出的事件契约**。它不验证模型有没有遗漏生成某个真实机理，不裁定候选机理的物理因果真伪，也不证明手机端 KB 词表/钩子已经加载、触发或返回。

## 独立盲测证据包入口
正式盲测题面固定为 `刀法盲测题包_T01-T15_v0.2.md`。v0.1 的通用指令显式列出结果分支、工作量、安全边界等评分维度，存在提示诱导；v0.1 仅保留作历史记录，不得作为正式盲测题面。v0.2 改为中性任务指令，评分维度只保留在独立评分规程中。


T01–T15 × 3 次盲测的原始输出封存格式见同目录《盲测证据包格式_v0.1.md》。使用 blind_test_evidence.py 校验 45 行记录、45 个不同会话标识、批次模型/版本/题面与 05/06/07/09 Blob 一致性、采样设置一致性、原始输出文件路径安全及 SHA-256 字节匹配。

该入口只做证据完整性检查，不验证执行人陈述或平台会话身份，不评分模型行为，不证明评分规程事实上未泄露。确定性模型在不同会话输出相同文本是允许的；输出文件路径必须各自独立，哈希按各文件实际字节核对。合成测试数据只用于校验器测试，不得作为盲测成绩。

运行命令：

~~~bash
python "重构施工/可执行反例回放/blind_test_evidence.py" "/path/to/blind-test-batch/evidence.jsonl"
~~~

## 当前覆盖与未覆盖

已由测试覆盖的契约类别：

- 方向卡第二遍按候选方向记录场景长短语/专有描述/具体失效场景的核对回执；不把标点切分片段当作固定匹配词库；
- 机理定义须独立记录因果主体、过程、前提、结果边界、E-KB-10 六维投影字段、结构化判读轴详情（物理量×触发窗×作业状态）、反事实预测及存活/死刑/疤痕预言；L0 G8 凭证属于候选池行的产生/回填接口，不属于机理定义层；
- E7 证据评估必须把生成依据、相容事实、直接支持、反向事实和未知量分栏；任何直接支持/反向事实都必须绑定该机理自己的判读轴、测点、时机、工况与覆盖范围；
- 方向排除不得连坐杀死未覆盖机理；
- 死亡登记重新进入必须新建 registration_id 并从待核开始；
- 暂排的仪器、测点、时机、轴/窗口及算术边界；缺失嵌套算术字段不能按零值通过；
- 机理死亡必须有明确 own-axis evidence、evidence_refs 和 covered_axes；
- 机理拆分必须记录父子身份映射、父项历史保留、子身份新建，且不得自动继承父分数/证据；
- 机理合并必须记录 canonical/alias、物理因果命题/成立前提/判读轴等价性及证据适用性复核；
- 候选视图快照必须形成单一线性历史链；展示成员绑定登记三键与当前 revision/state；终态登记不得出现在 active 行；
- 刀与刀账本不得拥有机理诊断状态；
- 事件 ID、序号、时间戳、actor 权限、身份快照；
- 同一 action_id 的计划/执行/账本身份一致；
- 动作计划目标 registration 与 revision 的有效性；
- L1 与 runtime_adapter 的明确事件权限；
- KB 查询、召回、迁移、反例、决策链的正反例；
- 五阶段 KB 钩子回执的正反例：`fired=not_triggered` 必须同时将 `returned` 与 `verified` 标记为 `not_applicable`；正常 fired→returned→verified 路径仍须通过。
- 普通运行包七份文件的 Git Blob SHA 与 README 清单逐字节一致；旧 R2 L0 候选不得混入七件上传清单。
- 缺失迁移证据和缺失算术字段失败关闭。

仍未覆盖、不得宣称已解决：

- D1–D7 候选视图契约已在当前分支完成规则裁决并接入 `candidate_view_contract.py`：覆盖完整解释行/AND 必要成员、OR 分行、拆分父子登记、共同必要成员死亡后的视图重建、canonical/alias、快照行 ID、候选分数与 Σ、每轮重推及语义投影变化触发重建。对应回放测试只证明事件数据符合已编码规则，不证明这些机理在现场物理上成立；
- 真实手机端 loaded/fired/returned/verified 是否发生，仍须目标端原始证据；当前事件契约只能验证提交的回执是否自洽，不能验证回执来源本身未被伪造；
- 生产环境是否完整导出所有事件，是否存在漏记/篡改；
- KB 检索器真实召回率、排序质量、索引版本一致性；
- 归一映射是否正确，结构同构判断是否符合真实设备；
- 机理迁移内容是否物理正确，反例集是否足够；
- 未知案例是否能从基本因果关系推理出新机理；
- 生产事件是否由可信签名/不可抵赖机制保护；
- 跨进程并发、重复投递、重放攻击和分布式时钟偏差。

## 接入要求

未来必须从真实运行环境导出原始事件轨迹，并保留输入快照、模型/Agent 版本、KB/索引版本、检索查询与召回结果、归一映射、结构模型版本、迁移依据、反例结果、机理登记依据、刀状态包、动作计划、执行回报、账本记录及引擎结算。

人工构造的规范事件只能验证判定器，不得伪装成生产运行轨迹。缺少可信时间戳、身份或证据引用时，应报告不完整并停止验收，不得补造。


## Engine↔Knife 七步诊断循环事件契约

`runtime_trace.py` 现注册并校验状态接口 v0.2 §14.8 的七步事件。校验覆盖事件顺序、同动作账本读数回指、读数逐条 O 矩阵、链级先于节点级、矩阵/状态包引用、重评估与候选快照一致性、封存与轮次审计引用。测试位于 `test_diagnostic_cycle_contract.py`，包含完整正向轨迹、前缀逐步追加、越序、漏审、错账本、缺测点字段、状态包错矩阵和审计漏引用等负向对照。

该层只验证事件结构与引用闭环，不裁定现场读数真伪、O 矩阵的物理解释、机理生死或根因正确性；不等于真实 Engine 执行器或 Knife 宿主接入完成。

## E-KB-10 身份解析夹具回放

新增独立校验模块：`identity_resolution_replay.py`。它读取 E-KB-10 v0.5 的基础成对夹具与反向/生命周期夹具，校验四层状态边界、结构化定义投影、证据与身份版本引用、覆盖身份集合、blocked_unknown、观察轴证据隔离，以及 L01–L08 已定义生命周期约束中的 L01–L07 主流程与 L05/L06/L08 登记分支。

运行新增测试：

    python -m unittest discover -s "重构施工/可执行反例回放" -p "test_*.py" -v

新增40项单元测试，覆盖有效夹具回放、定义投影缺失、零命中身份伪造、覆盖身份不一致、观察轴证据类型篡改、create_new缺覆盖证据、claim revision错绑、历史blocked_unknown删除、L03服务端从完整定义投影重算SHA-256并执行同revision幂等/冲突分流（包括调用方伪造摘要反例）、四层状态expected一致性、状态枚举、L01/L02事件证据版本绑定、L04并发请求及提交结果绑定、L05活动registration精确复用与多活动冲突分支、L06终态registration新ID重建、L08状态快照冲突阻塞及全部registration事件对象引用。

**边界：** 当前回放器是夹具契约校验器，不是生产身份解析器。L03当前是离线纯函数回放，不是生产服务端实现；L05/L06/L08 已增加离线registration快照、事件对象、ID/状态/引用绑定与冲突分支回放，但仍不是连接真实registration存储的事件执行器；L04的数据库隔离/原子提交也没有被真实运行时验证。通过只证明当前夹具与上述已编码断言相容，不证明物理机理真假、生产KB召回完整性或L0/L1钩子实际执行。

**运行链边界：** `identity_resolution_replay.py` 的 E-KB-10 v0.5 六维比较与生命周期夹具已存在，但尚未接入本轮 stage_contracts/runtime gateway。现将 `identity_resolution` 与 `formal_registration` 列为完整性必需阶段；在运行时适配完成前，网关没有对应确定性契约，阶段保持 unverified，候选最终化必须 fail-closed。合成 fixture oracle 不得充当生产身份真值。


## 跨样本引用与并发生命周期审计（本轮）

新增15项破坏性 mutation tests：全夹具 evidence_ref 全局唯一与 case_id 跨集合唯一；L04 声明事件序列与事件记录双重顺序、事件ID唯一、A 的正向差异必须与实际目录定义存在字段级差异、覆盖证据闭环、B 指向 A 胜出 canonical identity 的正向等价证据、提交证据闭环，以及唯一键冲突异常恢复与正常串行化路径分离；L07 同一 claim 的 R1/R2 独立版本、R1 身份映射不得继承到 R2，并要求追加绑定 R2 的新审查事件；未发生的比较/裁决不伪造为已完成事件。N12A/N12B共享的对照事实保留，但各自 evidence_ref 已独立命名，避免跨样本引用别名。

**边界：** 上述仍是静态夹具和离线契约校验；不能证明生产数据库事务隔离、唯一键约束、原子提交或并发线性化点真实生效。


**L04/L07 补充限制：** L04 唯一键冲突恢复目前是与正常串行化分离的条件分支描述，尚无独立异常恢复 event_records；L07 仅回放 R2 新审查启动及旧决策不继承，尚未执行 R2 的新身份比较或最终裁决。两者不得表述为生产事件执行器已验证。


## 第五轮独立语义复审与修正（2026-12-03）

本轮逐项复核 P01–P12、N01–N12A/B、L01–L08 的身份语义，不以原回放器通过作为语义正确性的依据。发现并修复三类缺口：

1. **P02 证据层级混淆：** 原正向差异描述把“上游电源先跌落、接点压降正常”这一观察性内容混入 identity create_new 证据，同时本案证据层仍标记 not_assessed。现改为纯定义投影比较：候选必要因果过程位于支路串联接点，对照必要因果过程位于上游电源；明确标记 `identity_definition_comparison`，不把本案观测当作身份差异依据。增加反例测试，防止 case_observation 被用作身份定义证据或与 not_assessed 并存。
2. **P12 占位字符串伪装完整定义：** 原六字段虽非空，内容却是“待解析/边界未定/待补充”等占位语句，简单非空校验会放行。现将正式 `definition_projection` 置空，把原始片段单列为 `incomplete_definition_fragments`；增加约束：`needs_definition` 不得携带通过六字段完整性检查的定义投影。
3. **L01/L02 补证生命周期缺少可执行不变量：** 现检查补证前后 claim_id、claim_revision_id 和规范化定义投影必须完全相同；L01 的 map_existing 必须与已有身份完整投影等价；L02 的 create_new 必须与对照身份存在真实定义差异，且新身份投影必须与候选投影一致；最终事件必须引用正确语义证据闭环。增加对应 mutation tests。

新增4项破坏性测试后，E-KB-10测试数为40项；连同原有53项，总数为93项。CI是否通过以本轮最新提交对应的 Actions 日志为准。

**复审边界：** P/N样本中的语义事实仍是合成夹具预设，不是现场证据、真实KB定义或物理真值。L03是离线纯函数回放；L04唯一键冲突恢复仍无独立异常事件轨迹，生产数据库事务隔离/原子提交未验证；L07只验证R2新审查启动与不继承，未执行R2最终身份裁决。第五轮语义复审通过不等于生产接入通过。


## 建案执行完整性闸 v0.1

新增 execution_completeness.py，在候选最终化前校验建案执行覆盖、双遍方向扫描、五步模型重建、结构覆盖、候选生成路线账目及空候选集结算凭证。test_execution_completeness.py 由现有 unittest discover 自动运行。

调用方式：从 execution_completeness 导入 validate_candidate_finalization(engine_run_manifest, candidate_view_payload)。若返回非空错误列表，必须 fail closed，不得最终化候选视图或交接。

边界：当前模块已由 candidate_view_contract.py 在离线回放中强制校验空候选快照的 execution_manifest；它仍没有被模型对话生产运行时自动调用，不能证明模型实际完成语义扫描，也不能证明证据引用真实。CI 仅证明合成正反例被正确区分；生产接入和目标模型行为测试仍未完成。


## 方向扫描契约修正（2026-12-06）

方向扫描的两遍范围现明确分开：

- 第一遍：完整覆盖宿主固定的 14 张方向卡，建立方向级结果。
- 第二遍：以第一遍已验证结果为输入，只审查所有 hit/pending 候选方向（包括低置信方向）；候选集合必须与第一遍结果一致。
- 第二遍不要求重新覆盖 14 张卡，也不要求逐项匹配卡片原文碎片。方向卡源单元/片段索引仅用于原文追溯，不构成扫描词库。
- 每个候选方向的第二遍记录应说明本案的症状模式、结构关系、因果约束或具体场景依据。验证器只检查范围、结构与引用，不替代语义/物理判断。
- 形态扫描是条件触发项；若本轮没有满足触发条件，允许 not_triggered，但必须有触发评估、理由和证据引用。

本修正针对旧验证器把第二遍扩大为“14 卡 × 全部子项”的过度约束。它不修改 L0 的方向闭集、候选准入或结算规则，也不把词面匹配升级为候选生成机制。
