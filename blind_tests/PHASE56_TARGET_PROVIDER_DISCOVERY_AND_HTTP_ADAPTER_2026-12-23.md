# Phase56 — 目标模型Provider发现与真实HTTP适配器边界（2026-12-23）

## 本阶段结论

**未完成“元宝AI真实模型接入”，不得标记为目标模型已接通。**

本阶段完成了两项可验证工作：

1. 核实腾讯当前公开模型调用路径，并实现可运行的TokenHub OpenAI兼容HTTP适配器。
2. 核实公开的“元宝联网问答Agent”API与普通TokenHub模型API并非同一个服务形态，避免将混元/TokenHub调用冒充为元宝App底层模型调用。

## 官方接口发现

### A. TokenHub模型推理接口

腾讯云TokenHub公开提供OpenAI兼容API，默认广州接入域名为 `https://tokenhub.tencentmaas.com`，新加坡接入域名为 `https://tokenhub-intl.tencentmaas.com`；通过Bearer API Key鉴权，可先调用 `GET /v1/models`查询实际可用模型ID，再调用Chat Completions。官方文档：
- https://cloud.tencent.com/document/product/1823/130078
- https://cloud.tencent.com/document/product/1823/130058

该接口可调用TokenHub中实际开放的模型，但**不能据此宣称调用的是元宝App当前使用的模型路由或完全相同模型版本**。

### B. 元宝联网问答Agent

腾讯云开发者社区于2026-12-21更新的公开说明显示，元宝联网问答Agent提供独立API：
- POST `https://agentapi.tiyas.cloud.tencentcs.com/openapi/v1/chat/completions`
- 鉴权要求：API Key + Agent ID
- 服务链路：元宝搜索检索 + 混元大模型推理总结
- 支持快/深度思考、联网搜索策略和流式/非流式输出
- 页面披露账号限流为3 QPS

官方说明：https://developer.cloud.tencent.cn/techpedia/2776

这是一项面向合作伙伴的联网问答Agent服务，不等同于普通元宝消费者App的原始模型推理接口。公开说明页未给出足以安全实现的完整请求/鉴权Header字段及Agent配置结构，因此本阶段没有猜测字段、伪造接入。

## 代码改动

新增 `engine_runtime/tokenhub_model_adapter.py`：

- 使用Python标准库HTTP客户端，调用TokenHub OpenAI兼容Chat Completions接口。
- 从环境变量读取 `TOKENHUB_API_KEY`、`TOKENHUB_MODEL`、可选 `TOKENHUB_BASE_URL`。
- 默认只允许腾讯TokenHub广州/新加坡HTTPS域名，拒绝任意外部URL。
- 固定非流式响应、temperature=0，设置请求超时与Engine request_id。
- 不记录API Key、原始提示词或原始响应正文。
- 记录Provider ID、精确模型ID、请求ID、请求/响应SHA-256、HTTP状态、调用耗时和时间戳。
- JSONL审计记录带前序哈希链；追加时验证完整既有链，检测篡改。
- Provider身份明确标为 `tencent_tokenhub_openai_compatible`，不会标记成Yuanbao。

新增 `engine_runtime/test_tokenhub_model_adapter.py`：
- HTTPS域名白名单；
- 缺少API Key/模型ID时fail closed；
- HTTP请求路径、请求ID和响应解析；
- 审计记录不泄漏密钥和原始响应；
- 审计哈希链连续性及篡改检测；
- HTTP 429失败记录。

适配器可作为现有 `invoke_physical_hypothesis_model(packet, model_adapter)` 的注入调用对象，但尚未在真实部署环境配置密钥，也未向腾讯服务发出真实请求。

## 本阶段未完成项 / 阻塞

1. 当前运行环境没有已连接的腾讯模型Provider工具，也没有用户的TokenHub API Key、模型ID或元宝Agent ID。
2. 未调用任何真实远端模型；测试中的HTTP响应由本地mock构造，只验证客户端协议与审计逻辑。
3. TokenHub的具体模型ID必须以用户账号实际 `GET /v1/models` 返回为准，不能猜测。
4. 元宝联网问答Agent的公开说明确认API存在，但未充分公开请求鉴权字段细节；需取得控制台生成的API Key、Agent ID和官方完整API调用示例后才能实现准确适配。
5. 即使真实模型调用成功，仍需案例库多案例逐轮揭示测试；不能用结构测试或单次生成结果替代根因命中验证。

## 下一阶段准入条件

- 先确定实际目标：元宝联网问答Agent，还是TokenHub中某个明确模型ID。二者必须分开标识。
- 使用用户在腾讯云控制台生成的凭据，通过环境变量/部署密钥注入，禁止写入Git。
- 取得真实请求与响应审计记录（密钥和原文脱敏），记录服务端返回模型标识、HTTP状态、token usage（若返回）及请求ID。
- 真实响应必须通过现有物理假设校验器和因果模型编译器；无效响应不得进入Engine。
- 随后对未暴露答案的案例做多轮盲测；已曝光案例只能标记为回放审查。

## 安全与分支约束

- 只提交到 `redesign/knife-diagnostic-strategy-v2`。
- 不合并PR #4，不改main。
- 不在仓库保存API Key、Agent ID密钥或真实现场敏感内容。
- 本阶段不更新上传包，不宣称Engine/Knife根因准确率提升。

## CI结果

- PR run `51370938967`：success。
- Experience Compiler：503 tests passed。
- Engine Runtime：105 tests passed。
- 合计：**608 tests passed**。
- 该CI验证适配器HTTP协议处理、配置fail-closed、审计链及现有Engine Runtime回归；没有真实调用腾讯服务，不构成目标模型能力或根因准确率验收。
- PR #4仍为Draft/Open/Not merged；本阶段所有提交均在研发分支。
