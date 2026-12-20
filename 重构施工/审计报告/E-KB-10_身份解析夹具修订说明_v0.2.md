# E-KB-10 身份解析夹具修订说明 v0.2

## 1. 修订定位

本版依据《E-KB-10_身份解析夹具交叉语义审计_v0.1.md》修订。v0.1原始文件保持不变；本版是待独立复审的设计夹具，不是生产规则、真实KB目录或已执行回放结果。

基线分支：`refactor/four-module-architecture`
修订前HEAD：`db1e7a6c6c6574ef7ecf6c0b492bf9273a50b434`

## 2. 修订文件

- `重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.2.json`
- `重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.2.json`

## 3. 三层正交状态

每个适用样本分别表达：
- `claim_admissibility`
- `case_evidence_assessment`
- `identity_resolution`

不适用层显式标记`not_applicable`。定义充分不代表本案成立；本案证据不足不代表身份关系未知；观察项和定义不足的主张不进入身份解析。

## 4. 关键样本修订

### P05 / N07
删除将“原始事件序号缺口”包装成待解析因果claim的做法。分别保留：
- 采集状态记录间歇停摆；
- 原始事件序号缺口。

另建两条独立待核关系：
- `direct_causal_link(E2,E3)`
- `same_underlying_process(E2,E3)`

两者均为`undetermined/open`。没有合格因果claim，不创建mechanism_claim，不进入身份解析。

### P12 / N11
P12标记`claim_admissibility=needs_definition`；N11列出“异常”缺少的因果过程、成立前提、结果边界和反事实判据。两者身份解析均为`not_applicable`，不再用`blocked_unknown`代替主张定义不足。

### P07 / N12
把身份差异与本案证据评价拆开。热脱扣和磁脱扣属于不同物理触发机理；本次是否由磁脱扣引起单独标记`case_evidence_assessment=insufficient`。身份层依目录决定`map_existing`或`create_new`，不因本案记录缺失而身份未知；身份创建也不自动创建正式registration。

## 5. 证据和覆盖可追溯性

比较证据结构化为：
- `evidence_ref`
- `evidence_kind`
- `compared_endpoints`
- `criterion`
- `provenance`

合成预设一律标记`fixture_oracle`，不得伪装现场证据。覆盖回执补充：
- `scope_id`
- `catalog_version`
- `compared_identity_refs`
- `excluded_identity_refs_with_reasons`
- `coverage_basis`
- `unresolved_identity_refs`
- `decision_limitations`

## 6. 生命周期和并发

- L01/L02补证但定义未变：`claim_revision_impact=evidence_only`，同一claim revision追加评价。
- L07定义实质变化：`claim_revision_impact=claim_definition_changed`，必须创建新claim_revision并重新资格审查。
- L03增加同revision ID、不同内容摘要的冲突反例。
- L04明确唯一性作用域、规范化比较键、原子唯一约束、线性化点和冲突后重新映射/阻塞策略。离线夹具不能证明生产并发安全。

## 7. 未做事项与接入门槛

本次仅修订设计夹具：
- 未修改v0.1原件；
- 未修改回放器代码、测试或CI；
- 未修改L0/L1、引擎说明书或生产规则；
- 未运行回放测试；
- 未裁决真实身份目录或本案物理机理。

下一步必须由独立复审逐项检查状态正交性、样本预期、证据来源结构、覆盖回执、revision语义及并发约束。复审通过前不得接入回放器。
