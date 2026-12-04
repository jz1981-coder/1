# E-KB-10 身份解析夹具 v0.5：第六轮回放器语义漏洞审计

## 1. 本轮范围

只审查回放器对身份解析正向证据的结构绑定能力。未修改生产 L0/L1、引擎说明书或正式候选状态；未连接 PLC、保护器或现场设备；未合并 PR。

本轮区分：
- **结构契约**：字段、状态、引用、版本、端点与声明的比较对象是否闭合。
- **语义比较契约**：正向等价/差异证据是否绑定到实际候选定义和对照身份定义，并声明逐维比较结果。
- **物理语义真伪**：即使结构和比较声明通过，也不能由合成夹具回放器证明现实机理真假。

## 2. 审计对象与基线

- 仓库：`jz1981-coder/1`
- 分支：`refactor/four-module-architecture`
- 修复前基线：`a982971a99266f222d0ff765d1b55969d0be712c`
- 回放器：`重构施工/可执行反例回放/identity_resolution_replay.py`
- 测试：`重构施工/可执行反例回放/test_identity_resolution_replay.py`
- 夹具：paired v0.5 与 adversarial/lifecycle v0.5

## 3. 发现：通用 paired/adversarial 路径缺少定义内容与正向证据的语义绑定

当前通用 `validate_case` 对 map/create 主要检查：
- 决策引用的 evidence_ref 是否存在；
- evidence_kind 是否为 `causal_equivalence` 或 `positive_distinction`；
- evidence 的 claim_ref、compared_endpoints、机制定义 revision refs 是否与候选/身份元数据一致；
- create_new 是否同时引用覆盖证据。

但在通用路径中，没有将候选的六字段定义投影与对照身份的六字段定义投影进行实际比较，也没有验证正向证据陈述是否与两份定义投影相符。证据文字仍是自由文本；引用闭合并不等于语义结论闭合。

### 3.1 破坏性变异 A：map_existing 可在对照定义被替换后仍通过

测试：`test_audit_exploit_map_existing_accepts_replaced_unrelated_mechanism`

操作：
- 选取 paired 样本 P01（原状态 map_existing）。
- 保持候选定义、identity_resolution、evidence_refs、claim_ref、端点和机制 revision 元数据不变。
- 将对照身份的六字段定义整体替换为无关的液压执行器/液压阀卡滞机理。
- 保留原有 causal_equivalence 证据文本。

观察：
- `validate_fixture_pair` 返回空错误列表。
- 校验器未发现“候选线圈欠压释放”与“液压阀卡滞导致执行器无法动作”之间的定义冲突。

结论：当前通用校验器会把引用闭合误当作正向因果等价成立。

### 3.2 破坏性变异 B：create_new 可在候选与对照定义完全相同时仍通过

测试：`test_audit_exploit_create_new_accepts_identical_candidate_and_comparison`

操作：
- 选取 paired 样本 P02（原状态 create_new）。
- 将候选定义六字段逐项替换为对照身份定义的完全相同内容。
- 保留原有 positive_distinction 证据、覆盖证据、引用与版本元数据。

观察：
- `validate_fixture_pair` 返回空错误列表。
- 校验器未发现候选与对照身份已变成同一份定义投影。

结论：当前通用校验器会把 positive_distinction 证据类型存在误当作正向机理差异成立。

## 4. CI 证据

- 漏洞复现提交：`ffb95ec1799458bc63fbca93ce94012b3606d000`
- GitHub Actions Run ID：`47048109357`
- Run number：400
- Job：`contract-replay`
- 结果：success
- 日志：`Ran 95 tests in 0.289s`；`OK`
- 两个 audit exploit 测试均出现在测试日志中并执行成功。

这里的 CI success 只证明测试套件执行成功；两项测试刻意断言当前漏洞变异仍被接受，因此不能将本次 CI success 描述为漏洞已修复。

## 5. 当前结论

<badge>确认存在通用语义绑定缺口</badge>

本轮已用两项可重复的破坏性变异证实：
1. map_existing 的正向等价证据未与实际候选/对照定义内容绑定；
2. create_new 的正向差异证据未与实际候选/对照定义内容绑定。

这不是单纯的 evidence_ref 缺失或 revision 串线问题，而是“证据对象引用正确”与“证据结论适用于被引用定义”之间缺少契约。

## 6. 修复设计约束（尚未实施）

后续不能采用“六字段字符串必须完全相等/必须不同”的粗暴规则：
- map_existing 样本存在同义表达、术语差异、观察轴变化，以及把隐含前提显式化的情况；
- create_new 的差异必须落在因果主体、必要因果过程、成立前提、结果边界或反事实预言等定义维度，不能仅凭观察轴、型号、参数名称或措辞变化；
- 纯文本相似度或关键词命中不能作为因果等价/独立性的充分证明。

需要设计显式的、版本绑定的逐维比较契约：每条比较声明必须指向候选 claim revision 与具体对照 mechanism definition revision；逐维标记等价、实质差异或未解决，并提供可审查理由；map_existing/create_new 必须满足相应的维度闭合规则；未解决维度不得被静默当作相同或不同。

该契约仍只能验证比较声明的完整性、端点绑定和规则一致性，不能自行证明人类/模型填写的语义判断为真。真实 KB 目录完整性、服务端事务与生产持久化仍属于运行时证明范围。

## 7. 下一步

在保留本轮两个 exploit 测试作为回归测试的前提下，先提出并审查通用逐维比较契约，再实施校验器与夹具迁移。修复后必须反转两项测试预期：相同/无关定义变异必须被拒绝；原有同义表达、前提显式化、仅观察轴变化样本仍应按其正确边界通过。不得以测试作者的文字说明替代实际定义绑定。
