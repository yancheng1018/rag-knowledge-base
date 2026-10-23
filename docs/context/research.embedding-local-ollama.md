# research.embedding-local-ollama.md · 本地 Ollama 路线普查与多维度评估（含本机实测）

> 组级研究大纲 research.embedding-zero-cost.outline.md 子题 1（第 1 波）
> 消费方：core-ingest.spec.md（D1–D14 已拍板）；本研究只产出事实与建议，不改 spec、不改代码
> 外部事实核对日期一律 2026-10-23；本机实测同日执行

## 1. 问题定义

在零成本口径下，Ollama 生态当前（2026-10）有哪些值得用于个人知识库 RAG 的 embedding 模型，各自在大小、中文效果、OpenAI 兼容、安装可行性、许可证、本机（RTX 3070 Ti 8G + 32G RAM）实测表现上如何，且维度选择不给 #4 Qdrant 建 collection 埋雷。

## 2. 现状（相关代码/配置/本机环境在哪里）

- 项目侧 embedding 供给现状：`docs/context/core-ingest.spec.md` §0/§3/§4——现拍板供方为智谱 `https://open.bigmodel.cn/api/paas/v4/embeddings`（OpenAI 兼容形态），D3=自写 httpx OpenAI 兼容客户端（不引 SDK，换供方只改 base_url），D4=`embedding_dimensions=1024`（core-ingest.spec.md:133-138、:335-336）。客户端契约 `embed_texts(texts) -> list[list[float]]`（core-ingest.spec.md:168、:184）对本地/云端供方同构。
- 本机硬件（2026-10-23 `nvidia-smi --query-gpu` + `wmic` 实测）：NVIDIA GeForce RTX 3070 Ti 8192 MiB（驱动 616.64）/ i5-12400F / 32GB RAM（wmic TotalPhysicalMemory=34164035584 字节）。
- 本机 Ollama：0.40.8（`ollama --version`）；上游最新 v0.40.9（2026-10-22 发布，api.github.com/repos/ollama/ollama/releases/latest，2026-10-23 核对）。
- 研究开始时已装模型（`ollama list`）：qwen3.5:9b / qwen2.5:latest / qwen3.5:9b_uncen，全部聊天模型、无 embedding 模型——实测全程未动这三个模型（结束后的 `ollama list` 原样在列）。
- 项目尚无 embedding/storage 代码（仓库仅 FastAPI 骨架，src/app/core/ 未建），无本地兼容负担。

## 3. 关键发现（每条附来源/命令，外部来源核对日期 2026-10-23）

**F1 普查范围：ollama.com embedding 分类首页列出 14 个模型**（ollama.com/search?c=embedding，页面标注 "14 of 260 models"，2026-10-23）：embeddinggemma-2、laya、nomic-embed-text-v2-moe、nomic-embed-text、qwen3-embedding（0.6b/4b/8b）、mxbai-embed-large、bge-m3、embeddinggemma、all-minilm、snowflake-arctic-embed（v1，22m–335m）、paraphrase-multilingual、snowflake-arctic-embed2（568m）、granite-embedding（30m/278m）、bge-large。

**F2 本机实测：8 个 ≤2GB 候选全部 pull 成功并跑通，`ollama pull` 各一次成功**（2026-10-23 实测）：

| 模型（ollama tag） | 下载体积 | 实测维度 | 默认 ctx（/api/ps） | 量化/参数（/api/ps） | VRAM 占用（size_vram） | warm batch3 延迟 | 1500 字符长文本 |
|---|---|---|---|---|---|---|---|
| qwen3-embedding:0.6b | 639MB | 1024 | 4096 | Q8_0 / 595.78M | 1172 MiB | 33ms | 62-73ms |
| bge-m3:latest | 1.2GB | 1024 | 4096 | F16 / 566.70M | 657 MiB | 32ms | 67-85ms |
| snowflake-arctic-embed2:latest | 1.2GB | 1024 | 4096 | F16 / 566.70M | 657 MiB | 35ms | 70-82ms |
| nomic-embed-text-v2-moe:latest | 957MB | 768 | 512 | F16 / 475.29M | 562 MiB | 24ms | 28-31ms |
| embeddinggemma-2:270m | 303MB | 768 | 4096 | Q8_0 / 271.00M | 363 MiB | 34ms | 56ms |
| embeddinggemma:latest | 621MB | 768 | 2048 | BF16 / 307.58M | 654 MiB | 29ms | 56-66ms |
| mxbai-embed-large:latest | 669MB | 1024 | 512 | F16 / 334M | 596 MiB | 36ms | 38-45ms |
| nomic-embed-text:latest | 274MB | 768 | 2048 | F16 / 137M | 320 MiB | 25ms | 54-67ms |

实测方法：`POST /api/embed`（input 为 3 条混合中英文文本），每模型 warmup 后取 3 次最小值；VRAM 取 `GET /api/ps` 的 `size_vram`（ollama 自报，比 nvidia-smi 干净——本机桌面空闲基线即 ~5.7-5.8GiB/8192MiB，nvidia-smi 差值不可分辨）。首次加载 2.4–30s（含前序模型卸载/切换），均一次进入显存，无一失败；8GB 显存对全部候选余量巨大。

**F3 检索方向性 sanity（同一组 query+4 文档，含 2 条中文相关、1 条中文无关、1 条英文无关）**：8 个模型的 top-2 均为两条相关文档、番茄炒蛋文档均排 3-4 位，方向性全部正常；绝对相似度基线差异大（nomic-embed-text 全部 0.59-0.79 vs nomic-v2-moe 0.10-0.55），区分度差距显著但不构成排名结论（n=1 toy set）。mxbai-embed-large 对所有文档给 0.54-0.70 的高相似度，区分度最差。原始数据见 §4 矩阵「本机实测」列备注。

**F4 ollama /v1/embeddings（OpenAI 兼容端点）实测与文档一致，可直接套用 spec D3 客户端形态**：
- 官方支持字段：`model`、`input`、`encoding format`、`dimensions`；input 仅支持 string / 字符串数组，token 数组不支持；`user` 不支持（docs.ollama.com/api/openai-compatibility，2026-10-23）。
- 实测（2026-10-23，本机 0.40.8）：基本调用返回 `{object, data, model, usage}`、`data[i].{index, object, embedding}`；`dimensions=256`（native 768 的 nomic）返回 256 维；`dimensions` > native 维度返回 HTTP 400 `"dimensions 1024 exceeds embedding length 768"`；空数组 input 返回 HTTP 400 `invalid input`（与 spec 测试 1「空输入不发 HTTP」的客户端短路设计兼容）；实测 256 条批量一次成功，文档未给批量上限（智谱上限 64 条，见 core-ingest.spec.md:22）。
- **`dimensions` 参数语义 = 截断 + 重新归一化**：对 nomic-embed-text 同一输入取 dims=768 与 dims=256，前 5 个分量数值不同（tr[:3]=[-0.00752,0.14059,-0.29901] vs full[:3]=[-0.00458,0.08559,-0.18202]）但两者 L2 范数均=1.0——即 ollama 做的是 slice+renorm。对声明 MRL 的模型（qwen3、nomic-v2、embeddinggemma-2）这正是训练时的降维机制；对 bge-m3（其 HF README 无任何 MRL/Matryoshka 字样，rg 核实）截断降维属「模型未训练支持」，质量损失未经评估——**降维只对 MRL 模型安全，此发现交子题 3 参考**。

**F5 bge-m3 NaN issue 已修复，本机版本无复现**：
- github.com/ollama/ollama/issues/13572（"Ollama embedding model bge-m3 produces Nan output in some seemingly unrelated cases"）：2025-12-26 创建，**2026-01-03 关闭（state=closed, state_reason=completed）**；评论区考据：bug 由 v0.13.5 引入（flash attention 下 F32→F16 cast），用户报告升级 0.18.1 后解决（api.github.com 逐条核实，2026-10-23）。
- 本机 0.40.8 实测：25 条覆盖中文重复文本×20、空串、纯空格、emoji、单字符、8000 字符的输入，NaN/Inf 计数 **0**（2026-10-23 `POST /api/embed` 逐条扫描）。风险关闭。

**F6 中文效果对比（同源榜单数字，标注榜单快照日期）**：
- Qwen3-Embedding 模型卡（Qwen/Qwen3-Embedding-0.6B README，hf-mirror 取，2026-10-23；其对照分数取自 MTEB leaderboard 2025-05-24 快照）：
  - C-MTEB（MTEB 中文）Mean(Task)：Qwen3-Embedding-**0.6B=66.33**（Retr. 71.03）/ 4B=72.27 / 8B=73.84；8B 曾居 MTEB multilingual 榜首（2025-06-05，70.58）。
  - MTEB (Multilingual) Mean(Task)：Qwen3-Embedding-0.6B=**64.33**（Retr. 64.64）vs **BGE-M3=59.56**（Retr. 54.60）。
  - 系列 100+ 语言，instruction-aware：查询侧加 instruct 可提升 1–5%（模型卡自述）；MRL 支持维度 32–1024（0.6B），原生维度 1024，上下文 32K。
- Snowflake arctic-embed-l-v2.0（即 ollama snowflake-arctic-embed2:568m）模型卡自报对比表（hf-mirror，2026-10-23）：**MIRACL(4)：arctic-l-v2.0=55.8 vs bge-m3=56.8**（MIRACL 含中文子集）；BEIR(15) 55.6 vs 48.8；Apache-2.0，768/1024 两档，MRL 最低 256，构建于 bge-m3-retromae（8192 ctx via RoPE）。
- nomic-embed-text-v2-moe 模型卡（hf-mirror，2026-10-23）：~100 语言，MIRACL 65.80（其自报对比表中 bge-m3=69.20，nomic v2 反而低于 bge-m3）；MRL 768→256；**最大序列长仅 512**。
- 官方 C-MTEB 榜 2026-10 当期现值未能直接核对（huggingface.co 直连/WebFetch 均超时，见 §6 疑点 1）；上述为模型卡转载值，日期已如实标注。

**F7 ollama 默认上下文截断普遍存在（影响分块预算设计，交子题 3）**：bge-m3 原生 8192 / ollama 实测默认 4096；qwen3-embedding 原生 32K / 实测 4096；embeddinggemma-2 README 称 8K / 实测 4096；nomic-v2 512、mxbai 512（模型自身上限）。长文本输入不报错、正常返回（8000 字符实测通过），超长部分按上下文窗口截断处理。

**F8 许可证（hf-mirror.com 各模型 README/API tags，2026-10-23）**：bge-m3=MIT；qwen3-embedding=Apache-2.0；snowflake-arctic-embed2（l-v2.0）/m-v2.0=Apache-2.0；nomic-embed-text v1/v1.5、nomic-embed-text-v2-moe=Apache-2.0；mxbai-embed-large-v1=Apache-2.0；granite-embedding-278m-multilingual=Apache-2.0；paraphrase-multilingual-mpnet=Apache-2.0；all-MiniLM-L6-v2=Apache-2.0；bge-large-en-v1.5=MIT；**embeddinggemma(300m)=license:gemma（Google 自定义许可，HF 原始 README 未登录不可读，raw 请求返回 "Invalid username or password"）**；**embeddinggemma-2=license:apache-2.0**（hf-mirror API tags，模型 2026-09-14 创建）。

**F9 laya 不是检索 embedding 模型**：Convai Innovations 的 421M「decision model」（ModernBERT-large 微调，做意图/路由分类打分），English only，需专用 `/v1/systemone` 端点（ollama.com/library/laya，2026-10-23）——虽有 embedding 徽章，**从 RAG embedding 候选中排除**。

**F10 qwen3-embedding 4b/8b 超出本次授权未 pull**：ollama 库页体积 4b=2.5GB、8b=4.7GB（>2GB 授权线，ollama.com/library/qwen3-embedding，2026-10-23）；8B 维度 4096（0.6B/4B 的 MRL 上限分别为 1024/2560）。若未来显存/质量需要可再评估。

**F11 下载的 8 个 embedding 模型全部保留未删**（按 2026-10-23 授权），`ollama list` 结束态见 §2；总磁盘占用 `~/.ollama/models` 28GB（含原有 3 个聊天模型）。

## 4. 可选方案对比（候选矩阵，组级要求列全）

列定义：大小=下载体积；易用=前缀/instruction 负担；OpenAI 兼容=经 ollama /v1/embeddings 可用性；中文效果=榜单证据（见 F6）；安装可行性=ollama 库可得性+本机 pull 实测；许可证；本机兼容=8GB 显存实测。除标注外均为 2026-10-23 核对。

| 候选（ollama tag） | 大小 | 易用 | OpenAI 兼容 | 中文效果 | 安装可行性 | 许可证 | 本机兼容（实测） |
|---|---|---|---|---|---|---|---|
| **qwen3-embedding:0.6b** | 639MB（库页/ollama list） | 无需前缀；查询侧可选 instruct 提 1–5%（模型卡） | ✅ 实测（F4，dimensions 32–1024 可用） | ★★★ C-MTEB 0.6B 档 66.33/Retr 71.03（模型卡 2025-05 快照） | ✅ `ollama pull qwen3-embedding:0.6b` 实测 | Apache-2.0（HF 卡） | ✅ 1172MiB VRAM，warm 33ms |
| **bge-m3:latest** | 1.2GB（库页） | 无需前缀；官方用法 dense 直出 | ✅ 实测（dimensions 256/512 可截断但非 MRL 训练，慎用） | ★★☆ MMTEB 59.56/Retr 54.60（同表对照，2025-05 快照）；MIRACL 56.8（arctic 卡表） | ✅ 实测；NaN issue 已修（F5） | MIT（HF 卡） | ✅ 657MiB，warm 32ms；默认 ctx 4096（原生 8K） |
| **snowflake-arctic-embed2:latest（=l-v2.0 568m）** | 1.2GB（库页） | 无需前缀（库页未提） | ✅ 实测 | ★★☆ MIRACL 55.8（自报表）；官方基准未含中文单项 | ✅ 实测 | Apache-2.0（HF 卡） | ✅ 657MiB，warm 35ms |
| **nomic-embed-text-v2-moe:latest** | 957MB（库页） | 需 `search_document:`/`search_query:` 前缀（HF 卡） | ✅ 实测（MRL 768→256） | ★★☆ ~100 语言；自报表 MIRACL 65.80 < bge-m3 69.20 | ✅ 实测 | Apache-2.0（HF 卡） | ⚠️ 可跑但序列长仅 512（ollama 实测 ctx=512） |
| **embeddinggemma-2:270m** | 303MB（ollama list） | 有 task instruction prefixes 机制但库页未给字符串（疑点 3） | ✅ 实测（MRL 128/256/512） | ★★☆ MTEB multilingual v2 61.36（740m 全量值，库页）；270m 无单项中文榜 | ✅ 实测 | Apache-2.0（HF API tags） | ✅ 363MiB，warm 34ms；太新（2026-09 发布） |
| embeddinggemma:latest | 622MB（库页） | 同上（前缀字符串未核实） | ✅ 实测 | ★★☆ 100+ 语言训练；无中文单项分（库页无数字） | ✅ 实测 | ⚠️ Gemma 自定义许可（HF tags） | ✅ 654MiB，warm 29ms；ctx 2048 |
| nomic-embed-text:latest | 274MB | 需 `search_document:`/`search_query:` 前缀（HF v1.5 卡） | ✅ 实测（MRL 可 256） | ✗ 英文为主（卡无多语声明），toy 实测中文可排序但无证据 | ✅ 实测 | Apache-2.0（HF v1 卡） | ✅ 320MiB，warm 25ms |
| mxbai-embed-large:latest | 669MB | 检索查询需固定前缀（HF 卡） | ✅ 实测 | ✗ 英文模型（卡无多语声明）；实测中文区分度差（F3） | ✅ 实测 | Apache-2.0（HF 卡） | ✅ 596MiB，warm 36ms；ctx 512 |
| laya:latest | 844MB | 非检索模型，专用 /v1/systemone | ✗ 不走标准 embeddings 端点 | ✗ English only（库页） | ✅ 可装但不适用 | Apache-2.0（库页） | — 排除（F9） |
| qwen3-embedding:4b / :8b | 2.5GB / 4.7GB（库页） | 同 0.6b | ✅（同端点，未实测） | ★★★★ C-MTEB 72.27 / 73.84（模型卡） | ❌ 超 2GB 授权线未 pull | Apache-2.0 | 8B 维度 4096 需注意；未实测 |

toy 实测相似度原始值（query「如何把文档切块后做向量化」vs 4 文档，warm 后）：qwen3-0.6b=[0.643, 0.686, 0.115, 0.227]、bge-m3=[0.673, 0.666, 0.259, 0.315]、arctic2=[0.596, 0.475, 0.084, 0.037]、nomic-v2=[0.545, 0.547, 0.100, 0.135]、embeddinggemma-2:270m=[0.778, 0.765, 0.609, 0.608]、embeddinggemma=[0.565, 0.500, 0.089, 0.118]、mxbai=[0.698, 0.592, 0.548, 0.539]、nomic=[0.792, 0.773, 0.609, 0.590]。

## 5. 结论与建议

1. **本地路线首选 = qwen3-embedding:0.6b**：0.6B 档中文榜面最强（C-MTEB Mean 66.33 / Retr 71.03，模型卡快照值）、Apache-2.0、原生 1024 维 + MRL 32–1024、32K 上下文（ollama 默认 4096）、无需前缀、本机 VRAM 1172MiB/warm 33ms、OpenAI 兼容端点全部通过 F4 实测。与 spec D4 的 `embedding_dimensions=1024` 正好取其原生维度，零妥协。
2. **稳妥并列 = bge-m3**：MIT、1024 维固定、多语证据最厚（100+ 语言、MIRACL 56.8 高于 arctic 的 55.8）、dense/sparse/colbert 三功能（本项目只用 dense）、NaN 历史问题已修复且本机 25 条扫描零复现。若不想赌 qwen3 的 instruction-aware 调教，bge-m3 是最「省心」的一档。
3. **备选**：snowflake-arctic-embed2（Apache-2.0，1024 维，MRL→256，表现与 bge-m3 同档）；embeddinggemma-2:270m（Apache-2.0、303MB、MRL，但发布仅月余、中文无直接榜单证据，观察后再议）。
4. **否决（本项目用途）**：nomic-embed-text / mxbai-embed-large（英文模型，中文无证据且实测区分度差）、nomic-v2-moe（512 ctx 对文档分块过短）、embeddinggemma 300m（Gemma 自定义许可）、laya（非检索模型）、qwen3-embedding:4b/8b（体积超授权未实测；且 8B 维度 4096 会显著放大 Qdrant 内存）。
5. **对 spec 的影响面（供子题 4 汇总，本研究不裁定）**：D3（自写 OpenAI 兼容客户端）无需动——ollama /v1/embeddings 与智谱形态同构，换供方只改 `embedding_base_url`（→ `http://localhost:11434/v1`）与 `embedding_model`，API key 可留空串；D4 的 1024 维与本地首选/并列两个候选原生维度一致；新增注意点只有一个——ollama 端 `dimensions` 参数是截断+renorm（F4），**非 MRL 模型不要用降维**。维度/Qdrant 落地由子题 3、综合由子题 4 裁决。
6. **本机实测口径已备好可复跑**：模型均在本地（不删），`POST localhost:11434/api/embed` 或 `/v1/embeddings` 即可复现本文全部数字。

## 6. 疑点与需人工协助清单

人工协助项：**无**（全部取证维度已会话内自取；8 个候选 pull+实测均成功）。

需记录的信息缺口（不阻塞结论，交综合子题参考）：

1. **MTEB/C-MTEB 官方榜 2026-10 当期现值未核对**：huggingface.co 直连 curl=000、WebFetch 连接超时；榜单数字取自各模型卡转载（Qwen 卡注明对照值取自 MTEB leaderboard 2025-05-24 快照），检索日期 2026-10-23 已逐处标注。若需当期现值需人工开浏览器访问 huggingface.co/spaces/mteb/leaderboard（AI 侧 WebFetch 对该站不可达）。
2. **embeddinggemma-2 的 ollama 库页 tags 表标注 256K context，本机 `/api/ps` 实测默认 ctx=4096**——两处不一致，本文以本机实测为准（默认体验 4096），库页值疑为模型能力上限标注而非默认值；不影响推荐排序。
3. **embeddinggemma / embeddinggemma-2 的 task instruction prefix 具体字符串未核实**：HF 原始 README 未登录不可读（raw 请求返回 "Invalid username or password"，即 gated/需许可）；ollama 库页只说「有轻量前缀机制」未给字符串。两模型均非首选，不阻塞；若将来启用需先补此事实。
4. **ollama `dimensions` 截断+renorm 对非 MRL 模型（bge-m3）的质量损失未评估**：属检索质量实验，超出本次普查范围；已在 F4 标注「降维只对 MRL 模型安全」的操作性结论，量化损失留给子题 3 引用文献数据。
5. **bge-m3 冷启动首条长文本一次 11.3s**（后续同长度 67–85ms）：观察到一次，判断为 llama.cpp 长上下文首次重分配，未深究；对批量摄取影响仅一次/进程，不改变结论。
