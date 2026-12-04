# E-KB-10 身份解析夹具 v0.3 修订说明

## 基线与定位

- 分支：`refactor/four-module-architecture`
- v0.2复审基线：`ecec5579de157fcb55b601c324e9b0a01c6d1c75`
- v0.3修订后基线（本说明提交前）：`bef1473c164688492f6a86b61fdf87a46e543f5d`
- 父版本：v0.2
- v0.1/v0.2及其审计报告均保留，不覆盖。
- 本版为待独立复审的设计夹具，不是生产规则、真实KB目录或已执行回放结果。

## 新增文件

1. `重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.3.json`
2. `重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.3.json`

样本数量：基础12组、反向13组（N12拆为N12A/N12B）、生命周期8组（新增L08）。

## 修订内容

### 1. P/N统一四层状态对象

P与N样本统一使用：
- `claim_admissibility`
- `case_evidence_assessment`
- `identity_resolution`
- `formal_registration`

每层均为`{status, reason, evidence_refs}`对象，状态值按顶层`state_schema`枚举。预期结果逐层重复四个状态，供一致性检查。身份解析与正式registration保持分离。

### 2. N样本明确状态和证据

- N01/N02/N10：`create_new`，逐条结构化正向独立证据；
- N03/N04/N05/N09：`map_existing`，逐条结构化正向等价证据；
- N06：型号间身份命名空间政策未定义，`blocked_unknown`；
- N08：零命中且覆盖不完整，`blocked_unknown`；
- N07：观察/关系记录，不进入身份解析；
- N11：`needs_definition`，不进入身份解析；
- N12拆为两个确定性分支：
  - N12A：目录已有等价磁脱扣身份，`map_existing`，增加对磁脱扣身份的正向等价证据；
  - N12B：声明范围内无等价身份，`create_new`，有正向差异证据。
  两者本案证据均为`insufficient`，均不创建正式registration。

N样本的覆盖回执统一补充scope、目录版本、比较对象、排除理由、覆盖依据、未解决身份和决策限制。N07/N11明确`execution_status=not_executed`。

### 3. P12未执行比较上下文隔离

P12移除已执行的`comparison_identities`、`coverage`和身份关系记录。潜在未来比较对象只放入`deferred_comparison_context`，标记`not_executed`。资格通过前不生成身份覆盖回执。

### 4. L02资格门槛

L02事件序列补入`admissibility_reviewed(admissible)`，身份解析只能在资格审查通过后启动。

### 5. L04语义裁决与持久化唯一性分离

分为两个层次：
- 语义身份比较与裁决；
- canonical mechanism_id持久化及唯一ID约束。

进一步明确并发create_new必须在同一目录/命名空间的串行化提交区内重新读取最新目录并重新比较。后提交请求若发现前一请求已创建等价身份，则映射到胜出身份；若语义不同且证据、覆盖充分，才可创建另一个身份；仍不确定则blocked_unknown。

数据库ID唯一约束只防止ID重复，不承担机理语义去重；唯一键冲突本身不证明语义等价。离线夹具不证明生产数据库并发安全。

### 6. Revision内容不变性

L01/L02补充补证前后的claim revision、定义投影和摘要一致性约束；L07补充R1/R2定义投影与不同摘要，明确旧身份决策不得继承。

注意：`FIXTURE-DIGEST-...`是明确标记的合成夹具令牌，用于验证样本中“定义不变/定义变化”的逻辑，不是密码学哈希。生产实现必须对规范化定义字段计算密码学摘要，并校验摘要与内容一致。

### 7. Registration冲突

L05补充多活动registration或快照不一致时阻塞复用；新增L08独立冲突样本。不得任意挑选活动registration、创建额外活动registration或静默改写历史。

## 本轮结构核验

对GitHub回读的v0.3文件进行结构性检查：
- P/N共25个样本的四层状态对象形态完整；
- 所有样本的`expected`与四层状态一致；
- 非admissible样本均未进入身份解析；
- create_new样本均具有正向差异证据和声明范围完整覆盖；
- map_existing样本均具有正向等价证据；
- P12未保留身份覆盖回执；
- L02资格审查事件先于身份解析；
- L04语义比较与持久化唯一性已分层；
- L01/L02摘要相同，L07 R1/R2摘要不同；
- L08存在。

**上述仅为夹具文件结构与预设一致性检查，不是回放器测试、CI结果或独立语义复审通过。**

## 未做事项与接入门槛

- 未修改回放器、测试、CI、L0/L1或引擎说明书；
- 未运行回放器或CI；
- 未证明生产数据库并发安全；
- 未裁决真实身份目录或现场机理；
- v0.3仍须独立语义复审，通过前不得接入回放器。
