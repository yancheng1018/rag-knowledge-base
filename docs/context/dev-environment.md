# dev-environment · 本机服务环境档案（人工验收备环境用）

> 事实档案：路径/二进制名/模型名均为本机实测结果（2026-11-12 首版，2026-11-24
> native-runtime 去 Docker 化更新），照抄执行即可，不要重新发现。服务或模型变更时更新本文件。

## 1. 依赖服务清单

| 服务 | 形态 | 地址 | 健康检查（curl，200/含 ok 即绿） |
|---|---|---|---|
| Qdrant | 原生二进制 `tools/qdrant/qdrant.exe`（Windows）/ `tools/qdrant/qdrant`（其他），storage=`data/qdrant-storage` | http://localhost:6333 | `curl -s http://localhost:6333/collections`（应见 `knowledge_base`，首次空库为空数组） |
| rerank | 应用进程内 fastembed ONNX（无独立服务） | — | 应用启动后首调用预热（见 §4），无端口 |
| Ollama | 本机进程 | http://localhost:11434 | `curl -s http://localhost:11434/api/tags` |

## 2. 启动序列（按序执行，命令原文）

```bash
# ① Qdrant 原生二进制（已在运行则脚本打印后 exit 0；未就绪则轮询最多 60s）
uv run python scripts/start_qdrant.py
#   默认 --binary tools/qdrant/qdrant.exe --storage data/qdrant-storage --url http://localhost:6333
#   二进制缺失时脚本打印 v1.20.2 下载 URL 并 exit 1（一次性下载见下）

# ② Ollama（本机安装，PATH 中无服务常驻；ollama.exe 在 PATH 但进程可能未起）
"/c/Users/Yucheng/AppData/Local/Programs/Ollama/ollama.exe" list   # 会顺带拉起服务

# ③ 应用（项目根目录，后台）
uv run uvicorn app.main:app --reload
```

Qdrant v1.20.2 一次性下载（固定版本，脚本不代下载）：

```bash
# Windows x64（release asset 已核对：qdrant-x86_64-pc-windows-msvc.zip）
mkdir -p tools/qdrant && cd tools/qdrant
curl -LO https://github.com/qdrant/qdrant/releases/download/v1.20.2/qdrant-x86_64-pc-windows-msvc.zip
unzip -o qdrant-x86_64-pc-windows-msvc.zip   # 得到 qdrant.exe（tools/ 已 gitignore，不入仓）
# Linux x64 用 qdrant-x86_64-unknown-linux-musl.tar.gz，macOS 用 qdrant-aarch64-apple-darwin.tar.gz
```

旧 Docker 容器停用（保留不删，卷与数据不自动迁移）：

```bash
# docker.exe 不在 PATH，用全路径；仅 stop，不 rm
D="/c/Users/Yucheng/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe"
"$D" stop qdrant tei-rerank
```

## 3. 模型清单（Ollama + fastembed）

| 用途 | 模型 | 冷启动实测 |
|---|---|---|
| embedding | `qwen3-embedding:0.6b`（639MB） | 首次调用数秒级，可接受 |
| 生成 | `qwen2.5:latest`（4.7GB） | **首次加载可超 60s，超过 `generation_timeout_seconds` 默认 60.0 → 首问 502**，见 §5 |
| rerank | `BAAI/bge-reranker-base`（fastembed 本地 ONNX，约 1GB 下载） | 下载另计；加载约 8s（2026-11-24 探针：加载 9.4s），之后进程内 warm 调用 |

## 4. 起服务 + 预热 + 冒烟（交给人工前必须全绿）

```bash
# ① qdrant + 应用（见 §2；应用后台）
uv run python scripts/start_qdrant.py

# ② 预热三模型（防人工首问撞冷启动 502；中文 query 存文件 --data-binary，避免 shell 编码问题）
printf '{"model":"qwen3-embedding:0.6b","input":"预热"}' > /tmp/warm-e.json
curl -s --max-time 120 http://localhost:11434/v1/embeddings -H "Content-Type: application/json" --data-binary @/tmp/warm-e.json > /dev/null
printf '{"model":"qwen2.5:latest","messages":[{"role":"user","content":"预热"}],"stream":false}' > /tmp/warm-g.json
curl -s --max-time 180 http://localhost:11434/v1/chat/completions -H "Content-Type: application/json" --data-binary @/tmp/warm-g.json > /dev/null
# rerank（fastembed 进程内）：首调用自动下载/加载，之后进程内复用；可用一次性客户端预热缓存
uv run python -c "from app.core.rerank import build_rerank_client; print(build_rerank_client().rerank('warmup', ['warmup document'], top_n=1))"
#   下载慢/受限时设镜像：HF_ENDPOINT=https://hf-mirror.com uv run python -c "..."（同上）

# ③ 冒烟（200 且 answer 含引用编号即绿）
printf '{"query":"孔明是谁"}' > /tmp/smoke.json
curl -s --max-time 120 -X POST http://127.0.0.1:8000/api/answers -H "Content-Type: application/json" --data-binary @/tmp/smoke.json | head -c 300

# ④ MCP 工具 smoke（需 uvx；首次下载 duckduckgo-mcp-server 可能 >60s）
uv run python scripts/mcp_tool_smoke.py --query "三国演义" --max-results 3
# 代理环境：MCP_SERVER_ENV 显式带代理（stdio 子进程不继承 HTTP(S)_PROXY）
MCP_SERVER_ENV="DDG_REGION=cn-zh,HTTPS_PROXY=http://127.0.0.1:7890,HTTP_PROXY=http://127.0.0.1:7890" \
  uv run python scripts/mcp_tool_smoke.py --query "三国演义" --max-results 3
# 真实 stdio 回归
MCP_INTEGRATION=1 uv run pytest -m integration tests/test_tools_integration.py -q

# ⑤ Agent 模式 smoke（rag 默认；agent 需工具可用；Ollama 已预热）
printf '{"query":"2026 年诺贝尔文学奖得主是谁？","mode":"agent"}' > /tmp/smoke-agent.json
curl -s --max-time 180 -X POST http://127.0.0.1:8000/api/answers \
  -H "Content-Type: application/json" --data-binary @/tmp/smoke-agent.json | head -c 500
# 真实 Ollama tool_calls + MCP search 闭环（需代理；AGENT_INTEGRATION=1）
AGENT_INTEGRATION=1 \
  MCP_SERVER_ENV="DDG_REGION=cn-zh,HTTPS_PROXY=http://127.0.0.1:7890,HTTP_PROXY=http://127.0.0.1:7890" \
  uv run pytest -m integration tests/test_agent_integration.py -q
```

人工验收入口：http://127.0.0.1:8000/（问答页 + 文档管理页）。

## 5. 已知坑

- Qdrant storage 重建：原生形态用新目录 `data/qdrant-storage/`（与旧 Docker 卷隔离，
  旧卷不迁移）；空库需重传语料或 seed 后再验收。若集合存在但缺 `chunk_text` 文本索引
  （旧状态），hybrid 查询会 400——触发 `build_qdrant_store().ensure_collection()` 或
  上传任一文档补索引。
- `scripts/start_qdrant.py` 只启动不下载；二进制缺位时按 §2 URL 手动放到 `tools/qdrant/`。
  启动日志被丢弃（DEVNULL），端口不通时先手动前台跑一次二进制看报错。
- 旧 Docker Desktop / 容器（`qdrant`、`tei-rerank`）已停用：容器仅 stop 不删除；`docker`
  / Docker Desktop 均不在 PATH（per-user 安装），二进制定位用注册表
  `HKCU\...\Uninstall\DockerDesktop` 的 InstallLocation，**不要全盘 `where /R`**（曾卡死 120s+）
- Ollama 重启后首次生成请求可超时（qwen2.5 冷加载 > 60s）→ 预热是硬步骤，非可选
- rerank 首调用冷加载约 8s（下载另计）→ 验收前按 §4 预热；模型缓存走 fastembed 默认
  （huggingface-hub），网络受限时 `HF_ENDPOINT=https://hf-mirror.com`
- Windows 下 curl 命令行直接写中文 JSON 会编码损坏（曾致 400），一律 printf 落临时文件再
  `--data-binary` 传输
- MCP stdio 子进程只继承 SDK 白名单 env（PATH/APPDATA 等），`HTTP_PROXY`/
  `HTTPS_PROXY`/`DDG_*` 必须在 `MCP_SERVER_ENV` 显式传入；`uvx` 首次下载包可能超过默认
  60s，先用 `uvx duckduckgo-mcp-server --help` 预热或临时调大
  `MCP_TOOL_TIMEOUT_SECONDS`
- DuckDuckGo 对抓取可能返回 HTTP 202 空页（研究已记）；可试
  `MCP_SERVER_ARGS='--with "duckduckgo-mcp-server[browser]" duckduckgo-mcp-server'` +
  `DDG_SEARCH_BACKEND=curl`（`MCP_SERVER_ENV` 内逗号分隔）
- Agent 模式（2026-11-20）：qwen2.5 原生 OpenAI `tools`/`tool_calls` 已实测可用，无需
  提示词 JSON 回退；每次 agent 请求重新 `list_tools`（约 1.6–4.0s）属预期；DDG 仍需
  在 `MCP_SERVER_ENV` 显式带代理。浏览器走查前先完成 §4 全绿与三模型预热。

## 6. 公开只读实例（deploy-rollout，2026-12-05 定稿）

与私有实例（6333 / `data/qdrant-storage` / `knowledge_base`）完全隔离，只碰
`data/public-qdrant-storage`。**密钥只走进程 env，模板/文档一律占位符**，不入仓、不打印。

| 项 | 值 |
|---|---|
| Qdrant | 原生二进制，`--host 127.0.0.1`、http 6335 / grpc 6336，storage=`data/public-qdrant-storage` |
| collection | `public_kb` |
| 应用 | `127.0.0.1:8001`；公开 app 显式 `ALIAS_TABLE_PATH=corpus/aliases.json` |
| 静态 | `read_only=true` → `static_public/` 问答单页（无 documents 页/上传/删除入口） |
| 鉴权 | Qdrant RW key（仅 seed 阶段）+ RO key（seed 后仅保留）；env 名 `QDRANT_RW_KEY` / `QDRANT_RO_KEY` 为占位，自行生成 |
| 应用键 | `QDRANT_API_KEY`（seed 阶段=RW，只读阶段=RO）、`READ_ONLY=false/true` |
| 曝光 | 未来 Tunnel 只映射 8001；6335/6336 永不进公网 |

### 6.1 启动序列

```bash
# ① 公开 Qdrant：独立 storage，仅 bind 127.0.0.1，RW+RO key（值来自环境变量）
uv run python scripts/start_qdrant.py \
  --host 127.0.0.1 --http-port 6335 --grpc-port 6336 \
  --storage data/public-qdrant-storage \
  --api-key "$QDRANT_RW_KEY" --read-only-api-key "$QDRANT_RO_KEY"

# ② seed 用应用（可写；RW key；8001；显式别名表）
QDRANT_URL=http://127.0.0.1:6335 QDRANT_COLLECTION=public_kb \
QDRANT_API_KEY="$QDRANT_RW_KEY" READ_ONLY=false \
ALIAS_TABLE_PATH=corpus/aliases.json \
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001

# ③ seed 五文件公开轨（sanguo 三格式 + xiyouji txt/pdf；默认校验 127.0.0.1:8001；已有文档无 --reset 会拒绝）
uv run python scripts/seed_public_demo.py --base-url http://127.0.0.1:8001
#    重跑：--reset --confirm-reset（先列出并逐个 DELETE，再重新上传）
#    输出每文件耗时/chunk_count/按 --embedding-batch-size 估算的批次数，最后断言 5 文档

# ④ 停 seed 应用（Ctrl+C；或定位 8001 监听进程后 taskkill /PID <pid> /F）
#    Windows: netstat -ano | findstr :8001

# ⑤ 停公开 Qdrant 后以「仅 RO key」重启（写通道物理关闭；storage 数据保留）
#    Windows: netstat -ano | findstr :6335  → taskkill /PID <pid> /F
uv run python scripts/start_qdrant.py \
  --host 127.0.0.1 --http-port 6335 --grpc-port 6336 \
  --storage data/public-qdrant-storage \
  --read-only-api-key "$QDRANT_RO_KEY"

# ⑥ 只读应用（RO key；read_only=true 关 docs/写入口）
QDRANT_URL=http://127.0.0.1:6335 QDRANT_COLLECTION=public_kb \
QDRANT_API_KEY="$QDRANT_RO_KEY" READ_ONLY=true \
ALIAS_TABLE_PATH=corpus/aliases.json \
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
```

### 6.2 预热 + 冒烟

```bash
# 预热三模型（同 §4）；再对只读 app 打一次 search，让进程内 rerank 完成加载
printf '{"query":"诸葛亮是谁"}' > /tmp/warm-search.json
curl -s --max-time 300 -X POST http://127.0.0.1:8001/api/search \
  -H "Content-Type: application/json" --data-binary @/tmp/warm-search.json > /dev/null

# 应用面冒烟（health/documents 白名单/search/answers rag+agent/写删 403/docs 关闭）
uv run python scripts/smoke_public_demo.py --base-url http://127.0.0.1:8001
# 用户提供私轨关键词时（原值不入仓、脚本不打印）：
#   uv run python scripts/smoke_public_demo.py --base-url http://127.0.0.1:8001 \
#     --private-keywords "$PRIVATE_KEYWORDS"
# 未提供 → 关键词项标「未核」；空结果不算通过；只允许 127.0.0.1:8001。
```

### 6.3 一次性 RO key 直写验证（全部应 403；输出进 gate）

```bash
# 建 collection / 写 points / 删 points 均为写操作，RO key 必须 403
curl -s -o /dev/null -w '%{http_code}\n' -X PUT http://127.0.0.1:6335/collections/ro-probe \
  -H "api-key: $QDRANT_RO_KEY" -H "Content-Type: application/json" \
  -d '{"vectors":{"size":1024,"distance":"Cosine"}}'
curl -s -o /dev/null -w '%{http_code}\n' -X PUT http://127.0.0.1:6335/collections/public_kb/points \
  -H "api-key: $QDRANT_RO_KEY" -H "Content-Type: application/json" \
  -d '{"points":[{"id":1,"vector":{"text":[0.0,0.0]}}]}'
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  http://127.0.0.1:6335/collections/public_kb/points/delete \
  -H "api-key: $QDRANT_RO_KEY" -H "Content-Type: application/json" \
  -d '{"points":[1]}'
```

### 6.4 边界核对

```bash
netstat -ano | findstr :6335   # 只应见 127.0.0.1:6335，不应见 0.0.0.0:6335
netstat -ano | findstr :8001   # 只应见 127.0.0.1:8001
tasklist | findstr /I cloudflared   # 本阶段应无输出（未启动 Tunnel）
```

未来可选（本阶段不执行）：`cloudflared tunnel --url http://127.0.0.1:8001`，
只映射 8001，绝不映射 6335/6336。

## 7. 评测运行（eval-10q）

评测集 `corpus/eval/sanguo-10q.json`（10 题，冻结后不改题/锚/事实）。脚本只读：
仅 `GET /health`、`GET /api/documents`、`POST /api/search`、`POST /api/answers(mode=rag)`，
不写文档；`--base-url` 只接受 loopback（127.0.0.1 / localhost / ::1）。评测对象是
**公轨只读实例（6335 / 8001 / `public_kb`）**，不碰私轨（6333 / `data/qdrant-storage` /
`knowledge_base`）。原始 JSON 落 `data/eval/`（gitignore），记录入仓。

```bash
# ① 起公开 Qdrant + 只读应用（§6.1 第 ⑤⑥ 步；此处假设 RO key 已在进程 env）
uv run python scripts/start_qdrant.py \
  --host 127.0.0.1 --http-port 6335 --grpc-port 6336 \
  --storage data/public-qdrant-storage --read-only-api-key "$QDRANT_RO_KEY"
QDRANT_URL=http://127.0.0.1:6335 QDRANT_COLLECTION=public_kb \
QDRANT_API_KEY="$QDRANT_RO_KEY" READ_ONLY=true \
ALIAS_TABLE_PATH=corpus/aliases.json \
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001   # 后台

# ② 预热（§6.2）：embedding + 生成 + rerank，并对 8001 打一次 search
printf '{"model":"qwen3-embedding:0.6b","input":"预热"}' > /tmp/warm-e.json
curl -s --max-time 120 http://localhost:11434/v1/embeddings \
  -H "Content-Type: application/json" --data-binary @/tmp/warm-e.json > /dev/null
printf '{"model":"qwen2.5:latest","messages":[{"role":"user","content":"预热"}],"stream":false}' > /tmp/warm-g.json
curl -s --max-time 180 http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" --data-binary @/tmp/warm-g.json > /dev/null
uv run python -c "from app.core.rerank import build_rerank_client; print(build_rerank_client().rerank('warmup', ['warmup document'], top_n=1))"
printf '{"query":"诸葛亮是谁"}' > /tmp/warm-search.json
curl -s --max-time 300 -X POST http://127.0.0.1:8001/api/search \
  -H "Content-Type: application/json" --data-binary @/tmp/warm-search.json > /dev/null

# ③ 评测（preflight 校验 3 个 required_docs，逐题 search top_k=10 + answers rag top_k=5）
uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 \
  --eval-set corpus/eval/sanguo-10q.json \
  --out docs/context/eval-record-sanguo-10q.md \
  --raw-out data/eval/sanguo-10q.json
#    任一题非 200 立即失败退出 1（不跳过/不重试）；环境不可达=失败，不粉饰

# ④ 校验记录（只读，不发评测请求）：hash 与当前评测集一致、10 题、指标齐全
uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 \
  --eval-set corpus/eval/sanguo-10q.json \
  --out docs/context/eval-record-sanguo-10q.md \
  --raw-out data/eval/sanguo-10q.json --verify
#    违规非空 → 退出 1

# ⑤ 停止（先停应用再停 Qdrant；storage 保留，不删）
netstat -ano | findstr :8001   # taskkill /PID <pid> /F
netstat -ano | findstr :6335   # taskkill /PID <pid> /F
```

- 记录内容：eval set sha256、环境、文档清单、overall + 分类指标、逐题答案/引用/失败标记、
  复现命令；`--verify` 读现有 record/raw 比对 hash 与题目。
- 复评超时/运行时口径（2026-12-11）：server `GENERATION_TIMEOUT_SECONDS=300`，client
  `--timeout 360`；eval 进程也导出 300，否则 record.environment 写默认 60。Ollama 显存紧张时
  以 `OLLAMA_KEEP_ALIVE=0s` + `OLLAMA_MAX_LOADED_MODELS=1` 重启，避免 prompt cache 累积
  导致 token 速度跌到 0.3 tok/s；本次 recheck2 即按此跑。
- 评测运行后不改评测集；题面/锚缺陷须停下报 blocked 并按新版本重跑。
- 只读红线：脚本没有文档写入口；写/删端点不调用。评测集与记录只含三国公版内容。

## 8. corpus-hygiene 数据运行（RUN2，2026-12-09）

数据链：重抽 9 张主人物卡 + 替换 → 校验 → 旧索引 candidate A/B → 公轨 reset 重灌 →
复评。全程不碰私轨（6333 / `data/qdrant-storage` / `knowledge_base`）；服务不可达 =
blocked，停报不猜。本节为 RUN2 执行口径（plan.v2）；2026-12-09 已执行，复评
0.7/0.8/0.5/0.8 未达门槛，用户 D14=A 接受部分达成（余项转 #29），未跑项标「未核」。

### 8.1 服务预检

```bash
curl -s http://localhost:11434/api/tags | head -c 200      # Ollama（抽取需生成模型）
curl -s http://127.0.0.1:6335/collections                  # 公轨 Qdrant，应见 public_kb
curl -s http://127.0.0.1:8001/health                       # 旧公轨应用
curl -s http://127.0.0.1:8001/api/documents | head -c 400  # 应含 sanguo.txt/.pdf/-entity-cards.md 与 xiyouji.txt/.pdf
```

任一不可达 → 记 blocked 停报；不查私轨 6333。

### 8.2 重抽 + 定向替换 + 校验

```bash
# 需 Ollama；全量逐节抽取，只替换 9 张主人物卡（其余卡内容不动、别名行按表重渲染）
uv run python scripts/extract_entity_cards.py --input corpus/sanguo.txt --outdir corpus \
  --alias-table corpus/sanguo-aliases.json \
  --base-cards corpus/sanguo-entity-cards.md \
  --targets 關羽,張飛,許褚,典韋,曹丕,曹叡,諸葛亮,姜維,劉備
#    覆盖写 corpus/sanguo-entity-cards.md + corpus/sanguo-extraction-report.json；
#    不再产 alias 表 JSON（唯一源=corpus/sanguo-aliases.json，勿把产物回写）
#    报告核对：sections_failed=0（120 节全处理；偶发 LLM 失败重跑）、replaced_cards/retained_cards、
#    alias_count=184（RUN2 抽取时 183；review 补 鳳雛 后 184）、elapsed_seconds；任一新 target 卡缺失 → exit 1

uv run python scripts/validate_entity_cards.py \
  --cards corpus/sanguo-entity-cards.md --aliases corpus/sanguo-aliases.json \
  --audit corpus/sanguo-alias-dropped.json --corpus corpus/sanguo.txt
#    RESULT: ... issues=0；退出码非 0 只修实现/数据，不放宽校验
```

### 8.3 旧索引 candidate A/B（reset 前）

用重启后的旧公轨实例（旧卡 + 旧索引；8001 旧进程停掉后按 §7 ① 起，新代码与最终
alias 表在进程启动/首次展开时加载，换代码或换表必须重启）逐题 `POST /api/search`，
top_k=5 与 top_k=10 各 10 题。一次性探针放项目外临时目录、不入仓、不新增 CLI，原始
响应落 `data/eval/`（gitignore）。对照 baseline record 的 recall@5 / recall@10 / MRR@10：
**quota 使 recall@5 下降即停报**；不达再按需加 isolation（关闭 `RETRIEVAL_DEDUP_ENABLED`
重启 8001，对比旧行为），不预排矩阵。旧索引已不可用 → 记 blocked（plan.v2 D11）。

请求形状（中文一律 printf 落文件，见 §5）：

```bash
printf '{"query":"<eval 题面>","top_k":10}' > /tmp/ab.json
curl -s -X POST http://127.0.0.1:8001/api/search \
  -H "Content-Type: application/json" --data-binary @/tmp/ab.json
```

### 8.4 公轨 reset 重灌

```bash
# seed 应用（可写、RW key、8001、显式 alias 表）按 §6.1 ② 起；
#   若 8001 已是只读实例，先停（netstat/findstr :8001 → taskkill）再起可写 seed 应用
uv run python scripts/seed_public_demo.py --base-url http://127.0.0.1:8001 \
  --reset --confirm-reset
#    先列出并逐个 DELETE 再上传五文件（sanguo 三格式 + xiyouji txt/pdf）；末尾断言 5 文档
# 随后按 §6.1 ⑤ 停 Qdrant 换 RO key 重启、⑥ 起只读应用（read_only=true）
```

### 8.5 复评 + 记录

```bash
# 预热见 §6.2；先跑评测（生成新记录，baseline 不动）
uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 \
  --eval-set corpus/eval/sanguo-10q.json \
  --out docs/context/eval-record-sanguo-10q-recheck.md \
  --raw-out data/eval/sanguo-10q-recheck.json
# 再只读校验记录（hash 一致、10 题、指标齐全；不发评测请求）
uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 \
  --eval-set corpus/eval/sanguo-10q.json \
  --out docs/context/eval-record-sanguo-10q-recheck.md \
  --raw-out data/eval/sanguo-10q-recheck.json --verify
#    10/10 HTTP 200；任一非 200 立即退出 1，不跳过/不重试
```

recheck 记录要点：before（现有 baseline raw 离线计算，plan.v2 记 0.750）/ after 对照；
10 题平均 `avg_context_fact_coverage`；逐题 `failure_layer`（recall→context→generation，
全过=None；引用问题看引用证据率/失败理由）；门槛 recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、
avg_context_fact_coverage≥0.85，不达停报裁决。baseline
`eval-record-sanguo-10q.md` 与评测题不改。

实测（2026-12-09/10）：抽取 120/120、1023 卡、validator 0 issue；旧索引 A/B
recall5=0.700（无下降）；复评 10/10，after recall@5=0.7/recall@10=0.8/MRR@10=0.5/
coverage=0.8；未达门槛，用户 D14=A 接受部分达成（余项转 #29）。

