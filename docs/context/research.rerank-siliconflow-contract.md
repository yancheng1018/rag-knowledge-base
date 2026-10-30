# research.rerank-siliconflow-contract · SiliconFlow /v1/rerank 端点契约取证（组级子题 2，无 key 口径）

> 组级大纲：research.rerank-provider.outline.md §3.2。取证日期 2026-10-28（除注明先例日期）。
> 口径（用户拍板）：不注册、不使用任何真实密钥；无 key 的 401 响应体即错误契约素材，逐字记录。
> 服务对象：roadmap#5（POST /api/search = Qdrant 检索 + rerank），契约供其 spec 直接引用。

## 1. 问题定义

SiliconFlow `/v1/rerank` 的完整 API 契约（请求/响应字段、参数缺省语义、错误码与错误体格式、限速）究竟是什么，以及它能否套用项目 embedding 已定的「.env 换供方 + 单一错误出口」客户端范式——供 #5 spec 直接引用，本研究不做选型裁决。

## 2. 现状

- **代码/配置现无任何 rerank 痕迹**：`src/app/config.py:12-17` 仅有 embedding 配置段（api_key/base_url/model/dimensions/batch_size/timeout），全文至 `config.py:25` 结束无 rerank 字段；`.env.example` 全文 11 行同样无 rerank 项。#5 需从零新增 `rerank_*` 配置段。
- **可套用的既有范式（embedding 节）**：`docs/context/core-modules.md:22-35`——OpenAICompatibleEmbeddingClient = 同步 `httpx.Client` POST `{base_url}/embeddings`（裸 httpx，**不依赖 openai SDK**）；`build_embedding_client()` 读 `app.config.settings` 装配（模块内唯一触碰全局配置处）；`EmbeddingError` 为模块唯一失败出口；换供方只改 `.env` 的 base_url/model/api_key，客户端零改动。
- **先例可直接引用的事实**：`BAAI/bge-reranker-v2-m3` 免费——`research.embedding-free-api.md:32`（2026-10-23 定价页直读，本研究 2026-10-28 复证一致，见 §3 F7）；`docs.siliconflow.cn` 文档域不可用、`docs.siliconflow.com` 可 curl 直读 `.md`——`research.embedding-free-api.md:164`。
- **Q5 参照问题**（组大纲 §2 横切）：rerank 能否照搬 embedding 的「OpenAI 兼容客户端 + .env 换供方 + 单一错误出口」范式——答复见 §4.4。

## 3. 关键发现

以下除先例行号引用外，均为 2026-10-28 抓取/实测。

- **F1 端点存在、双域同构、Bearer 鉴权**：官方 OpenAPI 定义 `post /rerank`，server = `https://api.siliconflow.com/v1`（国际站），security = bearerAuth（key 管理入口 `https://cloud.siliconflow.com/account/ak`）——来源 https://docs.siliconflow.com/cn/api-reference/rerank/create-rerank.md。实测国内平台 `api.siliconflow.cn/v1/rerank` 与国际站 `api.siliconflow.com/v1/rerank` **同日均存活且无 key 均返 401**（同错误体，见 F5）——双域可互换，.env 换 base_url 即切换。
- **F2 请求共 7 字段（3 必填 + 4 可选）**：必填 `model`/`query`/`documents`；可选 `top_n`/`return_documents`/`max_chunks_per_doc`/`overlap_tokens`。`documents` 仅支持字符串数组（`minItems: 1`，原文「Currently, only string lists are supported. Document objects will be supported in the future.」）；`top_n` 与 `return_documents` **官方未文档化缺省值**（OpenAPI 无 `default` 键，HTML 版同）——来源同 F1。
- **F3 model 枚举与平台实际模型清单不一致（大纲预期偏差）**：OpenAPI `model` 枚举仅列 Qwen3 家族三档（`Qwen/Qwen3-Reranker-8B`（example/default）、`-4B`、`-0.6B`），**不含 `BAAI/bge-reranker-v2-m3`**；但同 spec 的 `max_chunks_per_doc`/`overlap_tokens` 字段描述明文提及 `BAAI/bge-reranker-v2-m3` 与 `netease-youdao/bce-reranker-base_v1` 支持该字段——即 bge 型号真实存在、OpenAPI 枚举滞后。定价页（https://siliconflow.cn/pricing，2026-10-28 直读页内嵌数据）今日列有 rerank 模型：bge-reranker-v2-m3（免费）、Pro/BAAI/bge-reranker-v2-m3（¥0.07/M）、Qwen/Qwen3-Reranker-0.6B（¥0.07/M，needAuth:false）、-4B（¥0.14/M，needAuth:false）、-8B（¥0.28/M，needAuth:false）、Qwen/Qwen3-VL-Reranker-8B（¥0.7/M，多模态）；`bce-reranker` 字样在定价页原始 HTML 中 0 命中（API 字段描述提及但定价页未见）。**结论：OpenAPI 枚举不可作 #5 的 model 取值依据，以模型广场/定价页为准。**
- **F4 响应结构**：顶层必填 `id`(string)/`results`(array)/`tokens`(object)；`results[]` = `{document: {text}, index: int（输入候选数组中的位置）, relevance_score: number（相似度分）}`；`tokens` = `{input_tokens, output_tokens}`。官方**未给响应示例 JSON**（spec 无 example）——来源同 F1。
- **F5 错误契约：实测 401 错误体为三字段 JSON，且与 OpenAPI schema 标注不一致**：
  - 实测（2026-10-28，双域同体）：HTTP **401**，body 逐字 `{"code":30014,"data":null,"message":"Token is invalid."}`。
  - OpenAPI 将 401 错误体标注为**纯字符串**（`UnauthorizedData: type: string, example: Invalid token`），与实测 JSON 不符——**以实测为准**；400/404/504 在 schema 中同样标为 string 或混合形态，429/503 标为 `{message,data}`/`{code,message,data}` object。
  - 通用错误体格式（错误码 FAQ，https://docs.siliconflow.com/cn/faqs/error-code.md）：`{"code":20012,"message":"Model does not exist. Please check it carefully.","data":null}`；状态码语义：400=参数不正确、401=API Key 未正确设置、403=权限不够（最常见为模型需实名认证）、429=触发 rate limits（message 指明 RPM/RPD/TPM/TPD/IPM/IPD 哪一种）、503/504=负载高稍后重试、500=未知错误。
- **F6 限速：Reranker 类独立指标 RPM 2000 / TPM 500,000**：Rate Limits 页 §1.4 表「重排序模型 (Reranker) | RPM、TPM | RPM:2000 TPM:500000」（单值，非向量模型的 2000–10000 区间）——来源 https://docs.siliconflow.com/rate-limits/rate-limit-and-upgradation.md。规则：限速在**账户级**定义（非 key 级）、每模型单独设置、互不影响；免费模型固定值，收费模型按用量级别 L0–L5 分层；「随流量和负载变化，策略可能会不定时调整，SiliconFlow 保留解释权」。个人库场景 RPM 2000 足够。
- **F7 定价复证与扩充**：`BAAI/bge-reranker-v2-m3` 免费（先例 research.embedding-free-api.md:32，2026-10-23；2026-10-28 定价页复证一致）；Qwen3-Reranker 家族为**付费**（0.6B ¥0.07 / 4B ¥0.14 / 8B ¥0.28 每 M prompt tokens，completion 计 ¥0），均 `needAuth:false`——来源 https://siliconflow.cn/pricing 内嵌数据块，2026-10-28。
- **F8 Q5 定性：/v1/rerank 是 Cohere 风格独立端点，非 OpenAI 兼容层成员**：文档导航中仅 chat completions 标注「（OpenAI）」标签，rerank 无任何 OpenAI 兼容标注（create-rerank 页 HTML 导航，2026-10-28）；请求形状与 Cohere Rerank API 同构（model/query/documents/top_n → `results[].index/relevance_score`）——对照 https://docs.cohere.com/reference/rerank（2026-10-28，SDK 示例与 200 响应样例）。openai SDK 无 rerank 类型化方法可复用。
- **F9 长文分块重排仅 bge/bce 支持**：`max_chunks_per_doc`（长文切多 chunk 取最高分）与 `overlap_tokens`（相邻 chunk 重叠 token 数，上限 80）**仅 `BAAI/bge-reranker-v2-m3`、`netease-youdao/bce-reranker-base_v1` 支持**；Qwen3-Reranker 系无此能力。Qwen3 系模型卡数据：32K 上下文、100+ 语言（定价页内嵌 desc，2026-10-28）。对 #5：若分块 800 字符（现 spec 分块粒度），单 doc 远小于上下文，该参数非必需。
- **F10 模型可下线风险条款同样约束 rerank**：model 字段描述原文「we will make periodic changes to the models provided by this service, including but not limited to model on/offlining」——与 embedding 先例同款免责（research.embedding-free-api.md:36），#5 需将「供方可下线」记为已知风险。

## 4. 端点契约表（#5 spec 直接引用）

### 4.1 请求

`POST {base_url}/rerank`，`Content-Type: application/json`，`Authorization: Bearer <key>`。base_url 可取 `https://api.siliconflow.cn/v1`（国内平台）或 `https://api.siliconflow.com/v1`（国际站），双域 2026-10-28 实测均存活（F1）。

| 字段 | 类型 | 必填 | 缺省语义 | 依据 |
|---|---|---|---|---|
| `model` | string | ✅ | 无缺省可依赖：spec example/default = `Qwen/Qwen3-Reranker-8B`，但枚举滞后（F3），实际可用含 `BAAI/bge-reranker-v2-m3`（免费）等 | 文档级 |
| `query` | string | ✅ | 检索查询文本 | 文档级 |
| `documents` | string[] | ✅ | 候选文档字符串数组，`minItems: 1`；仅支持字符串（对象数组「未来支持」）；无上限说明（未见 maxItems） | 文档级 |
| `top_n` | int | ❌ | **未文档化**。描述「Number of most relevant documents or indices to return」；不传时行为（返全部 or 固定值）未知 → 疑点 1 | 文档级 |
| `return_documents` | bool | ❌ | **未文档化**。描述：false 则响应不含文档文本，true 则含输入文档原文；不传时缺省值未知 → 疑点 1 | 文档级 |
| `max_chunks_per_doc` | int | ❌ | 长文切 chunk 数上限，取各 chunk 最高分为文档分；仅 bge-reranker-v2-m3 / bce-reranker-base_v1 支持 | 文档级 |
| `overlap_tokens` | int | ❌ | 相邻 chunk 重叠 token 数，`maximum: 80`；支持模型同上 | 文档级 |

### 4.2 响应（200）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 请求标识 |
| `results` | array | 按相关性排序的结果数组 |
| `results[].index` | int | 该文档在输入 `documents` 数组中的原位置 |
| `results[].relevance_score` | number | 相似度分（取值范围未文档化 → 疑点 5） |
| `results[].document.text` | string | 文档原文（`return_documents` 为 false 时是否出现未验证） |
| `tokens.input_tokens` / `tokens.output_tokens` | int | token 消耗 |

示例 JSON（**按 OpenAPI schema 构造，非官方示例**，官方未给 200 样例）：

```json
{
  "id": "0196cf8e-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
  "results": [
    {"document": {"text": "apple"}, "index": 0, "relevance_score": 0.98},
    {"document": {"text": "fruit"}, "index": 2, "relevance_score": 0.81}
  ],
  "tokens": {"input_tokens": 12, "output_tokens": 0}
}
```

### 4.3 错误行为（状态码 × 场景 × 错误体格式）

| 状态码 | 场景 | 错误体格式 | 口径 |
|---|---|---|---|
| 401 | 无/错 key | `{"code":30014,"data":null,"message":"Token is invalid."}` | **实测**（双域 2026-10-28 同体；OpenAPI 标注为字符串「Invalid token」，与实测不符，以实测为准） |
| 400 | 参数不合法（如缺字段、model 不存在 code=20012） | `{"code":<int>,"message":<string>,"data":<string|null>}` | 文档级（FAQ + OpenAPI BadRquestData） |
| 403 | 模型需实名认证等权限不足 | 同上三字段体 | 文档级（FAQ） |
| 404 | 路径不存在 | OpenAPI 标注字符串「404 page not found」 | 文档级（端点本身存在，2026-10-28 实测未触发 404） |
| 429 | 触发限速（RPM/TPM 等） | `{"message":"Request was rejected due to rate limiting. ... Details:TPM limit reached.","data":...}`（message 指明具体指标） | 文档级（OpenAPI RateLimitData + 限速页 §3.1） |
| 503 | 模型服务过载 | `{"code":50505,"message":"Model service overloaded. Please try again later.","data":...}` | 文档级（OpenAPI OverloadedtData） |
| 504 | 超时 | OpenAPI 标注为 string（未给样例） | 文档级 |

错误体解析建议（供 #5）：统一按 `{code:int|null, message:string, data:any}` 三字段 JSON 解析，`message` 兜底展示；401 已有实测锚点，其余状态码体结构待有 key 后复核（疑点 3）。

### 4.4 Q5 范式适配结论

**可以套用，客户端形态 = 独立 client，而非 openai SDK 复用。**
- 端点为 Cohere 风格独立形态，OpenAI 兼容层不含 rerank（F8），openai SDK 无对应方法。
- 但项目 embedding 客户端本就是裸 `httpx.Client` POST（core-modules.md:24-26），不依赖 openai SDK——rerank 照搬该范式建 `RerankClient`（POST `{base_url}/rerank` + Bearer）零范式冲突。
- `.env` 换供方：`rerank_api_key` / `rerank_base_url` / `rerank_model` / `rerank_timeout_seconds` 四件套即可表达，双域 base_url 已实测可换（F1）。
- 单一错误出口：建 `RerankError` 镜像 `EmbeddingError`（core-modules.md:27），按 §4.3 三字段体解析。
- 差异点：rerank 无批量切批概念（一次请求即一批候选），无 `dimensions` 类参数，比 embedding 客户端更简单。

## 5. 可选方案对比

子题内单供方（SiliconFlow），按组大纲 §4「单候选可省」省略横向对比；供方间对比（vs 本地 Ollama 路线 / vs 智谱）归 #5 /plan-feature 读三份子题文档裁决。供方内档位差异已并入 F7：免费档 = bge-reranker-v2-m3，付费档 = Qwen3-Reranker 家族（0.6B ¥0.07 起）+ Pro/bge（¥0.07）+ VL 多模态（¥0.7）。

## 6. 结论与建议（对 #5 的引用建议，不做选型裁决）

1. **契约已可满足 #5 spec 编写**：端点方法/路径、7 个请求字段、响应结构、401 错误体（实测锚点）、限速（RPM 2000 / TPM 500,000）均已落 §4。
2. **免费可用事实成立**：`BAAI/bge-reranker-v2-m3` 免费（2026-10-23 先例 + 2026-10-28 复证），与 Q3 契约吻合；若 #5 选 SiliconFlow 免费档，model 默认值建议取它，且它恰是仅有的两个支持长文分块参数的模型之一（F9）。
3. **勿引用 OpenAPI model 枚举**作为取值清单（F3 滞后）；model 合法性以模型广场为准，代码侧将 model 做成配置项即可（错误时 400 code=20012 走单一错误出口）。
4. **客户端按 §4.4 建独立 RerankClient**，配置段参照 embedding 四件套命名（`rerank_*`），错误体按三字段 JSON 解析，401 语义 = key 未设置/无效。
5. **无 key 口径下 200 正常响应未实测**：§4.2 响应字段为文档级（OpenAPI schema 忠实转写）；top_n/return_documents 缺省值与 400/429/503 真实错误体留待注册后验证（§7 人工项 1）。
6. **已知风险随供方带入**：模型可上/下线（F10）、限速政策随时调整（F6）——建议 #5 在模块文档记为已知风险，与 embedding 节同口径。

## 7. 疑点与需人工协助清单

**疑点（无 key 口径下无法闭环，已如实标注）**：
1. `top_n` / `return_documents` 缺省值官方未文档化——不传时的实际行为未知，直接影响 #5 决定「是否必须显式传参」。
2. `netease-youdao/bce-reranker-base_v1` 在 API 字段描述中被引用，但 2026-10-28 定价页原始 HTML 0 命中——其现况（在架与否/定价）未证实。
3. 400/403/429/503/504 的真实错误体未实测（需有效 key 方能触发业务错误）；401 的 OpenAPI schema（字符串）与实测（JSON）不一致的原因未解。
4. `relevance_score` 取值范围/归一化口径未文档化（影响 #5 是否需做分数归一）。
5. `documents` 数量上限未见文档（embedding 有 batch ≤32 明文，rerank 无对应数字）。

**需人工协助项（条件触发，仿 research.embedding-free-api.md:151 先例）**：

- **1.（条件触发：#5 选型倾向 SiliconFlow 时）注册 SiliconFlow 并用 key 完整实测 rerank 契约**——同时了结疑点 1/3/4/5
  - AI 为何做不了：需用户手机号注册与账号操作，组大纲 §5 与用户拍板口径禁止本研究实际注册/使用真实 key。
  - 已备好的现场：端点契约（§4）与无 key 401 实测锚点已就绪；注册入口 https://cloud.siliconflow.cn；实测命令已在 §8 附录（将 `<key>` 换成真实 key 即可）。
  - 编号步骤：① 注册建 key（不实名先试）；② 跑 §8 附录命令 A（最小合法请求），记录 200 响应全文；③ 不传 `top_n`/`return_documents` 各跑一次，对比 results 长度与 document 字段有无，确认缺省行为；④ 跑命令 B（空 documents 数组）观察 400 错误体；⑤ 短时间连发 3 次（TPM 500k 内不会触发，仅确认）后记录 tokens 计费口径。
  - 通过/失败判定：通过 = 取得 200 响应（对照 §4.2 字段表核对 index/relevance_score/tokens）并确认 top_n/return_documents 缺省行为；失败 = 403 提示实名（则免费 rerank 档需实名，降级记录并回填疑点）。
  - 预计耗时：≈8 分钟。

## 8. 取证命令附录（可复现）

日期均为 2026-10-28，原始输出摘要逐字引用：

- `curl -sSL -m 20 "https://docs.siliconflow.com/cn/api-reference/rerank/create-rerank.md"` → HTTP 200（7278 字节）：完整 OpenAPI（请求 7 字段/响应 schema/6 种错误 schema/枚举三档 Qwen3-Reranker）。
- `curl -sSL -m 20 "https://docs.siliconflow.com/cn/api-reference/"` → HTTP 200（346281 字节）：索引页命中唯一 rerank 页 `rerank/create-rerank`。
- `curl -sSL -m 20 "https://docs.siliconflow.com/cn/faqs/error-code.md"` → HTTP 200：三字段错误体 `{"code":20012,"message":"Model does not exist. Please check it carefully.","data":null}` + 400/401/403/429/503/504/500 语义表。
- `curl -sSL -m 20 "https://docs.siliconflow.com/rate-limits/rate-limit-and-upgradation.md"` → HTTP 200：§1.4 表「重排序模型 (Reranker) | RPM、TPM | RPM:2000 TPM:500000」；账户级、每模型分设、免费模型固定值、政策可调。
- `curl -sSL -m 20 "https://docs.siliconflow.com/llms.txt"` → HTTP 200：全站 rerank 相关页仅 create-rerank（EN/CN 各一条），无其他 rerank 页。
- **无 key 实测（错误契约素材，逐字）**：
  ```
  curl -sS -m 12 -X POST https://api.siliconflow.cn/v1/rerank \
    -H "Content-Type: application/json" \
    -d '{"model":"BAAI/bge-reranker-v2-m3","query":"probe","documents":["probe"]}'
  → HTTP 401  {"code":30014,"data":null,"message":"Token is invalid."}

  # 同命令换 https://api.siliconflow.com/v1/rerank（国际站对照）
  → HTTP 401  {"code":30014,"data":null,"message":"Token is invalid."}
  ```
- 定价直读：`curl -sSL -m 25 "https://siliconflow.cn/pricing"` → HTTP 200（829916 字节）：渲染表格含 `BAAI/bge-reranker-v2-m3 免费`、`Pro/BAAI/bge-reranker-v2-m3 ¥0.07`；页内嵌数据块含 Qwen3-Reranker-0.6B price=0.07 / -4B price=0.14 / -8B price=0.28（均 ¥/M prompt tokens，needAuth:false，contextLen 32768，subType reranker）、Qwen/Qwen3-VL-Reranker-8B price=0.7；`bce-reranker` 0 命中。
- Cohere 对照（Q5 定性用）：`curl -sSL -m 15 "https://docs.cohere.com/reference/rerank"` → HTTP 200：SDK 示例 `co.rerank(model, query, documents, top_n)`、200 响应 `{"results":[{"index":2,"relevance_score":...`——与 SiliconFlow rerank 同构。（另 `docs.cohere.com/docs/rerank-guide` → 404，未使用。）
- HTML 版核对：`curl -sSL "https://docs.siliconflow.com/cn/api-reference/rerank/create-rerank"`（HTML 269856 字节）：`top_n`/`return_documents` 无 `default` 键；导航仅「创建对话请求（OpenAI）」带兼容标注，rerank 条目无。
