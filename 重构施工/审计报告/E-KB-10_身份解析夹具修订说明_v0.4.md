# E-KB-10 身份解析夹具 v0.4 修订说明

## 基线与定位

- 分支：`refactor/four-module-architecture`
- v0.3第三轮独立语义复审基线：`a2e09204f2c61e66ac8e60e26dd0d71b612b837e`
- 父版本：v0.3
- v0.1、v0.2、v0.3及各轮审计报告全部保留，不覆盖。
- v0.4仍是待独立语义复审的设计夹具，不是生产规则、真实KB目录或已执行回放结果。

## 新增文件

1. `重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.4.json`
2. `重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.4.json`

样本数量：基础成对样本12组；反向样本13组；生命周期样本8组。

## 对第三轮阻断项的修订

### B1｜L04并发协议字段统一

- 将旧目录快照上的语义判断明确限定为preflight/provisional，不是最终身份裁决。
- 最终裁决必须按以下顺序执行：取得命名空间串行化权 → 读取最新目录版本 → 对新出现身份重新进行语义比较 → 重新核验正向差异证据与覆盖 → 最终map_existing/create_new/blocked_unknown裁决 → 仅最终create_new进入原子持久化。
- 本并发等价样本明确A先创建唯一canonical identity；B随后读取A提交后的最新目录，重新比较并map_existing到胜出身份。
- `linearization_point`、`uniqueness_scope`、`atomicity_requirement`遗留字段与新阶段字段保持同义，不再出现旧的“规范化身份比较键唯一约束插入成功即为语义线性化点”表述。
- 唯一mechanism_id约束只防止ID重复，不承担机理语义去重；唯一键冲突不证明语义等价。

### B2｜证据绑定不可变版本并由正式状态反向引用

- 比较证据对象增加`claim_ref={claim_id, claim_revision_id}`。
- 增加`mechanism_definition_revision_refs`，逐一指向实际比较的mechanism_id及不可变定义版本。
- map_existing的`identity_resolution.evidence_refs`指向正向因果等价证据；create_new指向正向差异证据；blocked_unknown指向未解决关系或覆盖缺口证据。
- 所有证据继续明确标记`fixture_oracle`，不冒充现场证据或生产KB证据。
- 证据端点、覆盖比较对象与定义版本必须一致；回放器未来应检查引用存在、版本一致和端点一致。

### B3｜N08零命中与实际比较对象分离

- `zero_hit=true`时`compared_identity_refs=[]`。
- 新增`search_attempts`和`searched_domains`，记录执行过的检索域及零命中结果。
- 检索未返回匹配身份不再填入`existing_claim`，改为独立`search_result`。
- coverage basis只描述检索范围和零命中，不声称已经比较某个身份。
- 保持`blocked_unknown`，不得由零命中推导create_new。

### B4｜N12A/N12B证据端点修复

- N12A的等价证据指向候选N12A与既有磁脱扣身份`SYN-M-MAG-001`。
- N12A的差异证据比较候选磁脱扣定义与磁/热两个机理身份，且不改变其map_existing结论。
- N12B的差异证据指向候选N12B与实际纳入比较的热脱扣身份`SYN-M-THERM-001`。
- N12B目录中不存在磁脱扣身份是目录状态，不作为正向差异证据；新增`absence_is_not_evidence=true`标记。
- N12A/N12B各自证据端点绑定各自claim revision和相应机理定义版本。

### H1｜L01/L02生命周期对称与登记边界

- L01资格事件明确为`admissibility_reviewed(admissible)`。
- L01与L02均明确记录`case_evidence_assessed(insufficient)`。
- 明确`mechanism_identity_created`只创建知识身份，不代表创建本案formal registration；两样本均保持`formal_registration_expected=not_created`。

### H2｜Revision摘要可重算

- L01/L02补证前后均携带完整定义投影，而不只携带摘要令牌。
- L07移除不可重算的`FIXTURE-DIGEST-...`令牌，改为从完整定义投影重算。
- 规范化约定：UTF-8 JSON；对象键按字典序；字符串按Unicode NFC规范化；数组顺序保留；不裁剪或语义改写字符串；证据附件不纳入定义投影。
- 回放器应比较规范化后的完整投影；生产摘要使用规范化字节的SHA-256。夹具不把调用方提供的摘要字符串视为内容一致性证明。
- 定义投影变化必须记录`claim_definition_changed`并创建新claim_revision_id，旧身份决策不得继承。

## 本轮结构核验（仅文件结构层）

回读GitHub上的v0.4文件后，完成以下结构检查：

- 基础成对样本12组、反向样本13组、生命周期样本8组均存在。
- 基础成对样本37个证据对象均带claim revision引用和mechanism definition revision引用字段。
- 反向样本33个证据对象均带claim revision引用和mechanism definition revision引用字段。
- 所有map_existing/create_new/blocked_unknown正式身份状态均引用存在的证据对象；P10的blocked_unknown补入明确未解决关系证据。
- N08零命中时实际比较身份列表为空，检索尝试与比较对象分离。
- N12A/N12B证据端点与各自目录比较范围相符；N12B未把不存在的磁脱扣目录身份伪装成已比较对象。
- L04最终create_new发生在取得命名空间串行化权、读取最新目录并重新比较之后；旧字段与新阶段字段一致。
- L01/L02资格、case evidence assessment及registration边界明确。
- L07完整定义投影和重算规则已写入，移除不透明fixture digest token。

**以上是夹具结构和引用一致性检查，不是独立语义复审通过，不是回放器测试或CI结果。**

## 未做事项与接入门槛

- 未修改回放器、测试、CI、L0、L1或引擎说明书。
- 未运行回放器或CI。
- 未证明生产数据库的事务隔离、并发安全或SHA-256实现。
- 未裁决真实身份目录、现场机理或本案registration。
- v0.4须再次独立语义复审；复审通过前不得接入回放器。
