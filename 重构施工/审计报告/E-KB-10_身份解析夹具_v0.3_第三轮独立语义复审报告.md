# E-KB-10｜身份解析夹具 v0.3 第三轮独立语义复审报告

## 1. 审查范围与边界

- 审查分支：`refactor/four-module-architecture`
- 审查基线 HEAD：`b9c6e0b653d30a8b3b8d0465bdf74c96cab09a56`
- 审查对象：
  - `fixtures/identity_resolution_paired_cases_v0.3.json`
  - `fixtures/identity_resolution_adversarial_lifecycle_v0.3.json`
  - `E-KB-10_身份解析夹具修订说明_v0.3.md`
- 对照：v0.2独立语义复审报告及v0.3修订说明。

本轮仅做独立语义审查和接入门槛判定。未修改夹具、回放器、测试、CI、L0/L1或引擎说明书；未运行回放器/CI；不把fixture_oracle视为现场证据，也不把合成目录预设视为生产身份裁决。

## 2. 总体结论

**v0.3：不通过回放器接入门槛；需要第三轮夹具修订。**

v0.3确实修复了v0.2的若干结构性问题：
- P/N样本统一为四层状态对象；
- N12拆为确定性N12A/N12B；
- P12未执行比较上下文已与身份覆盖回执分离；
- L02补入明确的admissible审查事件；
- L04新增语义裁决与持久化唯一性分层描述；
- 新增L08多活动registration/快照冲突阻塞样本。

但复审发现4项阻断问题、2项高优先级问题。主要问题已从字段结构转向：事件语义与遗留字段冲突、证据未绑定不可变版本、零命中覆盖记录自相矛盾，以及反向样本证据端点错绑。

## 3. 阻断级问题

### B1｜L04新旧并发协议字段互相冲突，事件序列仍不能唯一表达最终裁决

L04新增的`semantic_resolution_phase`和`persistence_uniqueness_phase`方向正确，但旧字段没有删除或改写，仍保留：

- `linearization_point`：对“规范化身份比较键”执行唯一约束插入成功；
- `uniqueness_scope`：同一身份目录版本与已裁决命名空间内的canonical identity；
- `atomicity_requirement`：唯一键约束与canonical身份创建在同一原子事务提交。

这些旧字段仍把“规范化身份比较键唯一约束”描述成线性化点，与新字段“唯一ID约束只防止ID重复，不承担机理语义去重”的定义冲突。下游实现者无法判断哪组字段具有规范效力。

此外，L04的`input_replay`称A/B“两者因果等价证据充分”，但事件序列又写成两者均已完成`semantic_identity_resolution_completed(create_new_candidate)`。若“已完成”指最终身份裁决，则与等价前提冲突；若只是基于旧目录快照的暂定判断，则事件名称不准确，且必须明确它不是最终裁决。

**修订要求：**
1. 删除或重写旧的`linearization_point`、`uniqueness_scope`、`atomicity_requirement`，只保留一套无冲突的规范字段。
2. 把目录快照上的初步判断命名为provisional/preflight decision，不得称semantic resolution completed。
3. 明确串行化提交区内的最终顺序：取得命名空间锁/串行化权 → 读取最新目录版本 → 对新出现身份重新语义比较 → 最终map/create/blocked裁决 → 原子提交。
4. 对“语义等价”的并发请求，预期必须明确为一个canonical identity胜出、另一个映射到胜出身份；不得保留两个create_new最终决策。
5. 保留“唯一ID冲突本身不证明语义等价”的硬约束。

### B2｜56条正向身份证据均未绑定claim revision和mechanism定义版本，状态本身也没有引用证据

对两份夹具中可识别的正向等价/差异证据对象进行检查，共56条：
- 56/56缺少`claim_revision_id`；
- 56/56缺少`mechanism_definition_revision_id`或等价的不可变对照定义版本引用。

同时，所有进入`map_existing`或`create_new`的P/N样本，其`identity_resolution.evidence_refs`均为空数组。证据虽然放在样本其他字段中，却没有从正式身份决策状态反向引用，无法确认哪几条证据实际支撑了该次决策。

这不是简单的字段美化问题。若claim revision或mechanism定义后续变化，现有证据对象不能证明它究竟支撑哪个版本；若同一样本有多条比较关系，也无法从身份决策回执中准确确定采用了哪组证据。

**修订要求：**
1. 每条正向等价/差异证据绑定候选`claim_id`、`claim_revision_id`。
2. 每条对照证据绑定`mechanism_id`及不可变的`mechanism_definition_revision_id`；若对照对象尚无正式ID，必须有明确的fixture identity ref和版本。
3. `identity_resolution.evidence_refs`必须引用实际支撑该状态的证据对象；map_existing引用等价证据，create_new引用差异证据和覆盖依据，blocked_unknown引用未解决关系/覆盖缺口。
4. 回放器未来应校验引用存在、版本一致、端点一致，不只校验数组非空。
5. fixture_oracle来源标签继续保留；版本绑定不意味着它成为现场证据。

### B3｜N08零命中样本却记录了一个已比较身份，并把检索范围写成比较回执

N08同时声明：
- `zero_hit=true`；
- `existing_claim="检索未返回匹配身份"`；
- `coverage.compared_identity_refs=["SYN-REF-N08"]`；
- 覆盖依据称“按样本声明范围完成身份目录比较”。

这里的`SYN-REF-N08`没有对应的真实对照身份定义；`existing_claim`也不是身份，而是检索结果描述。零命中场景可以有检索范围、查询路径和未覆盖域，但不能把“没有返回匹配身份”包装成一个已比较身份。

**修订要求：**
1. 零命中时`compared_identity_refs`应为空，除非明确列出实际比较过但未匹配的身份对象；不能用虚构ref填充。
2. 将`search_attempts`/`searched_domains`与`compared_identity_refs`分开。
3. `coverage_basis`应记录检索覆盖依据，而不是声称已完成身份比较。
4. 保持`blocked_unknown`，并保留未覆盖域；不得据零命中创建新身份。

### B4｜N12A/N12B正向差异证据端点仍指向旧的抽象样本，不指向当前样本和实际对照身份

N12拆分后：
- N12A的身份预期是map_existing到`SYN-M-MAG-001`；
- N12B的身份预期是create_new；
- 两者的正向差异证据仍使用`candidate:magnetic_trip`和`comparison:thermal_trip`，没有绑定N12A/N12B，也没有绑定实际对照身份`SYN-M-THERM-001`。

这使证据对象无法回答：它是N12A还是N12B的比较证据？它比较的是哪个目录身份版本？N12A的正向等价证据虽已绑定磁脱扣身份，但其差异证据仍是一个游离的旧样本端点。

**修订要求：**
1. N12A/N12B各自建立独立证据对象，端点明确指向当前样本及实际对照身份。
2. N12A应明确：对磁脱扣身份为等价证据；对热脱扣身份为差异证据。
3. N12B应明确：对热脱扣身份为差异证据；声明范围内无磁脱扣身份是目录状态，不得伪装成正向比较证据。
4. 所有端点引用应与`coverage.compared_identity_refs`一致，并绑定定义版本。

## 4. 高优先级问题

### H1｜L01/L02生命周期的资格和证据评价事件仍不对称

L01事件是`admissibility_reviewed`，但没有明确写出`(admissible)`；L02已明确写出`admissibility_reviewed(admissible)`。两者都需要可审计的明确资格结果，不能依赖事件名推断。

L01包含`case_evidence_assessed`，L02没有对应事件或明确的既有评价引用。身份解析与本案证据评价是正交层，但夹具应明确记录各层状态，而不是让某个生命周期分支缺少状态事实。

**修订要求：**
- L01显式记录`admissibility_reviewed(admissible)`；
- L01/L02分别明确case_evidence_assessment状态及其事件/既有决策引用；
- 明确mechanism_identity_created只创建知识身份，不代表case registration创建；正式registration状态应明确保持not_created/not_applicable。

### H2｜L01/L02/L07的摘要仍是不可重算的fixture token，不能验证摘要与定义内容一致

v0.3已明确说明`FIXTURE-DIGEST-...`不是密码学哈希，这一诚实限定应保留。但L01/L02的补证快照只复制相同token，没有携带完整的补证后定义投影；L07虽列出R1/R2定义投影，也没有可重算的摘要算法/规范化规则。

因此当前样本只能验证“两个字符串相同/不同”，不能验证“定义内容相同/不同”。

**修订要求：**
1. 明确canonical definition projection的规范化规则；
2. 夹具至少携带补证前后完整定义投影，允许回放器对投影做确定性摘要或结构相等比较；
3. 生产密码学摘要要求另行保留，不得将fixture token称为hash；
4. 定义投影变化时必须转为claim_definition_changed并生成新revision。

## 5. 可保留的修订

1. P/N四层状态对象的基本形态和expected一致性比v0.2明显改善。
2. P12将未来比较上下文明确标记为not_executed，方向正确。
3. N07/N11不进入身份解析的状态方向正确。
4. N06将物理语义相同与型号命名空间政策未定义分开，blocked_unknown方向正确。
5. N12A/N12B拆分目录条件，避免同一条样本出现条件性双预期，方向正确。
6. L02已补入明确admissible事件。
7. L08对多活动registration/快照冲突采取阻塞而非任意选择，方向正确。
8. L04新增串行化提交前重读目录并重新比较的方向正确，但必须先消除B1所列旧字段冲突。

## 6. 修订优先级

建议v0.4按以下顺序处理：

1. 先统一L04并发协议，删除旧字段冲突并区分暂定判断/最终裁决（B1）。
2. 建立证据对象与claim/mechanism不可变版本的绑定，并由正式状态引用证据（B2）。
3. 修复N08零命中与比较对象混淆（B3）。
4. 修复N12A/N12B证据端点和对照身份绑定（B4）。
5. 补齐L01/L02生命周期状态事件对称性（H1）。
6. 将revision摘要改为可重算的定义投影一致性检查（H2）。

## 7. 最终接入裁决

**v0.3第三轮独立语义复审：不通过。**

本轮没有推翻E-KB-10的四层正交设计，也没有否定v0.3已完成的结构修订；阻断点在于：证据仍未与不可变版本和正式决策状态形成闭环，L04协议存在新旧语义冲突，个别样本的比较端点和覆盖记录仍不真实一致。

当前不允许：
- 接入回放器；
- 修改正式事件白名单；
- 把L04描述为已证明生产并发安全；
- 把N08零命中解释为身份比较已完成；
- 把N12A/N12B游离证据端点当成当前样本的有效证据链；
- 把fixture_oracle解释为现场证据。

本轮未修改夹具、回放器、测试、CI、L0/L1或引擎说明书；未运行回放器或CI；未作生产身份裁决。
