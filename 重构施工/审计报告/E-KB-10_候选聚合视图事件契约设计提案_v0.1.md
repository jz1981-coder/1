# E-KB-10｜候选聚合视图事件契约设计提案 v0.1

- 仓库：`jz1981-coder/1`
- 分支：`refactor/four-module-architecture`
- 设计基线 HEAD：`225a1f69c1daf52534a9af5d933b500fcd6c9930`
- 对照 L0：`2-L0_v2.45AF_固有分岔与结算对账.txt`
- 对照回放器：`重构施工/可执行反例回放/runtime_trace.py`、`test_contract_replay.py`
- 性质：设计提案，不是现行运行规则；未修改 L0/L1、回放器代码或既有测试。

## 一、设计目标与硬边界

本提案只补齐“机理身份生命周期 → 候选聚合视图生命周期”的可追溯接口。

必须保持：
1. 引擎是正式诊断状态唯一所有者。
2. mechanism_id / registration_id / revision_id 是机理身份与版本键；row_no 只是某一视图快照内的显示位置。
3. 机理表是一行一机理的独立搜索空间；候选展示区是机理表的聚合呈现，不反向拥有或改写机理身份。
4. 拆分、死亡、合并均先在机理身份/登记层发生，再由引擎重建候选展示视图。
5. 历史视图不可覆盖；新视图应能追溯其输入机理版本和变化原因。
6. 不得通过视图成员关系、别名或聚合运算重复计算同一机理/同一证据。
7. 不在回放器中自行发明 L0 未定义的候选评分公式、拆分后是否拆行规则或全员死亡后的展示策略。

## 二、建议的数据模型

### 2.1 视图快照，而非永久 candidate_id

建议引入 `candidate_view_snapshot_id`，标识一次完整候选展示快照。

每次候选展示发生重建时产生新 snapshot：
- `candidate_view_snapshot_id`：本次快照唯一 ID；
- `previous_snapshot_id`：前一快照 ID；首次快照为空；
- `created_by`：必须为 engine；
- `rebuild_reason`：本轮重建原因；
- `source_state_ref`：引擎诊断状态/输入快照引用；
- `rows`：本次展示行集合。

不建议引入跨快照永久 `candidate_id`。当前 L0 只规定展示视图和机理表的关系，没有定义候选展示行具有跨轮稳定实体身份。若未来确需稳定追踪某个展示分组，应另行由 L0 定义语义后再增加标识。

### 2.2 快照内展示行

每个展示行建议记录：
- `view_row_id`：仅在该 snapshot 内唯一；
- `row_no`：显示位置，不是身份；
- `member_registrations`：成员列表，每个成员至少包含 `mechanism_id`、`registration_id`、`revision_id`、`registration_state`；
- `canonical_mechanism_id`：若成员涉及合并别名，标明当时 canonical 身份；
- `alias_mechanism_ids`：只用于历史身份追溯，不得当作额外活跃机理计数；
- `row_status`：当前展示状态；
- `display_payload`：实际呈现内容及来源字段。

成员列表必须引用事件发生时的具体 revision，不得只写 mechanism_id 或 row_no。

### 2.3 成员关系变更

建议以完整新快照表达变更，而不是只保存一个会丢失上下文的局部差量。可附带：
- `added_members`
- `removed_members`
- `retained_members`
- `membership_change_reason`

这些差量是便于审计的派生信息；权威状态仍是完整快照中的成员集合。

## 三、建议的事件类型

以下事件名是提案，不是现行事件，也尚未加入回放器白名单。

| 事件 | actor | 作用 |
|---|---|---|
| `candidate_view_snapshot_created` | engine | 创建完整候选展示快照 |
| `candidate_view_rebuilt` | engine | 记录前后快照关系与重建原因 |
| `candidate_view_retired` | engine | 若 L0 最终定义某类视图应退役，记录退役及替代快照 |

不建议把 `mechanism_split`、`mechanism_merge`、`mechanism_death` 当成候选视图事件：它们属于机理身份/登记层事件。现有机理层事件应先完整记录身份变化，再由候选视图事件引用其事件 ID 和结果快照。

### 3.1 `candidate_view_snapshot_created` 最小字段草案

```json
{
  "snapshot_id": "CVS-001",
  "previous_snapshot_id": null,
  "rebuild_reason": "initial_build",
  "source_state_ref": "STATE-001",
  "rows": [
    {
      "view_row_id": "CVS-001-R1",
      "row_no": 1,
      "row_status": "active",
      "member_registrations": [
        {
          "mechanism_id": "M-1",
          "registration_id": "G-1",
          "revision_id": "R-1",
          "registration_state": "pending"
        }
      ],
      "canonical_mechanism_id": "M-1",
      "alias_mechanism_ids": []
    }
  ]
}
```

上例仅展示身份与成员关系结构，不定义真实候选行的物理含义或分数算法。

## 四、状态与聚合数值的处理边界

### 4.1 可直接规定的校验

回放器可检查：
- snapshot_id 全局唯一；
- previous_snapshot_id 必须引用此前已存在的快照；
- 快照只能由 engine 发出；
- 每个成员的三键必须完整；
- 每个 registration_id 必须已登记，mechanism_id 必须匹配；
- revision_id 必须是该 registration 在该事件时点的有效版本；
- 同一快照内同一 registration_id 不得重复；
- alias 不得同时作为独立活跃成员重复计入同一 canonical 合并结果；
- 新快照不得覆盖或改写旧快照；
- 任何机理身份变更后，若引擎声明本轮已重建视图，新快照必须引用相应变更事件。

### 4.2 不能由回放器自行规定的内容

目前 L0 尚未给出充分、可机械判定的规则：
- 多个独立机理何时可以聚合到同一展示行；
- 拆分后子机理仍在同一展示行还是拆为多行；
- 一个展示行所有成员死亡后，是移出当前视图、保留为无活跃成员历史行，还是另有处理；
- 合并后原展示行如何重组；
- 多机理聚合行的候选分数/摘要如何计算和重算；
- 候选展示分数与机理表字段之间的精确映射。

因此本提案不定义 `aggregate_score`，不允许回放器把成员分数求和、平均、复制父分数或把 canonical 与 alias 分数相加。也不能在缺少 L0 规则时，把“分数未重算”直接判为某个具体数值错误；只能报告“聚合数值规则未定义/不可判定”。

## 五、六组最小正反例的判定等级

### A｜机理拆分

**A+ 可直接形成正式身份层测试**
- 父机理保留历史；
- 每个可独立证伪子命题创建新 mechanism_id、registration_id；
- 记录 parent_mechanism_id、parent_registration_id 和拆分事件；
- 父证据不自动复制；
- 子机理不继承父分数；
- 子项独立 revision 与独立评估。

候选视图在拆分后究竟保留一行或拆为多行：**暂不能设预期**。

**A− 可直接形成正式身份层反例**
- 子项沿用父 mechanism_id；
- 子项复制父分数或自动继承父证据结算；
- 未记录父子派生关系；
- 覆盖父项历史或复用旧身份。

“拆分后展示视图成员仍旧不变”只有在引擎已声明重建且新快照仍引用不再有效的旧成员时，才能作为视图层反例；不能仅因展示行数没变判错。

### B｜机理死亡

**B+ 可直接形成正式机理层测试**
- 只对目标 registration_id 结算死亡；
- 死亡具备该机理 own-axis evidence、evidence_refs、covered_axes；
- 同一展示行的其他机理不连坐；
- 原登记与历史版本保留。

死亡后的展示行退出/保留策略：**暂不能设预期**。

**B− 可直接形成正式身份/状态反例**
- 死亡后原 registration_id 被原地复活；
- 方向排除直接杀死机理；
- 死亡证据缺少 own-axis / evidence_refs / covered_axes；
- 机理死亡导致同一展示行其他 registration 被连坐死亡。

视图快照在重建后仍把死亡 registration 标成活跃成员，可判快照状态与机理登记状态不一致；但全员死亡时该行应如何展示仍待 L0 决策。

### C｜机理合并

**C+ 可直接形成正式身份层测试**
- 合并依据证明物理因果命题、成立前提、判读轴等价；
- 指定 canonical_mechanism_id；
- 旧 mechanism_id 保留 alias/superseded；
- 原 registration、revision、动作和证据历史不改写；
- 证据映射与适用性重新核验。

合并后展示行是否合并成一行：**暂不能设预期**。

**C− 可直接形成正式身份层反例**
- 删除旧 mechanism_id；
- 没有 canonical；
- 只因名称相似/共同部件/共同症状就合并；
- 自动把旧证据映射到 canonical；
- 改写旧动作历史或旧 revision。

若同一快照把 canonical 与其 alias 同时列为两个独立活跃成员并重复计数，可作为身份去重反例；但原展示行如何重组仍需规则确认。

## 六、建议分阶段落地

### 阶段 1：先补正式测试，不改生产规则
先将 A+/A−、B+/B−、C+/C− 的机理身份层测试独立实现。它们已有 L0 明文规则，可形成确定性 oracle。

### 阶段 2：增加候选视图快照的结构校验
仅测试：
- 快照不可变；
- 成员身份三键完整；
- revision 与登记状态一致；
- canonical/alias 不重复；
- 前后快照可追溯；
- 事件权限正确。

此阶段不测试展示行如何聚合，也不测试候选分数公式。

### 阶段 3：先裁决 L0 未定义的展示语义
需要由 L0 设计明确：
1. 聚合成员分组判据；
2. 拆分后的展示行策略；
3. 全员死亡后的展示行策略；
4. 合并后的展示行策略；
5. 聚合分数/摘要计算与重算规则；
6. 视图重建触发时点和遗漏重建如何判定。

在上述规则裁决前，不把这些项目写成正式回放器预期。

## 七、当前结论

- 现有回放器没有候选视图生命周期事件模型，已确认。
- A/B/C 的机理身份层正反例可直接进入正式测试设计。
- 候选视图成员快照的结构性完整性可先做契约设计。
- 拆分/死亡/合并后的展示行形态和聚合数值仍未获得 L0 的明确预期。
- 本提案不构成生产运行证据，不代表元宝或生产引擎已执行这些事件。

**本提案等待规则确认；当前未改代码、未改 L0/L1、未新增测试。**
