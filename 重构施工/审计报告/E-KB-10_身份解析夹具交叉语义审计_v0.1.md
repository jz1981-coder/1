# E-KB-10｜身份解析基础、反向与生命周期夹具交叉语义审计 v0.1

## 1. 审计范围与边界

审计基线分支：`refactor/four-module-architecture`  
审计基线 HEAD：`28f561512cdfa9f8945a97b2d3c11b30b63d9087`

审计对象：
1. `fixtures/identity_resolution_paired_cases_v0.1.json`（P01–P12）
2. `fixtures/identity_resolution_adversarial_lifecycle_v0.1.json`（N01–N12、L01–L07）
3. E-KB-10既有三层判断语义、关系未知语义及C1–C5现行规则对照报告。

本轮只做语义交叉审计与问题登记：
- 不修改生产L0/L1、说明书；
- 不修改回放器代码、测试和CI；
- 不将夹具接入现有事件白名单；
- 不把合成样本结论当作生产身份裁决。

## 2. 总体结论

**当前夹具尚不具备接入回放器的条件。** 发现4项阻断级语义问题、3项高优先级契约缺口，以及若干可保留项。

最重要的问题是：部分夹具把主张定义资格、本案证据评价、身份解析三个判断层混为一谈。三者必须分开：

1. `claim_admissibility`：是否构成边界清楚、可检验、可证伪的因果主张；
2. `case_evidence_assessment`：本案证据是否支持、反对、混合或不足；
3. `identity_resolution`：合格主张与既有机理身份是等价、独立还是未知；
4. `formal registration`：只有在进入本案搜索空间时，按L0规则复用或创建registration。

若不先修正，测试可能在形式上通过，却验证了错误的状态转换。

## 3. 阻断级问题

### B1｜P05、P12、N07、N11把“主张定义不足”放进了identity blocked_unknown

- P05候选内容是“原始事件序号出现缺口”，这是观察事实/观察层，不是已经定义充分的因果主张。
- N07同样把“序号缺口”与“采集状态记录停摆”作为两个候选身份端点；它们之间的关系未知可以保留为独立待核关系记录，但不能因此把其中一个观察直接送入正式身份解析。
- P12明确写明“复合/边界不清”“关键前提尚未核验”“尚无法提出稳定的区分性预测”，这属于claim尚未达到可解析的定义门槛。
- N11“控制输出异常导致驱动器停止”中的“异常”没有具体因果过程、成立前提和可证伪边界，当前也不足以直接判身份未知。

**应修正：**
- P05/N07：观察事实分别保留；E2/E3关系用`unresolved_relation_record`表达；若没有独立的因果claim，不生成mechanism_claim，不进入identity_resolution。
- P12/N11：先进入`needs_definition`（或项目正式裁决后的等价资格状态），不能把资格不充分伪装成identity`blocked_unknown`。
- 只有一个已通过admissibility的claim，在与既有身份关系仍不明时，才使用identity`blocked_unknown`。

### B2｜N12把本案证据不足误作身份关系未知

N12候选是“保护器磁脱扣”，对照身份是“保护器热脱扣”。二者的物理触发机制可以在身份定义层比较；本次跳闸是否确由磁脱扣造成，则属于本案证据评价。

缺少本次电流-时间记录和机构核验，足以令`case_evidence_assessment=insufficient`，但不自动令磁脱扣与热脱扣的身份关系变成unknown。

**应修正：**
- 保留磁脱扣与热脱扣的正向物理差异比较；
- 若比较范围充分，身份关系可为`create_new`（或映射到已有磁脱扣身份）；
- 同时把本案证据评价记为`insufficient`，并禁止仅凭身份创建就宣称本案机理成立或自动创建活动registration。
- N12当前`blocked_unknown`应改为分层预期，不能用一个resolution值同时承载两层判断。

### B3｜P07同样缺少case evidence assessment字段，可能把身份创建误读成本案成立

P07以热/磁脱扣作为不同物理机理，身份层正向差异原则成立。但题卡只有`source_observation_refs`，没有记录这些观察是否真实支持本案磁脱扣。

**应修正：**每个涉及现场观察的夹具都应独立声明`case_evidence_assessment`及其依据。身份解析结果和本案证据结论必须可同时出现，例如`identity_resolution=create_new`与`case_evidence_assessment=insufficient`，不得互相覆盖。

### B4｜“claim_revision变化”与“补证重审”在L01/L02/L07未充分区分

L01/L02的补证可能只是新增本案证据，也可能改变claim定义。两者后果不同：
- 仅新增证据：可以对同一claim_revision追加证据评价并重开身份关系审查（若该证据确实影响身份关系）；
- 因果主体、过程、成立前提、结果边界、反事实预言等定义发生变化：必须产生新claim_revision，旧版关系判断不得自动继承。

当前L01/L02只写`supplemental_evidence_recorded`，没有明确补证是否改变claim定义；L07则只给出宽泛字段变化条件。

**应修正：**增加`claim_revision_impact`判别（`evidence_only` / `claim_definition_changed`），并分别测试同版本补证重审与新版本重新资格审查。不得以“补证”事件绕过新版本要求。

## 4. 高优先级契约缺口

### H1｜正向等价/独立证据缺少可追溯来源与可核验结构

目前`positive_distinction_evidence`、`causal_equivalence_evidence`大多是自由文本断言。它们可以作为人类设计说明，但不足以让回放器校验：
- 证据指向哪条观察/结构资料/测量记录；
- 对比的是哪两个claim revision或mechanism定义版本；
- 差异属于必要致因位置、成立条件、因果路径还是反事实预测；
- 该证据是事实输入还是测试作者的预设结论。

**应修正：**证据条目至少包含`evidence_ref`、`evidence_kind`、`compared_endpoints`、`criterion`、`provenance`。若只是合成测试真值，应显式标记`fixture_oracle`，不能伪装成现场证据。

### H2｜L02的“comparison_coverage_completed”没有携带可核验覆盖内容

create_new需要范围、目录版本、实际比较对象、排除对象及理由、未解决关系、覆盖依据。L02目前只有一个事件名`comparison_coverage_completed`，没有字段载荷，无法验证它是否真的完成声明范围比较。

**应修正：**覆盖完成事件必须引用具体`scope_id`、`catalog_version`、`compared_identity_refs`、`excluded_identity_refs_with_reasons`、`coverage_basis`、`unresolved_identity_refs`与`decision_limitations`。空列表也要有明确语义，不能默认代表全量覆盖。

### H3｜L04并发场景的预期结果过于宽泛，不能判定唯一性不变量

`single_identity_or_conflict_blocked`允许“一个身份创建”或“双方阻塞”，但没有明确事务竞争后的线性化点、幂等键、冲突重试或唯一性约束对象。事件顺序也无法证明两个并发事务不会各自成功创建不同mechanism_id。

**应修正：**
- 明确共享身份目录唯一约束的作用域和规范化身份比较键；
- 明确创建身份的原子提交/唯一约束冲突处理；
- 对同一等价机理，最终只能有一个canonical mechanism_id；
- 失败请求必须引用胜出身份或保留blocked状态，不得另建第二个ID；
- 离线回放只能验证事件一致性，生产并发安全还需要真实数据库/服务集成测试。

## 5. 其他边界与可保留项

1. **P01/P03/P08/P11及N03/N04/N05/N09：**同一因果命题、不同术语/证据轴/补全前提的映射方向可保留；后续需把自由文本等价依据结构化。
2. **P02/P04/P06/P07/P09及N01/N02/N10：**不同必要致因位置、物理过程或反事实预言支持独立身份的方向可保留；但证据必须绑定可核验来源，不能只靠测试作者声明“不同”。
3. **P10/N08：**零命中且覆盖不完整不能创建新身份，判断正确。
4. **P12/N11：**未比较完相关身份不能create_new的原则正确，但应先区分claim定义不足与身份关系未知。
5. **L03：**同一claim_revision与同一内容的重复提交应幂等复用决策；还需增加“同一revision_id却内容摘要不同”的冲突反例，防止ID被复用或内容被覆盖。
6. **L05：**同案已有活动registration时复用，方向符合L0；若发现多个活动registration或三键快照不一致，应阻塞并报告既有状态冲突，不能任意挑一个。
7. **L06：**旧registration终态后新建registration、旧实例保留终态且不继承分数/席位，方向符合L0。
8. **L07：**新claim revision必须重新资格审查与身份解析；旧版关系和决策保留，方向正确。

## 6. 当前裁决矩阵

| 场景 | 当前问题 | 应归属层 | 处理 |
|---|---|---|---|
| P05/N07 | 观察被当成因果claim | observation/relation | 从identity resolution移出 |
| P12 | claim边界和反事实不足 | claim_admissibility | needs_definition |
| N11 | 因果定义含混 | claim_admissibility | needs_definition |
| N12 | 缺少本次跳闸证据 | case_evidence_assessment | insufficient；身份比较独立处理 |
| P07 | 身份结果与本案成立未分离 | case_evidence_assessment + identity_resolution | 补正交字段 |
| L01/L02 | 补证是否改变claim定义不明 | claim revision lifecycle | 区分证据补充与定义修订 |
| L04 | 并发唯一性缺少原子约束 | global identity registry | 增加唯一约束和集成测试 |

## 7. 接入回放器前必须完成的修订

1. 为基础12组与反向12组增加独立的`claim_admissibility`、`case_evidence_assessment`、`identity_resolution`预期字段；不适用的层明确标记`not_applicable`，不能用一个状态代替三个状态。
2. 将P05/N07改为观察与待核关系样本；P12/N11改为主张定义不足样本。
3. 将N12改为身份定义差异与本案证据不足的正交样本。
4. 将L01/L02拆分为“同claim revision补证重审”和“产生新claim revision后重新资格审查”两条路径。
5. 结构化等价/独立证据和比较覆盖回执。
6. 补充同revision不同内容、多个活动registration冲突、并发registration创建等幂等与冲突样本。
7. 对照现有`runtime_trace.py`后再确定最终事件名和字段，不直接采用本夹具中的自然语言事件序列。

## 8. 本轮结论

**交叉审计：不通过接入门槛；设计方向可保留，夹具需先修订。**

这不是说12+12+7组样本全部错误，而是当前样本集仍有层级混淆和可执行契约缺口。尤其不能把“观察关系未知”“主张定义不足”“本案证据不足”统一装进identity`blocked_unknown`。

本轮未修改原始夹具、回放器、测试、L0/L1或CI；未运行新测试。后续应先按第7节修订夹具，再做一次独立复审。
