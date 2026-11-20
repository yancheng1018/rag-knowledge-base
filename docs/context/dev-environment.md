# dev-environment · 本机服务环境档案（人工验收备环境用）

> 事实档案：路径/容器名/模型名均为本机一次性取证结果（2026-11-12 实测），照抄执行即可，
> 不要重新发现。服务或模型变更时更新本文件。

## 1. 依赖服务清单

| 服务 | 形态 | 地址 | 健康检查（curl，200/含 ok 即绿） |
|---|---|---|---|
| Qdrant | Docker 容器 `qdrant` | http://localhost:6333 | `curl -s http://localhost:6333/collections`（应见 `knowledge_base`） |
| TEI rerank | Docker 容器 `tei-rerank` | http://localhost:8080 | `curl -s http://localhost:8080/health` |
| Ollama | 本机进程 | http://localhost:11434 | `curl -s http://localhost:11434/api/tags` |

## 2. 启动序列（按序执行，命令原文）

```bash
# ① Docker Desktop（GUI 式 per-user 安装，不在 PATH——勿找 Program Files，勿全盘扫描）
cmd //c start "" "C:\Users\Yucheng\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe"

# ② 等引擎就绪后起容器（docker.exe 也不在 PATH，用全路径）
D="/c/Users/Yucheng/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe"
for i in $(seq 1 30); do "$D" ps >/dev/null 2>&1 && break; sleep 10; done
"$D" start qdrant tei-rerank

# ③ Ollama（本机安装，PATH 中无服务常驻；ollama.exe 在 PATH 但进程可能未起）
"/c/Users/Yucheng/AppData/Local/Programs/Ollama/ollama.exe" list   # 会顺带拉起服务
```

## 3. 模型清单（Ollama）

| 用途 | 模型 | 冷启动实测 |
|---|---|---|
| embedding | `qwen3-embedding:0.6b`（639MB） | 首次调用数秒级，可接受 |
| 生成 | `qwen2.5:latest`（4.7GB） | **首次加载可超 60s，超过 `generation_timeout_seconds` 默认 60.0 → 首问 502**，见 §5 |

## 4. 起服务 + 预热 + 冒烟（交给人工前必须全绿）

```bash
# ① 起应用（项目根目录，后台）
uv run uvicorn app.main:app --reload

# ② 预热两模型（防人工首问撞冷启动 502；中文 query 存文件 --data-binary，避免 shell 编码问题）
printf '{"model":"qwen3-embedding:0.6b","input":"预热"}' > /tmp/warm-e.json
curl -s --max-time 120 http://localhost:11434/v1/embeddings -H "Content-Type: application/json" --data-binary @/tmp/warm-e.json > /dev/null
printf '{"model":"qwen2.5:latest","messages":[{"role":"user","content":"预热"}],"stream":false}' > /tmp/warm-g.json
curl -s --max-time 180 http://localhost:11434/v1/chat/completions -H "Content-Type: application/json" --data-binary @/tmp/warm-g.json > /dev/null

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

- `docker` / Docker Desktop 均不在 PATH（per-user 安装）；二进制定位用注册表
  `HKCU\...\Uninstall\DockerDesktop` 的 InstallLocation，**不要全盘 `where /R`**（曾卡死 120s+）
- Ollama 重启后首次生成请求可超时（qwen2.5 冷加载 > 60s）→ 预热是硬步骤，非可选
- Windows 下 curl 命令行直接写中文 JSON 会编码损坏（曾致 400），一律 printf 落临时文件再
  `--data-binary` 传输
- Qdrant 集合 `knowledge_base`（1024 维 named vector "text"，Cosine）随容器卷持久化，
  不需重建；若已存在但缺 `chunk_text` 文本索引（旧状态），hybrid 查询会 400——先触发
  `build_qdrant_store().ensure_collection()` 或上传任一文档补索引。
- MCP stdio 子进程只继承 SDK 白名单 env（PATH/APPDATA 等），`HTTP_PROXY`/
  `HTTPS_PROXY`/`DDG_*` 必须在 `MCP_SERVER_ENV` 显式传入；`uvx` 首次下载包可能超过默认
  60s，先用 `uvx duckduckgo-mcp-server --help` 预热或临时调大
  `MCP_TOOL_TIMEOUT_SECONDS`
- DuckDuckGo 对抓取可能返回 HTTP 202 空页（研究已记）；可试
  `MCP_SERVER_ARGS='--with "duckduckgo-mcp-server[browser]" duckduckgo-mcp-server'` +
  `DDG_SEARCH_BACKEND=curl`（`MCP_SERVER_ENV` 内逗号分隔）
- Agent 模式（2026-11-20）：qwen2.5 原生 OpenAI `tools`/`tool_calls` 已实测可用，无需
  提示词 JSON 回退；每次 agent 请求重新 `list_tools`（约 1.6–4.0s）属预期；DDG 仍需
  在 `MCP_SERVER_ENV` 显式带代理。浏览器走查前先完成 §4 全绿与两模型预热。
