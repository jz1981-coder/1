# E-KB-10 身份解析夹具 v0.5 修订说明

## 基线与定位

- 分支：`refactor/four-module-architecture`
- 父版本：v0.4
- 本版本是待第五轮独立语义复审的设计夹具，不是生产规则、真实KB目录或已执行回放结果。
- v0.1–v0.4及既有审计报告全部保留，不覆盖。

## 新增文件

1. `重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.5.json`
2. `重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.5.json`

样本范围沿用父版本：基础成对样本12组、反向样本13组、生命周期样本8组。

## 对第四轮阻断项的修订

### B1 / H4｜成对样本与反向样本的实际比较身份和定义版本闭环

- P01–P09、P11的对照身份补齐完整定义投影和不可变定义版本；所有比较证据端点绑定候选claim revision和精确identity ID。\n- N01–N06、N09、N10增加结构化候选定义投影及对照身份定义投影。
- 每个对照身份具有稳定`mechanism_id`、不可变`mechanism_definition_revision_id`和完整定义投影：因果主体、因果过程、运行前提、结果边界、可证伪轴、反事实预言。
- 证据端点改为`claim_revision:<revision_id>`和`identity:<mechanism_id>`，不再使用`comparison:<自由文本>`。
- 每项比较证据的`claim_ref`、`compared_endpoints`和`mechanism_definition_revision_refs`明确绑定实际比较对象；coverage比较身份清单与证据端点/版本引用一致。
- N07仍是观察项，明确标记`observation_only`，不伪造机理定义或身份比较。
- N08保留零命中语义：有结构化候选定义，但实际比较身份为空，不因零命中虚构对照身份。

### B2｜L01/L02定义投影可重算

- 删除`FIXTURE-DIGEST-*`摘要令牌。
- 补证前后快照保留完整定义投影；`content_digest`置空且明确`digest_authority=none`，不得作为断言依据。
- 以规范化完整投影的结构比较判断定义是否变化；生产实现若需摘要，应由服务端重算规范化字节的SHA-256。
- 补证仅改变证据、不改变定义投影时沿用原claim revision；定义投影变化必须产生新revision。

### B3｜N12B实际比较版本引用

- N12B正向差异证据和覆盖证据只引用实际比较的热脱扣身份`SYN-M-THERM-001`及其定义版本。
- 目录中缺失的磁脱扣身份不进入证据端点或定义版本引用。

### B4｜L04并发证据闭环

- A/B各有独立claim、revision、request ID和最终decision ID。
- A的最终`create_new`引用正向差异证据及覆盖证据。
- B的最终`map_existing`引用B claim revision与A胜出身份定义版本之间的正向等价证据。
- 事件、证据、裁决和提交结果通过request ID及claim revision关联；事件记录带decision ID。
- 正常命名空间串行化、读取最新目录、重新比较路径，与唯一键冲突后的异常恢复支路分开。
- 唯一键冲突本身不构成语义等价证据。

### H1｜P03观测轴类型纠正

- P03原`falsifiable_axis`条目改为`observation_axis_mapping`。
- 明确它只描述测量/观测轴映射，不是机理定义差异，不得支持`create_new`。

### H2｜L01/L02生命周期事件证据引用

- 增加事件级`decision_id`、`evidence_refs`、`claim_revision_id`和适用的`mechanism_definition_revision_refs`。
- 为初始blocked_unknown、补充证据、最终map_existing/create_new补入对应证据对象。
- 历史blocked_unknown作为独立历史决策保留，不被最终决策覆盖。

### H3｜L03服务端幂等重算

- 幂等键不再信任调用方`content_digest`。
- 服务端从完整定义投影重算规范化内容与摘要；同revision同投影幂等复用，同revision不同投影拒绝冲突。
- 增加伪造调用方摘要的正反测试向量。

## 当前核验边界

本轮已将v0.5文件写入GitHub并回读解析。已检查：
- 两个JSON均可解析，schema_version为0.5。
- N01–N10均有候选投影或明确的观察项例外；N08零命中时无比较身份。
- N01–N10不存在`comparison:`自由文本端点，所有比较证据均有claim与定义版本绑定字段。
- N12B版本引用仅含热脱扣身份。
- L01/L02不再含旧摘要令牌，事件引用的证据对象已补齐。
- L03存在服务端重算契约。
- L04包含A/B独立请求、事件、证据、最终裁决和提交结果关联。
- P03观测轴证据类型为`observation_axis_mapping`。

**这些是文件结构与引用闭环核验，不是第五轮独立语义复审通过，不是回放器测试或CI结果。**

## 未做事项

- 未修改回放器、测试、CI、L0、L1或引擎说明书。
- 未运行回放器或CI。
- 未证明生产数据库事务隔离、并发安全或服务端摘要实现。
- 未裁决真实身份目录、现场机理或本案registration。
- v0.5已通过第五轮独立语义复审，达到回放器接入语义门槛。审计报告：\n\n`重构施工/审计报告/E-KB-10_身份解析夹具_v0.5_第五轮独立语义复审报告.md`\n\n该结论不代表回放器测试或CI通过；接入施工仍须先把本报告的语义约束转写为回放器契约并单独审查。
