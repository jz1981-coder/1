# Knife 预测推导运行时接口包 v0.1

## 包含内容

- engine_knife_handoff.py：从宿主验证的状态包、事件库候选快照和可信登记库构建 Engine → Knife 交接。
- formal_registration_store.py：SQLite 正式机理身份/登记实例及不可变回执存储，实际使用仍需宿主提供 host-verified artifact resolver。
- runtime_event_store.py：追加式事件存储与 verified event record 导出。
- runtime_trace.py：运行时事件合同与职责边界验证。
- candidate_view_contract.py：验证被交接的候选视图 D1–D7 语义与快照契约。
- execution_completeness.py：为候选视图空集的完整性审查提供运行时依赖。
- knife_prediction_derivation.py：校验 Knife 独立推导的操作性预测、身份版本、正式轴来源和可信知识引用。
- knife_discrimination_analysis.py：按共同物理测量条件比较候选预测差异。
- knife_candidate_gap_review.py：逐项审查症状事实覆盖；存在部分/未解释事实时退回 Engine，不创建新候选。
- knife_joint_candidate_analysis.py：逐成员检查 jointly_required 候选的因果连接、交互顺序、联合结果和单成员不足。
- knife_plan_contract.py：将预测绑定到 G0–G7 计划，检查区分模式、身份、安全门和结果分支。
- knife_runtime_adapter.py：校验覆盖、预测、差异、联合关系和计划后才记录 Knife 计划。
- knife_reasoning_orchestrator.py：构建限字段请求，调用宿主注入的 Knife 推理后端，验证响应并提交计划。

## 使用边界

这是 Python 接口与结构校验包，不是可独立运行的完整故障诊断 Agent，也不是 Yuanbao 的 SOUL/05/06 正式装载规则包。实际接入需要宿主提供：

1. 可信 formal_registration_store 实例；
2. 对每个正式判读轴返回真实来源引用的可信 resolve_axis_source；
3. 按机理身份返回可信知识引用白名单的 resolve_knowledge_refs；
4. Engine 冻结状态包、候选快照和完整症状事实；
5. Knife 模型/Agent 执行器，通过 reasoning_backend 回调完成真正的物理因果推导；
6. 经资格、隔离、仪器校准和现场规程约束的动作执行系统；
7. Engine-owned 证据裁定器。

本包附带 SQLite 登记库/事件库参考实现，便于宿主复用；登记决策 artifact resolver、state-packet resolver、模型 backend 和现场执行能力仍由宿主提供。本包只能验证结构、身份、引用和权限边界。它不能证明模型推导物理正确、来源真实、现场安全或设备根因已确定。缺少信息时 fail-closed。

## 接入顺序

1. 宿主从可信状态包存储解析 state_packet_ref；调用 build_engine_knife_handoff_from_trusted_state。该函数通过 runtime event store 的 hash-chain 与 candidate_view_contract D1–D7 校验定位唯一 Engine 候选快照，再核对当前登记身份、revision、状态、登记回执、正式轴来源和知识引用。
2. knife_reasoning_orchestrator 拒绝没有 host_verified 来源 attestation 的 handoff，再调用宿主注入的 reasoning_backend；模型只能看到 allowlist 中的上下文，不会收到任意 handoff 字段或隐藏答案字段。
3. Knife 对每个候选成员独立推导预测；对 jointly_required 候选补充联合因果关系分析。
4. Knife 逐项提交症状覆盖审查。存在覆盖缺口时退回 Engine 补充/修订候选，Knife 不得自行新增候选。
5. 只有覆盖完整、预测有效、差异可比且 G0 安全门通过时，才提交一把原子计划。
6. 执行后由 Knife Ledger 记录原始事实。
7. Engine 读取账本事实，按自己的正式判读轴独立裁定成立、证伪或待核。

## 重要边界

- Engine 不替 Knife 生成现场操作性预测。
- Knife 不创建/修改/删除正式候选，不改变 jointly_required 的 AND 关系，不裁定候选生死。
- 预测合同结构完整不等于物理正确；结构化预测差异不等于真实可观测差异。
- 安全门通过只是计划字段校验，不是现场安全证明。
- Knife 计划和账本原始观察都不是 Engine 证据裁定。


## Engine 来源验证

推荐使用 `resolve_candidate_snapshot_from_event_store(event_store, candidate_snapshot_ref, case_id)` 从 SQLiteRuntimeEventStore（或实现同等 hash-chain 保证的宿主事件库）直接解析快照。若使用自定义 resolver，它必须真实读取同一类可信事件库，并返回 `host_verified=true`、event_store_chain_verified=true、快照事件 ID 与 64 位事件哈希。状态包 resolver 也必须返回匹配的 state_packet_ref、artifact ref、事件哈希、case_id、candidate_snapshot_ref 和完整 symptom_facts。单纯在模型输出中填写这些字段不构成可信来源。


## 来源和输入隔离补充

- Engine handoff attestation 将 state packet、candidate snapshot、symptom facts 和完整 mechanism_definitions（含正式轴、登记回执及知识引用白名单）分别摘要绑定。该摘要用于检测 handoff 在构建后被修改；它不是数字签名，可信性仍取决于宿主 resolver 和调用边界不接受模型伪造的 attestation。
- 正式登记状态 `pending / 待验` 是非终态，允许作为候选成员交给 Knife；`dead / superseded / 已拆分` 等终态拒绝。候选行必须仍为 active view row，成员状态必须与当前生命周期投影一致。
- 送给 Knife 的 symptom facts 只保留 fact_id、description、source_ref、materiality；上下文引用列表只允许非空文本项，任意嵌套对象不转发。
- 若 Knife 返回 plan=null，编排器会将 predictions、coverage assessments、joint analyses 和阻断理由原样作为未裁定提案返回宿主，供 Engine 复核；不会持久化 plan，也不会将其当作证据。
- 本包的真实模型 backend、state packet resolver、formal registration store、知识 resolver 和执行器均需由目标宿主注入。本地 mock 测试不能证明宿主已经 loaded/fired/returned。


## 包件校验

CI 在构建后将 ZIP 解压到独立临时目录，并执行包内各模块的 Python import smoke test。该测试证明 ZIP 的模块依赖可导入，不证明模型服务、真实 Engine state-packet resolver、知识库或现场执行器已接通。


## 宿主安全授权与部件定位边界（2026-12-06）

Knife 计划中的 `safety_gate` 文本不再构成授权依据。运行时适配器现在要求调用方提供独立的 `safety_authorization` 回执和可信的 `safety_authorization_verifier`。宿主验证器必须校验签名/授权记录，并确认授权编号、动作 ID、目标身份快照、阶段、原子操作、设备状态、风险审查、人员能力、签发/到期时间及范围摘要。验证器返回的授权 ID 和范围摘要必须与提交回执一致；缺少回执、验证器或任一范围不匹配，Knife 计划不得写入账本。

模型提交的 `safety_gate: passed` 即使存在也会被忽略。合成测试中的 verifier 仅为测试替身，不是可用于生产的安全授权服务。生产环境必须接入真实的许可/作业票、人员资质、设备状态和风险控制系统。

Knife 计划必须包含 `localization_assessment`：
- `unlocalized`：没有可信设备拓扑时的默认状态，禁止命名具体节点/部件；
- `zone_hypothesis`：仅能引用宿主拓扑中存在的节点；
- `component_hypothesis`：必须映射到宿主拓扑中真实存在的 component_id，并引用每个目标节点的来源记录。

任何定位结果都只标记为假设，不会自动升级为现场验证。没有设备拓扑、节点来源或部件映射时，必须停留在 `unlocalized`，不得臆造轴承座、支架、底座等具体部件。

新增模块：
- `knife_action_authorization.py`：宿主授权回执范围绑定与可信 verifier 强制门；
- `knife_component_localization.py`：宿主资产拓扑约束下的部件定位校验。

边界：这些模块验证授权/定位记录的结构与绑定关系，不验证现场风险评估本身是否充分，也不替代现场负责人、设备隔离和作业许可流程。


## Engine 联合成员角色、区分预测与逐成员定位（2026-12-06）

对于 Engine 标记为 `jointly_required` 的候选，交接上下文会逐成员保留 Engine 的 `causal_role`、`causal_role_type`、角色依据、必要性依据及可证伪轴。Knife 不得重写这些正式角色，只能基于它们派生每个成员的观测预测。

Knife 联合分析现在要求：
- 每个成员都有自己的可观测预测；
- 对成员组内每一对成员提交显式 `member_prediction_contrasts`；
- 对比记录必须引用两条真实 Knife 预测，并且声称不同的物理量、测点、触发窗口、设备状态、预期签名或证伪签名必须在所引用预测中确实不同；
- `derived` 联合分析必须覆盖全部成员对，不能仅因为提交了多条预测就自动认定可区分；
- 结果仍为结构有效、物理正确性未评估；Knife 不改变 Engine 候选或证据状态。

选中联合候选的现场计划必须同时选中所有成员的预测，并对每个成员分别提交 `member_localizations`：
- 没有宿主资产拓扑时，每个成员都必须单独报告 `unlocalized`；
- 有拓扑时，每个成员可独立报告区域/部件假设，但目标节点、部件 ID 和来源必须由宿主拓扑解析；
- 每个成员的定位角色必须与 Engine 冻结交接中的角色一致；
- 任何定位结果都不是现场验证。

宿主状态包可提供 `asset_topology_snapshot`。Engine 交接器只从已验证的状态包转交拓扑快照，并在来源证明中记录摘要；不得把模型生成的拓扑作为可信输入。没有拓扑时不推断具体轴承座等部件。


## 案例回放发现后的联合分析门控补充（2026-12-06）

- Knife 联合分析的可信引用范围包含 Engine handoff 中的症状来源、成员角色/必要性/证伪依据、联合因果链接依据，以及联合解释内直接支持/反向证据引用。Knife 不能引用 handoff 外的模型自造来源。
- `analysis_status=derived` 现在要求每个联合成员都有 `prediction_status=derived` 且 `observability_status=observable` 的预测；仅有结构化差异或 partial/unknown 预测只能得到 `partial`，不能作为现场计划依据。
- 此门控只防止状态过度升级，不证明物理机理正确；`derived` 仍表示通过结构/可观测性合同，不等于设备根因成立。
