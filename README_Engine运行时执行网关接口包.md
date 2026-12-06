# Engine 主机侧运行时执行网关接口包

本包把 Engine 的 16 个必需阶段接到宿主侧执行边界，提供：
- 精确捕获阶段请求/响应字节与引用；
- HMAC 回执和 SQLite append-only 收据存储；
- 跨进程重启时按原始字节重新执行当前固定版本验证器；
- 只有重新验证成功的同一运行阶段输出才可恢复为后续阶段上下文；
- 前置阶段重跑时清除内存中的该阶段及其下游上下文，历史回执保留；
- Engine 正式登记仍通过可信宿主 resolver 与登记存储执行。

## 最小宿主装配

RuntimeExecutionGateway 可以直接使用 runtime_event_store 或 registration_store 的 SQLite 路径作为收据数据库；也可显式传入 SQLiteStageReceiptStore。同一个 run_id 重启后，宿主必须提供相同签名密钥和同版本的可信 stage verifier。启动时会核验 SQLite 收据链、每个请求/响应字节摘要、HMAC，并逐阶段重放验证器。

## 关键拒绝条件

- 收据记录链断裂、字节摘要不匹配或 HMAC 不匹配；
- 当前验证器与保存的验证结果不一致；
- 收据中出现未知阶段或序号断裂；
- 没有可信验证器却试图恢复此前标记为 contract-verified 的阶段；
- 早期阶段被重跑后，旧的下游输出不得继续作为当前可信上下文。

## 状态边界

- captured 只说明宿主捕获了字节；
- contract_verified 只说明固定结构/来源合同通过；
- 本包默认不提供语义真值 oracle，语义状态仍可能是 not_assessed；
- 不证明任何根因、预测或现场动作正确；
- 不会在 Yuanbao 普通对话内自动加载，不会替代 WorkBuddy/Agent 的宿主拦截器。

## 部署安全

签名密钥必须由目标宿主的密钥管理服务提供，不得写入 prompt、模型输出、普通上传件或源码仓库。SQLite 文件应放在有访问控制、备份、磁盘加密和审计的宿主数据目录。当前包是可执行接口原型，不代表已部署生产服务；上线前还需并发、恢复、权限、迁移和运行监控验收。

## Ordered Engine -> Knife build coordination

The package now includes `engine_build_coordinator.py`:
- Enforces the 16-stage `REQUIRED_BUILD_STEPS` order; stages cannot be skipped.
- Requires each model-owned stage response to pass its host deterministic contract before the next stage opens.
- Keeps `formal_registration` as a host store action, not a model-authored stage.
- Requires receipts for every same-run `map_existing/create_new` E8 decision; an all-blocked/empty result must be explicitly recorded.
- Treats G1-G8 candidate-pool generation/state update and D1-D7 candidate-view snapshot as separate outputs. A host-owned D1-D7 builder must return the event pair; the view contract rejects more than five rows and never silently trims.
- Builds Engine -> Knife handoff only after all Engine stages and trusted state-packet/snapshot sources validate; the Knife backend remains host-injected.

This coordinator does not contain a production Engine reasoning model, semantic oracle, candidate-view scoring implementation, WorkBuddy hook or Yuanbao adapter. Candidate-view scoring/projection remains a trusted Engine-host responsibility; G1-G8 pool rows are not automatically converted into D1-D7 view rows.

## D1-D7 capacity conflict

D1-D7 main candidate views remain capped at five rows. If a complete legal view cannot represent every main-pool source row/registration under that limit, the host must persist the full G1-G8 pool and state-update payload in an immutable artifact. The coordinator requires a receipt binding the complete payload digest and every main/bench row ID. It returns `candidate_capacity_conflict`, commits no D1-D7 snapshot, and blocks Knife handoff/action planning until a valid current view is committed in a corrected cycle. This is a generation/view completeness block, not “budget exhausted”. G1 mandatory cells are main-seat coverage requirements, not one-row-per-cell quotas; multiple distinct hypotheses may share a G1 cell so long as all three required cells retain a main row.

## G8 candidate credential alternatives

For each generated G1-G8 candidate row, the host contract accepts exactly one G8 credential family:
- **α structural locator**: one of `direction_card_id`, `position_class + position_subclass`, or `chain + segment`. These are alternatives; the validator rejects partial pairs and mixed locator families. Each form is checked against host-pinned direction-card, Appendix 7 position-subclass, or five-chain/segment inventories, and still requires resolvable evidence references.
- **β external retrieval**: one of the six host-pinned L0 §0.9.10 search areas, plus the original query, retrieval time, S1-S4 source level, source references, and an independent case-basis reference.
- **γ same-case fact backfill**: may update an existing legal candidate row only; it cannot instantiate a new row during generation.

These are structural/provenance checks only. A valid credential does not prove the evidence is physically true or causally sufficient. The inventory values and artifact resolver must be pinned by the trusted host from the applicable L0/L1 assets.

## Full 16-stage host driver

`EngineBuildCoordinator.run_build_pipeline(...)` drives the complete ordered stage sequence:
- The host supplies `task_input_provider(stage_id, verified_outputs, verified_output_refs)`; the provider receives deep copies of the currently verified prefix.
- The model backend is called only for model-owned stages. `formal_registration` remains a host-owned registration-store operation and is never delegated to the model.
- Any stage contract rejection stops the pipeline immediately; later stages are not called.
- The default result is `structural_pipeline_complete` with `semantic_status=not_assessed`. This is not a root-cause diagnosis or a semantic pass.
- Candidate-view commit is optional and explicit. Without a committed D1-D7 view, Knife handoff remains blocked. A successful structural build alone does not open Knife.

The coordinator does not decide whether the host's task-input provider is answer-isolated. Blind-test harnesses must pass only the symptom-stage material allowed by the sealed protocol; answer rows, final causes, and future process fragments must remain outside the provider and backend context until the prescribed reveal point.

## Candidate interaction review (Engine-owned)

The `candidate_pool_generation` stage now requires an explicit `interaction_review`:
- Every pair of main `single_mechanism` candidate rows must be reviewed exactly once.
- The relation must be explicit: `independent`, `alternative`, `jointly_required`, or `unknown`. Missing pairs fail closed.
- A `jointly_required` pair must reference a corresponding Engine candidate row with `composition_type=jointly_required`; the joint row must contain the reviewed members.
- Multi-member AND groups require every member pair to point to the same joint candidate row. The D1-D7 candidate-view contract continues to enforce the full AND explanation, member necessity, causal links, and falsification fields.
- Pair-review basis references are resolved by the host. An `unknown` relation is allowed only as an explicit unknown with rationale; it is not silently treated as independent.
- This review does not auto-create joint candidates. Engine remains the owner of candidate creation and composition; Knife can independently inspect and predict an already-created joint candidate but cannot mint one.

The first version scopes pair coverage to main single-mechanism rows. More complex multi-source or non-pairwise interactions require an explicit group-level extension rather than inferred closure from one pair.

## Evidence-cycle interaction re-review

Every Engine evidence cycle must now emit one `candidate_interaction_reviewed` event after the full matrix snapshot and before `state_re_evaluated`. The event carries:
- candidate-pool and interaction-review artifact refs;
- SHA-256 digest of the reviewed candidate pool plus pair-review artifact;
- sorted reviewed candidate row IDs, pair count, and jointly-required row IDs;
- `contract_status=verified` and `semantic_status=not_assessed`.

The re-evaluation and reissued state packet must bind the same pool ref, review ref, and digest. The event builder in `engine_candidate_interaction_review.py` validates the pair-review contract before emitting the event. The cycle coordinator fails closed if the event is missing, duplicated, out of order, or not bound to the re-evaluation and packet.

This is a structural gate. It proves that the Engine produced and host-validated an explicit interaction review for the cycle; it does not prove the semantic correctness of a claimed interaction.


## 联合候选因果角色与证据边界强约束（2026-12-06）

Engine 生成 `jointly_required` 候选时，不再只提交 `AND` 与成员列表。每个成员必须具有：
- `causal_role` 与受控类型 `causal_role_type`（激振源、响应放大、传递路径、使能条件、约束或未知）；
- `role_basis_ref`、`necessity_basis_ref`、`falsification_axis_ref`；
- `role_status`（hypothesis / supported / unknown）。

联合解释还必须提交有向、带类型的 `causal_links`，逐步的 `interaction_sequence`、结构化 `joint_expected_outcome_signature`、`joint_falsifying_conditions`，以及按每个 registration ID 精确列出的 `single_member_insufficiency`。所有成员须处于同一个显式因果连接图中。

`evidence_boundary` 必须区分直接支持引用、反向证据引用、未知事项与明确尚未成立的结论。没有原始记录、拓扑或测量时，必须将它们保留为未知；结构校验不把 hypothesis 升为 established。

Knife 独立消费这些角色生成成员预测和区分对照；不能创建、改写或淘汰 Engine 候选。D1-D7 候选快照也复用联合因果结构校验，防止候选池与最终视图不一致。


## Host-pinned state-interface coverage (2026-12-07)

The `five_step_model_rebuild` contract now requires a host-supplied `host_interface_requirements` object in verifier context:
- `requirement_ref` must resolve through the host artifact resolver.
- `required_checks` is a non-empty, host-pinned list of unique check IDs and their allowed `interface_kind`.
- Model output must cover that inventory exactly: missing or extra checks, duplicate IDs, or mismatched interface kinds are rejected.
- `not_applicable` is rejected unless the corresponding host requirement explicitly sets `allow_not_applicable=true`.
- The verifier proof records the host requirement reference, a canonical SHA-256 digest of the full host requirement object, and the exact required interface check IDs. The model cannot declare its own checklist complete.

The host must inject this requirement set through the coordinator's `host_interface_requirements` constructor argument, or through the direct gateway `verifier_context`. If the host has no trusted equipment/interface map for the case, it must not fabricate one: the stage remains unverified and the Engine build stops before downstream stages.

C684 regression scope: fan supply-to-load, fan-to-airflow, and airflow-to-thermal-state checks remain explicit and unknown until evidence is supplied. This is a structural completeness/provenance guard, not a semantic check that the chosen interface map is physically complete or that a given interface is consistent.
