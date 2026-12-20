# E-KB-10 通用逐维比较契约实施规格 v0.1

## 0. 状态与适用范围

- 状态：v0.1 已接入 `identity_resolution_replay.py` 的 `validate_fixture_pair` 回放入口；六样本 pilot 已绑定到 v0.5 源夹具的候选/身份 revision 与重算 digest；P01/P02 exploit 已改为拒绝回归测试。结构回放与 CI 已通过，人工语义复审和生产引擎集成仍未完成；六样本之外的 10 个旧 map/create 样本已标记为 legacy oracle 且 `production_decision_authorized=false`，N12A/B 由独立特殊分支校验。
- 基线：E-KB-10 逐维语义比较契约设计 v0.2；第六轮回放器语义漏洞审计。
- 本规格只定义“比较声明如何绑定两端定义、如何逐维登记、何种结构条件允许身份决策”。
- 不修改生产 L0/L1、引擎说明书、正式候选状态或仓库配置。
- 回放器只能验证结构、引用、版本、摘要、声明一致性和门槛；不能证明人工/模型填写的语义判断或物理机理为真。

## 1. 本次要修复的已证实漏洞

第六轮审计的两个 exploit 必须保留为回归用例：

1. P01 原为 map_existing。只替换 comparison identity 的六字段定义为无关机理，保留旧等价证据和引用，旧校验器仍接受。
2. P02 原为 create_new。将 candidate 六字段定义改成与 comparison identity 完全相同，保留旧差异证据和引用，旧校验器仍接受。

漏洞根因：旧校验器验证“证据引用指向了谁”，但没有验证“比较声明绑定的是哪两个精确版本的定义内容”，也没有要求逐维声明与两端投影绑定。

## 2. 最小数据对象：comparison_assessment

每一对候选主张与一个既有身份，必须有且只有一条比较声明。建议结构：

~~~json
{
  "comparison_id": "CMP-P01-001",
  "contract_version": "dimension_comparison_v1",
  "candidate_ref": {
    "claim_id": "CL-P01-B",
    "claim_revision_id": "CL-P01-B-R1",
    "projection_digest": "<replayer-recomputed-sha256>"
  },
  "compared_identity_ref": {
    "mechanism_id": "SYN-M-001",
    "mechanism_definition_revision_id": "SYN-M-001-DEF-R1",
    "projection_digest": "<replayer-recomputed-sha256>"
  },
  "subject_assessment": {
    "candidate_subject_role": "physical_component",
    "compared_subject_role": "state_variable",
    "subject_relation": "state_of",
    "rationale": "说明主体层级差异为何不改变或为何改变必要因果身份边界",
    "supporting_evidence_refs": ["..."],
    "reviewed_candidate_revision_id": "CL-P01-B-R1",
    "reviewed_mechanism_definition_revision_id": "SYN-M-001-DEF-R1",
    "reviewer_or_method": "human_review_or_named_method"
  },
  "dimension_assessments": [
    {
      "dimension": "causal_subject",
      "relation": "equivalent",
      "rationale": "逐维理由",
      "supporting_evidence_refs": ["..."],
      "reviewed_candidate_revision_id": "CL-P01-B-R1",
      "reviewed_mechanism_definition_revision_id": "SYN-M-001-DEF-R1",
      "reviewer_or_method": "human_review_or_named_method"
    }
  ],
  "causal_relation_assessment": {
    "relation_type": "same_causal_identity",
    "direction": null,
    "shared_result_boundary": "继电器释放",
    "combination_description": "",
    "why_not_same_identity": "",
    "why_not_automatically_separate_identity": "",
    "supporting_evidence_refs": ["..."],
    "reviewer_or_method": "human_review_or_named_method"
  },
  "comparison_outcome": "equivalent_for_identity"
}
~~~

以上为结构示意，不是完整可用夹具；实际 dimension_assessments 必须恰好包含六个维度，每维一次。\n\n存放位置与决策引用统一如下：每个 case 根对象增加 comparison_assessments 数组；数组中每个元素比较一个 candidate revision 与一个具体 mechanism definition revision。identity_resolution 增加 comparison_ids 数组：map_existing 必须只引用唯一胜出的等价比较；create_new 必须引用声明范围内全部实际比较；blocked_unknown 可以引用未解决的比较，但不得引用为最终 map/create 依据。coverage 增加 comparison_ids，并与 comparison_assessments 的 ID 集合及 compared_identity_refs 逐项闭合。零命中、观察项、needs_definition、not_applicable 样本的 comparison_assessments 和 comparison_ids 必须为空。\n\n候选定义投影取值规则：paired 样本优先取 candidate.definition_projection；若旧夹具以六字段平铺存储，则只提取固定六字段。adversarial 样本取 candidate_claim_projection.definition_projection。对照定义取 comparison_identities[i].definition_projection。缺失或多义时拒绝，不允许从 claim 文本或证据 statement 推测补齐。\n\n摘要算法固定为 sha256_canonical_json_v1：仅包含固定六字段；字符串先做 Unicode NFC；对象键排序；UTF-8；ensure_ascii=false；紧凑 separators；不接受浮点数或非 JSON 值。回放器必须从上述实际定义对象重算两端 digest。\n\n六维顺序固定为：

1. causal_subject
2. causal_process
3. operating_preconditions
4. result_boundary
5. falsifiable_axis
6. counterfactual_prediction

projection_digest 由回放器从实际绑定的完整六字段投影重算。夹具内的 digest 只能作为待核对声明，不能作为权威输入；若保留 digest 字段，必须与重算结果相等。另须建立 fixture 内 revision 注册表：同一个 claim_revision_id 在所有出现位置只能对应同一个 claim_id 和同一个重算 digest；同一个 mechanism_definition_revision_id 只能对应同一个 mechanism_id 和同一个重算 digest。相同 revision ID 对应不同内容时必须作为 revision-content conflict 拒绝，不能以更新 digest 的方式静默接受。

## 3. 枚举与必填约束

### 3.1 逐维 relation

仅允许：

- equivalent
- refinement
- observational_only
- materially_distinct
- unresolved

每维必须包含：dimension、relation、rationale、supporting_evidence_refs、两端已审 revision ID、reviewer_or_method。

六维不得缺项、重复或出现额外维度。所有引用必须存在；每条支持证据必须绑定同一个 candidate claim revision 和 compared mechanism definition revision。比较对象或任一 revision 变化时，旧 comparison_assessment 必须失效，不能自动继承。

### 3.2 refinement

出现 refinement 时必须提供 refinement_type：

- explicit_entailment
- scope_narrowing
- necessary_condition_added
- condition_conflict

explicit_entailment 必须提供可定位的蕴含路径（源字段/源语句、目标条件、支持证据）；validator 只检查路径字段和引用闭合，不判断自然语言蕴含是否成立。

necessary_condition_added 与 condition_conflict 不得自动通过 map_existing；必须阻断或转入 unresolved/独立审查。不得把“补充了更明确的措辞”直接等同于增加必要条件，也不得反向假设新增条件已被蕴含。

### 3.3 观察轴

falsifiable_axis 的差异可以标记为 observational_only，但必须有 observation-axis mapping 说明两端观察量如何映射到同一潜在过程。观察轴差异不得单独支持 create_new，也不能单独证明 map_existing。

## 4. 身份决策门槛

### 4.1 map_existing

每个被映射的既有身份比较必须同时满足：

1. 六维全部评估，无 unresolved。
2. 主体关系已解释；主体角色不同不能仅凭名称/字符串判等价。
3. causal_subject、causal_process、result_boundary、counterfactual_prediction 均为 equivalent 或经允许且有完整路径的 refinement。
4. operating_preconditions 不存在未解决的必要条件增加或条件冲突。
5. falsifiable_axis 可为 observational_only，但不得替代因果核心比较。
6. comparison_outcome=equivalent_for_identity。
7. causal_relation_assessment.relation_type=same_causal_identity。
8. 两端 ID、revision、重算 digest、证据引用均与当前实际定义对象一致。
9. 最终身份决策引用精确 comparison_id，不能只引用自由文本证据。

### 4.2 create_new

对声明覆盖范围内每一个实际比较的既有身份，均须满足：

1. 六维全部评估，无 unresolved。
2. 至少一个因果核心维度为 materially_distinct。核心维度为 causal_subject、causal_process、operating_preconditions、counterfactual_prediction；但 causal_subject 的角色/字符串差异不得单独作为 create_new 的充分差异。至少还须有 causal_process、operating_preconditions 或 counterfactual_prediction 中至少一维 materially_distinct，并有正向证据说明必要因果位置/过程/成立条件/反事实边界如何不同。
3. 差异理由明确说明必要因果位置、必要过程、成立条件或反事实预测为何不同，并绑定正向证据。
4. comparison_outcome=distinct_mechanism_candidate。
5. 因果关系不得只是不同观察层或同一机理的改写。若 relation_type 为 upstream_downstream、part_whole 或 composable，不能仅因存在该关系就自动合并，也不能直接 create_new；必须增加明确的 identity_boundary_resolution，说明两端各自具有独立的必要因果命题/成立条件/反事实边界，并有对应依据。该边界未解决时阻断。若 relation_type=unresolved，则阻断。
6. result_boundary 相同本身不否定机理差异；结果相同不等于因果过程相同。
7. 覆盖对象、comparison_id 集合、身份 revision 集合和排除理由闭合；零命中不构成正向差异证据。
8. 最终身份决策引用所有必要 comparison_id 与 coverage 证据。

### 4.3 related_or_composable / unresolved

- comparison_outcome=related_or_composable 或 unresolved 不得直接映射，也不得直接创建新身份。
- 上下游、整体/部分、组成环节、可并存关系应保留关系，必要时先拆分复合主张或澄清身份粒度。
- 不得因“有因果联系”就合并，也不得因“定义不同”就断言独立。

## 5. comparison_outcome 与因果关系枚举

comparison_outcome：

- equivalent_for_identity
- distinct_mechanism_candidate
- related_or_composable
- unresolved

causal_relation_assessment.relation_type：

- same_causal_identity
- independent
- upstream_downstream
- part_whole
- composable
- coexisting
- mutually_exclusive_under_stated_conditions
- unresolved

same_causal_identity 只允许与 equivalent_for_identity 配对。任何互斥声明必须写明条件范围和支持依据。夹具中的候选/对照并列，不等于现场互斥。若 relation_type 为 upstream_downstream、part_whole 或 composable，需用 identity_boundary_resolution（status、rationale、supporting_evidence_refs、reviewer_or_method）明确身份边界；未解决时 comparison_outcome 必须为 related_or_composable 或 unresolved。若边界已解决，才可进一步判断 distinct_mechanism_candidate；不能仅凭关系类型自动判异或判同。

## 6. 跨比较集合与决策闭环

对一个 candidate claim revision：

- 每条 comparison_assessment 的 candidate_ref 必须完全相同。
- 每个 compared_identity_ref 必须对应 coverage 中一个实际比较身份，且 revision 精确一致。
- 同一 identity revision 不得被重复比较或使用多个互相冲突的 outcome。
- map_existing 必须唯一指向一个 equivalent_for_identity 的 canonical identity；多个等价身份或身份冲突时 fail-closed，不得任取其一。
- create_new 仅当声明范围内所有实际比较均为 distinct_mechanism_candidate，且无 unresolved、无 related/composable 阻断，coverage 完整时允许。
- 未比较身份、排除身份必须列出范围和理由；不得把“没有返回”写成“已证明不同”。
- 观察项、定义不足项、not_applicable 项不生成 comparison_assessment。

## 7. 证据和审核声明的边界

每项 dimension assessment 的 supporting evidence 仅证明“此判断声称依据哪些对象”；validator 检查引用存在、端点、版本、证据类型和 provenance 一致性。它不验证自然语言理由是否真实，也不验证物理规律。

reviewer_or_method 不得为空，不得把 fixture_oracle 伪装成现场证据。合成夹具的语义预设须显式标为合成。若未来需要把审核者身份作为信任证明，必须另设仓库外/服务端认证机制；本规格不把普通字符串当数字签名。\n\n本规格也不防止同一操作者同时重写定义、revision ID、digest 和逐维审查声明。离线回放器只能发现局部/不一致变异；完整一致重写需要链外可信审阅或签名锚才能识别。此限制不要求当前为个人仓库部署仓库所有者防护，但必须保留为机制边界。

## 8. 必须保留的正反向测试

### 必须拒绝

- P01：替换为无关液压机理，但保留旧 comparison_assessment / revision / digest 声明。
- P02：候选和对照定义完全相同，却保留 materially_distinct 与 distinct_mechanism_candidate。
- 任一维缺失、重复、revision 不一致、digest 过期或证据端点串线。
- 观察轴变化被当成核心机理差异。
- necessary_condition_added / condition_conflict 被当作普通 refinement 放行。
- related_or_composable 或 unresolved 进入 map/create。
- 多个等价身份被任意选中，或覆盖范围不闭合仍 create_new。

### 必须保留

- P01 的术语/主体层级差异不能用字符串比较直接判定；其等价结论须由逐维审核声明支撑。
- P03 仅观察轴不同、核心因果定义相同，可保留 map_existing。
- N05 仅把原先隐含且确实被定义蕴含的工况前提显式写出，可在有蕴含路径时保留 map_existing。
- P02/P04/P06/P07/P09 的必要因果差异不能因结果相同而被合并；若存在上下游/复合关系，必须先解决关系分类。
- P08 无蕴含路径时保持 unresolved。
- P11 无设备结构来源时不得自动合并术语。
- N07 observation_only、N08 zero-hit、P12 needs_definition 不得进入身份比较。
- L03 同 revision 同定义幂等复用、同 revision 不同定义拒绝冲突；L04 运行时并发安全仍需独立实现验证。

## 9. 实施顺序与验收

1. 独立审查本规格，尤其是 map/create 的跨身份集合门槛与 related/composable 阻断规则。
2. 建立小型独立比较夹具，不立即迁移全部 N/L 生命周期样本。
3. 为 P01、P02、P03、N05、P08、P11 建立显式逐维声明。
4. 先实现比较对象版本绑定、digest 重算、六维完整性、证据端点绑定和 fail-closed 门槛。
5. 反转第六轮两个 exploit 的预期：旧声明在定义改变后必须失效；定义相同不得继续保留差异结论。
6. 执行正反向 mutation tests，并独立审查测试是否能被实现本身轻易绕过。
7. 稳定后再迁移其他样本；回放器通过不等于语义审查通过或生产验证通过。

## 10. 不可证明事项

本规格不证明逐维审查者填写的语义判断为真，不证明设备结构、因果规律、生产 KB 完整性、生产服务端持久化/事务安全、真实并发行为或现场机理成立。它只使“比较判断到底针对哪两个定义版本、逐维如何声明、决策是否满足已声明规则”可被回放器机械检查。
