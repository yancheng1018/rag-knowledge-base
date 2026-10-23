# research.qdrant-dimension-impact.md · 维度与检索质量对 #4 Qdrant collection 设计的影响

> 组级研究 `research.embedding-zero-cost.outline.md` 子题 3；消费方：core-ingest.spec.md（已拍板 D1–D14）
> 与综合子题 4。本文只产出事实与建议，不改 spec、不改代码。
> 外部事实核对日期：2026-10-23（除标注榜单原 snapshot 日期者）。

## 1. 问题定义

一句话：**embedding 的维度与度量一旦随 collection 建库固定，#4 建 collection 前必须把 vector size、距离度量、建库形态（匿名 vs named vectors）、换模型重建路径一次想清楚**——本研究回答"哪些是建库即定的硬决策、哪些是事后可补的软决策、个人库（千~万级 chunk）规模下推荐怎么定"。

## 2. 现状（相关代码/配置/数据在哪里）

| 位置 | 现状事实（本次实读） |
|---|---|
| `pyproject.toml` | 依赖仅 fastapi / uvicorn / pydantic-settings；dev 仅 pytest / httpx / ruff。`grep -c "qdrant" uv.lock` 输出 `0`（2026-10-23 实跑）——qdrant-client 未引入，与 spec D10（storage 随 #4 落地）一致 |
| `src/app/config.py:1-10` | Settings 现仅 `app_name` / `debug` 两字段；embedding 8 字段尚未加入（core-ingest 阶段待实施） |
| `src/app/` | 无 `core/` 目录；`api/` 三端点均为 501 stub——#3 未开工，#4 的 collection 设计没有存量代码包袱 |
| `docs/context/core-ingest.spec.md:17-25` | §0 外部事实：智谱 `POST /open.bigmodel.cn/api/paas/v4/embeddings`，`dimensions` 选填整数，embedding-3 默认 2048，可选 256/512/1024/2048；批量 ≤64 条；单条 ≤3072 tokens |
| `docs/context/core-ingest.spec.md:133-141` | 待加配置默认值：`embedding_dimensions=1024`（即拍板 D4，spec:336）、`embedding_model="embedding-3"` |
| `docs/context/core-ingest.spec.md:156-207` | §4 `embed_texts(texts) -> list[list[float]]`——**维度由供方决定**，storage 层（#4）拿到什么维度就得建什么库 |
| `docs/context/core-ingest.spec.md:342` | D10：本阶段不建 storage 模块、不引 qdrant-client——#4 是建 collection 的唯一落点 |
| `docs/context/roadmap.md:29-30` | v0.2.0 #3（parsing/chunking/embedding）与 #4（文档管理端点）；Qdrant 入库归属 #4 |

## 3. 关键发现（每条附来源与日期）

### 3.1 vector size 与距离度量：建库即定，无法原位修改（多证据推断，见疑点 3）

- 官方约束：**"The vector of each point within the same collection must have the same dimensionality and be compared by a single metric."**（同一 collection 内所有点同维度、单一度量）——Qdrant Collections 文档，qdrant.tech/documentation/manage-data/collections/，2026-10-23。
- 更新通道不含 size/distance：`update_collection` 的 `vectors_config` 走 `VectorParamsDiff`，其字段**只有** `hnsw_config / quantization_config / on_disk / memory`，**没有 `size` 和 `distance`**（qdrant-client 1.20.0 源码 `qdrant_client/http/models/models.py:4137-4154`，PyPI wheel 解包实读，版本经 PyPI JSON API 查得 latest=1.20.0，2026-10-23）。
- 换模型官方教程两条路线都以"新建 collection 或新增 named vector"为前提，从未提供"原地改 size"选项——Qdrant 官方教程 *Migrate to a New Embedding Model*，qdrant.tech/documentation/tutorials-operations/embedding-model-migration/，2026-10-23。
- **例外（v1.18.0+）：named vector 可事后增删**："Named vectors can be added to or removed from an existing collection without having to recreate the collection"；新增时请求体 "only accepts properties that define the vector space (size and distance for dense vectors)"，且 "Existing points will not have values for the newly added vector until they are upserted again"——Collections 文档 *Update Vector Schema* 节，同上，2026-10-23。

### 3.2 建库形态（匿名 vs named vectors）决定换模型成本，是本子题最值钱的发现

- 匿名向量（`vectors=VectorParams(...)` 单对象）与 named vectors（dict 形态）二选一建库；后者是官方迁移教程 named-vector 路线的**前提**："this approach only works when your collection was created with named vectors and your deployment is running version 1.18 or later"，且该路线 "Doesn't require a second collection or any data copying"——同上教程，2026-10-23。
- 两条换模型路线（同上教程）：
  1. **named-vector 原位路线**（v1.18+）：新增新模型 named vector（纯 schema 操作）→ 双写两份向量 → `update_vectors` 回填全量重嵌入（旧向量与 payload 不动）→ 查询切 `using` → 删除旧 named vector。迁移期 "searches and new inserts can continue, but updates and deletes to existing points must be paused"。
  2. **blue-green 路线**：建新 collection（按新模型 size/distance）→ 双写 → scroll 旧库批量重嵌入 upsert 新库 → 切查询（可用 alias）→ 停双写。alias 切换原子："Deleting and recreating the alias in a single request makes the switch atomic"（Collections 文档 Aliases 节，2026-10-23）。
- 重嵌入需要原文："Re-embedding all points: Required in both cases… the page says [source text] is usually in payloads"——同上教程。**原文存 payload 是换模型的隐性前置**。

### 3.3 维度直接线性决定存储与内存，但个人库规模下完全不构成约束

- Qdrant 存储：**"Qdrant always stores vectors in a memory-mapped file on disk."** 磁盘为底，内存分档：dense 向量默认 `cached`（启动预热页缓存，OS 可驱逐），可选 `cold`（不预热）；`on_disk` 参数已 deprecated 改为 `memory`——Storage 文档 qdrant.tech/documentation/manage-data/storage/ 与 *Memory Tiers* 指南 qdrant.tech/documentation/ops-configuration/memory-tiers/（memory 参数 v1.19 引入），2026-10-23。
- **自算估算（推导口径：Qdrant 官方 LAION-400M 教程的每向量字节数公式，qdrant.tech/documentation/tutorials-operations/large-scale-search/，2026-10-23；非官方对个人规模的推荐值）**：
  - 原始向量：1024 维 float32 = 4 KB/向量 → 1 万 chunk ≈ **40 MB**，10 万 chunk ≈ **410 MB**。
  - HNSW 图：官方公式 level-0 每向量 `2×M` 条连接 × 4 字节/连接（M=默认 16 → 128 B/向量）→ 1 万 chunk ≈ **1.3 MB**。
  - ID tracker：官方 400M 实测 ≈ 31 B/向量 → 1 万 chunk ≈ **0.3 MB**。
  - 结论：万级 1024 维全量 float32 + 索引 < 50 MB；32 GB RAM 本机（大纲 §6 已实测）余量百倍以上。**维度选择不必为省内存妥协**。
- 维度进 KB 阈值：`indexing_threshold` 默认 20,000 KB、"1kB = 1 vector of size 256"（qdrant-client 1.20.0 `models.py:2242-2244`）→ 1024 维 float32 时**单段向量数超过约 5,000 才建 HNSW**，之下走精确全扫；`full_scan_threshold` 默认 10,000 KB 同口径（Indexing 文档 qdrant.tech/documentation/manage-data/indexing/，默认 `m: 16` / `ef_construct: 100`，2026-10-23）。万级个人库落在"全扫也很便宜、HNSW 刚触发"区间，无性能风险。

### 3.4 距离度量怎么选：Cosine 是 embedding 模型的默认正解

- 支持度量：Dot / Cosine / Euclid / Manhattan（qdrant-client 1.20.0 `Distance` 枚举，`models.py:828-839`；Collections 文档同列）。**"Cosine similarity is implemented as dot-product over normalized vectors. Vectors are automatically normalized during upload."**——Collections 文档，2026-10-23。
- 候选 embedding 模型均为 cosine 训练口径：Qwen3-Embedding 系列（ModelScope README resolve 端点实读，2026-10-23）、bge-m3（同渠道，2026-10-23）、智谱 embedding-3（spec §0）。无证据支持选 Dot 的场景（需供方文档明示 dot 训练才有理由）。

### 3.5 量化与低精度 datatype：全是"事后可加项"，不是前置决策

- Collections 文档明言：**"Quantization, storage type, and index configuration can be set afterward."** 事后调整会后台重建段："Segments (with index and quantized data) will automatically be rebuilt in the background."（同页，2026-10-23）。
- 三种量化（Qdrant Quantization 文档 qdrant.tech/documentation/manage-data/quantization/，2026-10-23）：
  - **scalar int8**：内存 ÷4，"the error introduced by scalar quantization is usually less than 1%"，无需 rescoring——规模上去后的默认首选。
  - **binary**：内存 ÷32（2-bit/1.5-bit 变体 ÷16 / ≈÷21），最快 "up to a 40x speedup"，**必须配 oversampling（建议起点 3×）+ rescoring**；官方示例 ada-002 1536 维 0.98 recall@100（4× oversampling）；"Best suited for high-dimensional, centered vector distributions"。
  - **product**：最高 ÷64，但有精度损失、非 SIMD 较慢，"only for high-dimensional vectors" 且仅当内存是第一优先级——个人库无适用场景。
- 低精度 datatype（Vectors 文档 qdrant.tech/documentation/manage-data/vectors/，2026-10-23）：float16 ÷2、uint8 ÷4（需值域 0–255）、TurboQuant turbo4/8/16（÷8 / ÷4 / ÷2；v1.19/v1.20 起）；TurboQuant "replaces the original vectors with their compressed form, so no full-precision copy is kept"——与量化不同，**不保留全精度副本**，属更激进的不可逆压缩。
- 注意：qdrant-client 1.20.0 的 `VectorParamsDiff`（事后更新对象）无 `datatype` 字段，而 Collections 文档声称 storage type 可事后设置——细节出入见疑点 3。

### 3.6 MRL（可变维度）：是"选模型时的期权"，不改变"建库即定"铁律

- MRL 机制（论文 *Matryoshka Representation Learning*, arXiv 2205.13147，ar5iv 全文，2026-10-23）：单向量前缀即可用，官方口径 "up to 14x smaller embedding size for ImageNet-1K classification at the same level of accuracy"；自适应检索（短维召回+全维重排）"∼128× more efficient in theory and ∼14× faster in practice"（ImageNet-1K）。**注意：论文数据是图像分类/检索，非文本检索**。
- Qdrant 侧：*Matryoshka Models* 文档（qdrant.tech/documentation/inference/matryoshka-models/，2026-10-23）的 `mrl` 参数**仅 Qdrant Cloud inference 支持的模型可用**；自托管路径官方只给模式：同一文本存两个 named vector（全维 "large" + 截断维 "small"），两段式检索（64 维 prefetch 1000 → 全维重排 top10）。Qdrant 服务端不做任意截断——截断仍意味着"另一个 size 的向量"，**照样受 3.1 建库即定约束**，MRL 的补救价值正是经由 named vector 兑现。
- 候选模型 MRL 支持（2026-10-23 实读）：
  - Qwen3-Embedding-0.6B：**"Up to 1024, supports user-defined output dimensions ranging from 32 to 1024"**，MRL Support=Yes（4B=2560、8B=4096 同样 MRL）；Apache-2.0；32K ctx——ModelScope README（hf 原站不可达，见疑点 2）。
  - bge-m3：1024 维固定、8192 ctx、MIT，README 无 MRL 表述——ModelScope README，2026-10-23。
  - Cohere embed-v5.0-pro：`output_dimension` 支持 [256,512,768,1024,1536,2048]——docs.cohere.com/docs/embeddings，2026-10-23。
  - OpenAI text-embedding-3 系每维分数表：**未取到**（见疑点 1）。
- **降维对检索质量的典型损失区间：本次只有间接证据**（MRL 论文为图像域；Qdrant 官方仅定性 "reduced in size with minimal loss of information"，同上 2026-10-23）；Qwen3 README 的 C-MTEB 表只给满维分数（leaderboard snapshot 2025-05-24：0.6B Retrieval 71.03 / 4B 77.03 / 8B 78.21），无按维分数。定量区间记入疑点 1。

## 4. 可选方案对比（建 collection 的形态选择）

| 方案 | 换模型成本 | 前提 | 额外代价 | 证据 |
|---|---|---|---|---|
| A. 匿名单向量（`VectorParams` 裸对象） | 高：只能 blue-green 整库重建+重嵌入 | 无 | 建库代码最短 | 迁移教程（2026-10-23） |
| **B. named vectors dict（推荐）** | 低：原位加新 named vector + 回填，不停检索 | Qdrant ≥1.18；原文存 payload | 建库时多写一层 dict、查询带 `using` | 迁移教程 + Collections *Update Vector Schema*（2026-10-23） |
| C. B + 预留双 named vector（当前维+低维 MRL） | 最低：检索质量调整不换模型 | 同上 + 选 MRL 模型 | 双份向量存储（个人规模 ≈+40 MB/万级，可忽略） | Matryoshka Models 文档（2026-10-23） |
| 量化前置开启（scalar/binary） | —— | 无 | 早期收益≈0（内存本就不紧张），白担精度风险；且**可事后开启**，无前置必要 | Collections 文档 "can be set afterward"（2026-10-23） |

## 5. 结论与建议：#4 建 collection 前置决策清单

> 排序原则：先定模型（供方），维度跟着模型走；建库即定项一次锁死，可事后加项一律推迟。

| # | 决策项 | 建议 | 性质 | 依据 |
|---|---|---|---|---|
| 1 | 模型先于维度 | 维度不是独立决策——先锁 embedding 供方/模型，再取该模型档位建库 | 硬（牵动重嵌入成本） | §3.1/§3.2 |
| 2 | vector size | **1024**（与 spec D4 一致）：智谱 embedding-3 官方档位之一（256/512/1024/2048）；Qwen3-Embedding-0.6B MRL 上限恰 1024；bge-m3 固定 1024。2048 仅内存 ×2（个人规模无感），**判据是检索质量证据而非省存储**——若综合子题选出质量明显更优的 2048 档/模型，存储不构成否决理由 | 硬（建库即定） | spec:19-25、Qwen3/bge-m3 README（2026-10-23）、§3.3 |
| 3 | 距离度量 | **Cosine**（主流模型 cosine 训练；Qdrant 上传自动归一化）。无供方 dot 训练证据前不选 Dot | 硬（建库即定） | §3.4 |
| 4 | 建库形态 | **named vectors dict**（方案 B），向量名建议 `"text"`；**原文 text 与文档元数据存 payload** | 硬（决定换模型路线） | §3.2 |
| 5 | 量化 | **前置不开启**。万级无内存动机；确需时 scalar int8 首选（÷4、<1% 误差、免 rescoring），binary 需配 oversampling+rescoring | 软（事后可加） | §3.5 |
| 6 | datatype | **默认 float32**。float16/turbo 与量化同理推迟 | 软（事后可加，见疑点 3 出入） | §3.5 |
| 7 | 内存档 | 默认 `cached` 不动（万级 ≈50 MB 全常驻无压力）；`cold`/量化/ID 优化留 10 万级以上 | 软 | §3.3 |
| 8 | Qdrant 版本底线 | 部署 **≥1.18**（named vector schema 更新）；2026-10 当前线 1.20（qdrant-client 1.20.0 配套，Apache-2.0，Python ≥3.10，PyPI 2026-10-23 查得） | 硬（方案 B 前提） | §3.1/§3.5 |
| 9 | 换模型成本预案（写进 #4 设计注释） | 首选 named-vector 原位路线（§3.2 路线 2）：双写 → `update_vectors` 回填 → 切 `using` → 删旧；备选 blue-green + alias 原子切换。成本主体=**全量重嵌入**（供方 API 配额/时长，1 万 chunk 按批量 64 ≈ 157 次调用；Qdrant 侧写入万级为秒级小操作）；迁移期暂停对既有点的更新/删除 | 预案 | §3.2、spec:23（批量 ≤64） |
| 10 | 千~万级规模总结论 | 内存/磁盘不是维度决策的约束（万级 1024 维 ≈40 MB）；**唯一硬约束是检索质量与换模型重嵌入成本**。所有压缩优化推迟到 >10 万级 | —— | §3.3 |

## 6. 疑点与需人工协助清单

**疑点（不阻塞 #4 主体设计，供综合子题与实施时知悉）：**

1. **文本检索降维损失无直接定量来源**：OpenAI text-embedding-3 每维 MTEB 分数表未取到——openai.com 返回 403、platform.openai.com 连接重置（2026-10-23 实测）；MRL 论文数据为图像域，Qdrant 官方仅定性表述。影响：综合子题 4 若需在"同模型不同维"间做质量取舍，缺权威数字，只能实测。
2. **huggingface.co / github.com / raw.githubusercontent.com 本环境不可达**（curl 000 / exit 35，2026-10-23 实测；代理地址未登记，按大纲 §5 不猜端口）。bge-m3 / Qwen3-Embedding 卡片改经 ModelScope `resolve/master/README.md` 原文实读；Qdrant 1.20 的**发布日期**未能核到（docs release-notes 页无日期、GitHub Releases 不可达），版本号以 PyPI latest=1.20.0（2026-10-23 查询）与 docs "Qdrant 1.20" 特稿为准。
3. **"vector size 建库即定"系多证据推断**（同 collection 同维度约束 + 更新参数对象无 size/distance + 官方迁移教程从不提供原地改维），非官方一句明文。另有一处细节出入：Collections 文档称 "storage type … can be set afterward"，但 qdrant-client 1.20.0 `VectorParamsDiff`（`models.py:4137-4154`）无 `datatype` 字段——datatype 的事后变更通道待 #4 实施时对 REST API 原文核实。
4. **MRL 自托管截断支持面未逐一验证**：Qdrant `mrl` 参数仅 Cloud inference（官方页明示）；自托管下"哪些模型可安全截前缀"属子题 1/2 模型选型交叉项，本研究未对具体模型实测。

**需人工协助项：无。**（按用户级 AGENTS.md 第 11 条准入：本子题全部取证为公开文档 + 本地只读命令/源码解包实读，无需注册、无需真实 Qdrant 实例；真实实例验证属 #4 实施与 integration 测试范围，非本子题。）
