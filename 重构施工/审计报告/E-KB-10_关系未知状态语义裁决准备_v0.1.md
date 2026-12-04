# E-KB-10｜“关系未知”状态语义裁决准备 v0.1

## 1. 本轮目的与边界

承接：
- `D1-B_T01_F1_硬失败专项复盘_v0.1.md`
- `E-KB-10_机理身份资格契约审查_v0.1.md`

本轮只提出“关系未知”的语义模型与裁决建议，不修改生产 L0/L1，不修改回放器、测试或 CI，不批准 D1-A/D1-B，也不创建任何真实案件机理身份。

本稿是待裁决设计提案，不是现行规则。

## 2. 本轮裁决焦点

必须避免把以下三种命题混成二态判断：

1. 已证明两个因果机理独立；
2. 已证明两个机理定义等价/同一；
3. 现有证据不足以判断二者关系。

第三种不是前两种的弱化表达，也不是系统错误或空值。它是有明确语义的待核状态。

**建议裁决：将“关系未知”建模为独立的待核关系记录（unresolved relation record），而不是把 unknown 直接写进 mechanism_id、registration_id、revision_id，也不把它伪装成 split/merge 事件。**

## 3. 为什么不把 unknown 直接挂在 mechanism_id 上

mechanism_id 的职责是稳定标识一个已经定义的机理身份。若把“与另一个机理的关系未知”写进 mechanism_id 本身，会混淆：
- 机理定义身份；
- 两个身份之间的关系判断；
- 当前案件证据状态；
- 后续判断变化的历史。

关系可能随新证据从 unknown 变为 distinct、equivalent，甚至发现原先提出的其中一个主张不成立。身份定义不应因关系状态变化而被重写。

同理，不建议把 unknown 作为 registration 的生命周期状态。registration 状态描述本案该机理实例的诊断状态，不应兼任两个机理主张之间的关系状态。

## 4. 建议的数据层与关系对象

### 4.1 Observation

观察事实独立登记。观察项可被多个证据轴或机理主张引用，不直接生成 mechanism_id。

最低语义字段建议：
- observation_id
- source/evidence_ref
- observed_subject / node
- observed_field
- time_window
- raw_value_or_statement
- epistemic_status（事实、推断、未知等）

### 4.2 Evidence axis

证据轴表达一个可核验的判读目标，不等于机理身份。

最低语义字段建议：
- evidence_axis_id
- discrimination_target
- supporting_observation_ids
- counter_observation_ids
- scope/time_window
- falsification_condition

同一机理主张允许关联多个证据轴；不同证据轴不自动构成不同机理。

### 4.3 Mechanism claim

建议将待审查的因果主张与正式 mechanism_id 分离。

- `mechanism_claim_id`：临时、可版本化的机理主张标识，不代表正式机理身份。
- `causal_claim`：明确因果主张。
- `required_preconditions`：成立前提。
- `causal_path_or_boundary`：因果路径或边界。
- `predicted_observations`：成立时应出现的观察。
- `falsification_conditions`：可证伪条件。
- `evidence_axis_ids`：支撑/反向判读轴。
- `qualification_status`：draft / qualified / rejected / unresolved（具体枚举待总契约裁决）。

只有通过身份资格审查的主张，才可映射或创建正式 mechanism_id。未通过或尚未判定的 claim 可以保留，但不得进入正式机理登记、候选机理计数或正式分数结算。

### 4.4 Unresolved relation record

建议作为独立对象，关系端点采用有类型引用，以便记录不同层级的待核关系：

- `relation_record_id`
- `endpoint_a`：`{type, id}`
- `endpoint_b`：`{type, id}`
- `relation_question`：待判定的问题，例如 causal_link / same_mechanism / independent_causes / equivalent_claims
- `relation_status`：unknown / supported / refuted / superseded（枚举仍待裁决）
- `basis_observation_ids`
- `missing_discriminators`
- `scope`：设备、节点、时间窗或适用范围
- `review_trigger`：什么新证据或事件会触发重审
- `created_at / updated_by / revision`：留痕信息

该对象记录的是“目前对某个关系问题的认识状态”，不创建端点身份，不替代端点自身的资格审查。

建议关系对象支持的端点：
- observation ↔ observation：例如两个观察是否存在直接因果联系；
- evidence_axis ↔ evidence_axis：两个判读轴是否独立、重叠或相互依赖；
- mechanism_claim ↔ mechanism_claim：两个因果主张是否独立或等价。

但必须限制：端点类型不同，关系问题的语义也不同；不能把“观察之间因果联系未知”直接推导成“机理身份关系未知”，更不能直接推导成 split/merge。

## 5. T01/F1 的正确落点

T01 中：
- E2：采集状态记录间歇停摆；
- E3：原始事件序号出现缺口。

建议登记：
1. E2、E3 各自保留为独立 observation；
2. 两者分别作为 M-SAMPLE 候选的证据轴/观察支撑，不因字段不同创建两个 mechanism_id；
3. 暂不创建“E2机理”和“E3机理”两个正式 mechanism_claim，因题面没有给出两条独立因果主张；
4. 建立一个观察关系待核记录，问题为“E2停摆与E3序号缺口是否存在直接因果联系/是否由同一采集链失效过程产生”，状态为 unknown；
5. M-SAMPLE 本身仍是一个待核因果主张，内部精确失效位置及 E2/E3 关系未决；
6. M-TIME 与 M-SAMPLE 因因果主张和判读轴不同，分别接受资格审查；二者不因同一时间窗而合并。

注意：第4项的 unknown 只表示 E2/E3 之间的具体关系尚未确定；它不表示“已证明同源”，也不表示“已证明独立”。

## 6. 关系状态转换建议

关系状态不是机理身份状态。建议只允许基于新证据产生追加式状态转换：

| 当前状态 | 新证据达到的条件 | 后续关系状态 | 身份层影响 |
|---|---|---|---|
| unknown | 证明两个主张具有独立因果机制及可区分成立条件/反事实 | supported: distinct | 通过资格审查后，才允许建立两个正式 mechanism_id 或执行正式 split |
| unknown | 证明两个主张是同一因果定义的重复表达，且证据适用性可统一 | supported: equivalent | 通过 merge 资格审查后，才允许 canonical/alias 处理 |
| unknown | 只证明二者相关、共现或处于同一 chain_id | 仍为 unknown | 不允许据此 split 或 merge |
| unknown | 证据只支持其中一个主张，另一个缺乏支持 | relation 可标记未决/不适用，另行处理 claim 状态 | 不得把 claim 被反证误记成身份合并 |
| supported | 后续出现冲突证据 | 新建关系修订/重审记录 | 保留历史，不覆盖旧判断 |

这里的 supported: distinct / supported: equivalent 是关系判断结果，不是直接的 mechanism lifecycle 状态。具体事件名称与枚举须在总契约中统一。

## 7. 与现有身份三键及 split/merge 的衔接

建议边界如下：

- `mechanism_claim_id`：身份资格审查前的主张对象标识。
- `mechanism_id`：通过资格审查后正式稳定的机理定义身份。
- `registration_id`：该机理在本案中的登记实例。
- `revision_id`：该登记/定义的不可变版本（沿用现有系统对 revision 的具体归属规则，不在本稿重定义）。

关系记录引用 claim 或正式 mechanism 身份，但不代替任何身份键。

`mechanism_split` 只能在已有证据支持独立机理、且身份资格审查通过后执行；它是正式身份谱系事件，不是把 unknown 改成 distinct 的快捷方式。

`mechanism_merge` 只能在机理定义等价及证据适用性经过复核后执行；不能因为暂时无法证明独立、展示行容量不足或同链共现而合并。

候选视图只能引用已经正式登记且满足当前状态条件的 mechanism/registration/revision。draft claim 和 unresolved relation 不得伪装成候选机理成员，也不得计入候选行数、Σ或机理分数。

## 8. 谁负责判断，谁负责校验

建议职责：
- **引擎**：唯一正式诊断状态所有者；创建 observation、evidence axis、mechanism claim 和关系待核记录；提出身份资格结论；决定何时将合格 claim 映射为正式 mechanism_id。
- **回放器**：不裁决真实物理机理是否成立；校验事件结构、引用完整性、状态转换合法性、资格记录是否先于身份创建、unknown 是否被非法折算为 split/merge、历史是否被覆盖。
- **刀**：可提出新的观察、证据轴、反事实区分方案和待核关系；不能创建或裁决正式 mechanism_id。
- **刀账本**：记录执行事实和原始观察，不决定关系状态。
- **L1**：提供知识与判据，不自行创建本案机理身份。

因此不建议让回放器承担不可可靠自动化的物理语义裁判。它应成为“资格流程与状态转换的可执行守门器”，而资格判断仍由引擎正式状态所有者负责，并留下可审计依据。

## 9. 必须禁止的隐式转换

以下转换应作为未来回放器反例测试：

1. `unknown → split`，没有新增独立因果证据；
2. `unknown → merge`，理由只是“未证明独立”；
3. 不同 observation_id 自动生成不同 mechanism_id；
4. 不同 evidence_axis_id 自动生成不同 mechanism_id；
5. 相同 chain_id 自动合并身份；
6. 同一设备/时间窗/周报/厂区自动合并身份；
7. 关系状态改变时覆盖旧关系记录，不保留历史；
8. draft/unqualified claim 进入正式候选视图或分数结算；
9. 仅凭回放器结构校验通过，就宣称机理语义资格已通过。

## 10. 本轮建议裁决项

建议将以下五项作为下一轮正式裁决对象：

**R1｜关系未知独立建模**  
批准将 unknown 作为独立待核关系记录，而不是 mechanism_id 或 registration 状态。

**R2｜端点分层**  
允许关系记录引用 observation、evidence_axis、mechanism_claim；不同端点类型必须使用不同 relation_question 语义。

**R3｜主张先于身份**  
批准 mechanism_claim 与 mechanism_id 分离；未经资格审查的 claim 不生成正式身份、不进入候选计数/分数。

**R4｜资格审查职责**  
引擎负责正式语义判断并留痕；回放器校验资格流程和状态转换，不冒充物理机理裁判。

**R5｜split/merge 门槛**  
只有关系证据与资格审查支持后，才允许正式 split/merge；unknown 本身永远不是 split/merge 的充分条件。

## 11. 未解决事项与风险

1. relation_status 的最终枚举、是否需要区分“未知/证据不足/问题尚未提出”，仍需统一。
2. mechanism_claim 的版本与 revision_id 的归属关系尚未定义。
3. claim 被反证、撤回、拆成多个 claim、多个 claim 证明等价时的完整生命周期尚待设计。
4. 关系记录是否允许多端点关系（例如一组观察共同对应一个链路主张），尚未裁决；首版可先限制为二元关系。
5. 是否需要记录“当前没有足够信息判断”的原因类别，需防止空泛 unknown 变成永久垃圾状态。

## 12. 当前结论

本轮提出的核心语义建议是：

**把“关系未知”放在独立的待核关系记录中；记录端点可以是观察、证据轴或临时机理主张，但关系未知本身不创建、不合并、不拆分任何正式 mechanism_id。**

T01 的 E2/E3 应保留为两个观察事实，挂在 M-SAMPLE 的待核解释下；其直接因果联系保持 unknown。不得因观察不同而拆成两个机理，也不得因暂不拆分而宣称已证明同源。

本稿不修改生产规则、回放器或 CI。待 R1–R5 裁决后，再设计完整事件契约与 Q1–Q8 回归夹具。


## 13. 关系问题、判断结果、记录生命周期必须分离

上一版字段草案中的单一 `relation_status` 仍过于粗糙。若将 `unknown / supported / refuted / superseded` 放在同一枚举中，会混淆三个不同维度：

### 13.1 relation_question：究竟在问什么

建议使用明确的问题类型，例如：
- `direct_causal_link`：观察 A 是否直接导致观察 B；
- `same_underlying_process`：两个观察是否由同一底层过程产生；
- `independent_causes`：两个机理主张是否具有独立致因；
- `same_mechanism_definition`：两个机理主张是否为同一机理定义；
- `evidence_axis_independence`：两个证据轴是否提供独立判读信息。

不同问题不能共用一个含混的“同源关系”标签。尤其：
- “A 是否直接导致 B”与“A、B 是否由同一过程产生”不是同一个问题；
- “两个证据轴是否独立”与“两个机理是否独立”不是同一个问题；
- “两个观察存在因果关联”不等于“两个观察只能属于一个 mechanism_id”。

### 13.2 determination：当前判断结果

建议结果值由 relation_question 的类型约束，而不是一套无差别枚举：

- `undetermined`：尚无足够证据判断；
- `affirmed`：该问题所表达的关系得到支持；
- `denied`：该问题所表达的关系被反证；
- `mixed`：在当前范围内存在部分支持、部分反向证据，不能作整体二分结论。

其中 `undetermined` 必须是合法、可持续、可复审的正式值，不得自动映射成 affirmed 或 denied。

注意：对 `same_mechanism_definition` 问题，affirmed 表示支持等价；denied 表示支持不等价。对 `direct_causal_link` 问题，affirmed/denied 则分别表示支持/反对直接因果联系。回放器必须根据 question type 解释结果，不能只看一个布尔值。

### 13.3 record_lifecycle：这条判断记录当前处于什么生命周期

建议独立设置：
- `open`：仍待核，允许追加证据；
- `resolved`：当前范围内已形成阶段性判断；
- `superseded`：被新的关系判断记录替代，但历史保留；
- `withdrawn`：原问题定义错误或不再适用，撤回原因必须留痕。

`superseded` 不是一种关系判断结果；它表示记录生命周期变化。旧记录不得删除或原地改写。

### 13.4 最小组合示例

| relation_question | determination | record_lifecycle | 含义 |
|---|---|---|---|
| direct_causal_link | undetermined | open | A是否直接导致B仍待核 |
| same_underlying_process | affirmed | resolved | 当前证据支持二者由同一底层过程产生 |
| independent_causes | affirmed | resolved | 当前证据支持两个致因独立 |
| same_mechanism_definition | denied | resolved | 当前证据不支持两个主张为同一机理定义 |
| direct_causal_link | undetermined | superseded | 旧问题/范围被新记录替代；不是已证明无因果联系 |

这三个字段必须共同参与事件校验。不得因为 record_lifecycle=resolved 就假定 relation 已被证明为同一或独立；也不得因为 determination=denied 就在所有问题类型下自动执行 split。

### 13.5 对 T01 E2/E3 的精确表达

至少存在两个不同待核问题，不能只用一个“同源未知”笼统覆盖：

1. `direct_causal_link(E2, E3)`：采集状态记录停摆是否直接造成原始事件序号缺口？当前 `undetermined/open`。
2. `same_underlying_process(E2, E3)`：两项观察是否由同一采集链失效过程产生？当前 `undetermined/open`。

即使第1项未来被否定，也不自动证明第2项为否；即使第2项得到支持，也不代表已经定位到唯一物理部件或精确内部失效点。

**本节是对 v0.1 字段语义的收紧：关系问题类型、判断结果、记录生命周期必须正交。它仍是待裁决提案，不是生产规则。**
