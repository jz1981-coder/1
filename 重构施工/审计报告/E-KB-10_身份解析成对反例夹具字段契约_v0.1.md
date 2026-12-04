# E-KB-10｜身份解析成对反例夹具字段契约 v0.1

## 1. 文件定位

机器可读夹具：
`fixtures/identity_resolution_paired_cases_v0.1.json`

夹具集ID：`EKB10-IDRES-PAIRED-001`  
Schema版本：`0.1`  
状态：`design_fixture_not_production_rule`

该JSON是设计阶段的输入数据，不是当前回放器已执行的测试，也不是生产KB/身份目录的真实导出。

本轮只新增夹具与字段契约说明；未修改 `runtime_trace.py`、`test_contract_replay.py`、回放器README、生产L0/L1或CI。

## 2. 顶层结构

| 字段 | 含义 |
|---|---|
| fixture_set_id | 夹具集稳定标识 |
| schema_version | 数据结构版本 |
| status | 明确标识为设计夹具 |
| baseline_branch | 施工分支 |
| source_design | 来源语义设计稿 |
| global_assertions | 全局判分不变量 |
| common_claim_fields | 每个claim必须具备的比较字段 |
| cases | P01–P12案例数组 |

## 3. 单个case结构

每个案例包含：

- `case_id` / `title`：稳定案例标识与名称；
- `candidate`：本次待解析claim；
- `comparison_identities`：实际纳入比较的既有身份摘要；
- `coverage`：比较范围、目录版本、路径、已比较对象、排除对象和覆盖状态；
- `positive_distinction_evidence`：支持独立身份的正向差异证据；
- `unresolved_relations`：尚未解决且可能改变结论的关系；
- `expected`：预期解析状态、目标身份（若映射）和判分理由。

### 3.1 candidate

必须表达因果主张，而不是仅有现象名称：
- 因果主体；
- 因果过程；
- 成立前提；
- 结果边界；
- 可证伪判读轴；
- 反事实预言；
- 来源观察引用；
- claim_id 与 claim_revision_id。

### 3.2 comparison_identities

仅记录本案例真正比较过的身份。不能把未比较身份塞进数组冒充覆盖。若关系为未知，显式写 `relation_status: unknown`。

### 3.3 coverage

`coverage_status` 使用本夹具的描述值：
- `complete_within_declared_synthetic_scope`：仅表示在声明的合成测试范围内完整；
- `partial`：存在明确未覆盖范围；
- `incomplete`：比较范围不足以支撑结论。

这不是生产KB覆盖率，不可解释为真实L1已扫描、钩子已执行或跨案件身份目录全量查重。

`zero_hit` 只记录检索结果是否零命中。它本身不改变身份结论。

### 3.4 expected

允许值：
- `map_existing`
- `create_new`
- `blocked_unknown`

`map_existing` 必须给出 target_mechanism_id。  
`create_new` 不预分配真实 mechanism_id；正式身份只能由未来引擎流程创建。  
`blocked_unknown` 必须说明 unresolved relation 或覆盖缺口。

## 4. 当前夹具统计

| 预期状态 | 数量 |
|---|---:|
| map_existing | 4 |
| create_new | 5 |
| blocked_unknown | 3 |
| 合计 | 12 |

12个案例均包含候选claim版本、比较范围、预期结果和原因字段。JSON已回读并通过解析；该校验只证明文件语法和基本字段完整，不证明语义判分器或生产引擎通过。

## 5. 后续执行前必须补足

1. 将每个case展开成至少一个机器可执行的正例/反例事件轨迹；
2. 给 map_existing 案例补充“近似但不等价”的对照样本；
3. 给 create_new 案例补充“只有观察差异、缺少正向因果差异”的拒绝样本；
4. 给 blocked_unknown 案例补充补证、目录版本变化、重审和解除阻塞的第二阶段轨迹；
5. 增加相同claim revision重复提交、并发相似claim新建、同案重复映射、终态registration重新登记的幂等样本；
6. 先确定生产身份目录的真实来源与覆盖边界，再讨论是否能验证跨案件全局身份唯一性。

在这些项目完成前，不应将本夹具直接接入现有回放器白名单或宣称双层状态机已验证。
