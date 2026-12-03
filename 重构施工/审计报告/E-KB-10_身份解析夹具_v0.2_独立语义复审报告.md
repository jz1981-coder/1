# E-KB-10｜身份解析夹具 v0.2 独立语义复审报告

## 1. 审查范围与边界

审查分支：`refactor/four-module-architecture`  
审查基线 HEAD：`fec2f557272d2f2380f72152c1743e2aae4987f7`

审查对象：
- `fixtures/identity_resolution_paired_cases_v0.2.json`
- `fixtures/identity_resolution_adversarial_lifecycle_v0.2.json`
- `E-KB-10_身份解析夹具修订说明_v0.2.md`
- 对照上一轮交叉语义审计 v0.1 的修订要求。

本轮只做独立语义复审与接入门槛判定，不修改夹具、回放器、测试、CI、L0/L1或说明书；不运行回放器，不把夹具预设当作现场证据或生产身份裁决。

## 2. 总体结论

**v0.2：不通过回放器接入门槛；需要第二轮夹具修订。**

v0.2已实质修复上一轮最重要的状态混淆：
- P05不再把序号缺口包装成因果claim，改为观察事实和两条待核关系；
- P12/N11改为`needs_definition`；
- P07/N12把身份定义差异与本案证据不足分开；
- 合成证据明确标记`fixture_oracle`；
- L03增加同revision不同内容摘要冲突反例；
- L04增加原子约束、线性化点和冲突处理描述。

但仍发现3项阻断级问题、4项高优先级问题。主要缺陷是：状态字段虽然被添加，却没有在所有样本中形成统一、互相一致、可由回放器判定的契约；生命周期事件序列也没有完整执行前置资格门槛。

## 3. 阻断级问题

### B1｜N01–N10的identity_resolution不是明确状态，N12内部状态互相矛盾

N01–N10多数把`identity_resolution`写为字符串`expected_as_declared`，而不是`map_existing`、`create_new`、`blocked_unknown`等正式状态。这样无法直接验证字段与`expected`是否一致，也无法形成统一状态枚举约束。

N12则出现更直接冲突：
- `identity_resolution=create_new`
- `catalog_condition`允许目录已有身份时`map_existing`
- `expected`也允许`create_new_or_map_existing_by_catalog`

因此同一个样本同时表达了条件分支和固定状态，且没有把目录条件作为明确输入变量。测试无法判定本次应得到哪一个结果。

**修订要求：**
1. 所有N样本的`identity_resolution`必须使用正式枚举，不能使用`expected_as_declared`等占位词。
2. 条件性预期必须拆成独立子样本，或把目录状态写成显式输入，并用确定性规则计算唯一预期。
3. `expected`与三个正交状态字段必须逐项一致；不得一个字段写固定状态、另一个字段写条件分支。

### B2｜L02绕过claim admissibility前置门槛

L02事件序列为：
`claim_created → claim_revision_created → identity_resolution_started → identity_resolution_decided(blocked_unknown) ...`

没有`admissibility_reviewed`，也没有明确确认claim已达到`admissible`。这与夹具全局断言“观察项和定义不足主张不进入身份解析”冲突。

L01包含资格审查事件，但L02未包含；两条生命周期路径不对称。不能因为L02的初始状态可能隐含合格，就省略可审计的资格状态和事件依据。

**修订要求：**
- L02必须显式给出初始claim资格状态为`admissible`，并在事件序列中体现资格审查/通过；
- 若L02从既有已合格claim开始，应明确引用该claim revision及其已存在的admissibility决策，不能省略前置状态；
- 对所有进入identity_resolution的样本统一检查资格门槛。

### B3｜L04把语义身份等价与数据库唯一键混为一谈

L04将规范化因果主体、必要过程、成立前提、结果边界、反事实判据列为`canonical_comparison_key`，并要求对该键执行唯一约束。

这里存在概念层级风险：
- 唯一约束只能防止相同键值重复写入；
- 机理身份等价是语义判定，不是字段字符串完全相同；
- 同一机理可能有不同术语、不同测量轴或补全前提；
- 两个不同机理也可能共享主体、结果边界和部分前提。

若将语义描述直接作为数据库唯一键，可能产生误合并；若规范化算法不同步，也可能产生重复身份。

**修订要求：**
1. 将“语义比较/身份裁决”与“canonical ID唯一性约束”拆成两个步骤。
2. 唯一约束保护的是已裁决canonical identity的持久化ID/登记键，不应直接替代机理等价判断。
3. 并发请求应先进行语义比较；若都尝试创建，事务唯一约束负责保证只提交一个canonical ID；失败方重新读取胜出ID，再重新比较并映射或阻塞。
4. 明确并发窗口中若两个请求的语义判断尚未完成，唯一约束冲突不能自动推导二者等价。
5. 离线夹具只验证协议约束，不声称证明真实生产数据库并发安全。

## 4. 高优先级问题

### H1｜N样本的三层字段没有形成统一结构

N样本中：
- `claim_admissibility`、`case_evidence_assessment`、`identity_resolution`是字符串；
- P样本则使用包含`status`与`reason`的对象；
- N07/N11/N12另有不同的特例字段。

状态含义可以相同，但结构不一致会导致回放器必须为P/N分别写解析分支，也容易漏掉状态理由和证据引用。

**修订要求：**统一为对象结构，例如`{status, reason, evidence_refs}`；不适用层仍显式使用`not_applicable`，并明确其数据形态。

### H2｜N03/N04/N05/N09的正向等价依据仍未结构化

本版为N样本添加了`evidence_provenance=fixture_oracle`，但这只是样本级来源标签。正向等价内容仍在`positive_equivalence`自由文本字段内，没有逐条`evidence_ref`、`evidence_kind`、`compared_endpoints`和`criterion`。

这意味着上一轮H1只在P样本中得到部分修复，没有覆盖反向近邻样本。

**修订要求：**正向等价证据与正向独立证据统一采用相同证据对象结构；每条证据绑定候选claim revision和对照mechanism定义版本。若证据仅是合成语义预设，继续标记`fixture_oracle`，不能因此声称具备现场可核验性。

### H3｜P12在claim资格不通过时仍保留身份比较对象和覆盖回执

P12的`claim_admissibility=needs_definition`且`identity_resolution=not_applicable`，但仍保留：
- `comparison_identities`中的SYN-M-012；
- `coverage`中的scope/catalog/比较对象；
- 针对M013/M014的未解决身份关系。

这会让执行器或后续维护者误以为身份比较已经启动，只是最终状态标记为不适用。

**修订要求：**
- 若该信息只是解释为什么主张定义不足，应移到`deferred_comparison_context`或类似非执行字段，并明确`not_executed`；
- 不得将未达到admissibility的样本同时表示为已执行身份覆盖比较；
- 资格审查通过前，identity层不得产生正式比较覆盖完成回执。

### H4｜L01/L02的补证事件缺少revision内容不变的可验证约束

L01/L02声明`claim_revision_impact=evidence_only`，但没有内容摘要/不可变版本指针，无法证明补证前后claim定义确实相同。

仅写一条`evidence_only`标签，不足以防止定义变化被错误地塞进同一claim revision。

**修订要求：**
- 记录补证前后`claim_revision_id`与`content_digest`；
- `evidence_only`要求revision ID与定义内容摘要保持不变；
- 若定义字段摘要改变，必须转入`claim_definition_changed`并创建新revision；
- L07也应对比R1/R2摘要，证明旧判决没有继承。

## 5. 可保留的修订

1. P05/N07观察事实与关系未知分离的方向正确；P05已移除身份比较对象和覆盖回执。
2. P12/N11使用`needs_definition`的方向正确。
3. P07同时表达身份层`create_new`与本案证据`insufficient`，状态正交方向正确。
4. N12已加入磁/热脱扣的合成正向物理差异说明，并把本案证据缺口单列；但其身份预期仍须按B1拆成确定分支。
5. P10零命中且覆盖不完整仍阻止create_new，原则正确。
6. L03增加同revision不同内容摘要冲突反例，方向正确；但需明确内容摘要的计算对象与不可变性。
7. L05/L06区分活动registration复用与终态后新建registration，方向正确；仍需补充多活动registration/快照冲突阻塞分支。
8. L04已意识到需要原子提交和唯一性保护，但必须按B3分开语义裁决与数据库唯一约束。

## 6. 修订优先级

建议下一轮按以下顺序修订：

1. 先统一P/N样本三层字段的schema和正式状态枚举（B1、H1）。
2. 修复L02资格门槛（B2）。
3. 把L04语义身份裁决与持久化唯一键约束拆开（B3）。
4. 补齐N03/N04/N05/N09正向等价证据结构（H2）。
5. 把P12未执行的比较上下文与真正的覆盖回执分离（H3）。
6. 为L01/L02/L07增加claim定义内容摘要与revision不变性判据（H4）。
7. 再做第二次独立复审；通过后才考虑对照runtime_trace.py设计回放事件契约。

## 7. 最终接入裁决

**v0.2独立语义复审：不通过。**

本轮发现的阻断点不是要求推翻三层正交状态设计，而是要求把它落实为跨样本统一、前置门槛完整、身份比较与存储约束分离的可判定契约。

当前不允许：
- 接入回放器；
- 修改正式事件白名单；
- 声称L04已证明生产并发安全；
- 把N12身份create_new当作本案磁脱扣成立；
- 把P12的未执行比较上下文当作覆盖完成；
- 将`fixture_oracle`表述为现场证据。

本轮未修改夹具、回放器、测试、CI、L0/L1或引擎说明书；未运行测试；未作生产身份裁决。
