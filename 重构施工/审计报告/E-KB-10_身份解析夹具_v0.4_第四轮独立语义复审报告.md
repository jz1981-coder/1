# E-KB-10 身份解析夹具 v0.4｜第四轮独立语义复审报告

## 1. 结论

**不通过回放器接入门槛。**

v0.4修复了L04并发字段表面冲突、N08零命中比较列表、N12A/N12B部分端点和L01/L02事件字段，但第三轮B2/H2并未完全闭环：反向样本N01–N10的机理定义版本绑定仍为空；L01/L02仍使用不可重算的fixture digest token。另发现N12B版本引用与比较端点不一致、L04缺少并发语义决定所需的证据对象级闭环。

本轮是对v0.4的独立语义复审，不修改夹具、回放器、CI、L0/L1或说明书。v0.1–v0.4全部保留。

## 2. 审查对象与范围

- 分支：`refactor/four-module-architecture`
- v0.4基础夹具：`重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.4.json`
- v0.4反向与生命周期夹具：`重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.4.json`
- 修订说明：`重构施工/审计报告/E-KB-10_身份解析夹具修订说明_v0.4.md`

本轮只审查夹具表达的身份语义、证据端点、版本引用、事件闭环和修订说明一致性。未运行回放器或CI；未连接生产KB、数据库或现场设备。

## 3. 阻断项

### B1｜N01–N10的证据没有绑定实际比较身份的定义版本

**观察：**
- N01、N02、N03、N04、N05、N06、N09、N10等反向样本的证据对象虽然有`mechanism_definition_revision_refs`字段，但值为空数组。
- 同时，这些样本的`coverage.compared_identity_refs`包含`SYN-REF-Nxx`或`SYN-MODEL-X/Y`，正向等价/差异证据端点却多为自由文本`comparison:...`，并非同一个稳定身份引用。
- 例如N03的等价证据端点是`comparison:用线圈端电压波形识别线圈欠压`，但覆盖记录比较的是`SYN-REF-N03`；没有该身份的不可变定义版本引用。
- N01/N02等样本仅有`candidate_claim`和`existing_claim`自由文本，没有与比较身份一致的正式定义对象及版本引用。

**为什么阻断：**
claim revision绑定不能替代对照机理定义版本绑定。当前无法确认“证据比较的对照定义”究竟是哪一版，也无法验证证据端点与覆盖目录中的身份是同一对象。字段存在不等于版本绑定完成。

**修订要求：**
1. 每个实际比较对象必须有稳定mechanism_id/fixture identity ref和完整定义投影或可引用的定义对象。
2. 每条等价/差异证据的`compared_endpoints`必须引用候选claim revision与对照mechanism identity，不使用描述性自由文本替代身份ID。
3. 每个实际比较身份必须在`mechanism_definition_revision_refs`中绑定其不可变定义版本。
4. `coverage.compared_identity_refs`、证据端点、定义版本引用三者必须逐项一致。
5. 对没有实际比较身份的blocked_unknown记录，允许机制定义版本引用为空，但必须明确其证据类型是未解决关系/覆盖缺口，而非比较证据。

### B2｜L01/L02仍保留不可重算的fixture摘要令牌

**观察：**
- L01和L02的`claim_revision_snapshot.content_digest`仍分别为`FIXTURE-DIGEST-L01-R1-DEF-001`和`FIXTURE-DIGEST-L02-R1-DEF-001`。
- `supplement_revision_snapshot.content_digest`仍复用同一令牌。
- `digest_kind`仍是`fixture_oracle_token`。
- 虽然增加了完整定义投影和规范化规则，但没有移除旧摘要字段，也没有给出可复算摘要值或明确声明该字段不得作为验证依据。
- v0.4修订说明称L01/L02已不依赖不透明令牌，与实际文件内容不一致。

**为什么阻断：**
同一字符串重复出现只能证明夹具作者填了相同字符串，不能证明补证前后定义投影相同。revision不变的关键不变量仍未被实际数据验证。

**修订要求：**
1. 删除旧`FIXTURE-DIGEST-*`令牌，或明确将其标为非权威、不得参与断言。
2. 从两份完整定义投影按同一规范化算法确定性计算摘要，或在夹具回放中直接比较规范化后的完整投影。
3. 补证前后投影一致性必须可由数据重算，不依赖作者声明。
4. 修订说明必须与文件实际字段一致。

### B3｜N12B差异证据的版本引用仍包含未实际比较的磁脱扣身份

**观察：**
- N12B的差异证据端点已经改为`candidate:N12B`与`identity:SYN-M-THERM-001`。
- 但两条差异证据的`mechanism_definition_revision_refs`仍同时包含`SYN-M-MAG-001`和`SYN-M-THERM-001`。
- 同一夹具又明确规定N12B不能把目录中不存在的磁脱扣身份当作实际比较对象。

**为什么阻断：**
端点说只比较热脱扣身份，版本引用却声称同时引用磁脱扣和热脱扣定义。身份端点与版本引用不一致，重新引入了“目录不存在对象被当作已比较对象”的问题。

**修订要求：**
N12B差异证据的机制定义版本引用只保留实际比较的热脱扣身份版本。磁脱扣身份的目录缺失只能留在目录状态/覆盖记录中，不能进入比较证据的端点或版本引用。

### B4｜L04并发样本缺少可追溯的语义证据闭环

**观察：**
- L04规定A/B两个claim并发，预判均为provisional create_new；A最终create_new，B看到A提交后map_existing。
- 事件序列记录了B重新比较和映射，但没有为A的最终create_new、B对A的等价映射分别提供具体证据对象及引用。
- 没有明确A/B的claim_id、claim_revision_id，也没有将B的等价证据绑定到A创建后的mechanism_id和定义revision。
- L04的`conflict_handling`仍以“唯一约束冲突方重新读取胜出身份”为叙述起点，而新的串行化流程并不一定会发生唯一键冲突；它应在最终提交前完成最新目录复核。

**为什么阻断：**
并发顺序描述已经改善，但还不能证明最终map_existing是由对A所创建身份的正向语义等价证据支持，而不是仅凭目录中新出现一个ID就映射。

**修订要求：**
1. 为A/B提供独立claim及不可变revision引用。
2. A的create_new必须引用对其最新目录覆盖和正向差异判断的证据。
3. B的map_existing必须引用B claim revision与A胜出mechanism definition revision之间的正向等价证据。
4. 把唯一键冲突恢复作为异常恢复分支，不要与正常串行化决策路径混为一谈。
5. 事件、证据、最终裁决和原子提交结果应有同一请求关联ID。

## 4. 高优先级问题

### H1｜P03把不同观测轴证据标成positive_distinction

P03的候选与既有身份被设定为同一机理、只是证据轴不同；但其`falsifiable_axis`对象被转换成`positive_distinction`。这会混淆“观测/测量轴不同”和“物理机理定义不同”。该对象目前没有被map_existing决策引用，但仍可能误导后续回放器或知识消费端。

建议将其改为独立的observation_axis_mapping/measurement_axis_difference类型，不能进入支持create_new的正向机理差异证据集合。

### H2｜L01/L02补证事件没有逐项引用证据对象

L01记录`identity_relation_recorded(affirmed_equivalence)`，L02记录`positive_distinction_recorded`，但事件序列没有引用具体证据对象、claim revision和对照定义revision。仅有事件名称不足以形成追加式证据链。

建议每个状态变化事件携带decision_id、evidence_refs、claim_revision_id及适用的mechanism_definition_revision_refs，并保持历史blocked_unknown决策不可覆盖。

### H3｜L03幂等判断仍将content_digest作为关键键，但未明确重算内容投影

L03的幂等键为`claim_id + claim_revision_id + content_digest`，冲突变体只写“同revision不同digest”。应明确同revision重复提交时，服务端对规范化完整定义投影重新计算/比较；不得信任调用方提供的digest字符串。否则调用方可通过重复提交旧摘要或伪造摘要绕过内容冲突检测。

### H4｜反向样本缺少结构化候选定义投影

N01–N10大多只有`candidate_claim`和`existing_claim`自由文本，没有与基础样本同等的因果主体、过程、前提、边界、可证伪轴、反事实预言结构。这会使资格审查和身份比较无法在同一语义维度上复核。

建议将反向样本统一为与基础样本相同的claim definition projection结构，不能把自然语言句子当成已完成的定义对象。

## 5. 本轮可保留的修订

- N08零命中时`compared_identity_refs=[]`，并将检索尝试与实际比较对象分开，方向正确。
- N12A的等价证据指向磁脱扣身份，N12B的差异证据端点已改为热脱扣身份，较v0.3清晰；但N12B版本引用仍需修复。
- L04已把旧目录快照结果降为provisional，并要求取得命名空间串行化权、读取最新目录、重新比较后才做最终裁决；方向正确，但缺证据级闭环。
- L01/L02明确admissible、case evidence assessment和formal registration分层，方向正确；L01/L02摘要验证仍未完成。
- L07完整定义投影与新revision要求比v0.3明确。
- fixture_oracle与现场证据的区分继续保留。

## 6. 本轮未做事项

- 未修改v0.4夹具或修订说明。
- 未创建v0.5。
- 未修改回放器、测试、CI、L0、L1或引擎说明书。
- 未运行回放器或CI。
- 未验证生产数据库事务隔离、唯一ID约束或SHA-256实现。
- 未作任何生产身份裁决、现场机理裁决或本案registration裁决。

## 7. 接入门槛

v0.4结论：**不通过**。

下一版至少必须关闭B1–B4；H1–H4应一并处理，避免将相同缺陷带入回放器。完成后再做新一轮独立语义复审。未通过前，不得将v0.4接入回放器，也不得把本轮结构字段完整误报为语义正确。
