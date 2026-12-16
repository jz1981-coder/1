# E-KB-10 / D4｜机理合并后的候选视图重建提案 v0.1

- 仓库：`jz1981-coder/1`
- 分支：`refactor/four-module-architecture`
- 提案基线 HEAD：`11616020a5481fb1a1f52f663bc3fa07336aadf2`
- L0：`2-L0_v2.45AF_固有分岔与结算对账.txt`
- L0 blob：`b0156d50e3b7aa4632d281f1703c546ccfd45a43`
- 关联：E-KB-10 语义裁决工作稿 v0.1、D1 聚合判据提案 v0.1、D2 拆分提案 v0.1、D3 死亡提案 v0.1
- 性质：D4 规则提案；不是现行 L0 规则，不代表已获批准。本轮不修改 L0/L1、回放器、测试。

## 一、D4 要解决的问题

多个原本独立登记的机理，经引擎核验后证明其实是同一物理因果命题，满足 L0 规定的物理因果命题、成立前提与判读轴等价条件，建立 merge_event 后：

1. canonical 与 alias 的身份关系如何进入当前候选展示视图；
2. 多个源 registration 如何处置，避免重复计数；
3. 原有证据、动作、revision 与历史快照如何保留；
4. 合并前多个展示行如何重建为当前展示行；
5. 合并后又出现新的独立证据或发现合并错误时，如何避免身份/历史被覆盖。

本提案只处理 D4 合并后的展示视图，不重新裁决“是否允许合并”的机理等价判据，不处理 D5 跨快照展示行身份、D6 数值/Σ重算、D7 通用重建触发矩阵。

## 二、L0 已明确的规则

### 2.1 合并的准入条件

L0 身份生命周期条款 G 明确：
- 只有引擎证明多个条目指向同一物理因果命题、成立前提与判读轴等价，才可建立 merge_event；
- 引擎指定 canonical_mechanism_id；
- 旧 mechanism_id 保留为不可复用的 alias / superseded 身份；
- 原 registration_id、revision_id、动作与证据历史均不改写；
- 证据映射与适用性须重新核验；
- 名称相似、同一部件、同一方向或共同症状，不构成合并依据；
- 合并后仍包含不同可独立证伪因果命题时，不得合并。

### 2.2 身份层与展示层分离

L0 同一身份生命周期条款规定 mechanism_id、registration_id、revision_id、row_no 各自职责；其中：
- mechanism_id 是机理定义身份；
- registration_id 是本案登记实例身份；
- revision_id 是登记实例不可变版本；
- row_no 仅是当轮显示位置。
L0 §0.2 第⑧步要求状态包必要时包含拆分/合并事件及 canonical／alias 身份映射。
L0 v2.45AA 明确机理表一行一机理，主候选区只是机理表聚合视图；机理状态必须按自身判读轴结算，不得按展示行/机理族整组结算。

### 2.3 每轮重新推理

L0 §0.9.9 允许每轮修正身份映射、拆分/合并机理或重审旧结论；历史快照不锁定当前候选和机理状态。因此，合并后必须建立新的当前视图，不得改写旧快照或仅把旧行名称替换为 canonical。

## 三、当前回放器已经实施的结构约束

当前分支回放器（基线 HEAD `11616020a5481fb1a1f52f663bc3fa07336aadf2`）已具备：
- `mechanism_merge` 事件；
- 必填 canonical_mechanism_id、alias_mechanism_ids、source_registration_ids；
- 要求物理因果等价、成立前提等价、判读轴等价、证据适用性已重核、历史已保留；
- 同一 alias 不得映射到多个 canonical 身份；
- 当前候选展示行中 alias mechanism_id 不得作为 active member；
- 展示行的 alias 必须映射到该行 canonical；
- canonical 必须由当前活跃成员代表；
- canonical 与 alias 不得双重计入。

现有正例只证明“一个 canonical registration + 一个 alias identity”的简单情况可通过；负例证明 alias 不得同时作为 active member。尚未覆盖多个源 registration 的迁移、canonical 源 registration 终态、历史证据映射、合并撤销/纠错以及跨快照视图成员重建。

## 四、D4 核心建议：合并事件先改身份映射，再重建当前展示视图

建议分成三个独立阶段：

### A. 身份层：不可逆地保留历史映射，不覆盖源身份

1. merge_event 必须列出完整源 mechanism_id 集合、源 registration_id 集合、canonical_mechanism_id、全部 alias_mechanism_id、合并理由和适用性核验结果。
2. canonical 身份与 alias 身份都保留其原始定义、revision、registration、动作和证据历史。
3. alias mechanism_id 标记为 superseded/alias，禁止作为新的独立活跃机理重复登记或单独进入当前视图；原身份只用于历史溯源与 canonical 映射。
4. alias 的原 registration_id 和 revision_id 不删除、不改写、不改绑 canonical；历史动作和证据继续绑定执行时的原三键快照。
5. 合并事件不能把 alias 的历史状态伪装成 canonical 原始状态；证据映射须逐条记录来源 registration、目标判读轴、触发窗、作业状态、覆盖范围和适用性结论。
6. 合并关系不得仅凭名称或共同症状创建；不满足 L0 等价条件时不得建立 merge_event。

### B. 登记层：源 registration 保留，但当前只允许一个 canonical 代表

建议：
1. 所有源 registration_id 永久保留历史；不得删除、复写或将 alias registration_id 直接改名为 canonical registration_id。
2. 对每个源 registration 独立核验状态和证据适用性；不得把一个源的死亡状态或存活状态机械复制给其他源。
3. 当前候选视图中，alias registration 不得作为独立 active member；同一个 canonical 机理在同一快照最多出现一个当前代表 registration，避免多个源登记实例因身份合并而重复计数。
4. canonical 代表 registration 的确定方式必须显式记录，不能只在展示行里写 canonical_mechanism_id 而不说明它由哪个 registration 承载。
5. **本提案暂不把“选择既有 canonical registration”或“新建合并后 registration”写成 L0 现行规则。** L0 明确原 registration 历史不改写，但没有规定合并后多个源 registration 如何选出唯一当前代表。该项是 D4 必须由规则设计者裁决的子问题，见第九节。

### C. 展示层：旧视图封存，当前 canonical 视图重新构建

建议：
1. 合并前各展示快照完整保留，不原地把旧行改名或合并成员。
2. 合并后创建新的候选视图快照，旧 alias 行不再作为独立 active 行。
3. 当前视图中只允许 canonical 作为该合并机理的 active identity；alias 仅作为该行的历史映射元数据，不进入 member_registrations。
4. canonical 必须由一个经裁决确定的当前 registration 代表；若没有可合法代表的 registration，则暂不生成 active 候选展示行，不得用 alias registration 冒充 canonical registration。
5. 合并后的展示行是否与其他机理再聚合，必须重新通过 D1；merge_event 本身只解决机理身份等价，不自动授权与第三个机理聚合。
6. 若合并后剩余的解释命题仍有独立可证伪分支，说明合并准入条件可能未满足，应退回机理层重审，不得在展示层把它们压成一个行。

## 五、合并前后视图场景矩阵

| 场景 | 当前视图建议 | 禁止行为 |
|---|---|---|
| 两个 active 机理 A/B 合并为 canonical A，B 为 alias | 新快照只保留 A 的一个 active 代表；B 作为 alias 元数据/历史映射 | A、B 同时作为 active member；把两行原地覆盖 |
| 三个源机理 A/B/C 合并为 A，B/C 为 alias | 一次 merge_event 或可追溯的有序合并链；新快照一个 canonical 代表 | B/C 各自仍占当前候选席位 |
| A 为 canonical，但 A 的 registration 已死亡，B 的 registration 仍活跃 | 先按 D3 和 D4 登记层规则解决 canonical 当前代表资格；未裁决前不擅自把 B 的 registration 改绑 A | 让死亡 A registration 进入 active row；把 B registration 的 mechanism_id 直接篡改成 A |
| A/B 均有多条历史 registration | 所有历史实例原样保留；当前只允许一个经明确裁决的 canonical 代表实例 | 把多个历史 registration 全部塞进 canonical active row 重复计数 |
| B 已经是 alias，之后又出现 B 的新资料 | 先解析 B→A 映射；新资料作为 B 的历史来源事实追加，再由引擎重核对 A 当前 revision 的适用性 | 重新创建独立 B 活跃候选；自动把资料结算到 A |
| 合并后出现反证，说明 A/B 不是同一机理 | 记录纠错/拆分审查，保留原 merge_event 历史；当前身份映射另行重建 | 删除 merge_event 或静默解除 alias 映射，改写旧快照 |
| A/B 合并后与第三机理 C 仍在同一候选展示行 | A/B 先按 D4 成为一个 canonical 机理成员；A+B 与 C 的展示聚合另按 D1 审查 | 把 merge_event 当作 A+B+C 自动聚合的依据 |

## 六、证据与动作历史迁移边界

建议把“身份合并”与“证据合并”明确分开：

- **身份合并**：canonical/alias 关系生效，alias 不再是独立当前机理身份。
- **证据适用性映射**：引擎逐条审查 alias 来源的原始事实是否适用于 canonical 当前判读轴。
- **证据结算**：只有映射通过后，才由引擎按 canonical 当前 revision 重新评估；不把 alias 原来的支持/排除/死亡结论直接复制为 canonical 结论。
- **动作历史**：历史动作永远绑定执行时原 mechanism_id、registration_id、revision_id；合并不重写刀账本。
- **迟到回报**：先按动作执行时三键归档，再由引擎核验对 canonical 当前实例的适用性；不能直接改绑 alias 或 canonical 的当前 row_no。

因此，合并不是把两份分数、状态或证据标签相加，也不是把 alias 历史重写成 canonical 历史。

## 七、D4 建议强制不变量

若 D4 获批，建议要求：

1. merge_event 记录完整 canonical/alias 身份集合、源 registration_id 集合和可核验的等价性理由。
2. 每个 alias mechanism_id 在一个有效映射链中只能指向一个 canonical；禁止循环映射和多 canonical 分叉。
3. canonical 不得同时作为自己的 alias；源身份集合不得重复。
4. alias 的原始 mechanism_id、registration_id、revision_id、动作与证据历史不可覆盖。
5. alias registration 不得作为当前 active view member。
6. 一个 canonical mechanism_id 在同一当前快照最多有一个 active 代表 registration；代表选择必须显式记录。
7. 当前快照不重复计数 canonical 与 alias；alias 只能出现在映射元数据，不进入活跃成员集合。
8. 证据映射必须逐条记录适用性复核，不允许自动复制支持/死亡/分数状态。
9. canonical 当前代表 registration 必须与其 mechanism_id、revision_id、状态三键一致；不得跨身份拼接。
10. 合并后若发现仍有不同可独立证伪的因果命题，停止合并结算，回到机理身份层重审。
11. 合并后的展示行若还要与其他机理聚合，必须另行通过 D1。
12. 历史快照只追加，不覆盖；合并后必须产生新的当前候选视图快照。
13. 不定义 canonical registration 选取算法、分数合并公式或 Σ 重算公式；这些分别留待 D4 登记规则与 D6 裁决。

## 八、现有回放器与待补测试边界

### 现有已覆盖

- 有效 canonical/alias merge_event 可通过；
- 缺失等价性或证据适用性标记应失败（按 REQUIRED 字段契约）；
- alias 映射到多个 canonical 时失败；
- 当前视图不允许 alias 作为 active member；
- alias 必须映射到该展示行 canonical；
- canonical 必须由 active registration 成员代表；
- canonical 与 alias 不得同时计入。

### 尚未覆盖

1. merge_event 是否拒绝 canonical 出现在 alias_mechanism_ids 中；
2. alias 列表是否为空、重复或包含 canonical 自身；
3. 源 registration 是否全部属于声明的 canonical/alias 源身份；
4. 多个源 registration 合并后只生成一个 canonical 当前代表；
5. canonical 源 registration 已死亡、alias 源 registration 仍存活时的处理；
6. canonical/alias 各有多条 registration 时如何选择当前代表；
7. alias 来源证据逐条映射及其适用性回执；
8. 多跳 alias 映射（B→A，C→B）是否归一到唯一 canonical，或必须禁止链式映射；
9. 合并纠错/撤销的事件模型及历史视图保留；
10. merge_event 后是否强制触发新的 candidate_view_rebuilt，并验证新快照不再包含 alias active member。

当前回放器允许 merge_event 本身成立，但没有完整的 merge→registration representative→candidate view rebuild 生命周期契约。不能把已有 alias 去重检查夸大为合并视图全链路已实现。

## 九、必须由规则设计者裁决的 D4 子问题

### D4-1｜合并后当前 canonical registration 如何确定？

这是本提案最大缺口。可选语义：

- **方案 A：保留 canonical 源 registration 作为当前代表。** 前提是它仍处于可参与当前诊断的非终态，且其判读轴/成立前提与合并后的 canonical 定义一致。alias 源 registration 退出当前成员集合，历史保留。优点是身份链短；风险是 canonical 源 registration 可能已死亡或证据覆盖不完整。
- **方案 B：创建新的 canonical registration。** 所有源 registration 保留历史，新的 canonical registration 从 pending 开始；引擎对所有来源证据逐条重核后决定适用性。优点是合并后的登记实例边界清晰；风险是需要明确旧 canonical 源 registration 如何终结，以及是否构成重复登记。
- **方案 C：在源 registration 中择一作为 canonical 代表，但允许选择非 canonical mechanism_id 的源 registration。** 这会造成 registration 的 mechanism_id 与 canonical identity 不一致，除非另设身份映射层；不建议在当前三键契约下采用。

**建议优先裁决 A 或 B。** 在裁决前，回放器不能擅自假定 alias registration 可以直接改绑 canonical。

### D4-2｜canonical 源 registration 已终态时如何处理？

建议：不得复活旧 registration。若选择 A 不成立，需由规则设计者明确是否转 B 新建 registration；否则当前合并机理暂不进入 active 候选展示。

### D4-3｜多个源 registration 的状态冲突如何处理？

建议：逐实例保留各自历史状态；不按“多数票”、最高分或任意一个成员状态合并。当前 canonical 代表状态须依据明确登记规则独立建立，证据映射逐条复核。

### D4-4｜多跳 alias 是否允许？

建议：对外和当前快照只暴露最终 canonical；内部保留原始事件链。若实现复杂度/追溯风险不可控，先禁止 alias→alias 链，要求新 merge_event 直接列出最终 canonical 与全部 alias。

### D4-5｜合并后出现反证如何恢复？

建议：不得删除旧 merge_event。建立新的身份纠错/拆分事件，说明哪些等价条件被新证据推翻；恢复后的身份与展示视图另建新快照。具体事件类型和身份复用规则需另案裁决，不在本提案臆造。

## 十、提案结论

1. L0 已明确合并准入条件、canonical/alias 身份映射、源身份历史不改写、证据适用性重核。
2. 当前回放器已能阻止 alias 作为当前活跃机理成员及 canonical/alias 双重计数，但未覆盖完整的合并后登记实例与视图生命周期。
3. 建议合并后封存旧展示快照，创建新快照；alias 退出当前活跃成员集合，canonical 作为唯一当前机理身份。
4. 当前快照必须明确哪个 registration 承载 canonical；不得把 alias registration 直接改绑 canonical。
5. 证据身份映射、证据适用性复核、证据结算三者分开；不自动复制 alias 状态、分数或证据效力。
6. canonical 与其他机理是否聚合另按 D1 判断，merge_event 不自动授权候选展示行聚合。
7. canonical registration 选取/新建规则是 D4 尚未裁决的核心缺口，不能在代码里自行补造。
8. 本提案不修改 L0/L1、回放器、测试和 README；等待 D4 裁决。

**状态：D4 提案 v0.1 已形成，未批准；E-KB-10 仍未闭合。**
