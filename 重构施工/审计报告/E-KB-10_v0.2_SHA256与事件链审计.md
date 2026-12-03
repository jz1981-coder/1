# E-KB-10 v0.2：规范化 SHA-256 与事件链审计

## 1. 本轮实现

将 v0.2 合成夹具从示意摘要切换为可重算的内容摘要：

- `digest_mode = sha256_canonical_json_v1`
- `event_chain_version = sha256_event_chain_v1`
- 对 candidate 与 compared mechanism 的六字段 `definition_projection` 分别计算 SHA-256。
- 比较事件保存双方 projection snapshot 与摘要。
- 五个合成比较事件按 fixture 顺序形成链：sequence、previous_event_hash、event_hash。
- 顶层 `event_chain_head` 指向最后一个事件摘要。

## 2. canonical_json_v1 规则

Validator 使用 Python 标准库实现，规则固定为：

1. 所有字符串和值中的对象键先做 Unicode NFC 规范化。
2. JSON 对象键按 Unicode 字符串排序。
3. UTF-8 编码。
4. `ensure_ascii=False`。
5. 紧凑分隔符 `(',', ':')`，不插入空格。
6. 禁止浮点数、NaN、Infinity 和非 JSON 值；对象键必须为字符串。
7. SHA-256 输出 64 位小写十六进制。

摘要输入：
- projection digest：仅为对应的完整六字段 `definition_projection` 对象。
- event hash：事件对象除自身 `event_hash` 字段外的全部字段，包含 `previous_event_hash`、sequence、身份、revision、digest 与双方快照。

该版本号是规范化规则的契约标识；未来若改变规范化规则，必须升级版本，不能静默沿用 v1。

## 3. 新增校验与 mutation tests

Validator 现在会：
- 实际重算两侧 projection SHA-256，不再只检查摘要格式；
- 比较事件快照与当前定义投影；
- 重算每个 event hash；
- 检查 sequence 连续性、前序摘要链接、event_id 唯一性及最终 chain head；
- 拒绝浮点数参与 canonical JSON。

新增测试覆盖：
- 修改投影但复用旧摘要；
- 修改投影并重算摘要、但保留旧事件快照；
- 同时改写投影和事件快照、却不重算 event hash；
- 修改事件身份字段；
- 篡改前序摘要；
- 事件重排；
- 篡改 chain head；
- 完整重写整条夹具链的已知边界。

## 4. 一个重要的负面结果：哈希链不能自证历史

本轮专门加入了 `test_full_fixture_rewrite_can_recompute_unanchored_chain_known_limit`。

该测试完整改写候选定义、重算 projection digest、同步改写事件快照、重算所有 event hash 和最终 chain head。当前 validator 会接受这份新的一致数据。

这不是安全测试通过，而是明确证明：

**只把哈希链和 chain head 放在同一份可被整体改写的 JSON 文件中，无法证明历史不可篡改。**

哈希链能检测局部篡改、遗漏、重排和未同步更新；不能抵抗有权同时重写整份文件及其 chain head 的攻击者。要获得历史真实性，需要链外信任锚，例如：
- 受保护的 Git commit / 经验证的签名提交；
- 外部 append-only 日志或受控事件存储；
- 独立保存且不可由同一写入主体改写的 checkpoint；
- 由可信密钥签名的事件/链头。

当前没有实现或验证这些外部信任锚，因此不能称为不可篡改事件账本。

## 5. Revision 绑定边界

事件把 candidate claim revision ID、mechanism definition revision ID 与对应 projection digest 一起记录，并由 event hash 覆盖。但 revision ID 仍是来源系统提供的标识，不是本工具生成的不可变版本注册表。

如果攻击者能同时改写定义、revision ID、事件内容及整条链，当前本地夹具校验器无法证明历史版本真实存在。后续需要受信任的 revision registry 或外部签名/提交锚点，才能把“revision ID 与投影摘要绑定”提升为来源可信的版本证明。

## 6. CI 核验

本轮最终 commit：`fe55673707bc8f36dff7e887d98ca13631d9673b`。

- Contract replay：Run `47059560240`，success，138 项测试全部通过。
- v0.2 专用 workflow：Run `47059560416`，success，138 项测试全部通过。
- 专用 workflow CLI：`STRUCTURE_OK: 5 synthetic cases`。
- 两个 job 日志均已读取，包含完整测试结束行 `Ran 138 tests` / `OK`。

测试数 138 是整个回放目录的 unittest 总数，不是 138 个 v0.2 专用 mutation tests。v0.2 专用 mutation 类当前 30 项（含 1 项明确记录完整重写可被接受的边界测试）。

## 7. 本轮新增：Ed25519 外部信任锚验证器

新增：
- `重构施工/可执行反例回放/verify_trust_anchor.py`：严格验证 Ed25519 detached checkpoint 签名。
- `重构施工/可执行反例回放/test_trust_anchor.py`：12 项正反向验签测试。
- `重构施工/可执行反例回放/外部信任锚操作契约_v1.md`：签名角色、checkpoint 字段、密钥隔离、验证命令和轮换边界。

Checkpoint 绑定 repository、branch、commit SHA、fixture 路径、event_chain_head、创建时间和 key_id。签名覆盖 canonical JSON 全部字段。验证器会检查调用方提供的上下文与 checkpoint 一致，并使用独立固定的 Ed25519 公钥验签。CLI 在公钥未配置时 fail-closed；同时核对实际 Git checkout HEAD 与传入 commit SHA，并在 GitHub Actions 环境下核对 repository/ref 环境变量。

12 项验签测试覆盖：正确签名、篡改链头、错误公钥、其他私钥签名、错误 repository/branch/commit/fixture path/chain head、额外字段、错误 Base64、错误 key_id。

### CI 修正记录

首次引入验签测试时，CI 暴露两处集成问题：旧 Contract replay workflow 未安装 cryptography 依赖；一个篡改测试先被上下文链头不匹配拦截，未到签名验证阶段。已修正为旧 workflow 在缺少依赖时显式 skip 验签测试，专用 v0.2 workflow 固定安装 cryptography，并调整篡改测试使上下文先匹配、再验证签名失败。

最终提交 `53fefcdbdc8433f5d132113a6738a0dea09d0058`：
- Contract replay：Run `47060636402`，success，150 项测试。
- v0.2 专用 workflow：Run `47060636537`，success，150 项测试，包含 12 项实际 Ed25519 验签测试全部通过。
- 专用 workflow CLI：`STRUCTURE_OK: 5 synthetic cases`。

Contract replay 环境没有 cryptography 安装，12 项验签测试在该 workflow 中跳过；专用 v0.2 workflow 已安装依赖并实际执行全部 12 项。不能把两个 workflow 都描述为执行了 12 项验签测试。

## 8. 阶段结论与未做事项

已完成：规范化 projection SHA-256 重算、比较事件内容哈希、五事件顺序链、局部篡改与重排检测。

未完成：
- 外部可信 checkpoint / 签名；
- 生产事件存储与 append-only 权限控制；
- 可信 revision registry；
- 完整的历史事件导入/重放协议；
- 自然语言语义蕴含与物理机理真实性判定。

所有数据仍为 synthetic design fixture。未修改生产 L0/L1、引擎说明书或旧生产回放器；未连接 PLC 或现场设备。PR 保持 Draft，未合并 main。


## 9. 当前信任锚状态（必须明确）

`ANCHOR_NOT_CONFIGURED`。

本轮没有生成或保存任何生产私钥，没有配置用户/组织正式固定公钥，没有由独立签名者签发真实 checkpoint，也没有建立仓库外 checkpoint 存储。CI 中的测试使用每次测试临时生成的密钥对，只验证实现行为。

因此，当前具备的是**外部信任锚验签机制与测试**，不是已启用的生产信任锚。要改变状态，必须由用户/组织独立保管私钥、独立配置验证公钥，并在仓库外保存真实签名 checkpoint。不得把测试临时密钥或仓库内公钥文件冒充正式信任根。


## 10. 外部信任锚攻击面审计（2026-12-03）

### 10.1 GitHub 仓库与分支保护实测

通过 GitHub REST 只读接口检查仓库 `jz1981-coder/1`：

- 仓库可见性：public；`allow_forking=true`。
- 默认分支：`main`。
- 分支列表返回：
  - `main.protected=false`
  - `refactor/four-module-architecture.protected=false`
  - `yuanbao-blindtest/t01-upload-pack.protected=false`
- Repository rulesets 接口返回空数组 `[]`。
- PR #1：open、draft=true、merged=false、maintainer_can_modify=false。
- 当前被审计的既有提交 `d01e8d4117da50a6505be3ae343f5605fe41c2f3` 的 GitHub commit verification 为 `verified=false, reason=unsigned`。
- 仓库 `web_commit_signoff_required=false` 是 sign-off 设置字段，不应误读为“强制签名提交”配置。

结论：当前 GitHub API 可见状态没有为 main 或工作分支启用经典分支保护；仓库 rulesets 也未配置。分支保护详情端点由当前 GitHub 集成返回 403（Resource not accessible by integration），因此无法读取保护规则细项；但分支列表的 `protected=false` 与 rulesets 空数组已经足以确认当前没有生效的分支保护/ruleset。

### 10.2 PR workflow 与 Actions 凭证边界

检查当前分支的两个 workflow：

- `.github/workflows/contract-replay.yml`
- `.github/workflows/e-kb10-v02-mutation.yml`

审计观察：
- 两个 workflow 使用 `pull_request`，没有使用 `pull_request_target`。
- 当前版本没有引用 `secrets.*`，没有配置 `id-token: write`。
- 初始版本没有显式声明 `permissions`，因此 token 权限依赖 GitHub 仓库/组织 Actions 默认设置；该设置无法通过当前只读连接确认。
- Actions permissions 读取端点不可用；Secrets API 属于连接器明确不支持的敏感端点。故不能声称仓库没有配置 secrets，也不能声称 GITHUB_TOKEN 的仓库级默认权限已确认。
- 两个 workflow 已增加顶层最小权限 `permissions: contents: read`。
- `actions/checkout` 与 `actions/setup-python` 从可变版本标签改为经 GitHub tag ref 实时核验的完整 commit SHA：
  - checkout v4 tag 当前指向 `11d5960a326750d5838078e36cf38b85af677262`
  - setup-python v5 tag 当前指向 `a26af69be951a213d495a4c3e4e4022e16d87065`
- checkout 设置 `persist-credentials: false`，避免将 checkout token 留在工作区 Git 配置中。

新增 `test_workflow_security.py`，静态检查两个 workflow：
1. 必须显式声明只读 contents 权限；
2. 所有 Actions 必须固定到 40 位 commit SHA；
3. checkout 必须关闭凭证持久化；
4. 不得使用 pull_request_target 或直接引用 secrets；
5. 不得请求 id-token 写权限。

这五项是工作流文件的回归检查，不是 GitHub 仓库权限、秘密存储或分支保护的运行时证明。

### 10.3 攻击场景逐项结论

| 场景 | 当前审计结论 |
|---|---|
| 仓库写入者同时替换 fixture 与仓库内公钥 | 仓库内没有正式公钥信任根；生产信任锚未配置。未来公钥不得从待验分支读取 |
| 仓库写入者可直接改写 main/工作分支历史 | **当前配置允许的风险**：分支 protected=false，rulesets 为空 |
| PR 通过 pull_request_target 获取基础仓库写权限 | 当前两个 workflow 未使用 pull_request_target |
| PR workflow token 权限过宽 | 已在两个 workflow 中收紧为 contents:read；仓库/组织默认设置仍未读取 |
| PR workflow 把 checkout 凭证留在工作区 | 已设置 persist-credentials:false |
| 第三方 Action 标签被移动 | 已固定到经查询确认的完整 commit SHA |
| 签名者未审阅内容就签名 | 仅靠验签代码不能防止；必须由独立签名流程规定审阅和授权，尚未部署 |
| 仓库管理员同时控制签名私钥与验证公钥 | 无法靠仓库内机制防范；必须把签名私钥和验证方固定公钥放在独立权限域 |
| 仓库 secrets 是否存在/是否可被其他 workflow 使用 | 当前连接无法读取 Secrets API；不得作不存在的结论 |

### 10.4 本轮 CI

工作流安全静态测试新增 5 项。最终 commit `adb541032cea357bd9a41b4852e663ccad071008`：

- E-KB-10 v0.2 专用 workflow：Run `47063728778`，success，155 项测试，5 项 workflow security tests 实际执行，CLI 输出 `STRUCTURE_OK: 5 synthetic cases`。
- Contract replay：Run `47063728819`，success，155 项测试，5 项 workflow security tests 实际执行。

### 10.5 必须保留的未解决风险

1. **分支保护尚未配置**：main 与工作分支目前都未受保护。需要仓库所有者在 GitHub 设置中配置；当前连接没有 branch-protection 写入能力，不能声称已经完成。
2. **生产签名流程尚未部署**：没有独立签名服务、审阅审批门槛、私钥隔离和外部 checkpoint 存储。
3. **签名者审阅无法由 Ed25519 验签本身证明**：签名只能证明对应私钥签署了 checkpoint，不证明签名者做过正确审阅。
4. **GitHub Actions 仓库级默认权限与 secrets 清单未核实**：当前接口权限不足。
5. **当前 commit 未启用/未证明签名**：本轮看到的历史提交为 unsigned；本轮新提交也没有建立签名强制策略。

因此状态继续保持 `ANCHOR_NOT_CONFIGURED`。本轮只完成可由仓库代码控制的 workflow 最小权限与静态回归约束，没有把 GitHub 管理面配置、签名者治理或生产信任根伪装成已完成。


### 10.6 管理面配置建议（尚未执行）

当前集成只能读取公开仓库元数据，不能写入 branch protection / rulesets；branch-protection 读取也返回权限不足。以下是待仓库所有者在 GitHub Settings 中实施的目标配置，不代表已经启用。

**优先保护 `main`：**
1. 对 `main` 建立 branch ruleset，目标分支仅匹配 `main`。
2. Require a pull request before merging。
3. Require status checks：`Contract replay` 与 `E-KB-10 v0.2 mutation tests`（确认实际 check-run 名称后再选）。
4. Require conversation resolution。
5. Require signed commits（启用前，提交者必须先配置自己的签名密钥；当前 HEAD 为 unsigned）。
6. Block force pushes 与 deletion。
7. Bypass list 尽量为空；不要默认给管理员绕过权。
8. 对 `.github/workflows/**`、验签器、信任锚契约和相关测试要求独立 Code Owner 审查。当前没有已确认的第二位可信 reviewer，不能擅自写入虚构账号或团队。

**工作分支：**
- 在当前施工和 PR 仍需直接更新期间，不建议立刻锁死 `refactor/four-module-architecture` 的推送权限。
- PR 完成后，可将该分支冻结或删除；如需长期保留，则增加 PR-only、禁止 force-push/deletion 的规则。
- 不要让 main 的管理员 bypass 变成常规合并路径。

**Actions 设置：**
1. 在 Settings → Actions → General 将 GITHUB_TOKEN 默认权限设为 read-only。
2. 限制允许使用的 Actions；第三方 Actions 固定 SHA。
3. 不向 `pull_request` 工作流提供签名私钥或其他长期凭证。
4. 签名操作应放在独立受保护环境/外部签名服务中，要求人工批准，并只签署已核对的 commit SHA 与 fixture chain head。
5. 若使用 GitHub Environment，审查者与仓库写入者应尽可能分离；环境审批不能替代签名密钥隔离。

**重要的反绕过说明：** 当前静态测试位于 PR 自己可修改的分支中。恶意 PR 可以同时修改 workflow 与测试，因此这些测试是回归护栏，不是独立的安全裁判。真正的门槛必须来自 main 上受保护的规则、不可由 PR 单方面修改的审查策略，以及独立权限域中的签名服务。
