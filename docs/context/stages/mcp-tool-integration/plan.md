# mcp-tool-integration · plan

plan_session:sess_9fa7f82a-94e4-4f97-8c15-d5d2315d8123

## 目标
交付最小、可离线测试的 MCP 工具接入：同步 `ToolClient` Protocol + `mcp` 2.3 适配器（stdio `uvx duckduckgo-mcp-server`）+ 工具发现/单次调用/错误超时映射 + CLI smoke；不动 API/答案契约。

## 范围
- 新增 `src/app/core/tools.py`、`scripts/mcp_tool_smoke.py`、`tests/test_tools.py`、`tests/test_tools_integration.py`
- 依赖 `mcp>=2.3,<3`；配置四键（D6）；`.env.example`、`core-modules.md`、`dev-environment.md`、README W6 状态同步
- 真实工具主选 DuckDuckGo MCP（research.mcp-tool-selection §5），配置可换其他 stdio server；备胎不实现
- 不做：`/api/answers`、`api-contract.md`、路由表、generation payload、前端、多轮 Agent、SearXNG/Tavily 适配

## 不变量
- 默认 `pytest -m "not integration"` 全离线：无网络、无 Node/uvx、无子进程
- 现有 7 路由/响应契约/答案测试零改动；app 启动不 import tools
- `ToolError` 是适配器唯一失败出口（协议/传输/超时/空结果）；工具执行失败返回 `ToolResult.is_error=true`，不抛
- 单次调用显式 `read_timeout_seconds`，不依赖 SDK 默认无限等待

## 验收
- 单测覆盖发现分页/调用参数/is_error/超时与错误映射/配置解析/CLI 渲染
- `MCP_INTEGRATION=1 uv run pytest -m integration tests/test_tools_integration.py -q` 真实 stdio 返回 search 结果（外网不可达转人工项）
- CLI `uv run python scripts/mcp_tool_smoke.py --query "三国演义"` 打印工具清单+结果；成功 0/失败 1
- 全量 `pytest -m "not integration"` + ruff 通过；`uv lock` 后路由表与现有测试无变化

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | SDK 锁 `mcp>=2.3,<3`（v2），不用 1.30 | 研究 F1/F2：v2 为现行 API、`Client(server)` 可进程内测试；锁文件影响由 RUN1 锁复核+RUN3 全量回归兜底 |
| D2 | 传输=stdio `uvx duckduckgo-mcp-server` | 零密钥/零注册/本地无入站；W7 再评估远程 HTTP |
| D3 | 每请求 `asyncio.run()` 建连（方案 A） | 不改同步端点/lifespan；握手成本 RUN3 实测；每请求进程独立，服务端限流状态不跨调用（#21 高频需改常驻） |
| D4 | 验收面=CLI，不加 HTTP 端点 | research F8：改契约性价比低；#21 再定答案接口 |
| D5 | 结果面=`ToolResult{text,structured_content,is_error}`；TextContent 拼接、非文本块占位、空结果→ToolError | 保留 #21 复用；外部内容不把 base64/大块注入提示词 |
| D6 | 配置四键：`mcp_server_command`/`mcp_server_args`/`mcp_server_env`（逗号分隔 KEY=VALUE）/`mcp_tool_timeout_seconds`；默认 `uvx`/`duckduckgo-mcp-server`/`DDG_REGION=cn-zh`/60s | 非敏感键沿 .env 纪律；60s 覆盖 uvx 首次下载，常态调用远低于此 |
| D7 | 集成测试默认 skip，`MCP_INTEGRATION=1` 才跑 | 避免默认/CI 出网；真实连通性单独门禁 |
| D8 | 阶段产物放 `docs/context/stages/mcp-tool-integration/` | 用户级阶段目录约定；旧平铺文件不迁移 |
| D9 | 预算按 28 请求/1.7M 提议（RUN1 12/0.8、RUN2 10/0.6、RUN3 6/0.3） | 项目未声明预算、无最近同类 RUN 实测；按阶段体量提议，用户一次拍板 |
| D10 | core-modules.md:147「事件循环内调用会 RuntimeError」措辞与适配器实际 ToolError(cause RuntimeError) 不一致；2026-11-20 用户裁决延后到 #21 顺手改，本阶段不改 | 低危文档措辞；不影响当前契约/测试；#21 复用该模块 |
| D11 | D3 握手成本仅有 integration 5.8s 上限（含 uvx 启动/网络搜索，未拆分）；2026-11-20 用户裁决 #21 规划前补 2–3 次调用分段计时，再决定是否常驻会话 | D3 每请求建连对 #21 多次工具调用影响未知；不阻塞本次验收 |

## 执行卡
RUN1=lock/sync+config 四键+`core/tools.py`（Protocol/ToolSpec/ToolResult/ToolError/适配器/纯函数）+单测；RUN2=CLI 参数/退出码+integration 测试+文档；RUN3=全量测试/lint/真实 smoke/gate.json。
| RUN | 档位 | 执行方式 | 写域 | 预算(请求/M) |
|---|---|---|---|---|
| RUN1 | low | 弱模型直改 | pyproject.toml、uv.lock、src/app/config.py、src/app/core/tools.py、tests/test_tools.py、.env.example | 12/0.8 |
| RUN2 | low | 弱模型直改 | scripts/mcp_tool_smoke.py、tests/test_tools_integration.py、docs/context/core-modules.md、docs/context/dev-environment.md、README.md、AGENTS.md（索引行） | 10/0.6 |
| RUN3 | low | 弱模型验证+实测 | docs/context/stages/mcp-tool-integration/gate.json（只读窗口，不改代码） | 6/0.3 |
- 修复通道：门禁失败只做机械修复（实现/测试/文档），涉规格语义停下报；每 RUN 收尾 report 记 `session:sess_9fa7f82a-94e4-4f97-8c15-d5d2315d8123` + DB 快照，report 只消费 gate.json。

## 测试用例
| 用例 | 输入 | 预期/断言 | 文件 |
|---|---|---|---|
| 发现分页 | fake 两页 tools+cursor | 汇总全部、cursor 传递、ToolSpec 映射（name/description/input_schema） | tests/test_tools.py |
| 调用参数 | name/args/timeout | fake 收到原值；text/structured/is_error 映射 | 同上 |
| 工具错误 | is_error=true | 不抛，原样返回 | 同上 |
| 协议/超时 | MCPError(-32001/-32000)、TimeoutError、ExceptionGroup | 统一 ToolError，`__cause__` 保留 | 同上 |
| 空结果 | content=[] 且无 structured | ToolError | 同上 |
| 环境键解析 | `A=1,B=two=2` / `A` | dict 合并；畸形→ToolError | 同上 |
| 配置装配 | monkeypatch 四键 | build 返回对应 command/args/env/timeout | 同上 |
| CLI 渲染 | 工具列表/结果 | 含 name/description、text；is_error 明确标注 | 同上 |
| 真实 stdio | search("三国演义") | 工具含 search；结果非 is_error 且文本非空 | tests/test_tools_integration.py |

## 运行测试
- `uv lock && uv sync`（RUN1，锁文件变动复核）
- `uv run pytest -m "not integration" -q`（默认门禁，全离线）
- `uv run pytest tests/test_tools.py -q`（RUN1/RUN2 快速回归）
- `MCP_INTEGRATION=1 uv run pytest -m integration tests/test_tools_integration.py -q`（RUN2/RUN3）
- `uv run python scripts/mcp_tool_smoke.py --query "三国演义" --max-results 3`（RUN3 实测）
- `uv run ruff check . && uv run ruff format --check .`（每 RUN 收尾）

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| DDG 真机连通/中文质量 | 2026-11-19 本沙箱访问 DDG 超时，AI 无法替代真实网络与中文质量判断 | 本机已装 uv/uvx 的终端 | 运行 CLI 中文查询（`--query "三国演义"`） | ≥3 条相关结果且无 202 空页 | 10min |
