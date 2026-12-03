# E-KB-10 身份解析夹具 v0.3 修订说明

## 基线
分支：`refactor/four-module-architecture`；修订前HEAD：`ecec5579de157fcb55b601c324e9b0a01c6d1c75`。保留v0.1/v0.2及既有审计报告。本版是待独立复审的设计夹具，不是生产规则或已执行测试结果。

## 修订
1. P/N统一四层状态对象：`claim_admissibility`、`case_evidence_assessment`、`identity_resolution`、`formal_registration`，均有正式状态、理由和证据引用；expected与四层状态对应。
2. N01/N02/N10为create_new并结构化正向差异证据；N03/N04/N05/N09为map_existing并结构化正向等价证据；N06/N08为blocked_unknown；N07为观察/关系记录；N11为needs_definition。
3. N12拆为确定性N12A（目录已有身份→map_existing）与N12B（完整声明范围内无身份→create_new）。两者本案证据均insufficient，均不创建registration。
4. P12移除已执行比较对象、覆盖回执和身份关系；潜在比较对象只保留在`deferred_comparison_context`，标记`not_executed`。
5. L02事件序列增加`admissibility_reviewed(admissible)`前置事件。
6. L04拆分语义身份比较/裁决与canonical ID持久化唯一约束。数据库唯一键冲突不证明语义等价，冲突方必须重新比较。
7. L01/L02补证前后增加claim revision、定义投影和摘要一致性约束；L07增加R1/R2不同定义投影摘要。摘要使用明确标记的合成fixture token，不冒充密码学哈希；生产实现须计算规范化定义字段的密码学摘要。
8. L05补充多活动registration/快照冲突处理，并新增L08独立冲突样本。

## 未做事项
未修改回放器、测试、CI、L0/L1或说明书；未运行回放器或CI；未证明生产并发安全；未作真实身份裁决。v0.3通过独立复审前不得接入回放器。
