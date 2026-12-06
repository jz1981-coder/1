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
