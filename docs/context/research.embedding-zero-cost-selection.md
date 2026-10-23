# research.embedding-zero-cost-selection.md · 子题 4：综合对比矩阵与选型建议（第 2 波，末位）

> 组级研究 research.embedding-zero-cost.outline.md 子题 4/4；消费方：core-ingest.spec.md（D1–D14 已拍板，待 /grill-spec）
> 方法论：~/.zcode/commands/research-doc.md；结构按组大纲 §4 子题 4 专节，约束按组大纲 §5（零成本口径等）
> 前置输入三份全读（2026-10-23）：research.embedding-local-ollama.md（下称子题 1）、research.embedding-free-api.md（下称子题 2）、research.qdrant-dimension-impact.md（下称子题 3）
> 引用口径：「子题 n §x / F*n*」= 三份前置文档小节（其中外部事实的来源 URL 与 2026-10-23 核对日期已在原文逐条登记，本文不重复罗列）；「spec:*行*」= docs/context/core-ingest.spec.md 本次实读；「本会话实测」= 本文新取证据，日期 2026-10-23
> 本文只产出事实与建议，不改 spec、不改代码；选型采纳由用户经 /grill-spec 拍板

## 1. 问题定义

一句话：在零成本口径（组大纲 §5：已有本机硬件 + 免费额度，不新增付费）下，把本地 Ollama 路线、免费 API 路线与维度/Qdrant 约束三份研究汇成统一候选全景与路线对比，面向 core-ingest.spec 现有拍板（默认供方智谱 embedding-3，spec:19-25、134-135）给出推荐/备选/否决清单，并标明哪些已拍板决策点需动、哪些不动。

## 2. 现状

- **三份前置文档均已产出且结论就位**：子题 1（本地 8 候选 ≤2GB 全部 pull+实测，首选 qwen3-embedding:0.6b、并列 bge-m3）；子题 2（免费 API 普查，真零成本仅 SiliconFlow 模型级免费与 CF 日额度两条路线，**智谱 embedding-3 确认无免费额度**）；子题 3（Qdrant 建库即定项/事后可加项十项决策清单，vector size=1024、Cosine、named vectors、量化推迟）。
- **spec 现拍板基线**（本次实读 docs/context/core-ingest.spec.md）：§0 外部事实前提整节按智谱写死（端点 `https://open.bigmodel.cn/api/paas/v4/embeddings`、批量 ≤64、单条 ≤3072 tokens，spec:17-25）；配置默认 `embedding_api_key=""`、`embedding_base_url="https://open.bigmodel.cn/api/paas/v4"`、`embedding_model="embedding-3"`、`embedding_dimensions=1024`、`embedding_batch_size=32`（spec:133-141）；D3 自写 OpenAI 兼容客户端「换供方只改 base_url」（spec:335）、D4 维度 1024（spec:336）、D10 本阶段不建 storage（spec:342）；§11 唯一疑点为建册产物未提交（spec:354-357）。
- **客户端确切线上形态**（综合层的核心对照物）：api_key 默认空串 → 请求头恒为 `Authorization: Bearer `（spec:133、196）；`dimensions` 非 None 时总是传参（spec:199-200），即默认配置恒发 `dimensions=1024`。子题 1 F4 只测过「无鉴权头 + dimensions<native / >native」，**「空 Bearer 头」与「dimensions=native」两个组合在子题 1 未覆盖**——本会话补测（见 F5）。
- **零成本口径下现拍板供方的地位**：智谱 embedding-3 无免费额度（子题 2 §3.1：0.5 元/M，定价文档无赠送/免费字样，2026-10-23 核对）→ 按组大纲 §5 仅作付费对照保留，**若严守零成本口径则默认供方必须换**。

### 本会话补充实测（2026-10-23，本地已装模型推理调用，无 pull、无状态变更；模型在列系子题 1 F11 授权保留）

命令：`curl -X POST http://localhost:11434/v1/embeddings -H "Content-Type: application/json" [可选 -H "Authorization: Bearer "] -d '{"model":"qwen3-embedding:0.6b","input":["维度核对测试"[,"第二条"]],"dimensions":1024}'`，三变体 + 一次双文本解析：

| 变体 | 鉴权头 | dimensions | 结果 |
|---|---|---|---|
| A | 无 | 1024（=native） | **HTTP 200**，正常 OpenAI 形态响应 |
| B | `Authorization: Bearer `（空 key，即 spec 默认形态） | 不传 | **HTTP 200**，同上 |
| C（=spec 客户端确切形态） | `Authorization: Bearer ` | 1024 | **HTTP 200**；body 解析 `dims=1024, count=2, object=list, indexes=[0,1]` |

结论：spec 客户端默认配置对本地 qwen3-embedding:0.6b **开箱即用**——空 Bearer 被接受、dimensions 传 native 值无 400（对照子题 1 F4：>native 才 400）、返回结构与 spec 校验逻辑（data 条数 + index 重排，spec:203-205）吻合。

## 3. 关键发现

**F1 零成本口径下现拍板默认供方失格**：智谱 embedding-3 纯付费（子题 2 §3.1，2026-10-23 官方定价文档核实），按组大纲 §5 只能作付费对照。选型问题的实质 = 在两条真零成本路线（本地 Ollama / SiliconFlow+CF 免费档，子题 2 §5.1）中选默认，而非「智谱 vs 免费替代」。

**F2 1024 维是全部存活候选的交集，D4 与任何路线零冲突**：本地 qwen3-embedding:0.6b 原生 1024（MRL 32–1024，子题 1 F2/F6）；本地 bge-m3 固定 1024（子题 1 F2）；SiliconFlow bge-m3 固定 1024（子题 2 §3.2）；CF qwen3-0.6b MRL 上限 1024（子题 2 §3.3）；智谱官方档位含 1024（spec:22）。子题 2 §5.7 已给此结论，综合确认成立。

**F3 D3 客户端形态对全部存活路线同构，「不动」是跨路线结论**：ollama /v1/embeddings（子题 1 F4 实测 + 本会话 A/B/C）、SiliconFlow 标准 OpenAI 兼容（子题 2 §3.2）、CF 官方 OpenAI 兼容层（子题 2 §3.3）三者均为「换 base_url/model + Bearer」形态，与 spec D3（spec:335）完全兼容；智谱更是现拍板对象。任何选型结果都不动 D3。

**F4 本会话实测补齐了「本地默认 + spec 现配置」的兼容性证据**（§2 表）：默认恒发的 `dimensions=1024` 对 qwen3-embedding:0.6b（=native）无副作用；空 Bearer 可用。**对照风险**：SiliconFlow 的 dimensions 参数仅 Qwen3 系支持，bge 系为固定维度（子题 2 §3.2）——spec 客户端对 SF+bge-m3 会恒发 `dimensions=1024`，其行为未测（需注册，子题 2 §6 疑点 3 关联）；且 spec 配置字段是 `embedding_dimensions: int`（spec:136），**int 类型无法表达客户端的 `dimensions: int | None`（spec:178）中的 None**，SF 路线需在配置层加「不传」语义（见 §5.3 影响面第 5 条）。

**F5 质量证据上本地首选不输免费 API 首选**：同一张 MTEB (Multilingual) 对照表内 Qwen3-Embedding-0.6B=64.33（Retr. 64.64）vs BGE-M3=59.56（Retr. 54.60）（Qwen3 模型卡 2025-05-24 快照，子题 1 F6）；C-MTEB 0.6B 档 66.33/Retr 71.03 为本地候选最强。免费档可得模型（SF bge-m3）官方无当期 C-MTEB 总分，多语证据为 2024 论文口径（子题 2 §3.9）。榜单当期现值均未核对（§6 疑点 1），但同源对照已足够候选间排序。

**F6 子题 3 的建库决策清单不被任何选型结果动摇**：vector size 1024 / Cosine / named vectors（向量名 `"text"`）+ 原文入 payload / 量化与 datatype 推迟 / Qdrant ≥1.18（子题 3 §5 表）。选型与 Qdrant 的唯一交叉点有二：① ollama `dimensions` 截断+renorm **只对 MRL 模型安全**（子题 1 F4）——推荐模型 qwen3 是 MRL（安全），bge-m3 非 MRL（不得用 ollama 降维）；② 未来换模型/换维度走 named-vector 原位回填（子题 3 §3.2 路线 1），1 万 chunk 重嵌入按批量 64 ≈157 次调用（子题 3 §5 表 #9）。

**F7 两条路线的运维前提都已就位或已知**：本地侧 8 个模型已按授权保留（子题 1 F11，磁盘 28GB 含原有聊天模型）、ollama 0.40.8 常驻、复跑口径已备（子题 1 §5.6）；云端侧 SF/CF 均需注册验证（子题 2 §6 人工项 2/3，未做）。

## 4. 可选方案对比

### 4.1 候选全景矩阵（合并子题 1/2 路线，仅收录通过各自筛查的存活者）

判定列为本文综合裁定；各格数据出处 = 对应前置文档小节（日期 2026-10-23）。「维度」列标注与 D4=1024 的关系。

| 路线 | 候选 | 成本/额度（2026-10-23） | 维度 | 中文效果证据 | OpenAI 兼容（D3 契合） | 许可证 | 关键风险 | 判定 |
|---|---|---|---|---|---|---|---|---|
| 本地 | **qwen3-embedding:0.6b** | 0；639MB 已装 | 1024 原生（MRL 32–1024）= D4 | C-MTEB 66.33/Retr 71.03；MMTEB 同表 64.33 > bge-m3（子题 1 F6） | ✅ 本会话 A/B/C 全 200 | Apache-2.0 | 需 ollama 随应用运行；0.6B 档上限（4B/8B 未实测，子题 1 F10） | **推荐** |
| 本地 | bge-m3 | 0；1.2GB 已装 | 1024 固定 = D4 | MMTEB 59.56（同表）；MIRACL 56.8（子题 1 F6） | ✅ 实测（F4；勿用 dimensions 降维，非 MRL） | MIT | NaN 历史 issue 已修（子题 1 F5）；ctx 默认 4096（原生 8K） | 备选 |
| 本地 | snowflake-arctic-embed2:568m | 0；1.2GB 已装 | 1024（MRL→256） | MIRACL 55.8（自报表，子题 1 F6） | ✅ 实测 | Apache-2.0 | 中文单项证据弱于上两者 | 备选（弱） |
| 云免费 | **SiliconFlow `BAAI/bge-m3`** | 模型级免费，无上限字样（子题 2 §3.2） | 1024 固定 = D4 | 多语 SOTA 自述（2024 口径）；无当期 C-MTEB 总分（子题 2 §3.9） | ✅ 标准 /v1/embeddings；**dimensions 仅 Qwen3 系支持，bge 需不传**（F4 张力） | 模型 MIT | 注册+实名疑点未验证；平台自认模型可下线/政策可调（子题 2 §3.2） | **备选（云端首选）** |
| 云免费 | Cloudflare `@cf/baai/bge-m3` 或 `@cf/qwen/qwen3-embedding-0.6b` | 10,000 Neurons/日 ≈9.3M tokens/日（子题 2 §3.3） | 页面未标注（疑点） | 同底模 bge-m3 / qwen3 系 | ✅ 官方兼容层（baseURL 含 account_id） | 底模 MIT / Apache-2.0 | 日额度硬顶；ctx 标注矛盾（60,000 vs 原生 8192）；dimensions 未文档化 | 备选（第二免费供方） |
| 云 | Voyage voyage-4-lite | 200M tokens/账户一次性（子题 2 §3.4） | MRL 2048/1024/512/256 | 官方仅称 multilingual，无 C-MTEB | ⚠️ 参数名不同（input_type/output_dimension），需字段适配 | 免费额度条款 | 是否需绑卡未明（子题 2 疑点 4）；额度一次性 | 观察 |
| 付费对照 | 智谱 embedding-3 | 0.5 元/M，无免费额度（子题 2 §3.1） | 256/512/1024/2048 可选 | 官方未给基准分 | ✅ 现拍板对象（spec:19-25） | 商用服务 | 违反零成本口径 | 付费对照（不作默认） |
| —— | **否决组** | | | | | | | 否决 |

否决组（每条一句理由，出处同前置文档）：本地 nomic-embed-text / mxbai-embed-large（英文模型，中文无证据且 toy 实测区分度差，子题 1 F3/F6）；nomic-embed-text-v2-moe（序列长仅 512，对 800 字符分块过短）；embeddinggemma 300m（Gemma 自定义许可，子题 1 F8）；laya（非检索 embedding 模型，子题 1 F9）；qwen3-embedding:4b/8b（体积超授权未实测，8B 维度 4096 放大内存，子题 1 F10）；Cohere trial（1,000 次/月 + 禁商用条款，子题 2 §3.5）；阿里云百炼（100 万 tokens 90 天过期即付费，子题 2 §3.6）；ModelScope（实测模型列表 0 个 embedding，子题 2 §3.7）；Mixedbread（$5 一次性 credits，非持续免费，子题 2 §3.8）。Gemini/Jina/Mistral/HF/NIM 因官方站本环境不可达**未核实**，不入矩阵亦不作否决（子题 2 §3.8/§6）。

### 4.2 本地 vs 免费 API 路线对比

| 维度 | 本地 Ollama 路线 | 免费 API 路线（SF / CF） |
|---|---|---|
| 边际成本 | 0（硬件已有、模型已装） | 0（免费档），但 SF 需注册、CF 需建账号 |
| 人工前置 | **0**（8 候选已实测，子题 1 F2） | SF 实名疑点需注册验证；CF 维度/ctx 疑点需注册实测（子题 2 §6） |
| 数据出域 | 文档不出本机（本地推理的定义性属性） | 文本明文交第三方（个人知识库内容） |
| 可用性依赖 | 本机 ollama 进程需随应用运行 | 第三方免费档政策：SF 官方自认模型可上/下线、限速随时调（子题 2 §3.2）；CF 日 10k Neurons 硬顶（超量 Free 计划直接停，子题 2 §3.3） |
| 额度/限速 | 无 | SF 向量类 RPM 2000–10000 / TPM 0.5M–10M，个人库足够（子题 2 §3.2） |
| 中文质量证据 | qwen3-0.6b C-MTEB 66.33（模型卡快照） | bge-m3 无当期 C-MTEB 总分（F5） |
| 跨设备 | 仅本机可用 | 任意设备/部署形态 |
| 换路线成本 | 配置级（D3 同构，F3/F4） | 配置级（同左）+ SF 需处理 dimensions 不传语义（F4） |

综合判断：本项目定位是**跑在本机上的个人知识库**（roadmap v0.2.0，本机 3070 Ti 已实测余量巨大，子题 1 F2），本地路线在人工前置（零注册）、数据主权、政策风险、额度焦虑四个维度全面占优，质量证据同源对照不落下风（F5）；免费 API 路线的不可替代价值在**跨设备/无 GPU 部署形态**与**本地服务不可用时**的替补。两者经 D3 配置形态互为热备，成本仅是改 `.env`。

## 5. 结论与建议

### 5.1 推荐/备选/否决清单

1. **推荐（默认 embedding 供给）：本地 Ollama `qwen3-embedding:0.6b`**。理由：① 真·零成本且零人工前置——模型已装已实测（子题 1 F2），而 SF/CF 的免费档均未过注册验证（子题 2 §6），智谱已确认失格（F1）；② 质量证据本地候选最强且同源对照优于免费档首选 bge-m3（F5）；③ 原生 1024 恰等于 D4，MRL 32–1024 留有降维修补期权（子题 3 §3.6）；④ spec 客户端默认配置开箱即用（本会话 A/B/C 实测，F4）；⑤ 数据不出本机、无第三方停服/条款风险；⑥ Apache-2.0、无需前缀、32K 上下文（ollama 默认 4096 对 800 字符分块余量充分，spec:139）。风险与缓解：需 ollama 随应用运行（本机自用成立；服务不可用时报错路径由 EmbeddingError 承接，spec:163-164）；0.6B 质量不足时升级路径 = 本地 4B（需动 D4 与 collection，走 named-vector 原位回填，子题 3 §3.2）或切 SF 付费 Qwen3 系（¥0.07/M，配置级）。
2. **备选 1（云端免费首选）：SiliconFlow `BAAI/bge-m3`**。适用：跨设备访问、或不想常开本地 ollama。前置：注册并验证免实名可用（子题 2 §6 人工项 3）+ 解决 dimensions 不传语义（F4/§5.3 第 5 条）。风险：免费档可下线、条款可调（官方自述）。
3. **备选 2：本地 `bge-m3`**（MIT、1024 固定、多语证据最厚、NaN 已修）。适用：不想依赖 qwen3 的 instruction-aware 表现时的最省心档（子题 1 §5.2）。
4. **备选 3（第二免费云供方）：Cloudflare Workers AI**。仅在 SF 被限流/下线时启用；启用前需注册实测维度/截断行为（子题 2 §6 疑点 2）。
5. **观察项**：Voyage voyage-4-lite（200M 一次性 + 绑卡疑点）；本地 embeddinggemma-2:270m（Apache-2.0 但发布仅月余、中文无直接榜单证据，子题 1 §5.3）。
6. **付费对照（不入零成本矩阵主列）：智谱 embedding-3**——保留 spec 形态作为质量/形态基准；若用户接受付费则现状零改动（子题 2 §5.6）。
7. **否决**：见 §4.1 否决组（9 条，各附理由）。

### 5.2 维度与 Qdrant 落地建议（引子题 3）

本推荐不改变子题 3 §5 十项清单的任何一项，直接沿用：**vector size=1024（硬）、距离=Cosine（硬）、named vectors dict（向量名 `"text"`，硬）+ 原文与元数据存 payload、量化/datatype/内存档全部推迟（软）、部署 Qdrant ≥1.18（硬）、换模型预案 = named-vector 原位路线并写进 #4 设计注释**。综合层增补三点：

- 1024 在推荐/备选 1/备选 2/付费对照间是精确交集（F2），#4 建 collection **不必等选型反复**——无论默认供方最终是谁，1024 + Cosine + named vectors 都不需要改。
- 若未来启用 MRL 低维档（qwen3 32–1024）：ollama 侧降维 = 截断+renorm，仅对 MRL 模型安全（F6①）；Qdrant 侧低维是「另一个 size」，走子题 3 §4 方案 C 双 named vector，而非改现有向量。
- 重嵌入成本预案的量级：1 万 chunk ≈157 次批量调用（批量 64，智谱口径；SF 口径批量 32 则 ≈313 次；本地 ollama 无上限、实测 256 条/次成功，子题 1 F4）——量级均为分钟级，不构成选型否决项。

### 5.3 对 core-ingest.spec 的影响面

**不动的决策点**：D3（三路同构 + 本会话实测坐实，F3/F4）、D4（1024 = 全候选交集 + 推荐模型原生值，F2）、D5（同步 httpx 与供方无关）、D6（决策本身；800 字符分块对 ollama 默认 ctx 4096 仍充分，其理由列引用的智谱 3072 上限属文字参照）、D10（storage 边界不变）、D14（空 key 占位在本地默认下恰为开箱可用形态，本会话 B 实测）。

**需动的项（若采纳推荐 = 本地默认；全部属规格变更，归 /grill-spec 与用户拍板，本文不裁定）**：

1. **§0 外部事实前提整节重写**（spec:17-25，该节自称「实施时不得另改口径」故必须先改）：端点改为 `POST {base_url}/embeddings`（base_url=`http://localhost:11434/v1`）；鉴权 = 空 Bearer 可用（本会话 B）；`dimensions` 语义 = 可传但仅 MRL 模型可降维、>native 返回 400（子题 1 F4）、=native 无副作用（本会话 A/C）；批量无官方上限（实测 256 条/次，子题 1 F4）；单条上限 = 服务端 ctx 截断（默认 4096，不报错，子题 1 F7）。
2. **配置默认值**：`embedding_base_url` → `http://localhost:11434/v1`、`embedding_model` → `qwen3-embedding:0.6b`（spec:134-135 及 .env.example 段 spec:146-152）；`embedding_api_key=""` 不动。
3. **integration 用例重述**（spec:281-286、320）：现用例名 `test_embed_texts_real_zhipu_api` 且以「无 EMBEDDING_API_KEY 则 skip」为前提——本地默认下无需密钥即可真调，skip 条件应改为对本地服务的可达性判断，用例名随供方改；此改动实际**解除了「integration 本地不要求执行」的限制**。
4. **测试夹具示例字符串对齐**（spec:268、273：`"embedding-3"`、`"Bearer test-key"`）：属夹具非契约，建议随默认供方对齐以免误导。
5. **若改采备选 1（SiliconFlow bge-m3）**：批量上限口径 64→32（恰等于 spec `embedding_batch_size=32` 默认，spec:137）；**新增一个 spec 细节缺口**——`embedding_dimensions: int`（spec:136）无法表达「不传 dimensions」，而 SF bge-m3 恰恰需要不传（仅 Qwen3 系支持该参数，子题 2 §3.2；对 bge 传参的实际行为未测需注册）→ 需把配置字段改 `int | None` 或约定空值哨兵，并相应调整 build 工厂（spec:187-189）。

## 6. 疑点与需人工协助清单

### 疑点（承接三份前置文档，本文复核后仍开放；均不阻塞推荐路线）

1. **~~MTEB/C-MTEB 官方榜 2026-10 当期现值未核对~~ → 已核对（2026-10-23，用户浏览器存档当页 HTML，本会话解析；huggingface.co 本环境直连仍超时）**。当期榜位（MTEB cmn v1 中文榜 / Multilingual v2 多语榜，Mean(Task) 为板块总分）：
   - qwen3-embedding-0.6B：中文 #35/262（66.35，TaskType 67.46；与模型卡快照 66.33 吻合）；多语 #20/478（64.34）
   - bge-m3：中文 #111/262；多语 #52/478（存档 DOM 分数列未渲染，排名列为当页现值）
   - embeddinggemma-2：中文 #181/262；多语 #40/478（60.52）
   - snowflake-arctic-embed-m-v2.0：中文 #128/262
   - 升级路径参照（同次存档）：Qwen3-Embedding-4B 中文 #14/262（72.28）、多语 #6/478；8B 中文 #8/262（73.86）、多语 #2/478、英语 #1/348——「0.6B 不足时升 4B/8B」的家族升级路径获当期榜位背书
   - **排序结论不变且加强**：qwen3-0.6b 与 bge-m3 的中文榜位差（#35 vs #111）远大于快照分数差；「新不新」核查=WebSearch（2026-10-23）未见任何 2026 新开源模型超越 Qwen3-Embedding 家族的开源榜首地位（闭源第一为 Google Gemini Embedding API，不在零成本口径）。来源：milvusio.medium.com（2026 RAG 十模型基准）、maximem.ai/best-embedding-models-2026、airbyte.com（均在 2026-10-23 检索）。
2. **CF bge-m3 页 ctx 标注 60,000 与原生 8192 矛盾、维度未文档化**（承子题 2 疑点 2）：仅影响备选 3 启用，不影响推荐。
3. **SiliconFlow 免费 bge 系是否需实名**（承子题 2 疑点 3）：仅影响备选 1 启用。
4. **Voyage 免费额度是否需绑卡**（承子题 2 疑点 4）：观察项属性不变。
5. **Gemini/Jina/Mistral/HF 四站不可达未核实**（承子题 2 疑点 1）：主结论不依赖——两条真零成本路线已坐实（F1/F3），四站若有更优免费档属锦上添花。
6. **SF bge-m3 对传入 `dimensions=1024` 的实际行为未测**（本文新增，F4 关联）：需注册后 5 分钟实测；在测得前，SF 路线按「必须不传」处理（§5.3 第 5 条）。
7. **文本检索降维损失的定量数据缺权威来源**（承子题 3 疑点 1）：只影响「同模型低维档」的未来取舍，不影响 1024 主张。
8. **spec §11 疑点 1（建册产物未提交）仍开放**（spec:354-357）：非本研究范围，仅登记关联。

### 需人工协助项（全部条件触发；**推荐路线本身人工项 = 0**，模型已装、端点已实测）

按用户级 AGENTS.md 第 11 条准入，以下均属「需用户账号权限/外部环境」类；四要素之外加预计耗时，格式承子题 2 §6：

- **1.（条件触发：采纳备选 1 SiliconFlow）注册并验证免费 bge-m3 可用性**——同时了结疑点 3/6
  - AI 为何做不了：需用户手机号注册，组大纲 §5 禁止实际注册。
  - 已备好的现场：定价页与 API 形态已核读（子题 2 §3.2：`POST api.siliconflow.cn/v1/embeddings`、batch ≤32、免费）；注册入口 cloud.siliconflow.cn。
  - 编号步骤：① 注册建 key（不实名）；② `curl` 带 key 调 `{"model":"BAAI/bge-m3","input":["测试"],"dimensions":1024}` 观察传参是 200/400/被忽略；③ 同请求去掉 dimensions 再调，记录向量维度；④ 连发 33 条数组验证批量 32 上限。
  - 通过/失败判定：通过 = ②③ 均 200 且③维度=1024、④前 32 条成功；失败 = 403 实名提示（免费档需实名，降级记录）。
  - 预计耗时：≈5 分钟。
- **2.（条件触发：启用备选 3 Cloudflare）注册并实测 bge-m3 维度/截断行为**——了结疑点 2
  - AI 为何做不了：需用户注册 Cloudflare 账号获取 account_id 与 API token。
  - 已备好的现场：兼容层形态已核读（子题 2 §3.3：baseURL=`https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1`）。
  - 编号步骤：① 注册免费计划建 token；② 调 `/v1/embeddings`（model=`@cf/baai/bge-m3`，input 一句中文）；③ 记录返回向量长度（对照疑点 2 的「维度未标注」）；④ 发一条 >8192 token 长文本观察截断或报错（对照 60,000 标注）。
  - 通过/失败判定：通过 = ③得到确定维度值并回填矩阵；失败 = 免费计划不可用/需付费计划，降级记录。
  - 预计耗时：≈10 分钟。
- **3.（条件触发：启用观察项 Voyage）注册实测免费额度是否需绑卡**——了结疑点 4（五要素全文见子题 2 §6 人工项 2，不再重复）。
- **4.（低优先级：提供外网代理地址核实四站免费额度）**——了结疑点 5（五要素全文见子题 2 §6 人工项 1）。主结论不依赖，仅在用户想穷尽免费档候选时执行。

---

## 附：本文新取证据的命令记录（2026-10-23，本会话实跑）

- `curl -X POST http://localhost:11434/v1/embeddings` 三变体（无鉴权+dimensions=1024 / 空 Bearer 无 dimensions / 空 Bearer+dimensions=1024）：逐次 `-w "%{http_code}"` 均 `200`；C 变体 body 经 `uv run python -c` 解析输出 `dims= 1024 count= 2 object= list indexes= [0, 1]`（命令与输出全文见会话记录）。
- 对照命令（子题 1 F4 既有结论，本文未重跑）：dimensions > native → HTTP 400。
