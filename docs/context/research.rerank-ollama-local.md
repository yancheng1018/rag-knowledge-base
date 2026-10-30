# research.rerank-ollama-local.md · 子题 1：Ollama 本地路线（原生端点核查 + 本地替代方案）

> 组级研究大纲 research.rerank-provider.outline.md 子题 1（三题并行之一）
> 方法论：~/.zcode/commands/research-doc.md；消费方：roadmap#5（POST /api/search = Qdrant 检索 + rerank，roadmap.md:29）
> 外部事实核对日期一律 **2026-10-28**（本会话 curl 实抓，逐条标注）；本机实测同日执行
> 边界：本地 Ollama 只探测不拉起服务；TEI/vLLM/Xinference 一律文档级（不部署容器不 pull 镜像）；
> 仅「Ollama rerank 端点存在」分支才允许 pull ≤2GB 模型（本分支未触发，见 F3）。不改代码、不改规格。

## 1. 问题定义

Ollama 原生有无 rerank 端点（/api/rerank、/v1/rerank）；若无，本地可行替代（TEI / vLLM / Xinference）
的 rerank 端点契约与部署成本是什么，能否套用 embedding 已定的「.env 换供方 + 模块单一错误出口」范式。

## 2. 现状（相关代码/配置/先例在哪里）

- 项目**无任何 rerank 配置**：src/app/config.py:12-22 仅 embedding_*/chunk_*/qdrant_*/max_upload_bytes；
  .env.example 同（:3-11）。
- embedding 已定范式（rerank 的 Q5 参照系）：core-modules.md embedding 节——
  OpenAICompatibleEmbeddingClient 同步 httpx、`build_embedding_client()` 读 settings 装配
  （模块内唯一触碰全局配置处）、**EmbeddingError 是模块唯一失败出口**、换供方只改 .env 的
  base_url/model/api_key 客户端零改动。
- 先例（组内参照）：research.embedding-local-ollama.md:14-15——本机 RTX 3070 Ti 8G + 32G RAM、
  Ollama 0.40.8（2026-10-23 实测）；:16 研究期已装模型全部为聊天模型。
- v0.3.0 状态：#5 检索链路「已立项」未施工（roadmap.md:29），无既有 rerank 代码约束本研究。

## 3. 关键发现（每条附来源与核对日期，外部均为 2026-10-28 实抓）

**F1 Ollama 原生无任何 rerank 端点——三份官方文档交叉验证，0 命中**：
- `docs/api.md`（api.github.com 取 main 分支原文）：全部端点 = POST /api/generate、/api/chat、
  /api/create、/api/blobs/:digest、GET /api/tags、/api/show、/api/copy、/api/delete、/api/pull、
  /api/push、/api/embed、GET /api/ps、/api/embeddings、GET /api/version——`grep -i "rerank|re-rank"` **0 命中**。
- `docs/openapi.yaml`（同法）：16 条 path（/api/generate…/api/version、/api/usage、/api/balance、
  /v1/systemone）——grep rerank **0 命中**。
- OpenAI 兼容层：大纲指定的 `docs/openai.md` 在 main 分支已 404（contents API 返回 "Not Found"），
  **已迁名为 `docs/api/openai-compatibility.mdx`**；其端点清单 = /v1/chat/completions、
  /v1/completions、/v1/models、/v1/models/{model}、/v1/embeddings、/v1/audio/speech、
  /v1/audio/transcriptions、/v1/audio/translations、POST /v1/responses——**无 /v1/rerank**。

**F2 官方 issue/PR 佐证：rerank 功能请求近 2.5 年未实现，无任何已合并 rerank 代码**（api.github.com
search/issues，q=repo:ollama/ollama+rerank+in:title，total_count=20，2026-10-28）：
- **#3368 "Reranking models"：open，2024-03-27 创建至今未关闭，113 条评论**（state_reason=null）。
- PR #14172 "Add reranking support"：open（2026-02-09 创建，merged_at=null，最后更新 2026-06-17）——唯一存活的社区实现 PR，未合并。
- 其余全部关闭未合并：PR #7219（2024-10-16 开，2025-09-16 关）、PR #11328 "Add reranking in new
  engine (ollamarunner)"（2025-07-08 开，仍 open 未合并）、PR #11389（2025-10-11 关）、
  PR #16514（2026-06-05 开次日关）、#16077（2026-05-10 开当日关）、#6978（2024-12-02 关）。

**F3 本地端点实测（2026-10-28 服务在线补测，首轮探测时服务离线）：/api/rerank 与 /v1/rerank 均
404 路由不存在——F1 文档级结论获实测确认**。控制组 GET /api/version → 200 `{"version":"0.40.11"}`
（较 2026-10-23 先例 0.40.8 已升级，仍无 rerank）；POST /api/rerank、POST /v1/rerank 空 JSON 探测
均 → HTTP 404，响应体**纯文本 `404 page not found`**（路由缺失形态）。阳性对照 POST /api/embed
空 JSON → 同为 404 但响应体为 JSON `{"error":"model '' not found"}`（业务错误形态）——**Ollama 的
404 须靠响应体区分路由缺失（纯文本）与业务错误（JSON error）**。已装 11 个模型 = 8 embedding
（qwen3-embedding:0.6b、bge-m3、mxbai-embed-large 等，即 embedding 研究 2026-10-23 的 8 候选）+
3 chat（qwen3.5/qwen2.5 系），无任何 reranker 模型；pull 分支未触发（路由不存在）。命令与原始
输出见 §8。

**F4 TEI（HuggingFace Text Embeddings Inference）`POST /rerank`——源码级契约**（github.com/huggingface/
text-embeddings-inference，router/src/http/types.rs:243-274 与 router/src/http/server.rs:283-344，
api.github.com 2026-10-28）：请求字段 query/texts/truncate/truncation_direction/raw_scores/return_text；
响应 `RerankResponse(Vec<Rank>)`，Rank={index, text?(return_text=true 时), score:f32}，**按 score 降序**
（server.rs:443-444 排序代码）；错误为 424/429/422/400 + `{"error", "error_type"}` 体（详 §4.2）。
- 官方支持 reranker（README 支持模型表，同日抓取）：**仅 4 个示例模型**——BAAI/bge-reranker-large、
  BAAI/bge-reranker-base（XLM-RoBERTa）、Alibaba-NLP/gte-multilingual-reranker-base（GTE）、
  gte-reranker-modernbert-base（ModernBert）；**bge-reranker-v2-m3 不在官方清单**（同属 XLM-RoBERTa
  seq-classification，理论可跑，未实测）。
- 镜像与资源（README 镜像表 + GHCR manifest 实算，2026-10-28）：CPU x86_64 镜像 `cpu-1.9` amd64
  **≈228 MB**（239,313,275 字节）；`86-1.9`（Ampere 8.6 = 本机 RTX 3070 Ti 档）amd64 **≈2.93 GB**
  （3,144,661,800 字节）；另有 arm64/Turing/8.0/Ada/Hopper/Blackwell 分档镜像。单容器单模型，无平台组件。
- 模型权重启动时从 HF Hub 拉 `--model-id`；本机 huggingface.co 不可达（2026-10-23 先例，
  research.embedding-free-api.md:164），部署需 HF 镜像环境（未实测，记 §7）。
- 许可证（hf-mirror.com API，2026-10-28）：bge-reranker-base=**MIT**、bge-reranker-large=**MIT**。

**F5 vLLM：Cohere/Jina 风格 rerank 端点，与 SiliconFlow 同构度最高**（docs.vllm.ai
/en/latest/serving/online_serving/ 与 /en/latest/models/pooling_models/scoring/，2026-10-28 实抓，
scoring 页标注更新于 2026-10-22）：
- 官方明示：**`POST /rerank`、`/v1/rerank`、`/v2/rerank` 三路径同时在线**，「compatible with both
  Jina AI's rerank API interface and Cohere's rerank API interface」；适用于 score 模型
  （cross-encoder/bi-encoder/late-interaction）。另有 Score API（/score、/v1/score，query-document
  两两打分，非重排）。
- 请求字段（docs 参数表原文摘录 §4.3）：model（单模型服务可缺省）、query、documents 必填；
  **top_n 缺省 0 = documents 全量返回**，响应按相关性排序、`index` 标原位；文档级官方示例响应
  **恒含 document.text**（参数表中无 return_documents 字段——与 Cohere 官方契约的字段差异，记 §7）。
- 响应示例（docs 原样）：`{id:"rerank-…", model, usage:{total_tokens}, results:[{index,
  document:{text}, relevance_score}]}`——比 Cohere 官方多 id/usage 顶层字段。
- 错误行为：本次抓取的两页均无 rerank 错误码表——**未取证**（§4.3 如实标注）。
- 部署：官方 Docker 镜像 vllm/vllm-openai；**hub.docker.com 本机不可达**（curl exit 7，
  2026-10-28），镜像体积未核实；vLLM 为 LLM 推理引擎栈，部署量级显著重于 TEI（定性判断，供 #5 参考）。

**F6 Xinference：`POST /v1/rerank`，内置模型含 bge-reranker-v2-m3**（inference.readthedocs.io
/en/latest/models/model_abilities/rerank.html 与 models/builtin/index.html，2026-10-28 实抓）：
- 请求 `{"model": <MODEL_UID>, "query": ..., "documents": [...]}`（model UID 必填）；
  响应 `{"id", "results": [{"index", "relevance_score", "document": "<字符串>"}]}`——**document 为
  字符串而非嵌套对象**，与 vLLM/Cohere v2 的 `document:{text}` 结构不一致（供 #5 响应解析对齐注意）。
- 内置 rerank 模型 17 个，**含 BAAI/bge-reranker-v2-m3**（另有 bge-reranker-base/large、
  jina-reranker-v2/v3/v3.5、Qwen3-Reranker-0.6B/4B/8B 等）。
- 部署：`docker run … xprobe/xinference:latest xinference-local -H 0.0.0.0`（README:168）——平台级
  全家桶（先起 server 再 launch model，含 LLM/embedding/image/audio 全模型管理）；镜像体积未核实
  （hub.docker.com 不可达）。**三家最重**。

**F7 reranker 模型许可证**（hf-mirror.com API，2026-10-28）：BAAI/bge-reranker-v2-m3=**Apache-2.0**、
BAAI/bge-reranker-base=**MIT**、BAAI/bge-reranker-large=**MIT**。（bge-reranker-v2-m3 在
SiliconFlow 免费的定价事实已证，research.embedding-free-api.md:32，直接引用不重证。）

**F8 Q5 范式适配结论**：三家均**非 OpenAI 兼容**（OpenAI API 无 rerank 端点，openai SDK 亦无
rerank 方法）——`OpenAICompatibleEmbeddingClient`（core-modules.md embedding 节）**不可复用直连**；
但「.env 换供方 + 模块单一错误出口」范式**可套用**：rerank 独立 client + rerank_base_url /
rerank_model 配置项即可保持换供方零改码。风格分组：vLLM = Cohere v1/v2 兼容（最标准）；
Xinference = Cohere 近似（model UID 必填、document 为字符串）；TEI = 独立形态
（query/texts/score，无 model 字段——模型在启动参数指定）。

## 4. 端点契约表（供 #5 spec 直接引用）

标注口径：「实测」= 本机或对真实服务发出过请求；「源码级」= 仓库类型定义/路由代码直读；
「文档级」= 官方文档页直读。本子题全部结论**未经真实调用实测**（Ollama 离线、替代方案按边界不部署）。

### 4.1 Ollama 原生：**不存在 rerank 端点**（文档级，F1/F2/F3）

- POST /api/rerank、POST /v1/rerank 均不在 api.md / openapi.yaml / OpenAI 兼容层任何清单中；
  2026-10-28 本地实测（Ollama 0.40.11 在线）两者均返回 404 纯文本 `404 page not found`——路由
  缺失形态，与 /api/embed 业务错误的 JSON `{"error":...}` 404 可判别（F3）。#5 若引用 Ollama
  本地 rerank 路线 = 引用不存在的能力。

### 4.2 TEI `POST /rerank`（源码级：router/src/http/types.rs:243-274、server.rs:283-344，2026-10-28）

请求字段（无鉴权头，无 model 字段——模型由启动参数 `--model-id` 固定）：

| 字段 | 类型 | 必填 | 缺省语义 |
|---|---|---|---|
| query | string | ✅ | 待查查询 |
| texts | string[] | ✅ | 候选文档数组 |
| truncate | bool | 否 | false（不截断，超长报 tokenizer 错） |
| truncation_direction | string | 否 | "right" |
| raw_scores | bool | 否 | false（false=归一化分数，true=模型原始 logits） |
| return_text | bool | 否 | false（true 时响应含 text 字段） |

响应（`RerankResponse`，按 score 降序）：`[{"index": 0, "text": "…"(可选), "score": 0.99}]`

| 状态码 | 场景 | 错误体（ErrorResponse 格式） |
|---|---|---|
| 424 | 推理失败（含「喂给非 reranker 模型」） | `{"error": "Inference failed", "error_type": "backend"}` |
| 429 | 模型过载 | `{"error": "Model is overloaded", "error_type": "overloaded"}` |
| 422 | 分词错误（超长且未开 truncate） | `{"error": "Tokenization error", "error_type": "tokenizer"}` |
| 400 | texts 空数组 | `{"error": "Batch is empty", …}` |
| 404 | 路径/方法错 | 未在路由文档标注，未实测 |

### 4.3 vLLM `POST /v1/rerank`（≡ /rerank、/v2/rerank；文档级：docs.vllm.ai，2026-10-28）

请求字段（摘 #5 相关主字段；Bearer 鉴权可配，公开服务可无）：

| 字段 | 类型 | 必填 | 缺省语义 |
|---|---|---|---|
| model | string | 否 | 单模型服务可缺省 |
| query | string | ✅ | 待查查询 |
| documents | string[] | ✅ | 候选文档数组 |
| top_n | int | 否 | 0 = 返回全部 documents（=数组长度），按相关性降序 |
| truncate_prompt_tokens | int≥-1 | 否 | 无（不截断） |
| max_tokens_per_doc | int | 否 | 0 = 文档级不截断（docs 建议长文档用它而非 truncate_prompt_tokens） |
| return_documents | —— | —— | **参数表中不存在此字段**；响应示例恒含 document.text |
| （其余） | | | truncation_side / padding / request_id / priority / cache_salt / use_activation / instruction / chat_template_kwargs / user / mm_processor_kwargs（见 docs 参数表） |

响应（docs 示例 JSON 原样）：

```json
{"id": "rerank-fae51b2b664d4ed38f5969b612edff77",
 "model": "BAAI/bge-reranker-base",
 "usage": {"total_tokens": 56},
 "results": [{"index": 1, "document": {"text": "The capital of France is Paris."},
              "relevance_score": 0.99853515625}]}
```

错误行为：**未取证**（本次抓取页无 rerank 错误码表；#5 引用前需补）。

### 4.4 Xinference `POST /v1/rerank`（文档级：inference.readthedocs.io，2026-10-28）

| 字段 | 类型 | 必填 | 缺省语义 |
|---|---|---|---|
| model | string（MODEL_UID） | ✅ | 无——先 `launch` 模型拿到 UID 再调用 |
| query | string | ✅ | 待查查询 |
| documents | string[] | ✅ | 候选文档数组 |

响应（docs 示例原样）：`{"id": "…", "results": [{"index": 0, "relevance_score": 0.9999,
"document": "A man is eating food."}]}`——**document 为字符串**（区别于 vLLM 嵌套 `{text}`）。
错误行为：**未取证**（REST 错误码页未找到）。

### 4.5 Q5 范式适配（汇 F8）

- 三家都不能复用 OpenAICompatibleEmbeddingClient（无 OpenAI rerank 端点/SDK 方法）。
- `.env` 换供方范式可套：`rerank_base_url` + `rerank_model`（TEI 例外：model 无请求字段，
  需容器启动参数承载——base_url 换供方范式对 TEI 残缺）。
- 单一错误出口范式可套：仿 EmbeddingError（core-modules.md embedding 节）定义 RerankError 承接
  HTTP 非 200/传输/结构不符。
- Cohere 风格统一度：vLLM ≈ SiliconFlow（若 #5 免费路线选中 SiliconFlow，vLLM 本地路线的请求
  字段几乎同构，切供方成本最低——跨路线对比归 #5 裁决）> Xinference（document 字符串）>
  TEI（全独立字段名）。

## 5. 可选方案对比（本地 rerank 路线，均为文档级/源码级，未部署实测）

| 候选 | 端点与风格 | 模型供给 | 部署成本量级 | 许可证 | Q5 适配成本 |
|---|---|---|---|---|---|
| **TEI** | POST /rerank，独立形态（无 model 字段） | 官方清单 bge-reranker-base/large（MIT）+ gte 两个；v2-m3 未列入 | **最轻**：CPU 镜像 ≈228MB；GPU(8.6) ≈2.9GB；单容器单模型（GHCR manifest 实算，2026-10-28） | 镜像 Apache-2.0 系（HuggingFace 项目） | 中：字段名全不同（texts/score/return_text），但结构最简 |
| **vLLM** | POST /v1/rerank（+/rerank、/v2/rerank），Cohere v1/v2 兼容 | 任意 HF cross-encoder（含 bge-reranker-v2-m3） | 重：LLM 推理引擎栈；镜像体积未核实（hub.docker.com 本机不可达） | Apache-2.0（项目） | **最低**：与 SiliconFlow /v1/rerank 同构（F8） |
| **Xinference** | POST /v1/rerank，Cohere 近似（model UID 必填） | 内置 17 个含 bge-reranker-v2-m3 | **最重**：平台全家桶，先起 server 再 launch model；镜像体积未核实 | Apache-2.0（项目） | 中：响应 document 为字符串需特判 |

## 6. 结论与建议（对 #5 的引用建议；选型裁决归 #5 /plan-feature）

1. **Ollama 原生 rerank 路线不存在**：三份官方文档 0 命中（F1）+ 功能请求 #3368 开 2.5 年未实现、
   无任何已合并 rerank PR（F2）。#5 规格不得引用「Ollama rerank 端点」；本地 rerank 必须外挂服务。
2. **若 #5 需要本地 rerank，TEI 是本地路线最轻解**：CPU 镜像 228MB 量级即可跑 MIT 许可的
   bge-reranker-base/large；单容器、契约简单（§4.2）。前置条件两条：容器环境 + HF 模型下载
   （本机 huggingface.co 不可达，需镜像源，未实测——§7 疑点 5）。
3. **契约形态建议按 Cohere /v1/rerank 落**（若 #5 愿意为此绑定）：vLLM 官方兼容 + SiliconFlow
   （子题 2）同为该形态——本地 vLLM 与免费 API 两路线可共用请求契约，切供方只换 base_url。
   此为跨路线观察，是否成立需对照子题 2 契约表后由 #5 裁决。
4. **Xinference 不建议**：平台全家桶对个人库过重，且响应结构（document 字符串、model UID 必填）
   与主流形态有偏差。
5. **配置面影响**（供 #5 参考，本研究不改配置）：现有 embedding 范式直接可复制——
   `rerank_base_url` / `rerank_model` / `rerank_top_n` / `rerank_timeout_seconds` 等
   pydantic-settings 字段 + 独立 client + RerankError 单一错误出口；embedding_dimensions 类
   「强约束」在 rerank 侧不存在（响应只有 index+score，无维度问题）。

## 7. 疑点与需人工协助清单

### 疑点（记录在案，不阻塞结论）

1. **本地 404 形态（已闭环：2026-10-28 服务在线补测）**：POST /api/rerank、POST /v1/rerank 均
   404 纯文本 `404 page not found`（F3）；F1 文档级结论获实测确认，无遗留。
2. **bge-reranker-v2-m3 在 TEI 的可跑性未实测**：官方支持表只列 base/large + gte 两个（F4）；
   v2-m3 同为 XLM-RoBERTa seq-classification，理论可跑，若 #5 指定 v2-m3 走 TEI 需先部署验证。
3. **vLLM rerank 参数表无 return_documents、响应示例却恒含 document.text**：字段语义以
   2026-10-28 docs 快照为准（§4.3），版本演进可能变化；引用前建议对当期版本复核。
4. **vLLM / Xinference 的 rerank 错误行为未取证**（两方 docs 无错误码表，§4.3/§4.4 已标注）；
   hub.docker.com 本机不可达（curl exit 7，2026-10-28），两家镜像体积未核实。
5. **TEI 部署的前置未实测**：启动拉模型走 HF Hub，本机 huggingface.co 不可达（2026-10-23 先例）；
   是否可经 HF_ENDPOINT 指向 hf-mirror.com 完成下载未验证（部署时才可知）。

### 需人工协助项

**无。** 本子题按大纲边界全部文档级/源码级完成；本地探测因服务离线降级且已记疑点 1
（不属「AI 尝试后仍失败」——拉起服务被大纲明确禁止）。若 #5 裁决走本地 TEI 路线，
届时「Docker 起容器 + HF 镜像源配置」的实测再按实施阶段规格另行安排。

## 8. 取证命令附录（可复现，2026-10-28）

```bash
# 本地探测（首轮 2026-10-28 服务离线 curl exit 7；同日用户启动服务后补测，输出如下）
curl -sS -m 5 http://localhost:11434/api/version
# → HTTP 200 {"version":"0.40.11"}
curl -sS -m 5 -w "\nHTTP:%{http_code}\n" -X POST http://localhost:11434/api/rerank -H "Content-Type: application/json" -d '{}'
# → 404 page not found / HTTP:404（路由不存在）
curl -sS -m 5 -w "\nHTTP:%{http_code}\n" -X POST http://localhost:11434/v1/rerank -H "Content-Type: application/json" -d '{}'
# → 404 page not found / HTTP:404（路由不存在）
# 阳性对照（存在端点的业务错误形态，与上面纯文本 404 可判别）：
curl -sS -m 5 -w "\nHTTP:%{http_code}\n" -X POST http://localhost:11434/api/embed -H "Content-Type: application/json" -d '{}'
# → {"error":"model '' not found"} / HTTP:404（JSON 业务错误体）

# Ollama 官方文档三件套（raw.githubusercontent.com 本机被重置，改走 api.github.com contents API）
curl -sSL -H "Accept: application/vnd.github.raw" \
  https://api.github.com/repos/ollama/ollama/contents/docs/api.md | grep -i "rerank\|^## \|POST /api\|GET /api"
# → 14 组端点小节，0 处 rerank（F1）
curl -sSL -H "Accept: application/vnd.github.raw" \
  https://api.github.com/repos/ollama/ollama/contents/docs/openapi.yaml | grep -n "rerank\|^\s*/api\|^\s*/v1"
# → 16 条 path（/v1/systemone、/api/generate…/api/balance），0 处 rerank（F1）
curl -sSL -H "Accept: application/vnd.github.raw" \
  https://api.github.com/repos/ollama/ollama/contents/docs/api/openai-compatibility.mdx
# → 兼容层 9 端点清单，无 /v1/rerank（F1；docs/openai.md 已迁名为此文件，原路径 404）

# 官方 issue/PR（GitHub search API）
curl -sSL "https://api.github.com/search/issues?q=repo:ollama/ollama+rerank+in:title&per_page=10"
# → total_count=20；#3368 open/113评论/2024-03-27；PR #14172 open 未合并；其余 PR 全关（F2）
curl -sSL "https://api.github.com/repos/ollama/ollama/issues/3368"        # state=open, comments=113
curl -sSL "https://api.github.com/repos/ollama/ollama/pulls/14172"        # merged_at=null

# TEI 契约源码与 README
curl -sSL -H "Accept: application/vnd.github.raw" \
  https://api.github.com/repos/huggingface/text-embeddings-inference/contents/README.md
curl -sSL -H "Accept: application/vnd.github.raw" \
  https://api.github.com/repos/huggingface/text-embeddings-inference/contents/router/src/http/types.rs
curl -sSL -H "Accept: application/vnd.github.raw" \
  https://api.github.com/repos/huggingface/text-embeddings-inference/contents/router/src/http/server.rs
# → RerankRequest/Rank 结构体、/rerank 路由 424/429/422/400 错误表、score 降序排序（F4）

# TEI 镜像体积（GHCR 匿名 token + OCI manifest 实算，只读元数据，未 pull 镜像）
TOKEN=$(curl -sSL "https://ghcr.io/token?scope=repository:huggingface/text-embeddings-inference:pull" | ...)
# cpu-1.9 amd64 = 239,313,275 B（≈228MB）；86-1.9 amd64 = 3,144,661,800 B（≈2.93GB）（F4）

# vLLM docs（直连可达）
curl -sSL "https://docs.vllm.ai/en/latest/serving/online_serving/"        # 端点总表：Cohere Rerank API 三路径（F5）
curl -sSL "https://docs.vllm.ai/en/latest/models/pooling_models/scoring/" # 参数表+请求/响应示例（页面更新 2026-10-22）

# Xinference docs（readthedocs 可达；/rest_apis/* 404，rerank 能力页在 models/model_abilities/）
curl -sSL "https://inference.readthedocs.io/en/latest/models/model_abilities/rerank.html"
curl -sSL "https://inference.readthedocs.io/en/latest/models/builtin/index.html"   # 内置 17 rerank 模型含 v2-m3（F6）

# 模型许可证（hf-mirror.com API；huggingface.co 本机不可达先例）
curl -sSL "https://hf-mirror.com/api/models/BAAI/bge-reranker-v2-m3"   # license=apache-2.0
curl -sSL "https://hf-mirror.com/api/models/BAAI/bge-reranker-base"    # license=mit
curl -sSL "https://hf-mirror.com/api/models/BAAI/bge-reranker-large"   # license=mit（F7）

# 本机网络不可达记录（均 exit 7 连接失败，2026-10-28）
# raw.githubusercontent.com（连接重置）、hub.docker.com（连接失败）→ vLLM/Xinference 镜像体积未核实
```
