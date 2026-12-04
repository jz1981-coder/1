# E-KB-10 逐维语义比较契约设计 v0.1

## 0. 状态与适用边界

本文件是第六轮审计后的设计提案，尚未接入校验器，尚未改变 v0.5 夹具结构或正式身份状态。它用于指导下一轮夹具迁移与 mutation tests。

目标不是让程序“理解物理机理”，而是防止以下结构性错误：
- 定义内容改变后，继续沿用旧的等价/差异证据；
- 只凭 evidence_kind、evidence_ref 或自由文本 statement 就通过身份决策；
- 把观察轴、型号、参数命名差异误当成新机理；
- 把未解决的比较维度静默当作等价或差异。

## 1. 比较对象必须版本化、内容绑定

每一条候选—目录身份比较必须包含：

- `candidate_claim_id`
- `candidate_claim_revision_id`
- `candidate_projection_digest`：由服务端/回放器从候选六字段定义投影重新计算，不接受调用方提供的摘要作为权威值
- `compared_mechanism_id`
- `compared_mechanism_definition_revision_id`
- `compared_projection_digest`：从该身份的精确定义投影重新计算
- `dimension_assessments`：六个定义维度逐项比较
- `comparison_contract_version`

六个维度固定为：
1. `causal_subject`
2. `causal_process`
3. `operating_preconditions`
4. `result_boundary`
5. `falsifiable_axis`
6. `counterfactual_prediction`

摘要只解决“证据是否仍针对这两份内容”，不证明内容语义正确。任何一端 revision 或投影摘要变化，都必须使旧比较声明失效并重新比较。

## 2. 维度关系枚举

每个维度必须且只能使用以下关系之一：

| relation | 含义 | 是否可单独支持 create_new |
|---|---|---|
| `equivalent` | 两边语义相同，措辞可不同 | 否 |
| `refinement` | 一边把另一边隐含/宽泛的条件显式化或收窄；未改变必要因果链 | 否 |
| `observational_only` | 测量位置、观测轴、术语、型号或参数表达不同，但未改变必要因果命题 | 否 |
| `materially_distinct` | 对必要因果主体、必要过程、成立条件或反事实干预结果存在实质差异 | 是，但须满足第4节 |
| `unresolved` | 现有定义/证据不足以确定关系 | 否；阻止 map/create 决策 |

每个维度对象至少包含：
- `dimension`
- `relation`
- `rationale`：具体说明比较两端什么语义内容，不能只写“不同/相同”
- `supporting_evidence_refs`：指向该维度的正向比较依据
- `reviewer_or_method`：比较责任来源/方法标识
- `reviewed_candidate_revision_id`
- `reviewed_mechanism_definition_revision_id`

禁止只用“六字段非空”“字段字符串不同”“statement 声称不同”代替逐维比较。

## 3. map_existing 的通过条件

map_existing 必须针对每个实际比较身份满足：

1. 六个维度全部完成评估，不得存在 `unresolved`。
2. `causal_subject`、`causal_process`、`result_boundary`、`counterfactual_prediction` 必须为 `equivalent` 或有充分说明的 `refinement`。
3. `operating_preconditions` 可为 `equivalent` 或 `refinement`，但理由必须说明条件包含/收窄关系，不得把新增的必要物理条件遗漏或冲突说成“只是补充”。
4. `falsifiable_axis` 可为 `equivalent`、`refinement` 或 `observational_only`。若为 `observational_only`，必须明确指出两个观测轴如何对应同一潜在因果过程；它不能单独作为等价证明。
5. 若任何因果核心维度为 `materially_distinct`，不得 map_existing；若为 `unresolved`，必须暂缓。
6. 决策 evidence_refs 必须引用这份比较声明，且声明绑定的候选 revision、身份 ID、身份定义 revision、双方摘要必须与当前对象完全一致。

注意：`refinement` 不是自动通过的语义豁免。它表示审查者提出了“同一机理下的条件细化”判断；校验器只能检查声明完整和引用一致，不能证明这个判断本身正确。

## 4. create_new 的通过条件

create_new 必须针对声明覆盖范围内每一个相关既有身份完成比较，并同时满足：

1. 六个维度全部评估，不得有 `unresolved`。
2. 至少一个因果核心维度——`causal_subject`、`causal_process`、`operating_preconditions` 或 `counterfactual_prediction`——标记为 `materially_distinct`。
3. 每个 `materially_distinct` 必须说明必要因果链/成立条件/反事实干预结果具体如何不同，并提供正向比较依据。
4. 仅 `falsifiable_axis` 不同，或仅型号、参数名、术语、观测位置不同，不得构成 create_new。
5. `result_boundary` 相同不排除新机理；两个不同机理可以解释同一外显结果。
6. 若候选和对照的因果主体、必要过程、成立条件及反事实预言实际相同，只是表达不同，则不得 create_new。
7. 还必须满足既有覆盖证据契约：覆盖证据的候选 revision、身份集合、身份定义 revision 与本轮实际比较集合一致；未比较、未解决或排除的身份必须明确列出理由。覆盖范围仅限已声明目录，不得外推为生产 KB 全量查重。

## 5. 与观察轴证据的边界

`observation_axis_mapping` 继续作为独立证据类型：
- 它可以解释候选与目录身份的测量/观察轴如何对应；
- 它不得改标为 `causal_equivalence` 或 `positive_distinction`；
- 它不得单独支持 map_existing；
- 它不得支持 create_new；
- 若观察轴不同但潜在因果过程相同，逐维关系应标为 `observational_only`，并另有因果核心维度的正向比较声明。

## 6. 证据与覆盖对象的强绑定

正向等价/差异证据不得再仅靠自由文本 statement 表达。每份证据必须引用唯一的 `comparison_id`，比较声明必须反向绑定：

- candidate claim + revision；
- 候选定义摘要；
- compared mechanism ID + definition revision；
- 对照定义摘要；
- 六个逐维评估对象；
- 每个维度的 supporting evidence refs。

identity_resolution 的 map/create 决策只引用比较声明 ID；比较声明再引用逐维证据。覆盖证据引用同一批 comparison_id，并列明实际比较身份集。所有端点必须闭合，任何定义变化必须触发摘要不匹配并拒绝旧证据。

禁止：
- 只更新 evidence statement 而不更新比较对象；
- 把 A 身份的正向差异证据串给 B 身份；
- 把旧 revision 的比较声明复用到新 revision；
- 用 coverage 的身份列表冒充逐身份比较；
- 用调用方自行填写的 digest 替代回放器重算。

## 7. 对现有 v0.5 样本的反例审查矩阵

以下是对现有样本设计意图的映射，不是程序已证明的语义事实：

| 样本 | 当前状态 | 逐维契约应捕获的要点 | 预期结果 |
|---|---|---|---|
| P01 | map_existing | 线圈欠压释放；“线圈”与“线圈端电压”措辞差异不得遮蔽同一因果链 | 允许等价声明；无关机理替换必须失败 |
| P03 | map_existing | 因果过程相同；释放时序/线圈电压的观察轴表达不同 | 观察轴差异不得单独否定映射，也不得单独证明映射 |
| P08 | map_existing | 换向间隙冲击；补充“传动链存在间隙、负载方向换向”等前提 | 允许经审查的 refinement；若新增条件改变适用机理则不得自动映射 |
| P11 | map_existing | “过滤器/滤网”术语变化，堵塞—流阻—入口压降/流量链 | 允许有依据的术语/结构等价声明 |
| P02 | create_new | 支路串联接点接触电阻变化 vs 上游电源输出瞬降 | 必须指出必要致因位置/过程差异 |
| P04 | create_new | 底座端子间歇开路 vs 线圈绕组内部断路 | 必须指出失效位置和必要过程差异 |
| P06 | create_new | 上位逻辑撤销命令 vs 物理使能链断开 | 必须指出命令因果与物理链路因果差异 |
| P07 | create_new | 磁脱扣 vs 热脱扣 | 必须指出磁触发与热积累的必要过程差异 |
| P09 | create_new | 控制换向时序异常 vs 机械间隙跨越 | 必须指出控制时序与机械传动的不同必要因果环节 |

P08 是当前最值得人工复核的边界样本：候选的原始前提“传动比已明确、负载方向与换向工况已明确”并未逐字写出“传动链存在间隙”。不能仅因原 evidence statement 声称“显式化隐含前提”就自动归为 refinement。需要由独立审查者确认：候选主张是否已蕴含间隙存在这一必要条件；若未蕴含，应将关系标为 unresolved 或要求补充定义，而不是由校验器猜测。

## 8. 必须新增的破坏性 mutation tests

### map_existing 必须拒绝
- 替换对照身份的六字段定义为无关机理，但保留旧比较声明和证据；
- 改变候选定义后保留旧 candidate digest；
- 改变对照 definition revision 后沿用旧 revision；
- 将 causal_process 或 counterfactual_prediction 标为 materially_distinct；
- 把 unresolved 维度强行保留 map_existing；
- 删除因果核心维度的逐维依据，只留下观察轴映射；
- 将 A 身份比较声明的证据引用到 B 身份。

### create_new 必须拒绝
- 候选六字段与对照完全相同，仍保留旧 positive_distinction；
- 仅改变 falsifiable_axis；
- 仅改变型号、参数名、术语或观察位置；
- 因果核心维度全部 equivalent/refinement/observational_only；
- 把未解决维度当成 materially_distinct；
- coverage 身份集合与逐身份比较声明集合不一致；
- 任何一端 revision/digest 变化后复用旧比较声明。

### 合法边界样本必须保留
- P01 允许经审查的同义/对象粒度差异；
- P03 允许观察轴映射，但不能由观察轴单独决定身份；
- P08 只有在前提细化被独立确认后才允许 refinement；
- P11 允许有证据支持的部件术语/结构位置归一；
- P02/P04/P06/P07/P09 的正向差异必须落在必要因果维度，而非仅观察轴。

## 9. 不能由本契约证明的事项

即使全部结构检查和 mutation tests 通过，也不能证明：
- 语义审查者对“同义”“前提细化”“必要因果差异”的判断必然正确；
- 真实设备的结构位置、物理过程或边界条件正确；
- 生产 KB 已完整覆盖所有既有身份；
- 生产服务端正确生成摘要、执行事务、保存不可变版本；
- 模型实际执行了 L0/L1 钩子或真实检索。

本契约将“声明结构一致”与“声明内容为真”分开。前者可被回放器约束；后者仍需独立语义审查、真实知识来源和生产运行时证据。

## 10. 实施顺序

1. 先将比较声明结构加入独立 v0.1 schema/夹具，不直接改写全部旧样本。
2. 用 P01/P03/P08/P11 检查 map_existing 的合法边界；P08 单独复核，不预设通过。
3. 用 P02/P04/P06/P07/P09 检查 create_new 的必要因果差异。
4. 加入本文件第8节 mutation tests，先确认旧通用校验器确实失败。
5. 实现 digest 重算、revision 绑定、维度枚举/闭合、map/create 决策约束。
6. 反转两项第六轮 exploit 测试：无关定义替换和完全相同定义必须被拒绝。
7. 最后迁移 N 类和 L01/L02 生命周期样本，确保不绕过通用比较契约。
8. CI 通过后回读最新 SHA、测试日志与 PR 状态；PR 保持 Draft，不合并。

