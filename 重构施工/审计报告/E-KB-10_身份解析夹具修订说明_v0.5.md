# E-KB-10 身份解析夹具 v0.5 修订说明

## 基线与定位

- 分支：`refactor/four-module-architecture`
- 父版本：v0.4
- 本版本是待第五轮独立语义复审的设计夹具，不是生产规则、真实KB目录或已执行回放结果。
- v0.1–v0.4及既有审计报告全部保留，不覆盖。

## 新增文件

1. `重构施工/可执行反例回放/fixtures/identity_resolution_paired_cases_v0.5.json`
2. `重构施工/可执行反例回放/fixtures/identity_resolution_adversarial_lifecycle_v0.5.json`

样本范围沿用父版本：基础成对样本12组、反向样本13组、生命周期样本8组。

## 对第四轮阻断项的修订

### B1 / H4｜成对样本与反向样本的实际比较身份和定义版本闭环

- P01–P09、P11的对照身份补齐完整定义投影和不可变定义版本；所有比较证据端点绑定候选claim revision和精确identity ID。\n- N01–N06、N09、N10增加结构化候选定义投影及对照身份定义投影。
- 每个对照身份具有稳定`mechanism_id`、不可变`mechanism_definition_revision_id`和完整定义投影：因果主体、因果过程、运行前提、结果边界、可证伪轴、反事实预言。
- 证据端点改为`claim_revision:<revision_id>`和`identity:<mechanism_id>`，不再使用`comparison:<自由文本>`。
- 每项比较证据的`claim_ref`、`compared_endpoints`和`mechanism_definition_revision_refs`明确绑定实际比较对象；coverage比较身份清单与证据端点/版本引用一致。
- N07仍是观察项，明确标记`observation_only`，不伪造机理定义或身份比较。
- N08保留零命中语义：有结构化候选定义，但实际比较身份为空，不因零命中虚构对照身份。

### B2｜L01/L02定义投影可重算

- 删除`FIXTURE-DIGEST-*`摘要令牌。
- 补证前后快照保留完整定义投影；`content_digest`置空且明确`digest_authority=none`，不得作为断言依据。
- 以规范化完整投影的结构比较判断定义是否变化；生产实现若需摘要，应由服务端重算规范化字节的SHA-256。
- 补证仅改变证据、不改变定义投影时沿用原claim revision；定义投影变化必须产生新revision。

### B3｜N12B实际比较版本引用

- N12B正向差异证据和覆盖证据只引用实际比较的热脱扣身份`SYN-M-THERM-001`及其定义版本。
- 目录中缺失的磁脱扣身份不进入证据端点或定义版本引用。

### B4｜L04并发证据闭环

- A/B各有独立claim、revision、request ID和最终decision ID。
- A的最终`create_new`引用正向差异证据及覆盖证据。
- B的最终`map_existing`引用B claim revision与A胜出身份定义版本之间的正向等价证据。
- 事件、证据、裁决和提交结果通过request ID及claim revision关联；事件记录带decision ID。
- 正常命名空间串行化、读取最新目录、重新比较路径，与唯一键冲突后的异常恢复支路分开。
- 唯一键冲突本身不构成语义等价证据。

### H1｜P03观测轴类型纠正

- P03原`falsifiable_axis`条目改为`observation_axis_mapping`。
- 明确它只描述测量/观测轴映射，不是机理定义差异，不得支持`create_new`。

### H2｜L01/L02生命周期事件证据引用

- 增加事件级`decision_id`、`evidence_refs`、`claim_revision_id`和适用的`mechanism_definition_revision_refs`。
- 为初始blocked_unknown、补充证据、最终map_existing/create_new补入对应证据对象。
- 历史blocked_unknown作为独立历史决策保留，不被最终决策覆盖。

### H3｜L03服务端幂等重算

- 幂等键不再信任调用方`content_digest`。
- 服务端从完整定义投影重算规范化内容与摘要；同revision同投影幂等复用，同revision不同投影拒绝冲突。
- 增加伪造调用方摘要的正反测试向量。

## 第五轮独立语义复审与修订

复审范围：P01–P12、N01–N12A/B、L01–L08。复审不是复读回放器输出，而是逐项检查候选定义、对照身份定义、正向等价/差异依据、覆盖边界、四层状态及生命周期语义。

发现并修复：
- **P02：** 将描述本案上游电源先跌落、接点压降正常的观察性语句误放入身份差异证据，同时 case evidence 状态为 not_assessed。现改为候选/对照完整定义投影的因果位置差异，并标记为 identity_definition_comparison；新增证据角色冲突测试。
- **P12：** 六个字段非空但实际均为待解析/待补充占位内容，可能被纯非空校验误认成完整定义。现正式 definition_projection 置空，保留 incomplete_definition_fragments；增加 needs_definition 与完整投影互斥约束。
- **L01/L02：** 原校验未强制补证前后定义投影保持不变，也未执行 L01 完整等价、L02 真实定义差异与新身份投影绑定。现已加入规范化结构比较、版本不变、最终事件证据闭环检查。

新增4项 mutation tests。当前回放器测试总数应为93项（原53项 + E-KB-10 40项），以最新CI日志为最终执行证明。

## 语义复审结果

| 样本 | 复审结论 |
|---|---|
| P01 | map_existing：因果主体、过程、前提及反事实判据等价 |
| P02 | create_new：接点电阻故障与上游电源瞬降是不同必要因果过程；本案证据状态与身份判断分离 |
| P03 | map_existing：测量/观察轴不同不构成新身份 |
| P04 | create_new：底座端子与线圈绕组内部是不同失效位置和必要过程 |
| P05 | not_applicable：无合格因果主张 |
| P06 | create_new：上位命令撤销与物理使能链断开是不同因果过程 |
| P07 | create_new：磁脱扣与热脱扣不同；本案证据不足不改变定义层身份区分 |
| P08 | map_existing：显式补全前提，不改变原机理身份 |
| P09 | create_new：控制换向时序与机械间隙是不同必要因果环节 |
| P10 | blocked_unknown：零命中且目录覆盖不完整 |
| P11 | map_existing：过滤器/滤网术语差异不改变结构位置与因果过程 |
| P12 | needs_definition / not_applicable：不允许用占位字段伪装定义充分 |
| N01 | create_new：上游电源输出级与支路接点的必要致因位置不同 |
| N02 | create_new：底座端子与绕组内部是不同失效位置 |
| N03 | map_existing：测量轴变化不改变欠压释放机理 |
| N04 | map_existing：滤网/过滤器术语差异不改变机理 |
| N05 | map_existing：补充隐含工况前提不改变机理 |
| N06 | blocked_unknown：跨型号命名空间映射规则未定义 |
| N07 | not_applicable：原始序号缺口仅为观察项 |
| N08 | blocked_unknown：检索零命中不等于覆盖完整 |
| N09 | map_existing：同一吸入流路堵塞机理 |
| N10 | create_new：节点B本地供电故障与节点A上游通信故障不能因共享chain_id而合并 |
| N11 | needs_definition / not_applicable：定义不足，不进入身份解析 |
| N12A | map_existing：候选磁脱扣身份已存在；本案证据仍不足 |
| N12B | create_new：声明目录仅有热脱扣身份，候选磁脱扣定义与其存在正向物理差异；本案证据仍不足 |
| L01 | 补证后 map_existing；定义投影和claim revision不变，历史blocked_unknown保留 |
| L02 | 补证后 create_new；定义投影和claim revision不变，候选与对照定义确有差异 |
| L03 | 同revision同投影幂等复用；同revision不同投影拒绝冲突（离线纯函数） |
| L04 | 正常串行路径中A创建、B重查并映射A胜出身份；异常恢复仍只有条件分支描述 |
| L05 | 唯一活动registration精确复用；多活动冲突必须阻塞 |
| L06 | 旧registration终态保留，新registration使用新ID并绑定新claim revision |
| L07 | R2启动新审查，不继承R1身份决策；尚未执行R2最终裁决 |
| L08 | 多registration/状态快照冲突时阻塞复用并保留全部冲突ID |

**复审结论：** 在合成夹具所声明的身份语义范围内，三类发现已修复并加入可破坏性测试；本轮语义复审通过。该结论不证明合成预设为物理真值，也不证明真实KB目录完整、生产身份解析器正确或生产数据库事务安全。

## 未做事项与接入边界

- 未修改生产L0、L1或引擎说明书。
- 未连接真实KB、registration存储或生产身份解析服务。
- L03未接入真实服务端；L04数据库唯一键、事务隔离、原子提交和并发线性化点未运行时验证；异常恢复分支尚无独立事件轨迹。
- L07未执行R2的新身份比较或最终裁决。
- 不据此宣称E-KB-10已完成生产验收或达到生产接入条件。

第五轮复审报告：`重构施工/审计报告/E-KB-10_身份解析夹具_v0.5_第五轮独立语义复审报告.md`。
