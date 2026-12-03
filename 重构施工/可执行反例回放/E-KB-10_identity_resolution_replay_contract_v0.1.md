# E-KB-10 身份解析回放契约 v0.1（施工前语义映射）

## 1. 文档目的与状态

本契约把已通过第五轮独立语义复审的 E-KB-10 v0.5 设计夹具，转写为后续回放器可执行的输入约束、引用完整性约束、状态转换约束和反例拒绝条件。

- 语义来源：`fixtures/identity_resolution_paired_cases_v0.5.json`、`fixtures/identity_resolution_adversarial_lifecycle_v0.5.json`。
- 语义审计：`审计报告/E-KB-10_身份解析夹具_v0.5_第五轮独立语义复审报告.md`。
- 当前状态：身份解析回放器已实现并接入 `validate_fixture_pair`；六样本逐维 pilot、P01/P02 exploit 回归、N12 特殊分支校验已通过 CI。v0.5 的 33 个样本集合已执行结构回放；10 个未纳入 pilot 的旧 map/create 结论已明确标记为合成旧 oracle、禁止作为生产决策。生产 L0/L1 接线仍未完成。
- 本文不是生产身份解析协议，不授权修改 L0/L1，不定义生产数据库表结构，也不裁决任何真实物理机理。

第五轮语义复审通过只说明夹具语义达到接入门槛。它不等于本契约已通过审查，更不等于回放器或生产引擎已实现。

## 2. 实施边界与模块拆分

建议新增独立校验模块 `identity_resolution_replay.py`，不要把身份解析夹具语义直接塞进现有 `runtime_trace.py`。

原因：
1. 现有 `runtime_trace.py`校验标准化运行事件信封、四模块权限、身份快照、动作链、候选视图和KB迁移事件。
2. E-KB-10 v0.5是身份解析夹具数据模型，包含claim revision、定义投影、证据对象、比较覆盖、四层状态及生命周期事件。
3. 两者输入形态和状态所有权不同。应由独立模块校验身份解析夹具，再由上层测试组合运行；不得让夹具oracle冒充生产runtime事件。
4. 不改变现有 `validate_runtime_events` 的既有职责、事件白名单或旧测试语义。

建议公开接口：

```python
def validate_identity_resolution_fixture(
    fixture: dict[str, Any],
    *,
    fixture_kind: str,
) -> list[str]:
    ...
```

`fixture_kind`只允许明确的`paired`或`adversarial_lifecycle`。未知类型、未知schema版本、缺失关键顶层字段一律失败关闭。校验器只读输入，不修复、不补默认值、不重写fixture。

## 3. 统一对象模型

### 3.1 四层状态必须分开

每个适用样本分别校验：

1. `claim_admissibility`：主张定义资格。
2. `case_evidence_assessment`：本案证据评价。
3. `identity_resolution`：候选定义与既有身份关系。
4. `formal_registration`：本案正式登记，独立步骤。

硬约束：
- admissible只说明定义充分，不代表现场机理成立。
- case evidence insufficient不得自动降级claim admissibility。
- identity map_existing/create_new不得隐式创建本案formal registration。
- claim admissibility不是admissible时，不得执行身份比较或产生正式身份决策。
- observation_only与needs_definition样本不得进入身份解析。
- fixture oracle证据不得被解释为现场证据。

### 3.2 Claim revision与定义投影

每个可比较claim revision必须绑定一个完整定义投影，至少包含：

- `causal_subject`
- `causal_process`
- `operating_preconditions`
- `result_boundary`
- `falsifiable_axis`
- `counterfactual_prediction`

每个字段按类型校验；必需文本不得为空，前提和判读轴必须是非空数组。不能用自然语言摘要或自由文本替代结构化投影。

同一claim revision在补充证据前后定义投影未改变时，revision保持不变；定义投影任何实质字段变化时必须产生新revision。不得用证据数量、证据评价变化或调用方摘要字段单独决定定义revision变化。

### 3.3 对照身份定义

每个实际参与比较的既有身份必须同时提供：
- 稳定`mechanism_id`；
- 不可变`mechanism_definition_revision_id`；
- 完整定义投影。

不得只给身份名称、自然语言描述、比较标签或检索命中标题。没有实际比较的身份不得出现在该证据对象的端点或定义版本引用中。

### 3.4 规范化摘要与幂等

摘要只能由校验器按固定规范从完整定义投影重算。规范化规则必须固定字段集合、键排序、Unicode处理、数组顺序规则和序列化编码；数组只有在该字段语义明确为集合时才允许排序，否则保留原顺序。

- 调用方提供的digest不能作为可信事实。
- fixture中的旧`FIXTURE-DIGEST-*`、`fixture_oracle_token`不得参与相等性、幂等性或revision判断。
- 同revision、同规范化投影：允许幂等重复。
- 同revision、不同规范化投影：必须报告revision内容冲突。
- 不同revision、相同投影：是否允许作为显式新revision，按夹具声明规则校验，不自动折叠。

## 4. 证据对象与引用闭环

### 4.1 证据对象最低字段

每个证据对象至少需要：
- 唯一非空`evidence_ref`；
- `evidence_kind`；
- `claim_ref`，指向精确claim revision；
- `compared_endpoints`；
- `mechanism_definition_revision_refs`；
- `provenance`；
- 可解释的statement/criterion。

证据引用必须解析到当前fixture中唯一对象。重复ref、悬空ref、引用错误revision、跨样本误引用均失败。

### 4.2 端点规范

实际比较证据端点只能采用精确引用：
- `claim_revision:<claim_revision_id>`
- `identity:<mechanism_id>`

禁止：
- `candidate:<自由文本或别名>`
- `comparison:<自然语言>`
- `compared_identity_set`
- 未注册的身份名称或目录标签。

对每项实际身份比较，必须同时满足：
1. 证据端点包含候选claim revision；
2. 证据端点包含实际比较的identity ID；
3. `mechanism_definition_revision_refs`逐个引用该身份实际比较的不可变定义版本；
4. 覆盖记录声明该身份属于实际比较范围；
5. 上述三类引用逐项一致，不多、不少、不串位。

只引用claim、不引用identity的证据仅可用于资格审查、case evidence评价或尚未发生身份比较的未解决关系；不得伪装成正向等价/差异比较证据。

### 4.3 证据类别的语义约束

- `positive_equivalence`：必须比较完整定义投影，并有正向因果等价依据。相同结果、相似术语或相同观测轴不够。
- `positive_distinction`：必须指出必要因果主体/过程/前提/边界中的真实差异，并给出可区分的证伪预言。单纯排除等价、零命中或观测轴差异不够。
- `observation_axis_mapping` / `measurement_axis_difference`：只表达观察/测量维度差异，不得作为positive_distinction，不得单独支持create_new。
- `comparison_coverage`：说明声明范围内哪些身份实际比较完毕；不能外推生产KB完整性。
- `unresolved_relation` / `coverage_gap`：记录尚未解决的关系或范围缺口，不得被解释为等价或差异。
- `claim_definition_review`：只支持admissibility。
- `case_evidence_assessment`：只支持本案证据评价。

### 4.4 create_new / map_existing / blocked_unknown证据门槛

- `map_existing`：必须引用至少一项正向等价证据，并绑定胜出identity及其定义revision。
- `create_new`：必须同时引用正向差异证据和明确覆盖证据。覆盖证据的范围与实际比较对象逐项一致。
- `blocked_unknown`：必须引用明确未解决关系或覆盖缺口证据；不得创建身份，也不得把未比较身份塞进定义版本引用。
- 零命中：`compared_identity_refs=[]`；搜索尝试/搜索域单独记录。零命中不能生成正向差异证据。
- `closed_no_identity`：必须有其自身适用条件和支持证据，不得作为缺少证据时的默认出口。

## 5. 生命周期与追加事件

### 5.1 事件通用字段

生命周期`event_records`中的每个事件必须至少有：
- `event_id`：样本内唯一；
- `event_type`：与`event_sequence`同位置逐项一致；
- `decision_id`：非空；
- `claim_revision_id`：绑定该事件作用的精确revision；
- `evidence_refs`：引用已存在证据对象；允许空数组仅限不产生语义判断的纯创建/接收类事件；
- `mechanism_definition_revision_refs`：只包含该事件实际比较或裁决涉及的身份定义版本。

事件记录数量必须与事件序列相同，顺序必须完全一致。不得只用`event_sequence`文本声明代替事件对象。

### 5.2 历史不可覆盖

- blocked_unknown是历史决策事件；补证后只能追加新的关系评价/身份决策事件。
- 新决策不得覆盖、改写或删除旧决策。
- 每个事件的claim revision、decision ID和证据引用必须自洽。
- 不得把最终map_existing/create_new结果反写成早期事件的既定事实。

### 5.3 L01/L02补证

L01/L02必须独立记录：
- claim admissibility及其证据；
- case evidence assessment及其证据；
- 初始blocked_unknown及未解决关系证据；
- 补证事件及补充证据；
- 新的关系评价、正向等价/差异证据；
- 最终身份决策及其证据；
- 适用的对照定义revision。

L01的等价判断必须以完整定义投影为基础；L02的create_new必须以正向因果差异和声明范围覆盖为基础。不得因case evidence insufficient改变定义资格。

### 5.4 L03幂等

L03必须包含同revision相同投影的幂等正例，以及同revision不同投影的冲突反例。验证必须由校验器重算规范化投影完成，不得信任fixture或调用方提供的摘要。

### 5.5 L04并发语义

L04校验两条独立claim/revision/request链：
- A先通过命名空间串行化取得最终裁决权，读取最新目录后重新比较；若有正向差异和覆盖，A可create_new。
- B在A提交后读取胜出身份，使用B自己的claim revision与A胜出身份定义revision做正向等价比较，再map_existing。
- A/B每个事件均绑定各自request ID；事件、证据、决策和提交结果可关联。
- 正常串行化路径不得依赖唯一键冲突才成立。
- 唯一键冲突只属于异常恢复支路，不能与正常路径混写。
- A的create_new必须引用正向差异+覆盖证据；B的map_existing必须引用B revision到A胜出身份revision的正向等价证据。
- 提交结果必须回指对应最终decision及canonical identity revision。

本契约只校验夹具中声明的线性化顺序和引用闭环，不证明生产数据库确实提供事务隔离或原子性。

## 6. 回放器断言清单

实现时按以下分组输出稳定错误码；错误文本可变，错误码应稳定，便于测试。

| 断言组 | 必须拒绝的情况 | 建议错误码 |
|---|---|---|
| 顶层结构 | 未知schema、缺字段、未知fixture_kind | IR-SCHEMA-* |
| 四层状态 | 层间越权推导、非法枚举、非admissible仍比较 | IR-STATE-* |
| Claim定义 | 缺定义字段、revision与投影冲突、观察项伪装机理 | IR-CLAIM-* |
| 身份定义 | 实际比较身份缺稳定ID/定义revision/完整投影 | IR-IDENTITY-* |
| 证据对象 | 重复ref、悬空ref、claim revision错配 | IR-EVIDENCE-* |
| 比较端点 | 自由文本端点、身份端点与版本引用不闭合 | IR-ENDPOINT-* |
| 覆盖范围 | create_new无覆盖证据、coverage与实际比较身份不一致 | IR-COVERAGE-* |
| 证据语义 | 零命中支持差异、观测轴支持create_new、map_existing无正向等价 | IR-SEMANTIC-* |
| 历史事件 | event_sequence与event_records不一致、事件无decision/revision绑定、覆盖历史决策 | IR-EVENT-* |
| 幂等 | 同revision不同定义投影被接受、信任调用方digest | IR-IDEMPOTENCY-* |
| 并发 | L04 A/B claim混用、B无胜出身份等价证据、正常路径依赖唯一键异常 | IR-CONCURRENCY-* |
| 来源边界 | fixture_oracle被标为field evidence或生产证据 | IR-PROVENANCE-* |

## 7. 必须具备的正反例测试

### 正例
1. 基础样本12组按各自状态合法通过。
2. 反向样本中N07 observation_only合法保持无身份比较。
3. N08 zero_hit且实际比较身份为空，合法通过。
4. N12A正向等价映射；N12B只比较热脱扣身份并凭正向差异及覆盖创建新身份。
5. L01补证后map_existing，历史blocked_unknown保留。
6. L02补证后create_new，定义资格与case evidence状态不混淆。
7. L03同revision同规范化定义投影幂等通过。
8. L04正常串行化路径A create_new、B map_existing通过。
9. L04唯一键冲突异常恢复支路独立通过。

### 反例
1. N01–N10任一对照身份缺定义投影或定义revision。
2. 证据端点写自由文本comparison或compared_identity_set。
3. 端点引用身份A而定义版本引用身份B。
4. coverage列身份A，证据端点/版本却指向身份B。
5. create_new缺正向差异证据或缺覆盖证据。
6. map_existing只凭结果相同、名称相似或目录命中。
7. 零命中被提升为正向差异。
8. observation_axis_mapping被纳入positive_distinction。
9. 历史blocked_unknown被覆盖或删除。
10. L01/L02事件缺证据引用、decision ID或claim revision。
11. 同revision不同完整定义投影被当成幂等重复。
12. 调用方提供伪造digest影响幂等判断。
13. L04 B复用A的claim revision，或未比较A胜出身份就map_existing。
14. L04 A没有覆盖证据却create_new。
15. L04正常串行化流程必须先发生唯一键冲突才可完成。
16. fixture_oracle证据被冒充现场证据。

测试还必须验证错误是由相应语义断言触发，而不是仅因JSON解析失败或其他无关字段缺失而“碰巧失败”。

## 8. 实施顺序与停机条件

1. 独立审查本文契约，尤其是规范化规则、事件必填条件、状态映射及L04线性化语义。
2. 审查通过后，先实现纯函数校验模块，不改现有runtime_trace。
3. 为校验模块编写正反例单元测试；逐条覆盖第6、7节。
4. 将现有v0.5夹具接入测试，记录每个样本的通过/拒绝原因。
5. 独立复审实现与测试是否忠实表达本契约。
6. 再运行完整现有53项回放器测试及新增身份解析测试。
7. 更新README，明确身份解析校验层的边界和实际测试数量。
8. CI通过后才可称“夹具回放契约测试通过”；仍不得称生产身份解析已验证。

任一步发现契约与v0.5夹具不一致，应停在该处，登记语义差异并修订契约/夹具；不得为了让测试通过而削弱语义约束。

## 9. 明确不在本轮范围内

- 不修改L0、L1、引擎说明书或生产规则。
- 不修改现有runtime_trace.py和test_contract_replay.py。
- 不连接生产KB、PLC、保护器或现场系统。
- 不做真实身份登记、合并、拆分或机理生死裁决。
- 不把fixture replay通过等同于生产运行时执行正确。
