# E-KB-10 / D5｜跨快照候选展示行身份与版本关系提案 v0.1

- 仓库：`jz1981-coder/1`
- 分支：`refactor/four-module-architecture`
- 提案基线 HEAD：`a1b4b1391dd08417875fdad2e59822e7d8285725`
- L0：`2-L0_v2.45AF_固有分岔与结算对账.txt`
- L0 blob：`b0156d50e3b7aa4632d281f1703c546ccfd45a43`
- 关联：E-KB-10 语义裁决工作稿 v0.1、D1/D2/D3/D4 提案 v0.1
- 性质：D5 规则提案；不是现行 L0 规则，不代表已获批准。本轮不修改 L0/L1、回放器、测试和 README。

## 一、D5 要解决的问题

候选展示行是机理表的聚合呈现，不是机理身份。当前回放器能校验候选视图快照的唯一性、线性前序关系和快照内行结构，但尚未定义：

1. 新快照中的展示行与上一快照中的哪些展示行存在历史关系；
2. 一行延续、成员变化、拆分、合并、替换分别如何表达；
3. 展示行重排后，如何避免把 row_no 当作身份；
4. 同一展示命题跨轮持续存在时，是否需要永久稳定的展示分组 ID；
5. 如何避免稳定展示 ID 被误当成 mechanism_id、registration_id 或永久 candidate_id。

本提案只处理展示行的跨快照身份/谱系与版本关系，不决定 D1 聚合准入、D2/D3/D4 的成员处置、D6 分数/Σ重算、D7 重建触发条件。

## 二、L0 已明确的边界

### 2.1 机理身份不等于展示行身份

L0 身份键分层条款明确：
- `mechanism_id` 标识机理定义；
- `registration_id` 标识本案登记实例；
- `revision_id` 标识登记实例的不可变版本；
- `row_no`／显示行号仅为当轮呈现位置，不是身份键；
- 动作与证据绑定执行时的三键快照，迟到回报不得改绑当前行号或新 revision。

因此，展示行不能取代机理三键，也不能以 row_no 追溯身份。

### 2.2 候选展示行是机理表的聚合视图

L0 v2.45AA 明确机理表一行一机理，主候选区是机理表的聚合视图；机理表不占 |C|、Σ、S6 或候选排名。机理状态按自身判读轴逐条结算，不得按展示行/机理族整组结算。

### 2.3 历史快照不锁定当前状态

L0 §15.1B 与 §0.9.9 要求每轮重新推理；历史快照用于连续性和审计，不锁定当前候选、机理状态或身份映射。允许补建、拆分、合并、修正映射和重审旧结论。

### 2.4 当前工作稿已提出的设计边界

E-KB-10 语义裁决工作稿记录：当前设计提案建议 `view_row_id` 仅在单一 snapshot 内唯一，且不引入永久 `candidate_id`；D5 尚待裁决是否需要跨快照稳定展示分组标识，以及若不需要是否每次重建重新分配 view_row_id。

## 三、当前回放器实际覆盖范围

截至本提案基线，回放器已实施：
- `snapshot_id` 唯一；
- 初始快照只允许一次，`previous_snapshot_id=null`；
- 后续快照必须引用已存在的最新快照，形成单一线性快照链；
- `view_row_id` 在单个快照内唯一；
- `row_no` 在单个快照内为唯一正整数；
- 每行的机理成员必须引用完整 mechanism_id / registration_id / revision_id；
- registration 不得在同一快照重复出现；
- canonical/alias 与 active member 有结构校验。

尚未覆盖：
- 跨快照展示行 lineage；
- 前一快照的行是否延续、分裂、合并、终止或被替换；
- 新行与多个旧行之间的谱系关系；
- 旧行无后继、新行无前驱的显式登记；
- row_no 改变与展示行身份变化之间的区分。

因此，现有“快照链是线性的”不能推导出“展示行谱系也是一对一线性”。

## 四、D5 核心建议：不设永久展示行身份，使用快照内 ID + 显式谱系关系

### 4.1 不新增永久 candidate_id / view_group_id

建议不设置跨轮永久的 `candidate_id` 或 `view_group_id`。

理由：
1. 展示行是某次快照中依据当前机理成员和聚合规则生成的呈现对象，不是稳定物理机理。
2. 一行可能因 D2 拆分变成多行，也可能因 D4 合并或 D1 重新聚合由多行变成一行；永久单一 ID 无法自然表达一对多、多对一。
3. 展示成员变化可能改变行所表达的本案解释命题；强行沿用 ID 容易把不同命题误认为同一候选。
4. 稳定展示 ID 容易被下游误用为机理身份、证据归属键或跨轮候选席位。

### 4.2 每个快照重新分配 view_row_id

建议：
- 每次创建新快照时，所有当前展示行都分配新的 `view_row_id`；
- `view_row_id` 只在其所属 `snapshot_id` 内唯一；
- 跨快照引用展示行必须使用复合引用 `(snapshot_id, view_row_id)`；
- 不允许仅凭 view_row_id 字符串、row_no、行标题或显示顺序建立跨快照身份连续性。

即使新旧两行成员完全相同，也使用新 view_row_id；其连续性由谱系关系表达，而不是复用 ID。

### 4.3 通过 row lineage 表达历史关系

建议在每次新候选视图快照中，增加独立的 `row_lineage` 记录。它是展示层谱系，不是机理身份事件，不改变 registration 状态，也不承担证据结算。

每条谱系关系至少包含：
- `current_row_ref`: 当前行的 `(snapshot_id, view_row_id)`；
- `predecessor_row_refs`: 直接前一快照中的零个或多个 `(snapshot_id, view_row_id)`；
- `relation`: 明确的关系类型；
- `reason_event_refs`: 触发/解释该关系的身份事件或状态变化事件引用；无对应身份事件时记录引擎重建理由；
- `membership_change_summary`: 机理成员新增、移除或变化摘要；
- `engine_rationale`: 引擎对该谱系关系的本案专属说明。

建议关系类型：
- `continued`：同一展示命题在新快照延续，成员集合与关键解释结构未改变；仅快照版本更新。
- `reconfigured`：展示命题仍可追溯，但成员集合或呈现结构发生变化，且不是明确的一对多拆分或多对一合并。
- `split_from`：当前行由一个前序行拆分派生；多个子行分别引用同一个 predecessor。
- `merged_from`：当前行由多个前序行重组/合并派生；一个当前行引用多个 predecessors。该关系仅记录展示谱系，不代替 D4 mechanism_merge。
- `new`：当前行没有前序行，且不是从旧展示行派生。
- `retired`：前序行在当前快照没有后继；作为前序行的终止记录，不伪造一个空的当前展示行。

关系方向统一为“当前行指向直接前一快照的前驱行”；`retired` 由独立终止记录指向旧行。不得跳过中间快照直接把当前行连到多轮之前的行作为唯一谱系边；需要追溯更早历史时沿快照链逐级回溯。

### 4.4 关系类型不自动决定机理状态

- `continued` 不代表其中任何机理自动存活。
- `reconfigured` 不代表新增成员自动继承旧行分数或证据。
- `split_from` 不代表子机理继承父项证据。
- `merged_from` 不代表多个旧行的分数、状态或证据可以相加。
- `retired` 不代表前序行内所有机理死亡；可能只是聚合展示策略变化或成员转入其他行。
- `new` 不代表相关机理是新发现；也可能是旧机理首次进入主候选展示区。

机理状态和证据适用性仍由引擎按各自身份三键、判读轴与覆盖范围独立管理。

## 五、跨快照场景矩阵

| 场景 | 建议 lineage | 必须保持的边界 |
|---|---|---|
| 仅 row_no 顺序变化，展示命题与成员不变 | 新 view_row_id + `continued` | 不因行号变化判定新机理或新候选 |
| 展示行成员不变，仅展示文案/摘要刷新 | 新 view_row_id + `continued` 或 `reconfigured`，由引擎说明是否改变解释结构 | 不得仅因文案变化推断机理身份变化 |
| 同一展示行一个成员 registration 死亡，其他成员仍在 | 新行引用旧行，按成员变化记录 `reconfigured`；D3 决定成员/行策略 | 一个成员死亡不能连坐其他成员 |
| 一个旧展示行按 D2 拆成多个新展示行 | 每个子行各自 `split_from` 同一旧行 | 父行历史保留；子行不继承父行 ID、分数或证据 |
| 多个旧展示行按 D4 重组为一个新展示行 | 新行 `merged_from` 多个旧行 | 展示谱系合并不等于 mechanism_merge；身份合并必须另有 merge_event |
| 旧行完全退出当前视图，且没有后继 | 旧行登记 `retired` | 不创建空成员行；不推断机理死亡 |
| 新机理首次进入候选展示区 | `new` | mechanism_id/registration_id 仍按机理身份规则生成，不由 view_row_id 生成 |
| 同一 mechanism_id 死亡后以新 registration_id 重新登记，再次进入展示区 | 新行与旧行可记录可追溯谱系，但不得称 registration 连续；通常用 `reconfigured` 或 `new` 并写明新旧 registration 关系 | 新 registration 从 pending 开始，不继承旧实例状态/分数/席位 |
| A/B merge 后 canonical 进入当前行，alias 不再作为 active member | 按实际旧行来源记录 `continued`、`reconfigured` 或 `merged_from` | 不能用 lineage 代替 D4 canonical/alias 映射及 registration 代表裁决 |
| 一旧行在新快照消失，但其成员分别进入两个不同新行 | 两个新行分别 `split_from` 旧行；旧行不另作为当前 active 行 | 不按 row_no 或名称匹配任意一个“主继承者” |

## 六、建议强制不变量

若 D5 获批，建议至少要求：

1. 每个 `view_row_id` 仅在一个 `snapshot_id` 内唯一；跨快照行引用必须使用二元复合键。
2. 每次新快照重新生成全部当前行的 view_row_id，不复用上一快照的 view_row_id。
3. row_no 只在单个快照内排序/定位，不参与 lineage 计算。
4. 每个当前行必须且只能有一条当前谱系声明：`continued`、`reconfigured`、`split_from`、`merged_from` 或 `new`。
5. 每个前序行必须在当前重建结果中被明确处置：至少有一个后继 lineage，或有一条 `retired` 终止记录。
6. lineage 前驱只能引用直接前一快照；引用的 snapshot_id 必须等于当前快照的 previous_snapshot_id。
7. `split_from` 允许多个当前行引用同一前序行；`merged_from` 允许一个当前行引用多个前序行。
8. lineage 不得改变、覆盖或替代 mechanism_id / registration_id / revision_id。
9. lineage 关系不得自动迁移证据、状态、分数、席位或刀账本动作目标。
10. `retired` 仅表示展示行不再出现在当前快照，不等于机理死亡或 registration 终态。
11. 不得依据相同 row_no、相同标题、相似文本或相同成员数量自动建立 lineage；必须由引擎声明并给出理由。
12. lineage 记录追加保存；历史快照和旧 lineage 不得原地覆盖。
13. lineage 记录应覆盖当前所有行和上一快照所有行，不能只记录“看起来重要”的拆分/合并而遗漏普通延续或退出。
14. D1–D4 尚未批准时，lineage 只能如实记录引擎明确给出的关系；不得由回放器推断未获批准的聚合、拆分或合并语义。

## 七、与现有快照契约的接口建议

当前 `candidate_view_snapshot_created` / `candidate_view_rebuilt` 事件继续负责：
- snapshot_id；
- previous_snapshot_id；
- rebuild_reason；
- source_state_ref；
- rows。

D5 建议在快照 payload 中新增 `row_lineage`，并对当前 rows 中每个 view_row_id 建立唯一谱系声明。示意结构（仅为字段形状，不是现行 schema）：

```json
{
  "snapshot_id": "CV-12",
  "previous_snapshot_id": "CV-11",
  "row_lineage": [
    {
      "current_row_ref": {"snapshot_id": "CV-12", "view_row_id": "CV-12-R1"},
      "predecessor_row_refs": [
        {"snapshot_id": "CV-11", "view_row_id": "CV-11-R2"}
      ],
      "relation": "split_from",
      "reason_event_refs": ["EV-SPLIT-7"],
      "membership_change_summary": "父展示行拆为两个独立子展示行",
      "engine_rationale": "子行分别表达独立可证伪的解释命题"
    }
  ],
  "retired_rows": [
    {
      "row_ref": {"snapshot_id": "CV-11", "view_row_id": "CV-11-R3"},
      "reason": "当前轮不再呈现该展示命题；机理状态另行保留"
    }
  ]
}
```

该 JSON 是提案示意，不是当前回放器已接受的事件格式。是否将 `retired_rows` 独立成事件或统一纳入 row_lineage，需在实现阶段统一；不得在没有裁决前同时设计两套重复记录。

## 八、仍需裁决的子问题

### D5-1｜每次快照是否全部重新分配 view_row_id？

建议：是。view_row_id 限定在单一 snapshot 内；谱系由 row_lineage 表达。这样避免把展示对象误作持久身份。

### D5-2｜是否需要永久稳定 view_group_id？

建议：不需要。展示行可能拆分、合并、重组或退出；稳定 ID 没有单一、可靠的身份连续语义。若将来外部系统需要引用某一历史展示行，使用 `(snapshot_id, view_row_id)` 即可。

### D5-3｜一旧多新、多旧一新如何表达？

建议：使用显式多对多谱系边；拆分和合并关系仅描述展示层谱系，不代替 D2/D4 的机理身份事件。

### D5-4｜成员完全相同但展示文本改变，是否延续？

建议：若本案解释命题与成员结构未变，记录 `continued`；若改变了命题边界或展示结构，记录 `reconfigured`。判断由引擎给出理由，回放器只校验字段与引用完整性，不做语义猜测。

### D5-5｜旧行没有后继是否等于死亡？

明确否。旧行 `retired` 只代表不再出现在当前展示视图。机理死亡只能由对应 registration 的独立结算事件表达。

### D5-6｜D1–D4 尚未批准时能否先实现 lineage？

建议暂不实施。可以先冻结字段提案，但 lineage 的具体 relation 与成员处置依赖 D1–D4 的最终裁决；过早写入回放器会把提案语义固化成貌似现行契约。

## 九、提案结论

1. L0 已明确 row_no 不是身份键，机理三键与候选展示行必须分离；历史快照不锁定当前状态。
2. 当前回放器已保证快照链线性，但没有跨快照展示行谱系契约。
3. 建议不引入永久 candidate_id / view_group_id；每次快照重新分配 view_row_id。
4. 用 `(snapshot_id, view_row_id)` 唯一引用历史展示行，并用显式 row_lineage 记录延续、重构、拆分、合并、新建与退出。
5. row lineage 只表达展示层历史关系，不改变机理身份，不迁移证据、分数、状态或动作目标。
6. row_no、标题和文本相似不得作为自动身份连续性依据。
7. D1–D4 未批准前，不实施 D5 回放器契约；待前序语义裁决完成后，再统一设计 D5 与 D7 的验证矩阵。
8. 本提案不修改 L0/L1、回放器、测试和 README；等待规则设计者裁决。

**状态：D5 提案 v0.1 已形成，未批准；E-KB-10 仍未闭合。**
