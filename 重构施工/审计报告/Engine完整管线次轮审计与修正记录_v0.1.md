# Engine 完整管线次轮审计与修正记录 v0.1

日期：2026-12-06  
施工基线：`cc4e5b784efb3db36362b0f49d131c3429992a8c`  
范围：执行完整性闸、D1–D7 组合解释回归、开卷案例 C113。  
性质：施工分支审计与离线结构回归；不是生产部署或真实设备验收。

## 1. 本轮发现

### 1.1 执行顺序缺口

基线 `execution_completeness.py` 的 `REQUIRED_BUILD_STEPS` 只有 13 个阶段，并且把 `candidate_route_accounting` 放在机理定义之前；它没有把 `claim_admissibility`、`candidate_pool_generation`、`candidate_pool_state_update` 列入完整性必需阶段。验证器按 ID 查找阶段，但未检查 `execution_coverage` 中的执行顺序。因此，即使阶段顺序违反 Engine 09 §13.2，完整性闸仍可能通过。

这不是文件命名问题，而是执行编排不完整，会削弱 E6/E7/E8 与候选池生成之间的阶段边界。

### 1.2 C113 组合解释回归

症状侧输入：工业离心风机振动超标约三个月；轴承更换、地脚紧固、皮带调整后振动仍约 8 mm/s。

症状侧独立回放保留了转子不平衡与支承结构动力学两个方向，但没有明确输出二者共同作用的 AND 解释，也没有把变转速时特定转速出现幅值峰值写成关键区分判据。

答案揭示后，案例记录给出的解释是：不平衡激励与轴承座结构共振叠加；一倍频幅值随工况波动，变转速试验在特定转速出现尖峰；动平衡后振动下降，再通过加固轴承座改变结构固有频率进一步降低。

### 1.3 已有能力与缺口分开

`candidate_view_contract.py` 已支持 `jointly_required` AND 组合，并要求成员身份不同、各自可证伪、有必要性依据及因果连接。已有通用正反例覆盖该机制。本轮新增 C113 专项结构夹具，验证“不平衡激振源”和“轴承座共振响应”保留两个独立机理身份，同时允许以一个共同必要解释行呈现。

该夹具只证明 D1–D7 结构规则可表示这种关系，不证明模型能从题面自动发现它，也不证明真实设备中的两因素均成立。

## 2. 本轮代码修正

`REQUIRED_BUILD_STEPS` 调整为 16 阶段顺序：

1. input_normalization
2. five_step_model_rebuild
3. direction_scan_pass_1
4. direction_scan_pass_2
5. morphology_scan
6. sg_scan
7. structure_coverage
8. stop_condition_review
9. mechanism_claim_definition
10. claim_admissibility
11. mechanism_evidence_assessment
12. identity_resolution
13. formal_registration
14. candidate_route_accounting
15. candidate_pool_generation
16. candidate_pool_state_update

新增严格顺序检查：所有必需阶段须按声明顺序出现；额外审计步骤可以存在，但不能打乱必需阶段的相对顺序。缺少任一阶段或乱序均阻断最终化。

新增回归：
- 完整 16 阶段列表身份与顺序；
- 路线结算不得早于正式登记；
- claim_admissibility 缺失阻断；
- 候选池生成/状态更新缺失分别阻断；
- 候选池状态更新不得早于生成；
- C113 的双成员 jointly_required 解释结构回归。

## 3. 尚未解决、不能虚报

- `claim_admissibility` 尚无独立 deterministic stage contract。
- `identity_resolution` 与 `formal_registration` 当前仍在 `stage_contracts.py` 中 fail-closed（无对应 deterministic contract）；生产登记 DB/provider 未接入。
- `candidate_pool_generation` 与 `candidate_pool_state_update` 本轮纳入必需编排顺序，但尚无独立 G1–G8 runtime validator / stage contract；本次顺序闸不能替代这些规则的结构校验。
- 没有完整的 `runtime_engine_pipeline.py` 生产诊断执行器；当前回放器只验证提交的结构化产物与事件契约。
- C113 是单模型开卷复盘，不是元宝独立盲测；没有真实设备动作回执。

## 4. 验收口径

只有本轮提交对应的 CI Actions 对施工分支 head SHA 成功、push workflow 测试日志列明实际测试数、装载件 ZIP 由同一 workflow 重新发布后，才报告本轮静态回归与装载包发布通过。无论 CI 结果如何，以上生产集成与语义验证缺口继续保留。


## 5. CI 失败回修记录

首次 push / pull_request CI 实际运行 296 项，报告 2 项失败。日志定位为：
- C113 专项夹具中的重评事件 ID 与快照自带 `re_evaluation_id` 不一致；
- 本轮新增的阶段状态检查缩进错误，使 required-step 缺失错误未按预期生成。

已按日志分别修正夹具绑定和检查块缩进。此前 CI 失败不计为通过；最终结果以回修提交对应的 Actions 为准。

## 5.1 C684 / C205 案例驱动的状态迁移模型补充

C684（变频器热保护停机）与 C205（螺杆空压机高温报警停机）表明，只记录“高温”与“运行时间”不足以完整表达因果链。Engine 必须在五步模型中显式留下状态节点和迁移边：运行→保护/停机、停机后介质或残余能量路径、冷却/润滑控制回路状态、复位/重启条件。输入未提供的风扇运行、风扇供电、油路阀位、油冷却器循环等信息只能列为未知和待取证项，不得提前写成现场事实。

C205 答案揭示的停机油迁移与油冷却器未投入循环，作为状态迁移图的事后复盘缺口；C684 答案揭示的风扇卡滞及 12 V 供电支路异常，作为散热链未知项。该复盘用于补全建模检查结构，不允许将案例答案倒灌进原始题面，也不自动建立新候选。


## 6. 状态迁移模型与宿主来源绑定的第二轮修正

C684 与 C205 的复盘显示，仅写症状时间线不足以描述运行、跳闸/停机、停机后流体/残余能量状态、冷却/润滑回路及复位重启之间的迁移。因此五步模型增加显式 `state_transition_model`，把状态节点和迁移边分别标记 observed / inferred / unknown / not_applicable；未知项必须列明所需证据，不能被“正常”默认值填充。

**安全边界修正：**状态节点/迁移边的 observed 引用必须来自本次运行中宿主已捕获且通过输入事实契约校验的 `input_normalization` 输出。网关对五步模型请求覆盖调用方自带的 prior outputs / refs，并只注入当前 run 内 host-captured、contract-verified 产物。C113/C684/C205 答案中的部件/机理不倒灌为症状事实。

五步模型的宿主验证回执现在导出状态 ID、迁移 ID、宿主输入事实引用和状态图 SHA-256 摘要；完整性闸校验这些派生证明字段，而不是接受模型自行填写的“review receipt”字符串。新增网关测试覆盖真实输入事实绑定、伪造 prior context 被覆盖、伪造事实 ID 被拒绝。

仍然保留：语义正确性 not_assessed；identity_resolution / formal_registration / claim_admissibility / candidate_pool_generation / candidate_pool_state_update 尚无独立 deterministic contract，必须 fail-closed；真实登记 DB/provider 未接入。

## 7. CI 回归修正记录（1929bca 首跑）

该提交首次 CI 运行 303 项测试，出现 2 项错误：旧网关单元测试使用非 JSON 合成响应，trusted fixture verifier 返回 contract_verified 后，网关将非 JSON bytes 直接 json.loads，导致 capture_stage 抛异常。

修正：回执仍照实保存；仅当已通过可信 verifier 且输出能解析为 JSON object 时，才将其纳入本次运行的 host-validated prior-stage context。非 JSON 响应不进入下游上下文，也不会被冒充事实。该兼容修正不放松五步模型对 host input_normalization 的依赖。
