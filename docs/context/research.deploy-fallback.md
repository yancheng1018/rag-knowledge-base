# research.deploy-fallback · Tunnel 不可行时的 VPS / 免费托管备选与兜底判据

> 组级研究 `research.deploy-rollout` 子题 3（阶段 B，消费子题 1/2 结论）；服务对象 roadmap v0.8.0 #23。
> 外部事实抓取日期：**2026-11-25**（经本机代理 127.0.0.1:7890 抓取，逐条注 URL）；本机事实引用仓库文档并标 file:line。
> 本文件只产出事实与建议，不改 spec/代码，不替 #23 裁决预算。

## 1. 问题定义

一句话：**若 cloudflared Tunnel 在本机/本网络不可行，VPS 与免费托管两条备选路线的成本、前置与资源可行性如何，「完整录屏 + 快速开始」兜底判据与迁移成本是什么。**

子问题 = 大纲 §5.1 F1–F5；不重证子题 1（Tunnel 实测）与子题 2（公开实例隔离）已坐实的事实。

## 2. 现状

| 维度 | 现状事实（本次实读/引用） |
|---|---|
| 本机模型体积 | embedding `qwen3-embedding:0.6b` 639MB、生成 `qwen2.5:latest` 4.7GB、rerank fastembed `BAAI/bge-reranker-base` 约 1GB（`docs/context/dev-environment.md:49-53`） |
| 本机 rerank 延迟 | 20 候选 CPU 实测 6.7s（load 9.4s；warm 6.7–7.1s；`docs/context/stages/native-runtime/gate.json:17,71`，2026-11-24 探针） |
| Qdrant 资源量级 | 万级 1024 维全量 float32 + 索引 < 50MB（`docs/context/research.qdrant-dimension-impact.md:45-48`，2026-10-23） |
| 启动链 | Qdrant 原生二进制 + 进程内 rerank + 本机 Ollama（`docs/context/dev-environment.md:16-27`）；`scripts/start_qdrant.py:23-25` Windows 取 `qdrant.exe`、其余取 `qdrant`，`:52-53` Linux 走 `start_new_session` |
| 配置面 | 供方全在 `.env`：EMBEDDING/GENERATION 的 BASE_URL/MODEL/KEY（`.env.example:3-21`），云端切换已有示例（`.env.example:21`） |
| 部署约束 | 无公网 IP/域名/服务器；日志与数据不入仓；服务需自持（`docs/context/project-spec.md:24`） |
| 验收兜底口径 | 「可访问 demo（公网方案待定…；兜底 = 完整录屏 + 快速开始）」（`docs/context/project-spec.md:41`）；#23 方向结论同样写明「兜底=完整录屏+快速开始（判据允许）」（`docs/context/roadmap.md:37`） |
| 快速开始现状 | `README.md:9-16` 仅 `uv sync` + `uvicorn` + 访问 `/health`——**未含 Qdrant 启动、Ollama 拉起、`.env` 准备**（对照 `dev-environment.md:17-27`） |
| 子题 1 结论 | Quick Tunnel 零成本可跑通（公网 /health 200），但 URL 每次变、125s 硬超时（140s 请求实测 126.03s 返回 524）、不支持 SSE、无 CF 侧限速/认证；Named Tunnel 受阻于账号/域名（`research.deploy-tunnel.md`） |
| 子题 2 结论 | 公开实例须独立 Qdrant 进程 + 新 storage/端口/collection + 只读 403 + 只读 key；公开轨三格式 seed 2934 chunk、93 次 embedding（`research.deploy-public-isolation.md`） |

## 3. 关键发现

### F1 模型侧的真实门槛是 RAM 不是磁盘，且本机实测延迟不能外推到 VPS

- 三模型权重合计约 6.3GB（639MB + 4.7GB + ~1GB，`dev-environment.md:49-53`）；万级 chunk 的 Qdrant 只占 <50MB（`research.qdrant-dimension-impact.md:45-48`）。→ 磁盘 20–40GB 的廉价 VPS 从不构成约束，约束是「要不要在云端常驻 qwen2.5」。
- 本机 rerank 6.7s/20 候选是台式 CPU 实测（`gate.json:17`）；**同一数值不能直接外推到共享型 VPS vCPU**（本文件按估算处理，不外推）。
- 无 GPU 的云端若仍跑本地 Ollama，生成阶段只能走 CPU 推理——本项目无 CPU 生成实测，**不推测 token/s**（见 §6 疑点 2）。

### F2 Hugging Face Spaces 免费档已不能承载计算型（Docker/Gradio）Space——这是相对旧假设的最大反转

- 「Static Spaces are free for everyone. Gradio and Docker Spaces run on compute and **require a paid plan to create: PRO for personal accounts, Team or Enterprise for organizations**」；免费个人账号仅剩「up to 2 Gradio Spaces running on ZeroGPU」（huggingface.co/docs/hub/spaces-overview，2026-11-25）。
- 免费 CPU Basic 规格仍为 **2 vCPU / 16GB RAM / 50GB 非持久磁盘**；仅 80/443/8080 端口放行；免费硬件闲置会休眠、无法常驻（同上）。
- **持久存储功能已下线**：「The persistent storage feature is no longer available so this setting will be ignored」（huggingface.co/docs/hub/spaces-config-reference，2026-11-25）；Docker Space 数据「lost whenever your Docker Space restarts」，替代品是需另付费的 Storage Bucket（huggingface.co/docs/hub/spaces-sdks-docker，2026-11-25）。
- PRO 定价 $9/月/人；Team $20/月/人；CPU Upgrade（8 vCPU/32GB）$0.03/小时、$22/月（huggingface.co/pricing，2026-11-25）。
- 结论：本项目是 FastAPI + Qdrant 进程，只能走 Docker SDK → **免费档不可用**；付费最低 $9/月，且仍无持久盘（每次重启丢 Qdrant 数据）。这与「免费托管零成本」的既有印象（`research.mcp-client-protocol.md:26` 仅记「免费托管无 GPU」）不同，需按 2026-11 实况修正。

### F3 Render 免费档：512MB RAM、750 实例小时/月、15 分钟休眠、无持久盘

- Free instance：**512MB RAM、<1 CPU**；带宽 5GB/月（render.com/pricing，2026-11-25）。
- 「Render spins down a Free web service that goes **15 minutes** without receiving any inbound traffic」，冷启「takes about one minute」（render.com/docs/free，2026-11-25）。
- **文件系统临时**：「Free web services cannot」挂持久盘；每次 redeploy/restart/spin-down 丢本地文件（同上）。
- 每 workspace 每月 **750 Free instance hours**，耗尽即全月停服（同上）。
- 结论：512MB 装不下 fastembed（~1GB）与 qwen2.5（4.7GB）→ 免费档必须「Qdrant 外置 + embedding 走云 + 生成走云 + rerank 关闭/走 API」。

### F4 Railway 免费档：0.5GB RAM、$1 额度、5–10 分钟休眠、无自定义域名

- Free：**$1/月用量额度**、单服务 **≤1 vCPU / 0.5GB RAM**、**0.5GB volume**、1 项目 3 服务、无需信用卡（railway.com/pricing，2026-11-25）。
- 「after **5 to 10 minutes** without outbound traffic they sleep, and the next request wakes them」；免费档「Custom domains: Trial only」（同上）。
- 结论：与 Render 免费档同量级且更小，不能承载本项目任何本地模型。

### F5 Qdrant Cloud 免费层是两条免费路线唯一可用的持久化落点

- Free Tier：**1GB RAM / 4GB 磁盘**、单 AZ、无 HA；超出即须升级 Standard Tier（qdrant.tech/pricing，2026-11-25）。
- 公开轨 2934 chunk × 1024 维 ≈ 12MB 向量（按 4KB/向量推算，`research.qdrant-dimension-impact.md:45`），远低于 4GB → **容量够用**；但引入外部依赖与网络出口（同页 tier 表：Free Tier 的 Uptime SLA 栏为空，FAQ 明写「without high availability」）。

### F6 VPS 价格锚点：海外可取证（$5–20/月），国内标价未取证

| 项 | 事实 | 来源/日期 |
|---|---|---|
| Vultr vc2-1c-1gb | 1 vCPU / 1GB / 25GB / 1TB 流量，**$5/月** | `api.vultr.com/v2/plans` 实抓 JSON，2026-11-25 |
| Vultr vc2-2c-2gb | 2 vCPU / 2GB / 65GB / 3TB，**$15/月** | 同上 |
| Vultr vc2-2c-4gb | 2 vCPU / 4GB / 80GB / 3TB，**$20/月** | 同上 |
| Hetzner 共享型 | 「starting from **€5.49 per month, excl. VAT**」 | hetzner.com/cloud，2026-11-25 |
| 国内云（阿里云轻量/腾讯轻量） | **未取证**：阿里云页面价格由 JS 渲染（HTML 内无「元/月」字样）；腾讯 `cloud.tencent.com/document/product/1207/44655` 返回 989B 反爬页；`help.aliyun.com` 三个候选 URL 均返回同一 24,736B 404 页 | 本次探测，2026-11-25 |
| 国内机房前置 | 实名/备案要求**本次未取得官方页面佐证**，不作断言 | — |

- 项目侧的价格预期是「¥几十/月」（`project-spec.md:24`），与 Vultr/Hetzner 量级（$5–20、€5.49 起）一致，但**项目那句话是自述，不是外部定价证据**。

### F7 VPS 最小可行配置（估算，标注假设）

| 形态 | 配置 | 依据 / 假设 |
|---|---|---|
| A. 保留本地模型（Ollama qwen2.5 + 本地 rerank） | **≥8GB RAM / 2 vCPU / 40GB 盘**，无 GPU 时生成延迟不可接受（未测） | 权重 6.3GB + 运行时开销（估算）；CPU 生成未实测，**不得引用本机 GPU 数据外推** |
| B. 生成走云 API、embedding 走云、rerank 关闭或走云（推荐最小档） | **2 vCPU / 2GB / 40GB 盘** 起（Vultr $15/月档） | Qdrant <50MB + app 数百 MB（估算）；若保留 fastembed rerank 需 +~1GB 峰值内存与 6.7s/20 候选量级的 CPU 时间（本机实测，VPS 会更慢） |
| 磁盘 | 20–40GB 足够 | 模型不进 VPS（B 形态），公开轨语料 ~5MB 级（`corpus/`） |

- 「无 Docker」口径在 VPS 上仍成立：Qdrant 官方 Linux tarball（`dev-environment.md:36` 记 `qdrant-x86_64-unknown-linux-musl.tar.gz`）+ systemd 两个 unit（qdrant、app）；`start_qdrant.py` 的 Linux 分支已存在（`scripts/start_qdrant.py:52-53`），但该脚本是「开发机启动器」，VPS 上更自然的落点是 systemd（本次未写 unit，仅指出落点）。

### F8 兜底「完整录屏 + 快速开始」的物料有实质缺口

- 验收只要求「可访问 demo + 10 问评测 + README 含架构图与快速开始」（`project-spec.md:41-43`），**兜底不要求公网 demo**——这条是判据的全部授权来源。
- 但现有 `README.md:9-16` 的快速开始**从零跑不通**：缺 ① Qdrant 二进制下载/启动（`dev-environment.md:29-37`）② Ollama 拉起（`:22-23`）③ `.env` 准备（`.env.example`）。录屏若以「跟着 README 能复现」为判据，这三步必须先补进 README。
- W8 还差「架构图 + 演示录屏」（`project-spec.md:37`），录屏属 W8 交付物而非 #23 专属，故兜底触发不改变 W8 范围。

## 4. 四路线对比矩阵

| 维度 | ① Tunnel（子题 1） | ② VPS（本机无 Docker 迁 Linux） | ③ 免费托管（Render/Railway + Qdrant Cloud） | ④ 兜底：录屏 + 快速开始 |
|---|---|---|---|---|
| 可行性 | 已实测跑通（Quick） | 高：tarball + systemd + uv，代码零改 | **低**：HF Docker 需 PRO；Render/Railway 512MB/0.5GB 装不下本地模型 | 最高：无外部依赖，仅需物料补齐 |
| 成本 | ¥0 | $5–20/月（Vultr）/ €5.49 起（Hetzner）/ 国内未取证 | $0（Render free + Qdrant Cloud free）；HF 路线 $9/月起 | ¥0 |
| 维护 | 电脑常开、URL 每次变、进程看护 | 一台机全包（systemd 重启、系统更新） | 三处外部依赖（托管+Qdrant Cloud+云 LLM），休眠/重建/额度 | 一次性录制，后续无运维 |
| 红线（私轨零暴露） | 公开实例需子题 2 全套隔离（独立进程/collection/只读 key） | 同左；VPS 独立机器，隔离更彻底 | 隔离更强（外部 Qdrant Cloud 单独 cluster），但 `.env` 密钥进平台 secrets | 无公网暴露，红线风险最低 |
| 演示效果 | 公网可点，但 125s 超时/无 SSE/URL 变动 | 公网稳定、可常驻、可绑域名（需自备） | 休眠冷启 1 分钟、无持久盘、无自定义域名（免费档） | 只能录屏，无「可访问 URL」 |
| 对 #23 范围的冲击 | 无（原路线） | 小：配置面不变，仅换 QDRANT_URL + 启动方式 | **大**：必须切 embedding/生成供方、关/换 rerank（超原范围，需裁决） | 无 |

## 5. 结论与建议

1. **主路线仍是 Tunnel，兜底不改变主路线**。子题 1 已实测 Quick Tunnel 可用；本子题的结论是「不要为兜底提前迁 VPS/免费托管」。
2. **VPS 是唯一能同时保住本地模型与公网稳定地址的备选**：推荐形态 B（生成/embedding 走云、rerank 关闭或走云、Qdrant 原生 tarball + systemd），2 vCPU/2GB/$15 月档起步；形态 A（云端跑 qwen2.5）不建议——无 GPU 生成延迟本机无实测，且需 ≥8GB RAM 档位（$40/月量级）。VPS 的国内机房价格与实名/备案要求本次未取证，若用户只考虑国内机房，需人工核对定价页。
3. **免费托管在 2026-11 实况下不构成可行路线**：HF Spaces Docker 需 PRO（$9/月，仍无持久盘），Render free 512MB/750h/15 分钟休眠、Railway free 0.5GB——都装不下 fastembed/qwen2.5，必须切 embedding + 生成供方并外置 Qdrant，属超 #23 原范围，需用户先行裁决。
4. **兜底判据（建议，待用户确认）**：交付物 = ① 可离线复现的 README 快速开始（补齐 Qdrant/Ollama/.env 三步）② 一份 6–8 分钟完整录屏，覆盖：启动全链 → 三格式上传入库 → 检索 → RAG 问答（带引用）→ agent 模式（外部来源）→ 只读/隔离效果；③ 10 问评测记录。
5. **建议的兜底触发条件**（满足任一即启用录屏，不替代 #23 裁决）：① Quick Tunnel 在验收窗口内连续不可用且 5 分钟内无法恢复；② 完整问答（含 agent）反复超过 125s 撞 524；③ 用户不接受「URL 每次变 + 电脑常开」；④ 演示必须面向第三方且需要稳定地址。
6. **迁移成本（F4）**：
   - → VPS：配置面零改（`.env` 指向新 QDRANT_URL/云供方）；数据两条路——拷 `qdrant-storage` 目录（同版本 v1.20.2）或按子题 2 的 API seed 重灌（2934 chunk/93 次 embedding）；启动由 `start_qdrant.py` 换 systemd；回滚 = 停 VPS、本机照旧，无数据迁移反向耦合。
   - → 免费托管：需新增 Dockerfile（当前无 Docker，`dev-environment.md` 已把 Docker 退役）+ 改端口（HF 仅 8080/80/443）+ 云供方三件套 + Qdrant Cloud URL；回滚成本最高。
   - → 兜底：零迁移，只补 README 与录制。

## 6. 疑点与人工协助

**疑点（需用户/后续裁决）**

1. 国内 VPS 标价与实名/备案前置**本次未取证**（阿里云 JS 渲染、腾讯反爬 989B、help.aliyun 404），所以「国内机房更便宜/更麻烦」无证据，只报探测事实。
2. 云端无 GPU 的生成延迟**本项目无实测**，形态 A 的可行性只能标「估算」，不得引用本机 3070 Ti 数据。
3. HF Spaces 的 Storage Bucket 计费单价未从页面抽出（只知「per-TB pricing」），若走 HF 付费路线需补价。
4. 录屏时长 6–8 分钟为建议值，无外部标准依据。

**人工协助（#11/#12 五要素）**

| 事项 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| VPS 预算/采购 | 需支付、实名、账号 | 用户持有的云平台控制台 | ① 看 Vultr/Hetzner 报价页 ② 回复预算上限与是否接受海外机房 | 给出「月预算 ≤X」或「不租」 | ≤5 分钟 |
| 国内 VPS 实际标价与实名/备案要求 | 页面反爬/JS 渲染，AI 取不到 | 阿里云/腾讯云轻量购买页（登录后） | ① 打开轻量套餐页 ② 记录 2 核 2G 档月价与实名提示 | 记录到本文件附录即可 | ≤5 分钟 |
| 免费托管是否允许切供方 | 属 #23 范围裁决（超原范围） | 无需现场 | 看 §4 矩阵后拍板「允许/不允许」 | 允许→免费路线可研；不允许→免费路线关闭 | ≤2 分钟 |
| 兜底启用阈值 | 属项目取舍 | 无需现场 | 确认 §5 第 5 条四个触发条件 | 逐条「接受/修改」 | ≤2 分钟 |

## 7. 附录：抓取命令与摘要

批量抓取（脚本置于项目外临时目录，未入仓）：

```bash
curl -sL -o <name>.html -w "%{http_code} %{size_download}" --max-time 45 \
  -x http://127.0.0.1:7890 <url>
```

| 目标 | 状态 | 结果 |
|---|---|---|
| huggingface.co/docs/hub/spaces-overview | 200 / 234,367B | 免费档=CPU Basic 2vCPU/16GB/50GB 非持久；Docker/Gradio 需付费计划；闲置休眠；端口 80/443/8080 |
| huggingface.co/docs/hub/spaces-config-reference | 200 / 201,667B | 持久存储功能已下线（`suggested_storage` 被忽略） |
| huggingface.co/docs/hub/spaces-sdks-docker | 200 / 235,009B | 重启丢盘；替代=Storage Bucket；容器 UID 1000 |
| huggingface.co/pricing | 200 / 247,047B | PRO $9/月、Team $20/人/月、CPU Upgrade $0.03/h |
| render.com/docs/free | 200 / 383,914B | 15 分钟休眠/约 1 分钟冷启/750 h/月/免费无持久盘 |
| render.com/pricing | 200 / 777,283B | Free=512MB RAM、<1 CPU、5GB 带宽；付费 $7/月起 |
| railway.com/pricing | 200 / 307,727B | Free=$1 额度、0.5GB RAM、0.5GB volume、5–10 分钟休眠 |
| qdrant.tech/pricing/ | 200 / 126,667B | Free Tier=1GB RAM/4GB 磁盘、单 AZ |
| api.vultr.com/v2/plans?type=vc2 | 200 / 7,519B(JSON) | $5 / $15 / $20 三档规格与价 |
| hetzner.com/cloud | 200 / 156,577B | 共享型「from €5.49/mo, excl. VAT」 |
| vultr.com/pricing | **403** / 5,374B | 改用官方 API 取价 |
| cloud.tencent.com/document/product/1207/44655 | **989B 反爬页** | 国内标价未取证 |
| help.aliyun.com（3 个候选 URL） | 200 但均 24,736B 404 页 | 国内标价未取证 |

本机侧只读引用：`docs/context/dev-environment.md`、`docs/context/project-spec.md`、`docs/context/roadmap.md`、`README.md`、`.env.example`、`scripts/start_qdrant.py`、`docs/context/stages/native-runtime/gate.json`、`docs/context/research.qdrant-dimension-impact.md`。未在项目内写任何非本文档文件。
