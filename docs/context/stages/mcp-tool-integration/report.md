# mcp-tool-integration · report

session:sess_9fa7f82a-94e4-4f97-8c15-d5d2315d8123

## 交付
- `src/app/core/tools.py`：ToolClient/ToolSpec/ToolResult/ToolError + MCPToolClient（mcp 2.3 stdio，每请求 asyncio.run）+ 配置装配 + CLI 渲染纯函数
- `scripts/mcp_tool_smoke.py`：工具清单 + 单次 search，成功 0/失败 1
- `tests/test_tools.py` 15 用例；`tests/test_tools_integration.py` 真实 stdio（integration，MCP_INTEGRATION=1）
- 配置四键 + `mcp>=2.3,<3`；`uv.lock`、`.env.example`、core-modules、dev-environment、README、AGENTS 索引同步
- 未动 `/api/answers`、`api-contract.md`、路由表、generation payload、前端

## 门禁（gate.json）
- unit: `uv run pytest -m "not integration" -q` → 181 passed, 8 deselected
- lint: `ruff check` + `format --check` → pass
- integration: `MCP_INTEGRATION=1 ... tests/test_tools_integration.py` → 1 passed
- CLI smoke: `--query "三国演义" --max-results 3` → exit 0，3 条中文结果，is_error=false
- CLI 失败路径：`--tool nope` → is_error=true（Unknown tool），exit 1
- 真实连通经用户代理 127.0.0.1:7890；直连 DDG 在本环境不可达，代理已实测可用

## 成本（DB 快照）
- `session:sess_9fa7f82a-94e4-4f97-8c15-d5d2315d8123`：2 轮 / 56 请求 / 5.27M tokens
- plan 预算 28 请求/1.7M；实际超 100%（约 3.1 倍），流程缺陷：预算按最小实现估，未计规划上下文与真实联调；非返工
- 后续同类阶段建议：plan 预算按 ≥6M，或 planning/implementation 分会话

## 遗留/疑点
- 直连 DDG 仍不可用；需代理时在 `MCP_SERVER_ENV` 显式传 HTTP(S)_PROXY（SDK 白名单不继承）
- CLI 同时打印 text 与 structured_content（DDG 两者同源，输出重复）；不影响契约
- DDG server 初始化日志走 stderr；CLI stdout 正常
- 无人工项：DDG 真机连通/中文质量已由 AI 经代理实测（3 条中文结果）

## 待办
- 下一步：新鲜会话跑 /review-spec（出 close.md）；用户验收后 /finalize
- 未 git add/commit/push（待用户确认）
