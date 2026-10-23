# research.embedding-free-api.md · 子题 2：免费 API 路线普查与多维度评估

> 建立：2026-10-23（/plan-research 组级研究 embedding-zero-cost，子题 2/4，第 1 波）
> 方法论：~/.zcode/commands/research-doc.md；组大纲：research.embedding-zero-cost.outline.md §3（查阅位置）/§4（结构）/§5（硬约束）
> 外部事实核对日期：除特别注明外均为 **2026-10-23**（本会话 WebFetch/curl 实抓）；禁用无日期二手转载——本文所有外部值均注明当日直接抓取的官方页面
> 边界：只做条款级调查，不实际注册、不实测调用（组大纲 §5）；不改代码、不改规格

## 1. 问题定义

当前（2026-10）真正零成本（模型级免费或免费额度，不新增付费）的 embedding API 供给有哪些？各自的免费额度/限速/注册门槛/OpenAI 兼容性/中文效果/维度选项/长期可用风险如何？其中确认现拍板供方智谱 embedding-3 有无免费额度。

## 2. 现状（项目内参照）

- 智谱已写进 spec 外部事实前提：端点 `POST https://open.bigmodel.cn/api/paas/v4/embeddings`、参数 `model/input/dimensions`、批量 ≤64、单条 ≤3072 tokens（docs/context/core-ingest.spec.md:19-25）
- 配置默认值：`embedding_base_url="https://open.bigmodel.cn/api/paas/v4"`、`embedding_model="embedding-3"`、`embedding_dimensions=1024`、`embedding_batch_size=32`（docs/context/core-ingest.spec.md:134-141）
- 已拍板决策点：D3 自写 OpenAI 兼容客户端「换供方只改 base_url，无 SDK 锁定」（docs/context/core-ingest.spec.md:335）、D4 `embedding_dimensions=1024`（docs/context/core-ingest.spec.md:336）
- 代码现状：embedding 模块未实施（spec 已拍板待 /grill-spec），无既有 embedding 代码约束本研究

换供方兼容成本以上述三处为对照基准（见 §4/§5）。

## 3. 关键发现（逐条附来源与核对日期）

### 3.1 智谱 BigModel：embedding-3 **无免费额度**，纯付费

- 定价：向量模型 Embedding-3（上下文 8K）单价 **0.5 元/百万 Tokens**，Batch API **0.25 元**；Embedding-2 同价。定价文档全文无「赠送/新人/免费额度/资源包」字样（关键词检索 0 命中；文档中「免费」仅出现在文本模型的缓存存储列「限时免费」与 GLM-4.7-Flash 行）——来源 https://docs.bigmodel.cn/cn/guide/start/pricing.md，2026-10-23 实抓
- 模型页：`embedding-3` 维度可选 256/512/1024/2048（默认 2048）、单条 ≤3072 tokens、批量 ≤64、并发限流按账户等级 V0=50→V3=500；页面只列 0.5 元/M 价目，无免费额度——来源 https://docs.bigmodel.cn/cn/guide/models/embedding/embedding-3，2026-10-23 抓取
- 官方定价页 open.bigmodel.cn/pricing 为 JS 壳页（抓取仅 5.9KB 无正文），curl 同样取不到表格——以 docs 站定价文档为准
- **结论（对大纲问题）：智谱 embedding-3 无免费额度；按组大纲 §5 仅作为付费对照基准保留在矩阵**

### 3.2 SiliconFlow（硅基流动）：**模型级免费**，本项目最强免费候选

- 免费模型（定价页表格原样渲染）：`BAAI/bge-m3` **免费**、`BAAI/bge-large-zh-v1.5` **免费**、`BAAI/bge-large-en-v1.5` **免费**（另 reranker `BAAI/bge-reranker-v2-m3` 免费）；付费对照：`Pro/BAAI/bge-m3` ¥0.07/M、`Qwen/Qwen3-Embedding-0.6B` ¥0.07/M、`Qwen/Qwen3-Embedding-4B` ¥0.14/M、`Qwen/Qwen3-Embedding-8B` ¥0.28/M——来源 https://siliconflow.cn/pricing（服务端渲染表格直读），2026-10-23
- embeddings API 形态（OpenAI 兼容）：`POST /embeddings`（Bearer；国际站 server=`https://api.siliconflow.com/v1`，国内平台 `api.siliconflow.cn`——2026-10-23 无 key 实测 `https://api.siliconflow.cn/v1/models` 返回 401，端点存活）；批量数组 **≤32 条**；单条 token 上限：bge-large-zh/en-v1.5 与 bce-embedding-base_v1 = 512、**bge-m3 = 8192**、Qwen3-Embedding 系 = 32768；`encoding_format` float/base64；**`dimensions` 参数仅 Qwen3 系支持**（0.6B: 64–1024，4B: 64–2048，8B: 64–4096），bge 系固定维度——来源 https://docs.siliconflow.com/cn/api-reference/embeddings/create-embeddings.md，2026-10-23
- 限速：官方 Rate Limits 页明示向量模型指标 **RPM 2000–10000、TPM 500,000–10,000,000**；「当前免费模型 Rate Limits 指标是固定值，收费模型根据账户用量级别有不同的指标」；账号级 L0–L5 表（L0 RPM=1000/TPM=40,000 为 chat 表值）；限速为**账户级**且每模型单独计——来源 https://docs.siliconflow.com/rate-limits/rate-limit-and-upgradation.md，2026-10-23。定价页内嵌的 Qwen3-Embedding 系分档数据（L0 RPM 2000 / TPM 1,000,000 → L5 RPM 10000 / TPM 10,000,000）与该区间一致，2026-10-23 直读
- 注册门槛：需注册用户（用户协议 §5.1–5.2，第三方账户注册）；**部分模型需实名认证**（FAQ 错误码页：403「权限不够，最常见的原因是该模型需要实名认证」）；定价页数据中 bge-m3/Qwen3-Embedding 均 `needAuth:false`。免费 bge 系是否需实名未见明文——见 §6 疑点——来源 https://docs.siliconflow.com/cn/faqs/error-code.md、https://docs.siliconflow.com/cn/legals/terms-of-service.md，2026-10-23
- 长期可用风险（官方自述）：embeddings API 文档 model 字段说明原文「we will make periodic changes to the models provided by this service, including but not limited to **model on/offlining**」；限速页「随流量和负载变化，策略可能会不定时调整，SiliconFlow 保留解释权」——免费模型可被下线，无承诺期。2026-10-23 抓取
- bge-m3 模型事实：MIT 许可、1024 维、8192 tokens、100+ 语言（多语/多粒度/多功能）；检索建议混合检索+rerank——来源 BAAI/bge-m3 模型卡（ModelScope 镜像 https://www.modelscope.cn/models/BAAI/bge-m3.md，卡面 last_updated 2024-09-14），2026-10-23 抓取。中文效果证据：MIRACL/MKQA 评测自称多语 SOTA（2024 论文口径，arXiv:2402.03216）；**未在页面给出 C-MTEB 总分**。bge-large-zh-v1.5：MIT、BERT 型、上下文 512——来源 https://www.modelscope.cn/models/BAAI/bge-large-zh-v1.5.md（last_updated 2024-09-13），2026-10-23

### 3.3 Cloudflare Workers AI：**每日免费额度**（Neurons 制）

- 免费额度：**10,000 Neurons/天**，Workers Free 与 Paid 计划同样享有；超出后 Free 计划直接停用（不扣费），Paid 按 $0.011/千 Neurons 计费——来源 https://developers.cloudflare.com/workers-ai/platform/pricing/（index.md 实抓），2026-10-23
- embedding 模型定价：`@cf/baai/bge-m3` 1,075 Neurons/百万输入 tokens（$0.012/M）、`@cf/qwen/qwen3-embedding-0.6b` 1,075 Neurons/M（$0.012/M）；bge-small/base/large-en-v1.5 与 plamo-embedding-1b 亦有列——来源同上定价页模型表，2026-10-23。**折算：10,000 Neurons/天 ÷ 1,075 ≈ 9.3M 输入 tokens/天**（本会话换算，非官方数字）
- OpenAI 兼容：官方明示支持 `/v1/embeddings`，`baseURL = https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1`，可直接换 OpenAI SDK baseURL（页面 dateModified 2026-09-18）——来源 https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/，2026-10-23
- 限速：Text Embeddings 任务类 **3000 requests/min**（`@cf/baai/bge-large-en-v1.5` 为 1500）；页面 last updated Sep 17, 2026——来源 https://developers.cloudflare.com/workers-ai/platform/limits/index.md，2026-10-23
- 模型页：`@cf/baai/bge-m3` 标注 Context Window **60,000 tokens**、$0.0118/M；`@cf/qwen/qwen3-embedding-0.6b` 标注 Context Window **8,192 tokens**、$0.0118/M；两页均**未标注向量维度**，REST 示例请求体无 dimensions 参数——来源两模型页 index.md，2026-10-23。bge-m3 原生 1024 维见 §3.2 模型卡；CF 页 60,000 tokens 与原生 8192 矛盾——见 §6 疑点
- 注册门槛：Cloudflare 账号（邮箱注册），免费计划即可用 Workers AI（定价页原文「Workers AI is included in both the Free and Paid Workers plans」）。2026-10-23

### 3.4 Voyage AI：**一次性大额免费额度**（200M tokens/账户）

- 免费额度（定价页，页面更新时间戳 2026-09-29）：`voyage-4-large`/`voyage-4`/`voyage-4-lite`/`voyage-context-4`/`voyage-code-3` 各 **200M tokens/账户**；`voyage-multilingual-2` 等 50M tokens；多模态 200M text tokens；旧模型无免费；**免费额度不适用于 Batch API**——来源 https://docs.voyageai.com/docs/pricing，2026-10-23
- 限速：Tier 1 = **2000 RPM / 8M TPM**，且表格中 Tier 1 资格条件为「**Payment method added**（已添加支付方式）」；Tier 2（≥$100 已付）2 倍、Tier 3（≥$1000）3 倍——来源 https://docs.voyageai.com/docs/rate-limits，2026-10-23。**免费调用本身是否必须先绑卡，定价页未写明**——见 §6 疑点
- 端点：`https://api.voyageai.com/v1/embeddings`（Bearer），请求参数 `model/input/input_type(query|document)/truncation/output_dimension/output_dtype`；批量 ≤1000 条且总量 ≤1M tokens（voyage-4-lite）/320K（voyage-4）/120K（voyage-4-large）——来源 https://docs.voyageai.com/docs/embeddings-api（reference/embeddings-api.md 同页），2026-10-23
- 维度选项（MRL）：voyage-4-large/voyage-4/voyage-4-lite/voyage-3-large/voyage-3.5/voyage-3.5-lite/voyage-code-3 支持 output_dimension = **2048/1024（默认）/512/256**；量化 output_dtype = float/int8/uint8/binary/ubinary——来源同上，2026-10-23
- 中文/多语效果：voyage-4 系官方描述「general-purpose and **multilingual** retrieval quality」（blog 2026-01-15）；上下文 32K——来源 https://docs.voyageai.com/docs/embeddings.md，2026-10-23。**官方未公布 C-MTEB 分数**，中文效果无直接证据——记疑点
- 付费价（免费用尽后）：voyage-4 $0.06/M、voyage-4-lite $0.02/M、voyage-4-large/context-4 $0.12/M——来源 pricing 页，2026-10-23
- 端点连通性：`https://api.voyageai.com/v1/embeddings` 无认证 GET 实测返回 405（端点存在、要求 POST），本环境可直连，2026-10-23 curl 实测

### 3.5 Cohere：免费 trial key，**限 1,000 次/月 + 禁商用**

- Trial key 注册即自动发放、调用免费；**每月上限 1,000 次 API 调用**；Embed 端点 trial 限速 **2,000 inputs/min**（与生产同）；官方明示 trial key「**rate limited and are not permitted to be used for production or commercial purposes**」——来源 https://docs.cohere.com/docs/rate-limits、https://cohere.com/pricing，2026-10-23
- 模型与维度：当前主力 `embed-v5.0-pro`，多语 100+ 语言（官方列明含 Chinese）；MRL 维度 **[256,512,768,1024,1536,2048]**；量化 embedding_types float/int8/uint8/binary/ubinary；`input_type=search_query/search_document` 前缀机制——来源 https://docs.cohere.com/docs/embeddings，2026-10-23
- 端点形态：原生 `/v2/embed`（SDK cohere.ClientV2），**非 OpenAI 兼容**；OpenAI 兼容层文档页（docs.cohere.com/docs/openai-compatibility）现返回 404，兼容端点现状未能核实——见 §6
- 端点连通性：`https://api.cohere.com/v2/models` 无认证实测 403（可达、需 key），2026-10-23 curl

### 3.6 阿里云百炼（DashScope）：**90 天一次性免费额度**（非持续免费）

- 向量模型规格（北京地域表格）：`text-embedding-v4`（官方注明属 Qwen3-Embedding 系列）维度 **2048/1536/1024（默认）/768/512/256/128/64**、批次 10 条、单批 ≤33,000 tokens、单价 0.0005 元/千 tokens（=0.5 元/M）、Batch 0.00025 元/千（=0.25 元/M）、**免费额度 100 万 tokens，有效期自开通百炼/模型发布/申请通过之日起 90 天（以较晚者为准）**、100+ 语种；`qwen3.7-text-embedding` 维度 2560/2048/1536/1024（默认）/768/512/256、批次 20、单批 128,000 tokens、0.0005 元/千、免费 100 万 tokens/90 天、201 语种；`qwen3.7-text-embedding-flash` 0.000125 元/千、免费 100 万/90 天；**新加坡地域无免费额度**——来源 https://help.aliyun.com/zh/model-studio/embedding，2026-10-23 实抓
- OpenAI 兼容：官方给出 OpenAI SDK 调用形态，base_url 为**含业务空间 ID 的地域域名** `https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1` + `/embeddings`（curl 示例 Bearer 认证）——来源同上，2026-10-23。注意：与 spec 现拍板的「纯 base_url 直换」形态不同，多出 WorkspaceId 前缀（兼容成本，见 §4）
- 100 万 tokens 对个人知识库：按 spec 现拍板 800 字符/块 ≈ 中文 500~800 tokens/块估算，约可嵌 1,250~2,000 块——量级为「一次性试用量」，用尽后转 0.5 元/M 付费。折算为本会话分析（非官方口径）

### 3.7 ModelScope（魔搭）API-Inference：**当前无 embedding 模型供给**

- 实测（2026-10-23，本会话 curl）：匿名 `GET https://api-inference.modelscope.cn/v1/models` 返回 200 与 OpenAI 形态 `{"object":"list","data":[...]}`，共 **37 个模型**，全部为 LLM/VLM/图像编辑类（DeepSeek/Qwen3.5/InternVL/ERNIE 等），**无任何 embedding 模型**（关键词 mbed/bge/gte 均 0 命中）
- 官方文档页（docs/model-service/API-Inference/intro）为 SPA 渲染，WebFetch 与 curl 均取不到正文，「是否免费/认证门槛/限流」条款**未能核实**——见 §6
- 结论：即使条款免费，当前无 embedding 供给，**判为不可用于本项目 embedding**

### 3.8 其他候选

- Mixedbread：Starter 免费计划 $5 一次性 credits、无需绑卡；页面已转向 search 平台定价（LLM/search 计费为主，embedding 单价未在可见表格标明）——来源 https://www.mixedbread.com/pricing，2026-10-23。非持续免费，仅列存档
- NVIDIA NIM（build.nvidia.com）：页面可达但 FAQ/credits 页均为 JS 渲染，免费额度数字**未能核实**；检索类模型页仅列 nemotron-embed 系名称，无额度/限速数据。2026-10-23 WebFetch 实抓（正文缺失）——记疑点
- **以下官方站本环境网络层不可达**（curl 与 WebFetch 均 Connect Timeout/无法建连，2026-10-23 实测）：`ai.google.dev`（Gemini API 免费层）、`jina.ai`（Jina 免费额度）、`docs.mistral.ai`/`help.mistral.ai`（Mistral Experiment 免费档）、`huggingface.co`（Inference Providers 免费额度）。按组大纲 §5「代理地址未登记，列入疑点问用户，不自行猜测端口」——**以上四家免费额度现状未核实，本文不给任何未经当期核实的数字**，见 §6

### 3.9 中文效果证据汇总（榜单名称/版本与检索日期注明）

| 供方/模型 | 证据 | 出处与日期 |
|---|---|---|
| BAAI/bge-m3 | MIRACL/MKQA 多语检索 SOTA（2024 论文口径）；官方页无 C-MTEB 总分 | bge-m3 模型卡（2024-09-14 版，2026-10-23 抓取） |
| Qwen/Qwen3-Embedding-0.6B | C-MTEB Mean(Task) **66.33**（Retr. 71.03）；4B=72.27、8B=73.84；MTEB Multilingual 8B 70.58（截至 2025-06-05 No.1）；MRL 32–1024 | Qwen3-Embedding-0.6B 模型卡（ModelScope，last_updated 2026-08-07，2026-10-23 抓取，C-MTEB 表随卡公布） |
| BAAI/bge-large-zh-v1.5 | C-MTEB 榜（2023-01 口径）中文 SOTA 自述；上下文 512 | 模型卡（2024-09-13 版，2026-10-23 抓取） |
| voyage-4 系 | 官方仅称 multilingual，无 C-MTEB | voyage embeddings 文档（2026-10-23 抓取） |
| embed-v5.0-pro（Cohere） | 官方称 100+ 语言含中文，无 C-MTEB | Cohere embeddings 文档（2026-10-23 抓取） |
| 智谱 embedding-3 | 官方页未给中文基准分 | docs.bigmodel.cn（2026-10-23 抓取） |

注：Qwen3-Embedding-0.6B 在 SiliconFlow 为**付费**（¥0.07/M），其 C-MTEB 证据服务于「若选付费档或 CF 免费档 qwen3-embedding-0.6b」的对照。

## 4. 可选方案对比（候选矩阵）

统一列（组大纲 §4）：候选 ×（额度 / 易用 / OpenAI 兼容 / 中文效果 / 接入可行性 / 许可证 / 限速风险）。所有外部值为 2026-10-23 核对，来源见 §3 对应条目。

| 候选 | 额度（2026-10-23） | 易用 | OpenAI 兼容 | 中文效果 | 接入可行性（对照 spec） | 许可证/条款 | 限速风险 |
|---|---|---|---|---|---|---|---|
| **SiliconFlow `BAAI/bge-m3`** | **模型级免费，无上限字样** | 中：注册→建 key→换 base_url 即可 | ✅ `/v1/embeddings` 标准 Bearer；batch ≤32、input ≤8192 tok；**无 dimensions 参数（固定 1024）** | 强（多语 SOTA 自述+社区公认中文强；无当期 C-MTEB 总分） | 高：改 base_url+model 即用；spec `embedding_batch_size=32` 恰合其上限（core-ingest.spec.md:137）；dimensions 参数须置 None（spec 代码已支持 None，core-ingest.spec.md:178-182,200） | 模型 MIT；平台条款：模型可上/下线、限速政策随时调（停服风险自认） | 低-中：embedding 类 RPM 2000–10000 / TPM 0.5M–10M，个人库足够；免费档固定值 |
| SiliconFlow `Qwen3-Embedding-0.6B`（付费对照） | ¥0.07/M | 同上 | ✅ dimensions 可选 64–1024（MRL） | 强：C-MTEB 66.33（2026-08 卡） | 高（同上） | 模型 Apache-2.0（模型卡） | 同上，L0 TPM 1M（定价页内嵌档位） |
| **Cloudflare Workers AI `@cf/baai/bge-m3`** | **10,000 Neurons/天 ≈ 9.3M tokens/天** | 中：需 Cloudflare 账号+account_id 入配置 | ✅ 官方 `/v1/embeddings`，baseURL 换用（2026-09-18 文档）；请求体为 `{"text":[...]}` 经兼容层转 OpenAI 形态；**dimensions 支持未文档化** | 同 bge-m3（同底模） | 中：兼容层 URL 含 account_id；维度/截断行为与 CF 页 60,000 tokens 标注待实测 | 免费计划可用；模型底座 MIT（BAAI） | 低：任务类 3000 RPM；**日 10k Neurons 硬顶**（超量 Free 计划即停） |
| Cloudflare `@cf/qwen/qwen3-embedding-0.6b` | 同上额度池 | 同上 | ✅（同上） | 强（Qwen3 系 C-MTEB 证据） | 中（同上）；维度选择（MRL 32–1024 原生）未在 CF 文档化 | Apache-2.0 底座 | 同上 |
| **Voyage `voyage-4` / `voyage-4-lite`** | **200M tokens/账户（一次性）** | 中 | ⚠️ 端点形似 OpenAI（`/v1/embeddings`+Bearer）但参数名不同（`input_type`/`output_dimension`/`truncation`），spec 自写客户端需适配字段 | 官方称 multilingual，无 C-MTEB | 中：字段适配 + 是否需绑卡未明 | 免费额度不适用 Batch API；Tier1 限速需绑卡 | 低（2000 RPM/8M TPM）但**资格门槛含绑卡** |
| Cohere `embed-v5.0-pro`（trial） | 1,000 calls/月 | 中 | ❌ 原生 `/v2/embed`；兼容层现状 404 未核实 | 官方称 100+ 语言含中文 | 低：需改请求/响应结构，且**禁生产/商用** | trial 条款禁商用（个人非商用勉强可，风险自担） | 中：1000 calls/月对批量重嵌入场景偏紧 |
| 阿里云百炼 `text-embedding-v4` | 100 万 tokens，**90 天过期** | 中：需阿里云实名+开通百炼 | ✅ 形态兼容但 base_url 需含 `{WorkspaceId}` 前缀 | 强（Qwen3-Embedding 系） | 中：URL 结构与 spec「纯 base_url」形态不同；batch=10（spec 32 需调小） | 阿里云服务条款；90 天后 0.5 元/M | 未核实（本次未抓限流页） |
| 智谱 `embedding-3`（付费对照基准） | **无免费额度**（0.5 元/M，Batch 0.25） | 高（现状默认） | ✅ spec 已按其形态设计（core-ingest.spec.md:19-25） | 官方未给基准分 | 零改动（现状） | 商用服务 | 低：并发 50–500 按等级 |
| ModelScope API-Inference | 条款未能核实 | — | ✅ `/v1/` OpenAI 形态 | — | **不可行：模型列表无 embedding**（2026-10-23 实测 37 个模型 0 个 embedding） | — | — |
| Mixedbread | $5 一次性 credits | — | — | — | 非持续免费，弃 | — | — |
| Gemini API / Jina / Mistral / HF Inference / NVIDIA NIM | **未能核实**（官方站本环境不可达或正文取不到） | — | — | — | — | — | — |

## 5. 结论与建议

1. **「真正零成本」的 embedding API 2026-10 只有两条可用路线**：① SiliconFlow 模型级免费（bge-m3/bge-large-zh/en-v1.5）；② Cloudflare Workers AI 每日 10,000 Neurons 免费额度。其余均为一次性额度（Voyage 200M/账户、DashScope 100 万 tokens/90 天、Mixedbread $5）或受限试用（Cohere 1000 次/月且禁商用）。
2. **免费路线首选建议：SiliconFlow `BAAI/bge-m3`**。理由：模型级免费无日额度焦虑；OpenAI 兼容 `/embeddings` 直换 base_url（与 spec D3 拍板一致，core-ingest.spec.md:335）；固定 1024 维恰等于 spec D4（core-ingest.spec.md:336），**对 Qdrant collection 设计零冲击、无换维度重建风险**；8192 token 上下文远超 spec 分块 800 字符（core-ingest.spec.md:139）；MIT 模型许可；中文效果证据在候选免费档中最充分。主要风险：平台自认模型可下线、免费档政策可随时调整——需在 spec/模块文档记「供方可下线」为已知风险，且 embedding_dimensions 已由配置承载（换模型时配置驱动，不改代码）。
3. **备选：Cloudflare Workers AI（bge-m3 或 qwen3-embedding-0.6b）**。优点：日额度 ≈9.3M tokens 对个人库绰绰有余、官方 OpenAI 兼容层、Cloudflare 账号注册门槛低。顾虑：免费日额度硬顶、dimensions/截断行为文档缺失（§6 疑点）、`baseURL` 含 account_id 属配置可行。适合作为 SiliconFlow 被限流/下线时的第二免费供方。
4. **一次性大额度（Voyage 200M）建议只作观察项**：额度最大但「是否需绑卡」未明、参数名与 OpenAI 形态有差异、官方无中文基准分；除非用户愿意注册实测（§6 人工项），暂不推荐直接接入。
5. **不推荐**：Cohere trial（月 1000 次 + 禁商用条款，双重不适配）；DashScope（90 天过期后即付费，量级仅够试用）；ModelScope（无 embedding 供给，实测排除）。
6. **对 spec 的影响面（供综合子题裁决，本研究不改规格）**：若综合选型切换 SiliconFlow 免费档——D3 形态**不用动**（同 OpenAI 兼容 + dimensions 可空）；D4 默认维度 1024 **不用动**（bge-m3 固定 1024）；需动的是配置默认值 `embedding_base_url`/`embedding_model`（core-ingest.spec.md:134-135）与 §0 外部事实前提的批量上限口径（64→32，恰与 spec `embedding_batch_size=32` 默认一致，core-ingest.spec.md:137）；智谱保留为付费对照不入矩阵主列。若维持智谱，则一切不动，仅接受 0.5 元/M。
7. **与子题 3 的衔接**：免费候选全部 1024 维（bge-m3）或含 1024 默认（qwen3 系 MRL 上限 1024/ Voyage 默认 1024），spec D4 的 1024 是各家交集值——维度层面免费 API 路线不构成对 #4 Qdrant 决策的额外约束。

## 6. 疑点与需人工协助清单

### 疑点（记录在案，不阻塞本研究结论）

1. **四个供方官方站本环境不可达**：ai.google.dev / jina.ai / docs.mistral.ai / huggingface.co——curl 与 WebFetch 均 Connect Timeout（2026-10-23 实测，`curl -m 15..25` 返回 000）。其免费额度现状**未核实**，本文未填任何数字。
2. **Cloudflare bge-m3 页 Context Window 标 60,000 tokens**，与 BAAI 原生 8192（模型卡）矛盾；CF 页亦未标注向量维度与 dimensions 参数支持。以哪边为准需注册实测。
3. **SiliconFlow 免费 bge 系是否需实名认证**：定价页 `needAuth:false`，但官方 FAQ 称部分模型 403 需实名；免费档是否触发未见明文。
4. **Voyage 免费额度是否需先绑卡**：定价页与限速页均未写明免费调用前置条件，仅 Tier1 限速资格含「Payment method added」。
5. **Cohere OpenAI 兼容层现状**：兼容文档页 404，兼容端点是否存在未能核实。
6. **NVIDIA NIM 免费额度数字**未能核实（页面 JS 渲染取不到正文）。
7. **ModelScope 免费条款**（是否免费/认证门槛）正文未能取得；但 embedding 供给缺失已由匿名模型列表实测坐实，该疑点不影响「不可用」结论。
8. bge-m3 的 C-MTEB 总分未见官方当期公布（模型卡仅 MIRACL/MKQA 多语证据，卡面 2024-09 版）；Qwen3 系有 C-MTEB 但在免费档不可得（SiliconFlow 付费；CF 未文档化维度）。

### 需人工协助项（按用户级 AGENTS.md 第 11/12 条准入与五要素）

- **1. 提供外网代理地址以核实四个不可达供方**（Gemini/Jina/Mistral/HuggingFace 免费额度现状）
  - AI 为何做不了：四站对本环境网络层不可达（2026-10-23 curl/WebFetch 双路实测 Connect Timeout），组大纲 §5 明示代理地址未登记、须问用户，不自行猜测端口。
  - 已备好的现场：四站官方定价/文档 URL 清单已列 §3.8；用户给出可用代理地址（形如 `http://127.0.0.1:PORT`）后，本会话即可用 `curl -x` 逐站抓取核实。
  - 编号步骤：① 用户提供代理地址；② AI 以 `curl -x <代理>` 重抓四站定价页；③ 逐条对照 §3 格式补记免费额度/RPM/维度并更新矩阵「未能核实」格。
  - 通过/失败判定：通过 = 每站取得含日期的官方免费额度数字并补入矩阵；失败 = 仍超时，则四站标记「外部环境不可达，维持未核实」。
  - 预计耗时：≤5 分钟（用户提供地址后）。
- **2.（条件触发）注册 Voyage 实测免费额度是否需绑卡**——仅当综合子题/用户决定采用 Voyage 路线时才需要
  - AI 为何做不了：需用户账号与支付方式操作，组大纲 §5 禁止实际注册。
  - 已备好的现场：定价页 https://docs.voyageai.com/docs/pricing（2026-09-29 更新版）与限速页已核读；注册入口 dashboard.voyageai.com。
  - 编号步骤：① 注册账号进入 dashboard；② 不绑卡直接建 API key；③ 用 key 调一次 `/v1/embeddings`（模型 voyage-4-lite）；④ 观察返回 200（免费无需绑卡）还是 401/403/需绑卡提示；⑤ 若通过，再记仪表盘显示的剩余免费 tokens。
  - 通过/失败判定：通过 = 不绑卡可调通且额度可见；失败 = 要求先添加支付方式（则该路线按「需绑卡」降级）。
  - 预计耗时：≈5 分钟。
- **3.（条件触发）注册 SiliconFlow 验证免费 bge-m3 免实名可用**——仅当综合选型确定切往该供方时需要
  - AI 为何做不了：需用户手机号/注册操作，组大纲 §5 禁止实际注册。
  - 已备好的现场：定价页（bge-m3 免费、needAuth:false）与 API 形态（`POST api.siliconflow.cn/v1/embeddings`、batch ≤32、8192 tokens/条）已核读，注册入口 cloud.siliconflow.cn。
  - 编号步骤：① 注册（手机号）建 key，不实名；② curl 调 `/v1/embeddings`（model=BAAI/bge-m3，input=一句中文）；③ 记录返回向量维度；④ 连调 33 条数组验证 batch=32 上限口径。
  - 通过/失败判定：通过 = 200 且维度=1024、33 条中 32 条成功；失败 = 403 实名提示（则免费档需实名，降级记录）。
  - 预计耗时：≈5 分钟。

> 说明：疑点 2（CF bge-m3 维度/上下文矛盾）可并入人工项 3 同法实测 Cloudflare（注册免费计划→调 bge-m3→读向量长度），如用户愿意可一次注册两家。

---

## 附：本研究运行过的取证命令与关键输出（摘要）

- `curl -sS -m 12 -o /dev/null -w "%{http_code}" <url>`：ai.google.dev/gemini-api/docs/rate-limits→000、jina.ai/embeddings/→000、docs.mistral.ai→000、huggingface.co→000（不可达）；docs.voyageai.com/docs/pricing→200、cohere.com/pricing→200、build.nvidia.com→200、docs.siliconflow.cn 404/307、help.aliyun.com/zh/model-studio/embedding→200
- `curl -sSL https://docs.siliconflow.com/rate-limits/rate-limit-and-upgradation.md`：向量模型 RPM 2000–10000 / TPM 500,000–10,000,000；免费模型固定限速
- `curl -sSL https://docs.siliconflow.com/cn/api-reference/embeddings/create-embeddings.md`：模型枚举/批量≤32/token 上限/dimensions 仅 Qwen3 系（0.6B:64–1024）
- `curl -sSL https://siliconflow.cn/pricing`（直读服务端渲染表格）：bge-m3/bge-large-zh-v1.5/bge-large-en-v1.5=免费；Pro bge-m3=¥0.07/M；Qwen3-Embedding-0.6B/4B/8B=¥0.07/0.14/0.28 per M（页内嵌 RSC 数据块解析）
- `curl -sSL https://docs.bigmodel.cn/cn/guide/start/pricing.md`：Embedding-3 0.5 元/M（Batch 0.25）；全文无赠送/免费额度字样（关键词 0 命中）
- `curl -sSL https://developers.cloudflare.com/workers-ai/platform/pricing/index.md`：10,000 Neurons/day 免费两计划同享；bge-m3/qwen3-embedding-0.6b=1,075 Neurons/M
- `curl -sSL https://developers.cloudflare.com/workers-ai/platform/limits/index.md`（last updated Sep 17, 2026）：Text Embeddings 3000 req/min
- `curl -sSL https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/index.md`（dateModified 2026-09-18）：`/v1/embeddings` 兼容层与 baseURL 形态
- `curl -sSL https://docs.voyageai.com/docs/pricing|rate-limits|embeddings.md`：200M 免费 tokens、Tier1=2000RPM/8M TPM（资格=已绑卡）、output_dimension 2048/1024/512/256
- `curl -sSL https://docs.cohere.com/docs/rate-limits|docs/embeddings`：trial 1,000 calls/月、Embed 2,000 inputs/min、embed-v5.0-pro MRL [256..2048]
- `curl -sSL https://help.aliyun.com/zh/model-studio/embedding`：text-embedding-v4 规格/价格/100 万 tokens 免费 90 天、兼容 base_url 含 WorkspaceId
- `curl https://api-inference.modelscope.cn/v1/models`：200，37 个模型 0 个 embedding
- WebFetch 实抓：docs.bigmodel.cn embedding-3 页（维度/批量/并发限流）、cohere.com/pricing（trial 免费但禁商用）、build.nvidia.com/explore/retrieval（模型名，无额度数据）
