# Phase57 — Yuanbao Agent API正式协议接入与Provider选择边界（2026-12-24）

## 本阶段结论

本阶段已完成**可按腾讯官方接口文档运行的元宝联网问答 Agent HTTP 适配器**，并把它接入 Engine 物理假设生成的现有注入边界。另补充 TokenHub 账号模型列表发现与模型在线状态预检。

但本阶段**没有发起真实腾讯云API调用**：当前环境没有用户的元宝 Agent API Key / Agent ID，也没有 TokenHub API Key。因此只能确认代码协议与本地测试通过，不能声称元宝服务已经实际接通，更不能声称根因诊断性能提升。

## 关键官方文档核验与纠错

### A. 元宝联网问答 Agent 的完整正式API文档已找到

腾讯云正式产品API文档：
https://cloud.tencent.com/document/product/1849/142342

文档更新时间：2026-12-17。该文档明确给出了之前只在产品概览中未见的完整请求/响应协议：

- POST `https://agentapi.tybas.cloud.tencentcs.com/openapi/v1/chat/completions`
- `Authorization: Bearer <API_KEY>`
- `X-Agent-Id: <agentId>`
- JSON请求；非流式 `stream=false`
- messages仅使用user/assistant角色，最后一条必须是user
- 请求体最大1 MB
- 可选 `thinking.type=enabled|disabled`
- 可选 `web_search_options.search_mode=auto|force`
- 可选 `citation.enabled`
- 返回兼容OpenAI Chat Completion结构，包含choices/message/content、model、usage、timing等
- 响应头包括 `X-Request-Id`、`X-Trace-Id`、`Retry-After`
- 429表示QPS或并发限制；文档说明账号级3 QPS

正式API文档比此前开发者技术百科的概览更具体，且正式文档给出的主机名为 `agentapi.tybas.cloud.tencentcs.com`；旧概览页中的 `agentapi.tiyas...` 不作为实现依据。

### B. TokenHub域名核验纠错

本阶段开始时，曾因看到另一个TokenHub产品文档（产品ID 1300）的新域名而怀疑Phase56域名过期。继续核对后确认：**Phase56使用的产品ID 1823 TokenHub接口文档于2026-12-23更新，仍明确列出原广州/新加坡主域名** `tokenhub.tencentmaas.com` 与 `tokenhub-intl.tencentmaas.com`，并列出对应 `.cn` 备用域名。因此不能把产品ID 1300的 `.tencentcloudmaas.com/.tech` 域名混用到产品ID 1823。Phase56默认域名并未过期，本阶段仅为其增加官方列出的备用域名白名单。

产品ID 1823文档：https://cloud.tencent.com/document/product/1823/130078

## 代码改动

### 1. 新增 `engine_runtime/yuanbao_agent_adapter.py`

实现 `YuanbaoSearchAgentAdapter`，可直接作为现有 `invoke_physical_hypothesis_model(packet, model_adapter)` 的 callable 注入对象：

- 只使用正式文档主机名和固定HTTPS endpoint，不接受任意用户可控URL。
- 通过环境变量读取 `YUANBAO_AGENT_API_KEY` 与 `YUANBAO_AGENT_ID`。
- 按文档使用Bearer鉴权和 `X-Agent-Id`。
- 由于Agent API只记录user/assistant消息，Engine system_prompt与allowlisted input_payload被组合成单条user消息；不会虚构不支持的system角色。
- 默认非流式，默认深度思考enabled，citation关闭。
- 搜索策略默认不覆盖Agent控制台设置；可显式配置auto/force。该API未在请求参数中提供明确的search-off枚举，因此不能声称省略字段就一定关闭搜索。
- 发出请求前执行1 MB大小限制。
- 捕获HTTP状态、Retry-After、X-Request-Id、X-Trace-Id、响应模型、usage、timing、finish_reason和references数量。
- 审计不保存API Key、原始提示词或响应正文；Agent ID只记录SHA-256摘要。
- 429不自动重试，避免绕过账号限流和重复执行。

### 2. 新增 `engine_runtime/model_provider_factory.py`

- 通过 `ENGINE_MODEL_PROVIDER` 显式选择 `yuanbao_search_agent` 或 `tokenhub`。
- 缺少provider配置或未知provider时fail closed。
- 不会在元宝凭据失败时静默回退到TokenHub，避免测试对象与实际目标模型混淆。
- 新增 `invoke_configured_physical_hypothesis_model`，把配置的适配器送入Phase55物理假设请求/响应校验器。

### 3. 扩展 `engine_runtime/tokenhub_model_adapter.py`

- 继续使用产品ID 1823文档所列广州/新加坡主域名，并新增官方备用域名。
- 新增 `GET /v1/models`账号模型列表发现。
- 新增 `preflight()`：只有精确配置模型ID出现在当前API Key的模型目录且status为online才通过。
- 调用审计增加provider返回的model ID、response ID、finish_reason和usage。
- 不猜测模型ID，也不将TokenHub混元模型标记为元宝App私有模型。

### 4. 测试

新增：
- `engine_runtime/test_yuanbao_agent_adapter.py`
- `engine_runtime/test_model_provider_factory.py`

扩展：
- `engine_runtime/test_tokenhub_model_adapter.py`

覆盖Agent请求endpoint/headers/body、1 MB限制、深度思考参数、显式搜索策略、响应/用量/追踪审计、429限流；Provider选择无静默回退；TokenHub模型目录发现和在线预检。

## CI结果

最新代码/测试提交 `eb4f6953087f45c420baea0f1bdca5c356914a9d` 的Push CI run `51381329802`：success。

- Experience Compiler：503 passed
- Engine Runtime：119 passed
- 合计：**622 tests passed**

最新PR CI结果已确认，见下方记录。以上测试均为本地HTTP mock与结构测试，不代表真实腾讯服务响应。

## 重要边界与风险

1. **没有真实调用**：缺少 `YUANBAO_AGENT_API_KEY`、`YUANBAO_AGENT_ID`。本环境没有获得用户控制台凭据，未向腾讯API发送请求。
2. **不是元宝消费者App私有后端**：该服务是腾讯正式开放的“元宝联网问答 Agent”企业API（元宝搜索 + 混元推理），不能声称与用户在元宝App中使用的内部模型路由、模型版本、策略完全一致。
3. **搜索策略与敏感数据**：Agent可联网搜索；若请求未传 `web_search_options`，按控制台Agent配置执行。工业现场信息若属敏感内容，部署前必须确认控制台Agent的搜索策略和数据授权。不能把citation关闭等同于搜索关闭。
4. **物理假设仍需Engine编译校验**：适配器只返回模型文本；必须经过Phase55 response validator与Phase54 causal compiler。不能直接把模型答案当根因。
5. **根因能力未验收**：尚未进行真实元宝Agent多案例逐轮测试、盲测或基线对比；没有准确率提升结论。
6. **审计链限制**：当前JSONL哈希链适用于单进程审计验证，不是具备密钥签名的不可抵赖审计，也未解决多进程并发追加的原子性。生产多worker部署前应替换为事务型持久化审计存储。

## 下一阶段准入条件

- 在受控部署环境注入API Key与Agent ID（不得写入仓库或聊天）。
- 先用单条合成无敏感请求完成一次真实服务连通性验证，确认HTTP状态、X-Request-Id、X-Trace-Id、model、usage和timing。
- 再用非敏感合成设备案例调用物理假设生成器，保存脱敏审计证据，并验证响应可通过物理模型编译器。
- 明确Agent控制台搜索策略；确认数据授权和保密要求后才允许发送真实现场内容。
- 最后才进入案例库多轮盲测。答案已曝光的案例只能用于回放审查，不得称作盲测。

## 分支约束

- 所有改动只在 `redesign/knife-diagnostic-strategy-v2`。
- PR #4保持Draft/Open，不合并。
- `main`保持不变。
- 本阶段不更新元宝上传包，不宣称Knife或Engine已达到根因验收。

- PR CI run `51381344599`：success；Experience Compiler 503 passed、Engine Runtime 119 passed，合计 **622 tests passed**。
- PR CI覆盖的代码/测试HEAD为 `eb4f6953087f45c420baea0f1bdca5c356914a9d`；随后仅提交本报告（文档）形成最终分支HEAD `7714704a91ba45ab9fc2553170f7fa5616c9635e`，没有改动运行时代码。
