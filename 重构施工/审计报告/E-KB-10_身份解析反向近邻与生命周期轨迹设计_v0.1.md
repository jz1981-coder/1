# E-KB-10｜身份解析反向近邻与生命周期轨迹设计 v0.1

## 1. 目的与边界

本轮在基础12组成对夹具之外，新增：
- 12组反向近邻样本（N01–N12），专门攻击错误映射、错误新建和错误解除阻塞；
- 7组生命周期样本（L01–L07），覆盖补证重审、重复提交、并发冲突、registration复用与终态后重新登记、claim revision变化。

机器可读文件：
`重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.1.json`

本轮基线HEAD：`ea590d5cc5af47e629907bc97e9fb6dd60c9707f`

本文件和JSON仍属于设计夹具，不是已接入的回放器测试，不是生产身份目录实现，也不是生产KB运行证据。

## 2. 反向近邻样本

| 编号 | 主要误判陷阱 | 预期 |
|---|---|---|
| N01 | 同一结果、上游致因位置不同 | create_new |
| N02 | 同一组件、端子与绕组不同失效位置 | create_new |
| N03 | 同一机理、不同证据轴 | map_existing |
| N04 | 同一结构过程、不同术语 | map_existing |
| N05 | 补全原有成立前提被误当新机理 | map_existing |
| N06 | 跨型号阈值差异，但身份命名空间规则未定义 | blocked_unknown |
| N07 | 采集状态停摆与序号缺口两个观察层被误拆 | blocked_unknown |
| N08 | KB零命中被误当独立性证明 | blocked_unknown |
| N09 | 滤网/过滤器词汇差异被误拆 | map_existing |
| N10 | 同一chain_id被误当同一机理身份 | create_new |
| N11 | 只排除一个身份就宣布create_new | blocked_unknown |
| N12 | 保护器热/磁脱扣只有标签，缺少本次动作证据 | blocked_unknown |

N06特别保守：同一物理过程仅阈值参数不同，是否跨型号共享mechanism身份取决于身份命名空间治理。该规则尚未裁决，因此不能提前强判map或create。

N12的“热脱扣/磁脱扣”是可区分的物理机理类型，但仅凭标签不能证明本次跳闸属于哪一种；缺少本次电流-时间与机构证据时保持blocked_unknown。

## 3. 生命周期轨迹

| 编号 | 场景 | 预期 |
|---|---|---|
| L01 | blocked_unknown补证后证明等价 | 追加新决策并map_existing |
| L02 | blocked_unknown补证后证明独立且覆盖充分 | 追加新决策并create_new |
| L03 | 同一claim_revision重复提交 | 幂等复用既有决策 |
| L04 | 并发近似claim同时请求新建 | 单一身份或显式冲突阻塞 |
| L05 | 同案已有活动registration | 复用活动registration，不重复建号 |
| L06 | 同案旧registration已终态 | 同一mechanism下创建新registration |
| L07 | claim_revision实质变化 | 新revision重新审查，不继承旧身份结论 |

L04明确标注为需要真实身份目录唯一约束/事务机制的系统级测试。离线事件回放只能验证记录契约，不能证明生产并发安全。

## 4. 事件序列的性质

JSON中的`event_sequence`是建议语义顺序，不是现有`runtime_trace.py`已经支持的事件白名单。不得把本轮事件名直接写入现有回放器并宣称契约完成。

尤其需要守住：
- 补证后新决策追加，不覆盖旧blocked_unknown；
- claim_revision变化不自动继承旧resolution；
- 同案活动registration复用与终态后重新登记是两个不同分支；
- claim身份解析与本案registration创建仍然分离；
- 并发唯一性必须有身份目录层原子约束，不能靠模型提示词保证。

## 5. 当前覆盖与未完成项

当前机器可读扩展包含12个反向近邻案例和7个生命周期案例。下一步应进行独立语义审查，重点检查：
1. 每个create_new是否有足够、非循环论证的正向独立性证据；
2. 每个map_existing是否真正证明同一必要因果过程，而非仅有相似结果；
3. blocked_unknown是否准确记录能改变决策的缺失信息；
4. L01/L02是否保留历史决策且不发生状态覆盖；
5. L03–L06是否能与L0 registration语义一致；
6. 并发唯一性和跨案件身份目录边界是否仍需独立治理设计。

本轮未修改`runtime_trace.py`、`test_contract_replay.py`、README、L0/L1或CI。没有运行测试，也没有声称任何CI通过。
