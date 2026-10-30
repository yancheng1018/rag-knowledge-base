# research.rerank-zhipu-availability.md · 子题 3：智谱开放平台 rerank 接口可得性与契约

> 建立：2026-10-28（/plan-research 组级研究 rerank-provider，子题 3/3，三题并行波）
> 方法论：~/.zcode/commands/research-doc.md；组大纲：research.rerank-provider.outline.md §3.3（取证范围）/ §4（结构）/ §5（约束）
> 消费方：roadmap#5（POST /api/search = Qdrant 检索 + rerank）
> 外部事实核对日期：除特别注明外均为 **2026-10-28**（本会话 curl 直抓 docs.bigmodel.cn 各 .md 页 + open.bigmodel.cn 无 key 实测）；禁用无日期二手转载——本文所有外部值均注明当日直接抓取的官方页面或实测
> 边界：不改代码、不改规格；密钥不入仓不入本文档（无 key 口径）；选型裁决归 #5 /plan-feature（用户）

## 1. 问题定义

一句话：智谱开放平台有无 rerank（重排序）接口？有则端点/请求响应契约/模型名/定价/限速是什么（供 #5 规格直接引用）；无则给证据链防 #5 误引用。

**本次核查结论方向：有独立 rerank API**（立项时「智谱无 rerank 接口」的防误引用预案未触发；证据见 F1–F8）。

## 2. 现状（项目内参照）

- **代码/配置现无任何 rerank 痕迹**：src/app/config.py:9-22 全部配置键为 app/debug/embedding_*/chunk_*/qdrant_*/max_upload_bytes，无 `rerank*` 键；.env.example:1-11 同（.env.example:3-6 仅有 embedding 段）。
- **Q5 对照物（embedding 已定范式）**：core-modules.md:22-35——OpenAICompatibleEmbeddingClient = 同步 httpx.Client POST `{base_url}/embeddings`、按 batch_size 切批、`build_embedding_client()` 读 `app.config.settings` 装配；「换供方只改 .env 的 base_url / model / api_key，客户端零改动」（core-modules.md:33-35）；配置键清单 core-modules.md:60-61。
- **先例口径**：上轮 embedding 研究（2026-10-23）只核查过智谱 embedding 线（research.embedding-free-api.md §3.1），**从未断言过「智谱无 rerank」**——本次为首次核查，不存在需要推翻的旧结论。
- **付费口径先例**：智谱 embedding-3 纯付费无免费额度已证（research.embedding-zero-cost-selection.md:34，引子题 2 §3.1：0.5 元/M，定价文档无赠送/免费字样，2026-10-23 核对）。

## 3. 关键发现（逐条附来源与核对日期）

**F1 智谱有独立 rerank API 端点（正面实锤）**：官方 OpenAPI 定义 `post /paas/v4/rerank`，server = `https://open.bigmodel.cn/api/`，即完整端点 **`https://open.bigmodel.cn/api/paas/v4/rerank`**，Bearer 认证（securitySchemes.bearerAuth，标准 HTTP Bearer，密钥从 bigmodel.cn 控制台 API Keys 页获取）。页面描述：「`Rerank` 用于文本重排序，通过接收用户的查询文本及候选文本列表，使用模型计算候选文本与查询文本的相关性得分并返回分数」——来源 https://docs.bigmodel.cn/api-reference/模型-api/文本重排序（.md 直读），2026-10-28。

**F2 模型名与页面归属**：请求 `model` 字段 **enum 仅 `rerank`**、描述「要调用的模型编码，默认为 `rerank`」；模型概览页「推荐模型 → 向量模型与其他」表列 `Rerank | 文本重排序模型 | 上下文 4K | 最大输出 -`，**该行无详情页链接**（同表 Embedding-2 有链接）；「最新模型」区无 rerank 条目。计费 FAQ 口径：「历史模型价格将继续保留……模型当前可用状态、详细说明及接口参数，请参见模型概览」——模型概览在列，故文档级推断**当前在册**；且端点 2026-10-28 实测存活（F7）。「在线运行」级证明需 key 实测（疑点 6）。——来源 https://docs.bigmodel.cn/cn/guide/start/model-overview.md（行 114 及计费 FAQ 节）、文本重排序 OpenAPI schema，2026-10-28。

**F3 定价：0.8 元/百万 Tokens，纯付费**：定价文档「其他模型」表 `| Rerank | 重排序模型 | 上下文 4K | 0.8 |`；该表**无 Batch API 折扣列**（对照「向量模型」表有 Batch 列 0.25）。全文无「免费额度/赠送」字样挂 rerank——**纯付费**，量级与 embedding-3（0.5 元/M）同档（付费口径一句话，按组大纲 §3.3 不展开；对照 SiliconFlow 免费档 BAAI/bge-reranker-v2-m3 见 research.embedding-free-api.md:32，2026-10-23，归属子题 2）——来源 https://docs.bigmodel.cn/cn/guide/start/pricing.md（行 151），2026-10-28。

**F4 知识库产品线的 GLM-rerank-pro 不是这个接口（防混引）**：定价文档「知识库服务 → 功能计费」表另有 `| GLM-rerank-pro | 多模态重排序 | 文本、图片、音频、视频 | 单价 | 0.8 元/百万 Tokens |`（pricing.md:176）——属知识库服务内部的重排能力计费项；llms.txt 索引显示知识库检索 API 描述「支持查询重写、重排、QA干预」「支持自定义重排模型」（llms.txt:218-219）。**模型 API 的独立端点只有 `/paas/v4/rerank`（F1）；#5 引用时勿把 GLM-rerank-pro 当独立模型 API**。2026-10-28。

**F5 限速：文档未给 rerank 类专属数字**：限速页为「并发请求数」模型——「不同模型设有独立的并发限制」「不同用户权益等级、不同套餐对应不同的并发限制」，分类列表仅示例「通用模型 / 图像视频生成模型 / 向量模型 / 实时音视频模型……」，**未见 rerank 类专属并发数字**；具体数值需登录控制台「速率限制」页查看（需用户账号，见 §7 人工项）。并发数定义「同一时刻正在处理中的请求数量」。——来源 https://docs.bigmodel.cn/cn/api/rate-limit.md（行 21-23、42-56），2026-10-28。

**F6 更新日志无 rerank 记录**：new-releases.md 全文 grep `rerank|重排` **0 命中**（2026-10-28）——上线时间线未能从日志获得，仅如实记录。

**F7 无 key 实测（本会话，2026-10-28）**：`POST https://open.bigmodel.cn/api/paas/v4/rerank`，空 Bearer 头 + 最小 JSON 体 → **HTTP 401**，响应体 `{"error":{"code":"401","message":"令牌已过期或验证不正确"}}`——端点存活、鉴权生效、错误体外层结构与 OpenAPI Error schema（`error.code` string + `error.message` string）一致。**注意偏差**：实测业务码为字符串 `"401"`，而平台通用错误码表中 HTTP 401 对应业务码 1000/1001/1003/1005（api-code.md），实测值不在表内——#5 错误处理不应假设业务码必在通用表内（亦记疑点 2）。

**F8 检索证据链（入口 × 关键词 × 日期，2026-10-28）**：
- 站点全量 URL 清单 sitemap.xml（HTTP 200，约 300 条 loc）：grep `rerank|reorder` → 唯一命中 `api-reference/模型-api/文本重排序`（api-reference 分类含：模型/工具/批处理/文件/知识库/Agent/Managed Agents/Channel 等，无其他重排类端点页）；
- 官方文档索引 llms.txt：grep `rerank|重排` → 3 命中（行 108 = 文本重排序 API；行 218/219 = 知识库检索的重排能力，见 F4）；
- pricing.md / model-overview.md 关键词命中（F2/F3/F4）；new-releases.md 0 命中（F6）；
- 外部搜索引擎旁证未取得：WebSearch 底层限流（429 Rate limit，多次重试未成功，2026-10-28）——不影响结论（文档级一手证据已闭合）；官方 Python SDK README（raw.githubusercontent.com/zhipuai/zhipuai-sdk-python-v4，HTTP 200 可达）grep `rerank|重排` 0 命中——README 级弱旁证（README 无该字样 ≠ SDK 无封装，仅记录）。

## 4. 端点契约表（供 #5 spec 直接引用；除标注「实测」外均为文档级，来源 F1 对应页，2026-10-28 快照）

### 4.1 请求

`POST https://open.bigmodel.cn/api/paas/v4/rerank`
Headers：`Authorization: Bearer <API Key>`（必填）；`Content-Type: application/json`

| 字段 | 类型 | 必填 | 缺省语义 / 约束（文档原文口径） |
|---|---|---|---|
| model | string | 是 | enum=["rerank"]；「默认为 rerank」 |
| query | string | 是 | 查询文本，最大长度 **4096 字符** |
| documents | string[] | 是 | 候选文本数组，**最多 128 条**，单条最大 **4096 字符** |
| top_n | integer | 否 | 返回得分最高的前 n 条；**默认 0 = 返回所有** |
| return_documents | boolean | 否 | 是否返回原始文本；**默认 false** |
| return_raw_scores | boolean | 否 | 是否返回原始分数；**默认 false**（false 时的分数形态文档未说明，疑点 3） |
| request_id | string | 否 | 6–64 字符，建议 UUID；未提供则平台自动生成 |
| user_id | string | 否 | 终端用户唯一 ID |

文档请求示例（OpenAPI examples 原样）：

```json
{
  "model": "rerank",
  "query": "查询候选文本A",
  "top_n": 4,
  "documents": ["需要打分的候选文本A", "需要打分的候选文本B"]
}
```

### 4.2 响应（200；schema required = id / results / usage）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 平台生成的任务序号（example `20241120141244890ab4ee4af84acf`） |
| created | int64 | unix 时间戳（example 1732083164） |
| request_id | string | 回显请求方提交或平台生成的编号 |
| results | RerankResult[] | 每条：`document: string`（原文）/ `index: integer`（原数组下标）/ `relevance_score: float`（example 0.99866986）；**schema 将三字段均标 required**——`document` required 与 `return_documents` 默认 false 表面矛盾，见疑点 1 |
| usage | object | `prompt_tokens: int` + `total_tokens: int`（均 required） |

响应示例（**按 schema 字段 example 拼装，正常响应未经实测**——无 key，见 §7 人工项）：

```json
{
  "created": 1732083164,
  "id": "20241120141244890ab4ee4af84acf",
  "request_id": "1111111111",
  "results": [
    { "document": "需要打分的候选文本A", "index": 1, "relevance_score": 0.99866986 }
  ],
  "usage": { "prompt_tokens": 72, "total_tokens": 72 }
}
```

### 4.3 错误行为

| 状态码 | 场景 | 错误体格式 | 依据 |
|---|---|---|---|
| 401 | 空/错误 Bearer | `{"error":{"code":"401","message":"令牌已过期或验证不正确"}}` | **实测**（2026-10-28，F7；业务码 `"401"` 与通用错误码表不一致，疑点 2） |
| 401 | 未带 Authentication 头 | `{"error":{"code":"1001","message":"Header 中未收到 Authentication 参数，无法进行身份验证"}}` | 文档级（平台通用，api-code.md 错误响应示例；是否适用 rerank 端点未单测） |
| 429 | 账户欠费（1113）/ 达到速率限制（1302）/ 模型访问量过大（1305）/ 用量上限（1308 等） | 同上 `{"error":{"code":"<业务码>","message":"<描述>"}}` | 文档级（平台通用错误码表，未对 rerank 端点单测） |
| 400 | 参数有误（1210）/ 模型不存在（1211）/ 参数缺失（1213）/ 参数非法（1214，如 documents>128、query>4096） | 同上 | 文档级（平台通用表；rerank 页未单独逐码列举，OpenAPI 仅给 default → Error schema） |
| default | 其余失败 | `{"error":{"code":string,"message":string}}` | 文档级（文本重排序 OpenAPI default response） |

错误码表来源：https://docs.bigmodel.cn/cn/api/api-code.md（2026-10-28 抓取）。

### 4.4 Q5 范式适配结论（能否套 core-modules.md embedding/storage 的「.env 换供方 + 单一错误出口」范式）

- **端点形态**：`{base_url}/rerank` 可表达——智谱 base_url=`https://open.bigmodel.cn/api/paas/v4` 时 rerank 即其子路径，与 embedding 同一 base_url、同 Bearer、同 JSON；配置/工厂/单一错误出口范式**可同构复制**（配置键如 `rerank_base_url/rerank_model/rerank_api_key/rerank_top_n` 等，具体归 #5 设计）。
- **客户端复用**：rerank 是 Cohere 风格请求/响应（query/documents/top_n/return_documents → results[].index/relevance_score），**OpenAI SDK 无 rerank 端点方法可复用**，客户端须自写 httpx——与项目 embedding D3「自写 OpenAI 兼容客户端」同一做法哲学（core-modules.md:24-25），非 SDK 锁定。
- **跨供方趋同观察（供 #5 裁决）**：SiliconFlow `/v1/rerank` 亦为 Cohere 风格（组大纲 §3.2 预期口径；细节契约以子题 2 文档 research.rerank-siliconflow-contract.md 为准，本文不代答）——若两端契约字段同构，「.env 换供方」在 rerank 上成立；若字段有差异，需配置/适配层表达。

## 5. 可选方案对比

单候选子题（智谱 rerank 一条线），按组大纲 §4 规则省略对比矩阵。仅记付费口径一句话：**智谱 rerank 0.8 元/M、无免费额度、无 Batch 折扣列（F3）**，与已证纯付费的 embedding-3 同为「付费对照」性质（research.embedding-zero-cost-selection.md:34）；免费 rerank API 路线归属子题 2（SiliconFlow），本地路线归属子题 1，跨路线选型裁决归 #5（组大纲拍板①）。

## 6. 结论与建议

1. **结论：智谱开放平台有独立 rerank API**——`POST https://open.bigmodel.cn/api/paas/v4/rerank`，模型名 `rerank`，上下文 4K，query ≤4096 字符、documents ≤128 条×4096 字符，0.8 元/M 纯付费（全部 2026-10-28 官方文档快照，契约表见 §4）。
2. **#5 引用建议**：① 契约一律引 §4（注明 2026-10-28 快照，API 文档时间敏感）；② 智谱路线为纯付费，与项目零成本取向的关系由 #5/用户裁决，本文不裁决；③ 错误处理勿假设业务码在通用错误码表内（F7 实测偏差）；④ 勿将知识库服务线的 GLM-rerank-pro（F4）误当模型 API。
3. **「无」预案未触发**：组大纲 §3.3 的证据链要求（检索入口/关键词/日期）已按 F8 执行并存档，结论为「有」，证据链同时就是防未来误引用「智谱无 rerank」的存证。

## 7. 疑点与需人工协助清单

### 疑点（记录在案，均不阻塞本文结论）

1. **`document` 字段 required 与 `return_documents` 默认 false 的表面矛盾**（OpenAPI schema vs 参数描述，F1 对应页）——正常响应未实测，实际返回行为待 key 实测判定。
2. **实测业务码 `"401"` 不在平台通用错误码表内**（F7；表中 401 ↔ 1000/1001/1003/1005）——rerank 网关的错误码与通用表的对应关系未文档化，#5 错误分支设计需容错。
3. **`return_raw_scores=false`（默认）时返回何种分数**（归一化范围？sigmoid 分？）文档未说明，example 0.99866986 仅为示例值。
4. **限速无 rerank 类专属数字**（F5）——仅「并发数 × 用户权益等级」模型描述，具体并发值需登录控制台查看。
5. **rerank 上线时间线未知**（changelog 0 命中，F6）；模型无独立详情页（F2），模型底座/效果基准分无官方页可考。
6. **模型当前可用性为文档级推断**（模型概览在列 + 端点 401 实测存活，F2/F7），无「200 正常出分」级证明——需 key 实测闭合（下条人工项）。

### 需人工协助项（按用户级 AGENTS.md 第 11/12 条准入；条件触发，当前预期不触发）

- **1.（条件触发：#5 选型倾向智谱 rerank 时）带 key 实测正常响应契约 + 读限速值**
  - AI 为何做不了：需用户智谱 API key（密钥不入仓不入研究文档，AGENTS.md 既有约定），且限速值在登录后控制台内。
  - 已备好的现场：端点与契约已核读（§4）；可直接执行的命令见 §8 附录 A/B/C/D；控制台入口 https://bigmodel.cn/usercenter/proj-mgmt/rate-limits。
  - 编号步骤：① `export ZHIPU_API_KEY=<key>` 后跑附录 A（最小请求），看 HTTP 200 与 `results[].index/relevance_score/usage` 是否齐备；② 跑附录 B（`return_documents=true`），对照 ①看 `document` 字段有无差异（了结疑点 1）；③ 跑附录 C（`return_raw_scores=true`），记录两种分数量纲与范围（了结疑点 3）；④ 跑附录 D（128 条 documents），验证批量上限口径；⑤ 打开控制台「速率限制」页，找 rerank/rerank 类行，读并发数值记下（了结疑点 4）。
  - 通过/失败判定：通过 = ①–④ 得到 200 且字段行为可判、⑤ 读到具体并发数；失败 = 出现 403/欠费/无权限等则记下错误码与报文原文回填 §4.3。
  - 预计耗时：≈5–8 分钟。

## 8. 取证命令附录（2026-10-28 本会话实跑，输出摘要）

- `curl -sS -m 25 https://docs.bigmodel.cn/cn/guide/start/pricing.md | grep -in "rerank\|重排"` → 2 命中：`151:| Rerank | 重排序模型 | 4K | 0.8 |`、`176:| GLM-rerank-pro | 多模态重排序 | … | 0.8 元/百万 Tokens |`
- `curl -sS -m 20 -o /dev/null -w "%{http_code}" https://docs.bigmodel.cn/cn/guide/start/pricing.md` → `200`（docs 站可达性）
- `curl -sS -m 25 https://docs.bigmodel.cn/sitemap.xml`（HTTP 200，37,949 字节）→ grep loc 全量约 300 条 URL，其中 `rerank|reorder` 唯一命中 `https://docs.bigmodel.cn/api-reference/模型-api/文本重排序`；API reference 分类清单（模型/工具/批处理/文件/知识库/Agent/Managed Agents/Channel/response/session）无其他重排页
- `curl -sS -m 25 "https://docs.bigmodel.cn/api-reference/%E6%A8%A1%E5%9E%8B-api/%E6%96%87%E6%9C%AC%E9%87%8D%E6%8E%92%E5%BA%8F.md"`（232 行）→ OpenAPI `post /paas/v4/rerank` 全文（server=https://open.bigmodel.cn/api/、RerankRequest/RerankResponse/RerankResult/RerankUsage/Error schema、examples）——§4 全部字段与示例的出处
- `curl -sS -m 25 https://docs.bigmodel.cn/cn/guide/start/model-overview.md` → grep `rerank|重排` 唯一命中 `114:> | Rerank | 文本重排序模型 | 4K | - |`（「推荐模型 → 向量模型与其他」表，无详情页链接）；页面章节仅「最新模型」「推荐模型」两节
- `curl -sS -m 25 https://docs.bigmodel.cn/cn/api/rate-limit.md` → 并发数模型说明；分类列表无 rerank 专属数字
- `curl -sS -m 25 https://docs.bigmodel.cn/cn/update/new-releases.md | grep -in "rerank\|重排"` → 0 命中
- `curl -sS -m 25 https://docs.bigmodel.cn/llms.txt | grep -in "rerank\|重排"` → 3 命中（108 文本重排序 API；218/219 知识库检索重排能力）
- `curl -sS -m 15 -w "\n---HTTP:%{http_code}---\n" -X POST https://open.bigmodel.cn/api/paas/v4/rerank -H "Content-Type: application/json" -H "Authorization: Bearer " -d '{"model":"rerank","query":"probe","documents":["probe"]}'` → `{"error":{"code":"401","message":"令牌已过期或验证不正确"}}`，HTTP 401（**实测**）
- `curl -sS -m 25 https://docs.bigmodel.cn/cn/api/api-code.md` → 平台通用错误码表（1000/1001/1003/1005↔401、1210-1222↔400、1302/1305/1308↔429、1113↔429 欠费等）
- `curl -sS -m 12 https://raw.githubusercontent.com/zhipuai/zhipuai-sdk-python-v4/main/README.md`（HTTP 200）→ grep `rerank|重排` 0 命中（README 级弱旁证）

带 key 实测用命令（人工项备用，本文未执行）：
- A：`curl -sS -X POST https://open.bigmodel.cn/api/paas/v4/rerank -H "Authorization: Bearer $ZHIPU_API_KEY" -H "Content-Type: application/json" -d '{"model":"rerank","query":"什么是知识库","documents":["知识库用于存储文档","今天天气好"],"top_n":2}'`
- B：同 A 加 `"return_documents":true`
- C：同 A 加 `"return_raw_scores":true`
- D：同 A，documents 以 python 生成 128 条数组（验证 ≤128 上限）
