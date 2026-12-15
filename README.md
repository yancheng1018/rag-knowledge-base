# rag-knowledge-base

个人知识库 RAG 问答服务：上传文档（pdf/md/txt/epub）→ 解析分块 → embedding 入库 → 检索 → rerank → LLM 生成带引用来源的答案；另接 1 个 MCP 真实工具（web search）展示 Agent 能力。项目定位、范围边界与 MVP 验收标准见 [docs/context/project-spec.md](docs/context/project-spec.md)。

技术栈：Python 3.12 · FastAPI · uv · Qdrant 官方原生二进制（v1.20.2，无 Docker）· fastembed 进程内本地 ONNX rerank（`BAAI/bge-reranker-base`）· openai SDK 兼容层（默认本地 Ollama `qwen3-embedding:0.6b` + `qwen2.5:latest`，可在 `.env` 切云端国产 API）。

## 架构图

```mermaid
flowchart LR
    FE["前端<br/>问答页 / 文档管理页 / 公开只读单页"] --> API["API<br/>FastAPI（/health + /api/*）"]
    API --> PARSE["解析<br/>pdf / md / txt / epub"]
    PARSE --> CHUNK["分块<br/>structure-aware chunk"]
    CHUNK --> EMB["embedding<br/>qwen3-embedding:0.6b"]
    EMB --> QD[("Qdrant<br/>dense + BM25 混合索引")]
    API --> RET["检索<br/>dense + BM25 混合召回"]
    QD --> RET
    RET --> RERANK["rerank<br/>fastembed ONNX bge-reranker-base"]
    RERANK --> GEN["生成<br/>LLM（Ollama / OpenAI 兼容 API）"]
    GEN --> ANS["带引用答案<br/>文档 citations [n]"]
    API --> AGENT["Agent 模式<br/>/api/answers mode=agent"]
    AGENT --> TOOL["工具调用<br/>function calling / tool_calls"]
    TOOL --> MCP["MCP 工具<br/>duckduckgo-mcp-server（web search）"]
    MCP --> EXT["外部来源 external_sources [W#]<br/>（与文档 citations [n] 分列）"]
    AGENT --> GEN
    GEN --> EXT
```

主链：前端 → API → 解析/分块/embedding → Qdrant → 检索/rerank → 生成 → 带引用答案。
Agent 分支：`/api/answers` 传 `mode=agent` 时，模型可调用白名单 MCP 工具（默认 `search`）；工具结果以 `[W1]…` 记入 `external_sources`，与文档 `citations` 的 `[n]` 分列。

## 快速开始

### 前置条件

- Python 3.12+ 与 [uv](https://docs.astral.sh/uv/)。
- LLM / embedding：本地 [Ollama](https://ollama.com/)（默认），或在 `.env` 切云端 OpenAI 兼容 API（`EMBEDDING_*` / `GENERATION_*` 的 `BASE_URL`、`MODEL`、`API_KEY`）。
- Qdrant v1.20.2 原生二进制（无 Docker），放到 `tools/qdrant/qdrant.exe`（Windows）或 `tools/qdrant/qdrant`（Linux/macOS）。

### 步骤

```bash
git clone https://github.com/yancheng1018/rag-knowledge-base.git
cd rag-knowledge-base
uv sync

# 配置：默认本地 Ollama；按需编辑 .env（云端 API、密钥等）。.env 已 gitignore，密钥永不入库
# 已有 .env 不覆盖，保留现有配置；按需与 .env.example 手工合并
[ -f .env ] || cp .env.example .env

# 本地模型（使用 Ollama 时）
ollama pull qwen3-embedding:0.6b
ollama pull qwen2.5:latest

# 下载 Qdrant v1.20.2 原生二进制并解压到 tools/qdrant/（tools/ 不入仓）
mkdir -p tools/qdrant && cd tools/qdrant
curl -LO https://github.com/qdrant/qdrant/releases/download/v1.20.2/qdrant-x86_64-pc-windows-msvc.zip
unzip -o qdrant-x86_64-pc-windows-msvc.zip
cd ../..

# 起 Qdrant（默认 storage=data/qdrant-storage，端口 6333；二进制缺失时打印下载 URL 并 exit 1）
uv run python scripts/start_qdrant.py

# 起应用（8000）
uv run uvicorn app.main:app --reload
```

其他平台：Linux x64 用 `qdrant-x86_64-unknown-linux-musl.tar.gz`，macOS 用 `qdrant-aarch64-apple-darwin.tar.gz`，均取自同一 release 页面。

健康检查：

```bash
curl -s http://127.0.0.1:8000/health
# 预期：{"status":"ok"}
```

> 首次 rerank 调用会下载/加载 `BAAI/bge-reranker-base`（约 1GB，网络受限可设 `HF_ENDPOINT=https://hf-mirror.com`），之后进程内复用。首次 Ollama 生成冷启动可能超过默认超时 60s（`GENERATION_TIMEOUT_SECONDS`）；建议先预热模型，见 [docs/context/dev-environment.md](docs/context/dev-environment.md) §4。

### 可选：写入语料

打开 `http://127.0.0.1:8000/documents.html` 上传，或用 curl（支持 pdf/md/txt/epub；`corpus` 留空即 `default`，西游填 `xiyouji`）：

```bash
curl -s -X POST http://127.0.0.1:8000/api/documents \
  -F "file=@corpus/sanguo.txt" -F "corpus=default"
```

公开轨 5 文件 seed（三国三格式 + 西游 txt/pdf）用部署节的 `scripts/seed_public_demo.py`（仅允许 `127.0.0.1:8001`）。

## 部署口径

本机**公开只读实例**与私有实例完全隔离：

- Qdrant：原生二进制仅 bind `127.0.0.1`，HTTP `6335` / gRPC `6336`，storage 为 `data/public-qdrant-storage`，collection 为 `public_kb`。
- 应用：`127.0.0.1:8001`，`READ_ONLY=true`；静态页切到 `static_public/` 公开问答单页（[src/app/static_public/index.html](src/app/static_public/index.html)）。
- 只读行为：写/删端点返回 403；`/docs`、`/redoc`、`/openapi.json`、`/documents.html` 关闭；Qdrant 侧 seed 后仅保留 RO key。
- 密钥：`QDRANT_API_KEY` / `QDRANT_RW_KEY` / `QDRANT_RO_KEY` 只走进程 env 或 `.env`；模板与文档均为占位符，不入仓、不打印。
- seed：`scripts/seed_public_demo.py` 仅允许 `http://127.0.0.1:8001`；已有文档且未传 `--reset` 会拒绝，`--reset --confirm-reset` 才重灌；seed 三国三格式与西游两格式，末尾断言 5 文档。
- 冒烟：`scripts/smoke_public_demo.py` 仅允许 `127.0.0.1:8001`，覆盖 health/documents 白名单/search/answers rag+agent/写删 403/文档关闭。
- **Tunnel 不启动 / 未启动**：未来可选 `cloudflared` 仅映射应用 `8001`，绝不映射 Qdrant `6335`/`6336`；**当前无公网部署**。

启动序列、RO key 验证与边界核对见 [docs/context/dev-environment.md](docs/context/dev-environment.md) §6。

## 语料

双轨口径：

- **公开轨**（可入仓）：两部公版书——《三国演义》（txt / pdf / 实体卡 md）与《西游记》（txt / pdf）。来源、指纹与再生方式见 [corpus/README.md](corpus/README.md)。
- **私有轨**（仅本地 `data/`，不入仓）：红线是原文与全部 RAG 提炼产物永不公开；提炼能力演示一律跑公开轨。

**为什么放公版书**：一是版权安全——公版书无现代点校负担，可公开、可复现、可入仓；二是长篇真实语料——章回结构天然适配结构感知分块与实体卡/别名检索，可回应朴素 RAG 对全书型问题的全局聚合短板。

## 评测

评测分两级（契约见 [docs/context/project-spec.md](docs/context/project-spec.md)）：

- **L1 基础（floor，硬门）**：#31 v3 契约，三国（`default`）与西游（`xiyouji`）各 10 题。2026-12-14 RUN5 两集 L1 floor 全部达成：sanguo 逐项等于 RUN0 控制，xiyouji 各项达标。证据：[docs/context/stages/corpus-onboarding/gate.json](docs/context/stages/corpus-onboarding/gate.json)、[docs/context/stages/corpus-onboarding/report.md](docs/context/stages/corpus-onboarding/report.md)、[docs/context/eval-record-sanguo-10q-recheck4.md](docs/context/eval-record-sanguo-10q-recheck4.md)、[docs/context/eval-record-xiyouji-10q-recheck2.md](docs/context/eval-record-xiyouji-10q-recheck2.md)。
- **L2 富化（目标，不作验收门）**：实体卡/别名补强与质量目标（如 MRR、answer_ok、R@5）**未达、不作验收门、不宣称**，仅作目标注记；实测残余见 report 与 [docs/context/current-work.md](docs/context/current-work.md)。

评测运行方式见 [docs/context/dev-environment.md](docs/context/dev-environment.md) §7。

## API

契约 7 条路由全部已实现（详见 [docs/context/api-contract.md](docs/context/api-contract.md)）：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /health | 健康检查，返回 `{"status":"ok"}` |
| POST | /api/documents | 上传文档（multipart `file`，可选 `corpus`，缺省 `default`；支持 pdf/md/txt/epub） |
| GET | /api/documents | 文档列表（含 `corpus`） |
| GET | /api/documents/{doc_id} | 文档详情 |
| DELETE | /api/documents/{doc_id} | 删除文档（204） |
| POST | /api/search | 仅检索（混合检索 + rerank），可选 `top_k`、`corpus` |
| POST | /api/answers | 问答：`mode` 为 `rag`（默认）或 `agent`，可选 `top_k`、`corpus` |

- `POST /api/answers`：文档引用 `citations` 用 `[n]` 编号；`mode=agent` 时模型可调用白名单 MCP 工具，外部来源 `external_sources` 用 `[W#]` 编号，与 `citations` 分列（`rag` 模式通常为 `[]`）。
- `search` / `answers` 的 `corpus` 为可选过滤：空/缺省不过滤；区分大小写，≤64 字符。
- 只读实例（`READ_ONLY=true`）：`POST /api/documents` 与 `DELETE /api/documents/{doc_id}` 返回 403；静态服务切到公开问答单页；`/docs`、`/redoc`、`/openapi.json` 与 `/documents.html` 关闭。

## 测试

```bash
# 离线单测（不依赖外部服务）
uv run pytest -m "not integration" -q
# Lint / 格式
uv run ruff check . && uv run ruff format --check .
```

- CI 运行 `ruff check` + `ruff format --check` + `pytest -m "not integration"`（见 `.github/workflows/ci.yml`）。
- 标 `integration` 的测试需要真实 Qdrant/Ollama，CI 跳过；本地运行方式与环境档案见 [docs/context/dev-environment.md](docs/context/dev-environment.md)。
- 1.0.0 的「真实 Qdrant/LLM integration 冒烟」判据为：核心链 Qdrant/LLM **8 passed**（deploy-rollout 记录：[docs/context/stages/deploy-rollout/report.md](docs/context/stages/deploy-rollout/report.md)）；agent/MCP 外部搜索（DDG，即 DuckDuckGo）遗留未复验，不计入门禁。

## 版本与进度

当前版本 **v1.0.0**（2026-12-16 收口）：v0.10.0 目标集全部完成——#31 多语料 onboarding 契约（2026-12-14）、#28 西游记接入（2026-12-14）、#25+26 README 重写 + 本地演示录屏（2026-12-16 验收通过），MVP 验收件齐备。演示录屏（64s 本地完整链路）见 [GitHub Releases](https://github.com/yancheng1018/rag-knowledge-base/releases) 的 v1.0.0 附件 `rag-knowledge-base-demo.mp4`。下一版本 v0.11.0 质量根因治理已入队列、未启动。版本队列与条目状态见 [docs/context/roadmap.md](docs/context/roadmap.md)，状态入口见 [docs/context/current-work.md](docs/context/current-work.md)。

| 周 | 内容 | 状态 |
|---|---|---|
| W1 | 需求定型、仓库建立、FastAPI 骨架、CI | 完成 |
| W2 | 文档解析 → 分块 → embedding → 入库 | 完成 |
| W3 | 检索 → 生成核心链路（命令行版） | 完成 |
| W4 | API 化 + 最简前端 + 引用来源标注 | 完成 |
| W5 | rerank + 混合检索（关键词 + 向量） | 完成 |
| W6 | MCP 工具接入 + function calling Agent 模式 | 完成 |
| W7 | 原生启动（Qdrant 二进制 + 进程内 rerank） + 部署上线 | 完成 |
| W8 | 小评测集、README 架构图、录演示 | 完成（多语料/评测/公开只读实例/README/本地演示录屏） |

## License

[MIT](LICENSE)
