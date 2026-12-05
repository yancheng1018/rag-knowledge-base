# research.deploy-lowcost · 免费/超低价部署与录屏兜底

> 单研究，消费大纲 `research.deploy-lowcost.outline.md` §1–§6；服务对象 roadmap v0.8.0 #23。
> 外部事实抓取日期：**2026-11-25**（本机；直连可达者直连，Google 走 `127.0.0.1:7890` 代理，逐条注 URL）。
> 本机事实 = 本次实测命令输出；仓库事实 = `file:line`；估算一律标注「估算」。
> 边界：未注册账号、未购买 VPS/域名、未改仓库（`git status` 仅多出研究文档）。不重证 Tunnel 实测、
> Qdrant read-only key、HF/Render/Railway/Vultr/Hetzner 基础事实（引用 `research.deploy-fallback.md`）。

## 1. 问题定义

**在无域名、零成本优先、录屏兜底已被视为最稳的前提下，除已实测的 Quick Tunnel 之外，Oracle Always Free / 免费 PaaS / 超低价 VPS 三条路径在 2026-11 的实况是否值得做，以及录屏兜底还缺哪些物料与判据。**

子问题 = 大纲 §2 L1–L5：L1 Oracle ARM 常免、L2 免费 PaaS + 云 API + Qdrant Cloud、L3 超低价 VPS、L4 录屏物料与判据、L5 对比与建议。

## 2. 现状

| 维度 | 现状事实（来源） |
|---|---|
| 本机应用内存占用 | `RERANK_ENABLED=false` 启动（不连 Qdrant）就绪 2s，WorkingSet **160.8MB**；发动 40 次 `/health`+`/` 后 **161.5MB**，Private 493.8MB，峰值 161.5MB（本次实测，Windows/py3.12，2026-11-25） |
| rerank 内存占用 | 单独进程加载 `BAAI/bge-reranker-base` 后 **峰值 WorkingSet 590.3MB**、私有提交 1560.4MB、推理后回落 104.8MB（本次实测，同上；加载约 28s） |
| 生成/embedding 供方 | 全在 `.env`（`.env.example:3-21`），云端切换例子已写在 `.env.example:21`（智谱）；默认本地 Ollama `config.py:14-15,31-36` |
| 向量维度锁定 | `EMBEDDING_DIMENSIONS=1024`（`config.py:16`）建 collection 时写死 `VectorParams(size=dimensions)`（`storage.py:119-120`）→ 换 embedding 模型若维度不同必须重建 collection 并重嵌 |
| rerank 开关 | `RERANK_ENABLED=true` 默认（`config.py:27`），进程内 fastembed 懒加载（`rerank.py:39-53`）→ 关闭只需改 env，无代码改动 |
| 语料量级 | 公开轨三格式 seed **2934 chunk / 93 次 embedding**（`research.deploy-public-isolation.md`，经 `research.deploy-fallback.md:26` 引用） |
| Qdrant Cloud 免费层 | 1GB RAM / 4GB 磁盘、单 AZ（`research.deploy-fallback.md:58-61`，2026-11-25 抓取，不重证） |
| 已有路线结论 | Quick Tunnel 零成本实测可跑通，但 URL 每次变 / 125s 超时 / 无 SSE（`research.deploy-tunnel.md`）；Render free 512MB、Railway 0.5GB、HF Docker 需 PRO（`research.deploy-fallback.md:36-56`） |
| 验收兜底口径 | 「可访问 demo（公网方案待定；**兜底 = 完整录屏 + 快速开始**）」（`project-spec.md:41`）；#23 写明「兜底=完整录屏+快速开始（判据允许）」（`roadmap.md:37`） |
| 录屏归属 | 录屏属 W8 #25+26「README 架构图/快速开始 + 演示录屏」（`roadmap.md:49`），非 #23 专属；兜底不扩大 W8 范围 |
| 快速开始现状 | `README.md:9-16` 只有 `uv sync` + `uvicorn` + `/health`，**缺 Qdrant 启动、Ollama 拉起、`.env` 准备**（对照 `dev-environment.md:16-27`） |

## 3. 关键发现

### F1 Oracle Always Free 的 ARM 额度已不是常被引用的 4 OCPU / 24GB，官方文档现为 2 OCPU / 12GB（文档）

- 官方 Always Free 资源页（docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm，抓取 2026-11-25）原文：A1 免费额度是「the first **1,500 OCPU hours and 9,000 GB hours per month**」，并明写「For Always Free tenancies, this is equivalent to **2 OCPUs and 12 GB** of memory」；同页「Details」段再述「**2 OCPUs total** … **12 GB total**，可弹性分配，或拆成两台 1 OCPU 实例」。
- 换算：1500 OCPU·h ÷ 730h ≈ 2.05 OCPU，9000 GB·h ÷ 730h ≈ 12.3GB → 与文字一致。**广泛流传的「4 OCPU / 24GB」与 2026-11 官方文档不符**，本文件一律按 2/12 记（差异见 §6 疑点 1）。
- 同页其它硬事实：AMD `VM.Standard.E2.1.Micro` 每 tenancy 最多 2 台（1/8 OCPU、1GB、公网 50Mbps）；Block Volume 共 **200GB**（含 boot，A1 最小 boot 47GB）；出网 **10TB/月**；实例必须建在 **home region**；A1 抢不到容量时报 `out of host capacity`（换 AD 或等，或升级付费）。
- 与本项目的关系：12GB 能把本地模型整套装下（qwen2.5 4.7GB + embedding 0.639GB + app 0.16GB ≈ 5.5GB，`dev-environment.md:49-53` + 本次实测），这是所有免费档里唯一「保住本地模型」的选项。

### F2 Oracle 免费档的三道现实摩擦：卡验证、闲置回收、容量（文档 + 推断）

- 注册需信用卡/借记卡做身份验证：页面 FAQ 明写「We accept credit cards and debit cards that function like credit cards. We do **not** accept debit cards with a PIN or virtual, single-use, or prepaid cards」；会做临时「authorization」hold，银行通常 3–5 天解除、不实际扣费（**金额页内未给，本次未取证**）（oracle.com/cloud/free/，2026-11-25）。
- 同页：「trying to create multiple free accounts is prohibited」「**Accounts left idle for 30 days or more may be deemed abandoned** and become eligible for suspension or termination」。
- 更直接的风险是 A1 实例级回收：官方文档原文——7 天周期内满足「CPU 利用率 95 分位 <20%、网络利用率 <20%、内存利用率 <20%（仅 A1）」即判定 idle，Oracle「may be reclaimed」。本项目 demo 实例平时无流量、内存占用约 1GB（12GB 的 8%）→ **三条判据全部命中**，随时可能被回收（推断，依据即上述文档原文）。
- 初始额度：$300 / 30 天试用 + 永久 Always Free（同页）。结论：Oracle 是「资源最好、前置最重、被回收概率最高」的一档。

### F3 ARM64 软件栈在本项目里没有硬阻塞（实测 PyPI/GitHub API，2026-11-25）

- Qdrant 最新 release `v1.20.2`（published 2026-11-16）资产含 **`qdrant-aarch64-unknown-linux-musl.tar.gz`（32,304,379B）**，与项目锁定版本一致（`scripts/start_qdrant.py:18`）。
- Ollama 最新 release `v0.40.18`（2026-11-24）资产含 **`ollama-linux-arm64.tar.zst`（1,704,011,634B）**。
- PyPI：`onnxruntime` 1.23.2 与 1.22.1 均有 `cp312-cp312-manylinux_2_27/manylinux_2_28_aarch64` wheel（fastembed 0.9.1 对 py3.12 约束 `onnxruntime<1.24`，故这两个版本才是可落地的）；`fastembed` 0.9.1 为纯 py wheel，其原生依赖 `tokenizers 0.23.3`、`mmh3 5.3.1`、`py-rust-stemmers 0.1.8` **均有 cp312 aarch64 manylinux wheel**。
- 结论：`uv sync` 在 ARM64 Linux 上不需 Rust 工具链即可装齐；先决是 glibc ≥ 2.27（manylinux_2_27），Ubuntu 22.04/24.04 满足。

### F4 ARM CPU 上的生成性能本项目无实测，只能给区间判断（估算）

- 2 OCPU A1 ≈ 2 个共享型 ARM 核（Ampere Altra 类），远弱于本机台式 CPU；qwen2.5 4.7GB 在该配置上的 token/s **本次未测、仓库也无 CPU 生成实测**（`research.deploy-fallback.md:33-34` 已声明不得外推本机 GPU 数据）。
- 可确定的部分：内存不是瓶颈（12GB 装得下 5.5GB 模型 + Qdrant <50MB，`research.qdrant-dimension-impact.md:45-48`）；风险全在延迟——单问若超 `GENERATION_TIMEOUT_SECONDS=60`（`config.py:37`）即 502。**若走 Oracle 且保留本地生成，必须实测一次再定**（§6 人工项）。

### F5 Koyeb 免费档仍是 512MB / 0.1 vCPU，但公司正在并入 Mistral AI（文档）

- 官方实例文档（koyeb.com/docs/reference/instances，页脚 last updated 2026-05-27，抓取 2026-11-25）：「Each Free Instance provides **512MB of RAM, 0.1 vCPU, and 2GB of SSD**. Each organization is limited to **one** Free Instance」；限制：只能 Frankfurt 或 Washington DC、**不能用 Volume**（无持久盘）、**1 小时无流量缩零**、不能当 Worker。
- 0.1 vCPU 是本次所有免费档里最弱的一档；512MB 对本项目意味着「关 rerank + embedding/生成全走云 + Qdrant 外置」。
- 定价页顶部横幅「**Koyeb is joining Mistral AI to Build The Future of AI Infrastructure**」（koyeb.com/pricing，2026-11-25）→ 免费档的长期可用性存在收购整合风险（判断，非事实）。

### F6 Fly.io 的「免费」是每月 $5 用量额度，且必须容器镜像（文档）

- 定价页 FAQ（fly.io/docs/about/pricing/，2026-11-25）：「Every new account starts on the **Free plan**. You get **$1** of credit with no credit card, and **$5 of usage every month once you add a card**… limits, such as up to **3 Machines**」。
- 机型价：`shared-cpu-1x` 256MB **$2.19/月**、512MB **$3.69/月**、1GB **$6.70/月**；Volume **$0.15/GB/月**；出网 $0.02/GB（北美/欧洲）。
- 解算：$5/月额度勉强覆盖「256MB 常驻机 + 10GB volume（$1.50）」，512MB 机 + volume 即 $5.19 超线；1GB 必超。Fly 只跑容器镜像 → **需新增 Dockerfile**（仓库当前无 Docker，`dev-environment.md:39-45` 已把 Docker 退役）。

### F7 Northflank Sandbox 是免费档里资源最宽松、且唯一「不休眠」的一档（文档）

- 定价页（northflank.com/pricing，2026-11-25）：「Sandbox / **Free** / **No card needed**」「**2 services, 2 jobs, and 1 database**」「Up to **$20/mo of resources** on Northflank Cloud」「Always on, **no sleeping**」；FAQ 重申同等内容。
- 存储与网络：「Ephemeral storage / **Not persisted** / Free」；出网 **$0.06/GB**；免费 TLS 与 DNS 在 **`code.run` 域**上（无需自有域名）。
- 可选规格含 `0.2 vCPU · 512MB`、`0.5 vCPU · 1GB`、`1 vCPU · 1GB`（同页 microservice 规格表）。**估算**：页内「From $0.01667 per vCPU hour」→ 0.5 vCPU 常驻 ≈ $6.1/月；内存单价未从页面抽出（同页只抽到持久盘 $0.11657/GB·月），故「$20/月额度可常驻一个 0.5vCPU·1GB 服务」按总量级判断，非精确报价。
- 前置：仍需容器镜像或 buildpack（`uv` + hatchling 项目大概率要自备 Dockerfile，推断）；持久化必须外置 Qdrant Cloud。

### F8 Google Cloud 免费档是「1 台 e2-micro + 1GB 出网」，Cloud Run 另有一套按请求额度（文档）

- 免费层页（cloud.google.com/free/docs/free-cloud-features，抓取 2026-11-25；直连 21s 超时，走代理 200）：Compute Engine「1 non-preemptible **e2-micro** VM instance per month」于 us-west1 / us-central1 / us-east1 之一，含「**30 GB-months** standard persistent disk」「**1 GB** of outbound data transfer from North America…per month」。
- 同页 Cloud Run 免费额度：「2 million requests / **360,000 GB-seconds** of memory, **180,000 vCPU-seconds** / 1 GB outbound from North America per month」→ 容器化 + 缩零可行，但仍需 Dockerfile。
- 前置：使用 Free Tier 必须绑定**计费账号**（同页：「A Google Cloud billing account is required」），$300/90 天试用随注册。1GB/月出网对 demo 偏紧（一次页面加载即数百 KB，尚可）。

### F9 AWS 与 Azure 的「免费」都已变成限时信用额度，不再是永久免费 VM（文档）

- AWS（aws.amazon.com/free/，2026-11-25）：「you get **$100 in credits** immediately… up to **$100 more**… up to **$200 over 6 months**」；Free plan「no charges… unless you upgrade」；EC2 页（aws.amazon.com/free/compute/）明写免费档机型 `T3.micro, T3.small, T4g.micro, T4g.small, C7i-flex.large, M7i-flex.large` 是「**Use credits to access** features」——即 6 个月内烧额度，**没有永久免费 VM**；永久免费的只剩 Lambda（100 万请求/40 万 GB-s 每月）等无状态服务。
- Azure（azure.microsoft.com/en-us/pricing/free-services/，2026-11-25）：「first **12 months** free services + **65+ always-free** + **$200 credit for 30 days**」；**免费 VM 的具体机型/小时数本次未取到**（页面表格由 JS 渲染，HTML 内无 B1s/750 字样）→ 标「未取证」。
- 结论：两家都需卡 + 手机验证，且「免费」= 6 个月或 12 个月，与「零成本且长期」不符。

### F10 超低价 VPS 的 $16/年档真实存在，但只在年付促销页（实测页面）

- RackNerd 黑五 2026 页（racknerd.com/specials/，抓取 2026-11-25）：「1 GB KVM VPS **$15.98/year**」（1 vCPU / 20GB SSD / 1GB RAM / 3TB 月流量 / 1 IPv4）；2.5GB/2vCPU **$27.98/year**；4GB/4vCPU **$47.98/year**；8GB/6vCPU **$94.98/year**。
- 常规 KVM 页（racknerd.com/kvm-vps，同日）只有 512MB **$26.99/year**，其余档为月付（1GB $17.99/月 等）→ **年付低价是促销页专属**，随时下架，不能当稳定锚点。
- 与既有锚点对比：Vultr 1GB **$5/月**、2GB **$15/月**；Hetzner 共享型 **€5.49/月起**（`research.deploy-fallback.md:63-74`）。年付 $16 ≈ $1.33/月，低一个量级，代价是无 SLA、小厂、口碑本次未取证（§6 疑点 5）。
- 资源解算：1GB/1vCPU 装不下本地模型（qwen2.5 4.7GB + rerank 峰值 590MB）→ 必须「云 API + 关 rerank」；要保本地模型最低是 8GB 档 **$94.98/年（≈$7.9/月）**，此时还不如 Vultr 2GB 月付 + 云 API。

### F11 512MB 能跑本项目，但只限「关 rerank + 供方全云 + 数据外置」（实测 + 推算）

- 实测：Windows 下 app 就绪即 160.8MB WorkingSet，40 次请求后 161.5MB，无随请求增长趋势（本次实测）。
- 推算：Linux/py3.12 + uvicorn 单 worker 通常低于 Windows（未测）；加 `qdrant-client`/`httpx` 的请求期内存，稳态按 **200–300MB RSS** 预留（估算）。512MB 档剩 200MB 余量，足够 demo 但不适合压测；1GB 档可再加 fastembed，但 rerank 峰值实测 590MB WorkingSet（Windows）→ **1GB 档开 rerank 余量极小，512MB 档必须关**。
- 说明：以上为 Windows 实测，Linux 不可精确外推（大纲 §6 已要求标注）。

### F12 切云 API 的改动面很小，成本在「一次性重嵌」而非「每次问答」（仓库事实 + 文档定价）

- **generation**：只改 `.env` 三项（`GENERATION_BASE_URL/MODEL/API_KEY`，`.env.example:17-21` 已给智谱示例）；代码零改动，超时 60s（`config.py:37`）对云 API 充裕。
- **embedding**：改 `.env` 的同时必须保证维度仍是 1024（`config.py:16` + `storage.py:119-120`）；若新模型维度不同→改 `EMBEDDING_DIMENSIONS` + 重建 collection + 全量重嵌（公开轨 2934 chunk/93 次调用），私有轨需用户本地重跑。**这是一次性成本，不是每次请求成本。**
- **rerank**：`RERANK_ENABLED=false`（`config.py:27`）一行 env，代码零改动。
- 价格锚点（本次抓取）：DeepSeek 官方定价页（api-docs.deepseek.com/quick_start/pricing，2026-11-25）`deepseek-flash` 输入 **$0.15（off-peak）/ $0.30（peak）每 1M tokens**（cache miss）、cache hit $0.003/$0.006、输出 **$0.6 / $1.2**。按单问 3k 输入 + 500 输出估算 ≈ **$0.001/问**（估算）→ demo 与 10 问评测的成本可忽略。
- **云 embedding 单价本次未取证**（未抓供应商定价页）；按 2934 chunk × 800 字 ≈ 120 万 token 量级，即使按 $0.02–0.1/M 计也 < $1 一次性（估算，单价待补）。

### F13 录屏兜底的物料缺口是 3 步启动 + 架构图，判据本身已允许无公网 URL（仓库事实）

- 判据授权：`project-spec.md:41` 明写「兜底 = 完整录屏 + 快速开始」→ **无公网 URL 不违反 MVP 判据**；W8 还要求「README 含架构图与快速开始」（`project-spec.md:43`）。
- 缺口（逐条对照 `dev-environment.md:16-27`）：README 快速开始缺 ① Qdrant 二进制下载/启动（`dev-environment.md:29-37`）② Ollama 拉起（`:22-23`）③ `.env` 准备（`.env.example`）；另缺架构图。
- 录屏与 #23/#25+26 的关系：录屏本来就是 W8 交付物（`roadmap.md:49`），**兜底触发不新增范围**；#23 若走公网，录屏里可用活 URL，否则纯本地录制（`research.deploy-fallback.md:90` 同结论）。
- 建议覆盖项（沿用 `research.deploy-fallback.md:108` 并补两条）：启动全链 → 三格式上传入库 → 检索 → RAG 问答（带引用）→ agent 模式（外部来源）→ 只读/隔离效果；**新增**：预热步骤（防冷启 502，`dev-environment.md:105`）与「README 复现」镜头（证明快速开始可用）。时长 6–8 分钟为建议值，无外部标准（需用户拍板，§6）。

## 4. 方案对比矩阵

| 维度 | ① Quick Tunnel（已实测） | ② Oracle Always Free | ③ 免费 PaaS（Northflank / Koyeb / Fly） | ④ 免费 PaaS（Render / Railway，已证不行） | ⑤ 超低价 VPS（RackNerd 年付） | ⑥ 录屏兜底 |
|---|---|---|---|---|---|---|
| 成本 | ¥0 | ¥0（长期） | ¥0（额度内） | ¥0 | $15.98–94.98/年 | ¥0 |
| 资源 | 本机全量 | 2 OCPU/12GB ARM + 200GB 盘 + 10TB 出网（F1） | Koyeb 512MB/0.1vCPU；Northflank ≤$20/月；Fly $5/月 | 512MB / 0.5GB | 1GB/1vCPU（保本地模型需 8GB 档） | 本机 |
| 能否保本地模型 | 能 | **能**（12GB 装得下 5.5GB） | 不能（512MB–1GB） | 不能 | 1–4GB 档不能；8GB 档能 | 能 |
| 持久化 | 本机盘 | 200GB block | 无（Koyeb 无 volume / Northflank ephemeral / Fly volume 付费）+ Qdrant Cloud | 无 | 20–140GB SSD | 本机 |
| 休眠/回收 | 进程停即失效 | **闲置 7 天可回收**（CPU/网络/内存 <20%） | Koyeb 1h 缩零；Northflank 不休眠；Fly 需自配 | Render 15min / Railway 5–10min | 无（年付） | 无 |
| 公网入口 | 随机 `*.trycloudflare.com` | **IP:端口**（无域名） | 平台子域 + 免费 TLS（Northflank `code.run` 已见） | 平台子域 | IP:端口 | 无（视频） |
| 前置门槛 | 无账号 | 卡验证 + 抢容量（`out of host capacity`） | 注册（Koyeb/Northflank 免卡）+ **Dockerfile** | 注册 + Dockerfile | 付费 + 实名/支付渠道 | 只需录制 |
| 改动面 | 0 | 0（配置只换 `QDRANT_URL`/启动方式） | 大：关 rerank + 云 embedding + 云生成 + Qdrant Cloud + Dockerfile | 同左 | 中：云 API（若 1–4GB 档）；8GB 档可零改 | 0（补 README） |
| 稳定性 | 低（URL 变 / 125s / 无 SSE） | 中（可被回收；抢容量） | 中（额度/收购/缩零） | 低（装不下模型） | 中低（小厂、无 SLA） | 高 |
| 红线（私轨零暴露） | 需公开实例隔离全套 | 独立机器，需隔离全套 | 外部 Qdrant Cloud，密钥进平台 secrets，需隔离全套 | 同左 | 独立机器，需隔离 | **无公网暴露** |
| 演示效果 | 可点，但有超时 | 稳定 IP，延迟待测 | 可点，冷启 | 可点但跑不动 | 稳定 IP | 只能看录像 |

> 「需隔离全套」= 公开实例独立 collection/data dir + upload/delete 403（`roadmap.md:37`、`research.deploy-public-isolation.md`）。

## 5. 结论与建议

**结论：值得做的只有两条——录屏兜底（默认主路径）与 Northflank 免费档（若愿意切云 API）；Oracle 是「资源最优但前置最重」的可选项；超低价 VPS 在 1GB 档不成立、8GB 档不如月付大厂；Koyeb/Fly/Render/Railway/AWS/Azure/Google 在本项目约束下都劣于 Northflank 或 Oracle。**

1. **默认路径 = 录屏兜底**（不改 #23 裁决，只补物料）：判据已允许（`project-spec.md:41`），零账号、零成本、零公网暴露。前置只有三件：README 补齐 Qdrant/Ollama/`.env` 三步、README 架构图、按 F13 覆盖项录制 6–8 分钟。
2. **若要一个「活 URL」且不愿注册任何账号**：Quick Tunnel 仍是唯一零门槛选项（已实测），接受 URL 变动与 125s 超时；它不是新方案，本文件不重证。
3. **若要稳定地址且愿意注册（不要卡）**：首选 **Northflank Sandbox**（$20/月额度、always-on 不休眠、`code.run` 免费 TLS）。代价：必须新增 Dockerfile + 关 rerank + embedding/生成切云 + Qdrant Cloud；512MB–1GB 档按 F11 的余量评估可行。
4. **若愿意提供卡做验证、且能接受抢容量与回收**：**Oracle Always Free** 是唯一能保住本地模型的免费档（12GB/2 OCPU/10TB 出网），且无需域名（IP:端口）。风险清单见 F2；若选它，**必须先实测「2 OCPU ARM 跑 qwen2.5 的单问延迟」再定**（超 60s 即不可用）。
5. **免费 PaaS 的排除项**：Koyeb 0.1 vCPU + 收购整合（F5）、Fly 要卡且免费额度只够 256MB 机（F6）、Render/Railway 已证装不下（`research.deploy-fallback.md:44-56`）、AWS/Azure 是 6/12 个月限时信用（F9）、Google e2-micro 仅 1GB 出网且需计费账号（F8）。
6. **VPS 的定位**：$15.98/年 1GB 档只能「云 API + 关 rerank」，与 Northflank 免费档能力重叠却要付费；要保本地模型需 8GB 档 $94.98/年（≈$7.9/月），不如 Vultr 2GB $15/月 有 SLA（`research.deploy-fallback.md:67`）。**VPS 只在「要固定 IP + 不接受任何 PaaS 依赖」时才有意义。**

**推荐主路径与触发条件**（供 #23 裁决，不代替裁决）

| 触发条件 | 走哪条 |
|---|---|
| 默认 / 验收窗口内不想折腾账号 | ⑥ 录屏兜底（+ 可选 ① Quick Tunnel 当加分项） |
| 需要一个可点的稳定 URL，且能接受切云 API + Dockerfile | ③ Northflank Sandbox |
| 能接受卡验证、且愿意实测 CPU 生成延迟 | ② Oracle Always Free（首次部署先跑延迟实测） |
| 必须固定 IP、且年付预算 ≤$20 | ⑤ RackNerd 1GB 年付（云 API 形态） |

**共同前置**（任一公网路线都需，且都属 #23 范围）：公开实例隔离（独立 collection/data dir + upload/delete 403）、`.env` 密钥只进平台 secrets 不入仓、部署后冒烟（health/检索/问答/agent）。

## 6. 疑点与人工协助

**疑点**

1. **Oracle A1 额度口径冲突**：公开资料普遍写「4 OCPU / 24GB」，本次官方文档两处均写「2 OCPU / 12GB」。本文件采信官方文档；若用户注册后控制台 Limits 显示 4/24，说明文档滞后或按 tenancy 类型区分——**未注册无法验证**。
2. **云 embedding 单价未取证**：只估了「重嵌总成本 < $1」的量级，未抓任何供应商价目表。
3. **Linux 内存未测**：F11 的 160MB/590MB 是 Windows 实测，512MB 档在 Linux 上的真实余量需部署后以 `docker stats`/`ps` 复核。
4. **Azure 免费 VM 规格未取证**：页面 JS 渲染，HTML 内无 B1s/750 字样。
5. **RackNerd 口碑/跑路风险无第三方证据**：本次只抓了官网页面，未取 LowEndTalk/Trustpilot 等评价。
6. **免费 PaaS 能否构建本项目未实测**：仓库用 `uv` + hatchling，buildpack 是否识别未知 → 以「需新增 Dockerfile」计成本（推断）。

**人工协助（#11/#12 五要素）**

| # | 事项 | AI 为何做不了 | 现场（入口） | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|---|
| H1 | Oracle 注册 / 区域 / 卡验证 | 需注册、实名、支付卡授权 | oracle.com/cloud/free/ | ① 选 home region ② 填卡做 $1 验证 ③ 建 A1 实例看是否 `out of host capacity` | 成功后看控制台 Limits：2/12 还是 4/24 | ≤5 分钟 |
| H2 | 2 OCPU ARM 跑 qwen2.5 的延迟 | 需真实 A1 实例 | Oracle 实例内 Ollama | ① 装 `ollama-linux-arm64` ② `ollama run qwen2.5` ③ 记一次中文问答耗时 | <60s → 可保本地生成；>60s → 切云 API | ≤10 分钟 |
| H3 | 是否接受「切云 API + 新增 Dockerfile」 | 属 #23 范围裁决（超原范围） | 无需现场 | 看 §4 矩阵 ③ 列后拍板 | 接受 → Northflank 路线可研；不接受 → 只剩 ⑥/①/② | ≤2 分钟 |
| H4 | VPS 预算上限 | 需付费决策 | 无需现场 | 看 F10 报价后回复 | 「≤$20/年」→ RackNerd 1GB；「不租」→ 关闭 ⑤ | ≤2 分钟 |
| H5 | 录屏时长与覆盖项 | 属验收口径取舍 | 无需现场 | 确认 F13 六段覆盖项与 6–8 分钟 | 逐条「接受/修改」 | ≤2 分钟 |

## 7. 附录：抓取命令与输出摘要

批量抓取脚本置于项目外临时目录（`/tmp/lowcost-probe/fetch.sh`，已删除）：

```bash
curl -sL --max-time 45 -o <name>.html -w "%{name} %{http_code} %{size_download} %{time_total}\n" [-x http://127.0.0.1:7890] <url>
```

| 目标 | 状态 / 大小 | 采用的结果 |
|---|---|---|
| oracle.com/cloud/free/ | 200 / 80,579B | 卡验证政策、$300/30 天、闲置 30 天终止、多账号禁止 |
| docs.oracle.com/.../freetier_topic-Always_Free_Resources.htm | 200 / 53,761B | A1 = 1,500 OCPU·h + 9,000 GB·h ≈ **2 OCPU/12GB**；200GB 盘；10TB 出网；闲置回收三判据 |
| koyeb.com/pricing | 200 / 274,111B | Pro/Scale 价目；「joining Mistral AI」横幅；无免费 compute plan 条目 |
| koyeb.com/docs/reference/instances | 200 / 364,889B | Free Instance = 512MB / 0.1 vCPU / 2GB SSD、单 org、无 volume、1h 缩零 |
| fly.io/docs/about/pricing/ | 200 / 352,149B | Free plan $1（无卡）/$5 每月（加卡）、≤3 Machines；256MB $2.19、512MB $3.69、1GB $6.70；volume $0.15/GB |
| northflank.com/pricing | 200 / 169,690B | Sandbox 免费免卡、$20/月额度、2 services、always on、`code.run` 免费 TLS、出网 $0.06/GB |
| cloud.google.com/free/docs/free-cloud-features | 直连 **000/21s 超时**；代理 200 / 181,770B | e2-micro 1 台 + 30GB PD + 1GB 出网；Cloud Run 2M 请求/180k vCPU-s；需计费账号 |
| aws.amazon.com/free/ | 200 / 434,059B | $100 + 最多 $100、6 个月上限 |
| aws.amazon.com/free/compute/ | 200 / 393,539B | EC2 免费档机型「Use credits」，无永久免费 VM |
| azure.microsoft.com/en-us/pricing/free-services/ | 200 / 184,975B | 12 个月 + 65+ always-free + $200/30 天；VM 规格未渲染 |
| racknerd.com/kvm-vps | 200 / 18,639B | 512MB $26.99/年；1GB 起为月付 |
| racknerd.com/specials/ | 200 / 197,490B | 黑五：1GB **$15.98/年**、2.5GB $27.98/年、4GB $47.98/年、8GB $94.98/年 |
| api-docs.deepseek.com/quick_start/pricing | 200 / 29,510B | deepseek-flash 输入 $0.15–0.30/M、输出 $0.6–1.2/M |
| api.github.com/.../qdrant/releases/latest | 200 / 18,630B | v1.20.2；`qdrant-aarch64-unknown-linux-musl.tar.gz` 32,304,379B |
| api.github.com/.../ollama/releases/latest | 200 / 34,297B | v0.40.18；`ollama-linux-arm64.tar.zst` 1,704,011,634B |
| pypi.org/pypi/onnxruntime/json（+1.23.2/1.22.1） | 200 / 1,123,855B 等 | cp312 `manylinux_2_27/2_28_aarch64` wheel 存在 |
| pypi.org/pypi/fastembed/json | 200 / 86,484B | 0.9.1 纯 py wheel；py3.12 约束 `onnxruntime<1.24` |
| pypi.org/pypi/tokenizers、mmh3、py-rust-stemmers | 200 | 三者均有 cp312 aarch64 manylinux wheel |

本机实测（2026-11-25，Windows 10 / Python 3.12.14 / 项目 `.venv`）：

```text
RERANK_ENABLED=false PYTHONDONTWRITEBYTECODE=1 .venv/Scripts/python.exe -m uvicorn app.main:app --port 8123
  → /health {"status":"ok"} @2s（Qdrant 未连，startup 不建连：storage.py:318-325）
  → WorkingSet 160.8MB / Private 493.6MB（就绪）；40 次请求后 161.5MB / 493.8MB
fastembed TextCrossEncoder('BAAI/bge-reranker-base') 单进程
  → 加载 ≈28s；PeakWorkingSet 590.3MB；Private 1560.4MB；推理后 WorkingSet 回落 104.8MB
```

清理：探针进程已停止（8123 无监听），`/tmp/lowcost-probe` 已删除；项目内未写任何非本文档文件（`git status` 仅多出研究文档）。
