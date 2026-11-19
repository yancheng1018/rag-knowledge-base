# research.mcp-client-protocol.md · 子题 1：Python MCP 客户端协议与接入形态

> 研究问题：Python MCP 客户端的协议行为、生命周期、错误语义，以及在现有
> FastAPI + 同步 httpx 服务中的可接入/可测试形态。
> 取证日期：2026-11-19。除标注「建议」外均为取证事实；未能实跑处标疑点。

## 1. 问题定义

为 #20 选定 MCP 工具后，项目需要一个最小、可离线测试、不破坏现有同步调用链的
MCP 客户端接入形态；本子题先固定 SDK 版本/API、协议交互、错误与并发语义，再比较
常驻会话与每请求会话的工程取舍。

## 2. 现状（本项目）

- `src/app/api/answers.py:52` 的 `create_answer` 是**同步** `def`（FastAPI 会放入
  threadpool 执行）；检索、rerank、生成均为同步调用。
- `src/app/core/generation.py:19` 的 `OpenAICompatibleGenerationClient` 用同步
  `httpx.Client`，每次 `generate()` 新建客户端（`generation.py:42`），超时来自配置
  （默认 60s）。
- 依赖：`pyproject.toml:5` 要求 Python `>=3.12`；运行时 `httpx>=0.28.1`
  （`pyproject.toml:11`），dev 组已有 `httpx2>=2.16.0`（`pyproject.toml:22`）；
  当前锁文件为 fastapi 0.162.0 / starlette 1.8.0 / pydantic 2.14.1 / anyio 4.15.1
  （`uv.lock:29,200,601,888`）。
- 测试用 `tests/conftest.py:25-111` 的 Protocol + Fake（FakeEmbedder/FakeStore/
  FakeReranker/FakeGenerator）在依赖注入层替换外部客户端，无网络、无外部进程。
- W7 部署候选为免费托管 / 轻量 VPS / Cloudflare Tunnel，免费托管无 GPU
  （`docs/context/project-spec.md:23`、`docs/context/roadmap.md:33-45`）。

## 3. 关键发现

### F1 版本与 Python 3.12 兼容性

- PyPI 当前稳定版 **mcp 2.3.0**（2026-10-02 上传）；1.x 维护线仍在发布，最新
  **1.30.0**（2026-09-07）。2.0.0 于 2026-07-28 发布，2.x 仅约 3 个月历史。
  `requires-python >=3.10`，wheel 为 `py3-none-any`（纯 Python）。
  来源：https://pypi.org/pypi/mcp/json（2026-11-19）。
- 以 `--python-version 3.12` 解析 `mcp==2.3.0` 成功，需 28 个包，无「无 wheel 需
  编译」提示（本机 uv 0.12.10 探测，2026-11-19）。Python 3.12 兼容性成立。
- 2.3.0 硬依赖要点：`httpx2>=2.10`（**不再是 httpx**）、`mcp-types==2.3.0`（精确
  锁版本）、`pydantic>=2.12`、`starlette>=0.48`、`opentelemetry-api`、`jsonschema`、
  `pyjwt[crypto]`、`sse-starlette>=3`、`uvicorn`、Windows 下 `pywin32`。
  wheel 368,664 B；临时 venv 实测安装后 site-packages **49 MB / 28 包**
  （不含项目依赖，Windows + Python 3.14 探针）。来源同上。
- 与项目共装探针：临时 venv 中 `mcp 2.3.0 + fastapi 0.162.0 + starlette 1.10.0 +
  pydantic 2.14.x + httpx 0.28.1 + httpx2 2.16.2` 可同时 import；mcp 不再安装
  httpx，项目自带 httpx 不会与之冲突。加入 mcp 会把锁文件中的 starlette 从 1.8.0
  抬到 >=0.48 范围（探针解析为 1.10.0），需一次 `uv lock` 复核。
- 1.x 对照：1.30.0 wheel 234,581 B，依赖 `httpx>=0.27,<1` + `httpx-sse`，
  `pydantic>=2.11`，与本项目现有 httpx 栈同源；但 1.x 为旧协议/旧 API 线。

### F2 客户端 API 与 v1/v2 差异（取证事实）

- v2 推荐入口是 **`Client`**（`mcp/__init__.py:68` 同时导出 `Client`、
  `ClientSession`、`StdioServerParameters`、`stdio_client`）。`Client` 按位置参数
  类型解析传输（mcp 2.3.0 源码 `mcp/client/client.py:267-293`）：
  - URL 字符串 → Streamable HTTP；
  - `StdioServerParameters` → 启动子进程 stdio；
  - 任何 `async with ... as (read, write)` 的 transport → 直接使用；
  - `Server`/`MCPServer` 实例 → **进程内**连接（测试/嵌入用）。
  来源：https://py.sdk.modelcontextprotocol.io/client/（2026-11-19）。
- v2 生命周期只有 `async with`：进入即连接并完成协商，退出即断开；**没有
  connect()/close() 对，退出后 Client 不可复用**。来源同上。
- v2 `ClientSession` 仍存在（低层 API，`mcp/client/session.py:388`），需自行
  `async with session` 后调用 `await session.initialize()`；`Client` 是其上层封装。
- 传输函数版本差异：
  - v2：`streamable_http_client(url, *, http_client=None, terminate_on_close=True,
    max_sse_event_size=...)`，yield **二元组** `(read, write)`；headers/timeout/auth
    必须放在调用方自建的 `httpx2.AsyncClient` 上，**没有 headers= 参数**。
  - v1：`streamablehttp_client(...)`（无下划线，v2 已删除）与
    `streamable_http_client(...)` 均存在，yield **三元组** `(read, write,
    get_session_id)`，可直接传 headers/timeout/auth。
  来源：https://py.sdk.modelcontextprotocol.io/client/transports/、
  https://py.sdk.modelcontextprotocol.io/migration/（2026-11-19）；v1 源码
  `mcp 1.30.0 mcp/client/streamable_http.py:619-735`。
- v1 的测试辅助 `mcp.shared.memory.create_connected_server_and_client_session`
  在 v2 **已删除**，替代为 `Client(server)`；低层 `create_client_server_memory_streams`
  保留（`mcp/shared/memory.py:16`）。来源：migration 页。

### F3 初始化握手与生命周期

- 2025 协议（legacy）：客户端发 `initialize`（protocolVersion/capabilities/
  clientInfo）→ 服务端回协议版本与能力 → 客户端发
  `notifications/initialized` → 正常请求。客户端在 initialize 响应前不应发其他请求。
  来源：https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle
  （2026-11-19）。
- SDK v2 `ClientSession.initialize()` 正是该序列：发送 initialize、校验返回版本、
  `adopt()` 能力、发送 initialized，并缓存结果（重复调用直接返回缓存）
  （`mcp/client/session.py:651-671`）。
- **v2 `Client` 默认 `mode="auto"`**：先探测 `server/discover`（2026-07-28 现代
  握手），失败才回退到 initialize 握手；`mode="legacy"` 强制旧 initialize 行为。
  来源：`mcp/client/client.py:335-343, 462-467`；文档
  https://py.sdk.modelcontextprotocol.io/client/。
- 关闭：stdio 由客户端关闭子进程 stdin，等待退出（SDK 宽限 2.0s，
  `mcp/client/stdio.py:61,249-267`），不退出则终止整个进程树；HTTP 关闭连接，
  `terminate_on_close=True` 时额外发 DELETE 终止会话。来源：lifecycle 页 +
  `streamable_http_client` 文档。
- 会话复用：一个 `Client`/`ClientSession` 在上下文内可连续多次调用并复用同一
  HTTP 会话（服务端返回的 `MCP-Session-Id` 由传输自动保存并附加到后续请求，
  `mcp/client/streamable_http.py:153-172`）；跨上下文不可复用。服务端可随时终止
  会话，之后携带旧 session id 的请求返回 HTTP 404。来源：spec transports
  §Session Management。

### F4 tools/list 与 tools/call 的 JSON-RPC 结构

- `tools/list` 请求参数可选 `cursor`；结果 `{tools:[...], nextCursor?}`。工具项含
  `name`、`title?`、`description?`、`inputSchema`（JSON Schema）、`outputSchema?`、
  `icons?`。分页是**手动**的：SDK 的 `Client.list_tools(cursor=...)` 只取一页，
  `next_cursor` 非空需继续请求（`mcp/client/client.py:951-971`）。
  来源：https://modelcontextprotocol.io/specification/2025-11-25/server/tools
  §Listing Tools（2026-11-19）。
- `tools/call` 请求 `{name, arguments}`；结果 `content` 是内容块数组，类型为
  `TextContent | ImageContent | AudioContent | ResourceLink | EmbeddedResource`；
  另有 `structuredContent`（与 `outputSchema` 对应的 JSON 对象）和 `isError`
  （bool）。为兼容旧客户端，返回 structuredContent 时 SHOULD 同时放一份序列化
  JSON 到 TextContent。来源：tools spec §Calling Tools、§Structured Content。
- SDK v2 的 `CallToolResult` 同时暴露 `content`、`structured_content`、`is_error`；
  `is_error=False` 时才会按 `outputSchema` 校验 structuredContent
  （`mcp/client/session.py:1038-1105`）。实跑（进程内 + stdio）均观察到三字段。

### F5 错误语义：协议错误 vs 工具执行错误

- 协议错误：JSON-RPC error 响应；v2 在客户端抛 `MCPError(code, message, data)`
  （`mcp/shared/exceptions.py:19-52`）。请求超时抛 `MCPError`，code **-32001**
  （REQUEST_TIMEOUT），连接关闭/进程退出抛 **-32000**（CONNECTION_CLOSED）
  （`mcp/shared/jsonrpc_dispatcher.py:340,442`）；v1 超时用 408，v2 改为 -32001
  （migration 页）。
- 工具执行错误：**不抛异常**，返回普通结果且 `isError=true`，错误文本在
  `content`；`structuredContent` 通常为 None。SDK 文档明确「工具抛错不在客户端
  抛异常」，并提醒调用方先看 `is_error` 再信 structuredContent。
  来源：https://py.sdk.modelcontextprotocol.io/client/（2026-11-19）。
- 未知工具存在实现差异：2025 spec 将 unknown tool 归入 Protocol Errors，但
  v2.3.0 自带 server 实跑返回 `is_error=true` / `Unknown tool: nope`（本机 stdio
  探针，2026-11-19）。接入时不能假设「未知工具必抛 MCPError」，两种都要处理。
- 超时/取消：v2 每个请求可传 `read_timeout_seconds`（float 秒）；调用方取消或
  超时会向服务端发 `notifications/cancelled`（v1 不发），这是 v2 的行为变更
  （migration 页「Cancellation now reaches the server」）。
- 断线/进程退出：stdio 的 stdout EOF 会唤醒所有等待中的请求并抛
  CONNECTION_CLOSED；不自动重启子进程，需重建 Client。实跑 `os._exit(7)` 得到
  `MCPError -32000 Connection closed`。

### F6 并发与重连

- 并发调用：调度器以请求 id 维护 `_pending` / `_in_flight` 字典
  （`mcp/shared/jsonrpc_dispatcher.py:312-313,370-371`），不同请求可同时在途；
  实跑两个各 sleep 1s 的 `tools/call` 并发执行耗时 **1.09s**（串行应约 2s）。
  因此同一会话内并发调用是安全的；但单个服务端实现是否并行执行由服务端决定。
- v2 回调/通知改为并发投递（v1 接收循环逐条串行），通知顺序不保证；需要严格
  顺序的回调要自行同步（migration 页「Callbacks and notifications now run
  concurrently」）。
- Streamable HTTP 重连：后台 GET 流自动重连，最多 2 次
  （`mcp/client/streamable_http.py:60,225-272`）；POST 响应流断开后可用
  `Last-Event-ID`/resumption token 续传，同样最多 2 次
  （同文件 502-607）。**没有**「会话失效后自动重新 initialize」的高层逻辑：
  HTTP 404（会话被服务端终止）需上层重建 Client/session。
- stdio 无重连语义：进程退出即连接结束（见 F5）。

### F7 可测试形态（官方能力）

- 进程内传输：`Client(mcp_server_object)` 不启进程、不开端口，仍走真实协议层；
  `raise_exceptions=True` 只影响「工具体之外的服务器异常」，不影响工具错误的
  `isError` 结果。来源：https://py.sdk.modelcontextprotocol.io/get-started/testing/
  （2026-11-19）；本机探针 `Client(MCPServer)` 调 `list_tools`/`call_tool` 成功。
- 低层：`create_client_server_memory_streams()` 返回双向内存流，可自行起
  `server.run(...)` 并用 `ClientSession` 驱动（`mcp/shared/memory.py:16`）；
  v2 的流是 context-propagating wrapper，`send_nowait/receive_nowait/statistics`
  已移除（migration 页）。
- 对本项目：不必让 `tests/conftest.py` 引入 async 测试栈。推荐沿用现有
  Protocol+Fake：在 core 定义同步 `ToolClient` Protocol（如
  `call_tool(name, args) -> ToolResult`），端点只依赖 Protocol；Fake 返回预置
  content/isError 或抛领域异常。真实 SDK 适配器的进程内测试再用
  `asyncio.run()` 包一层（或另加 pytest-anyio），并保留 `integration` 标记给
  真实 stdio/HTTP server。

### F8 运行环境：stdio 的 Node/uvx 与 Windows 差异（本机探针）

- 本机存在 Node v24.21.0、npx 11.19.0、uv 0.12.10、uvx（Git Bash `command -v`
  探测，2026-11-19）；项目本身不依赖它们。
- SDK 在 Windows 上会把命令解析为实际可执行文件：`npx` → `npx.CMD`，
  `uvx` → `uvx.EXE`（`mcp/os/win32/utilities.py:64-86`；本机实测输出）。子进程用
  `CREATE_NO_WINDOW` 启动并放入 Job Object，关闭时整棵树终止
  （`mcp/os/win32/utilities.py:136-173`）。
- stdio 子进程**不继承完整环境**，只得到最小白名单（POSIX 列 HOME/PATH/SHELL 等；
  Windows 同样极简），API key 必须通过 `env=` 显式传入
  （https://py.sdk.modelcontextprotocol.io/client/transports/，2026-11-19）。
- 本机 stdio 探针（临时 venv + 临时脚本，项目外）成功完成 initialize、列工具、
  调用、超时与进程退出；未测 npx 包下载耗时/出网。

### F9 接入形态：同步端点如何桥接 async-first SDK

- FastAPI 对同步 `def` 端点使用外部 threadpool（官方文档：
  https://fastapi.tiangolo.com/async/ ，2026-11-19），因此端点线程内**没有**
  运行中的事件循环。
- 可选桥接：
  1. **每请求 `asyncio.run()`**：在同步端点内新建事件循环，完成
     connect→initialize→tools/call→close。实现最小、无共享状态；代价是每次
     重新握手/重连（stdio 还要重启进程）。
  2. **后台常驻事件循环 + 持久 Client**：启动时在专用线程跑
     `anyio.from_thread.start_blocking_portal()`（本机 anyio 4.15.1 签名确认），
     之后同步代码用 portal/`run_coroutine_threadsafe` 调用。会话与事件循环绑定，
     需处理重连、空闲超时、进程退出和 lifespan 关闭。
  3. **端点改 async**：直接用 `await Client(...)`；但现有 generation/retrieval
     均为同步阻塞调用，需 `anyio.to_thread.run_sync` 包裹，改动面大于方案 1/2，
     且会改变现有端点执行模型。
- Python 3.12 的 asyncio 每个线程一个事件循环；`asyncio.run()` 会创建并关闭
  新循环，不能把上次的 ClientSession 留给下一次请求复用（会话对象绑定循环）。

## 4. 可选方案对比

| 方案 | 传输/会话 | 优点 | 代价/风险 | 适用 |
|---|---|---|---|---|
| A. 每请求 `asyncio.run` + 远程 Streamable HTTP | 每次新建 Client | 改动最小；无跨请求状态；易测试 | 每问一次握手（1-2 RTT）；无连接复用；超时需自设 | #20 最小接入、免费托管 |
| B. 后台线程持久 Client（远程 HTTP） | 单会话常驻 | 延迟最低；可复用 session | 生命周期/重连/关闭复杂；需 lifespan 钩子；故障恢复要自写 | 调用频繁或延迟敏感 |
| C. 端点改 async + 原生 await | 视实现 | 语义最干净、并发好 | 需改造同步 generation/retrieval；回归面大 | 后续 #21 Agent 化时 |
| D. stdio（npx/uvx）每请求或常驻 | 本地子进程 | 无需远程服务；工具可离线 | 依赖 Node/uvx；进程启动/退出成本；W7 免费托管可能禁子进程/无 Node | 本地开发/桌面形态 |

## 5. 结论与建议

1. **SDK 版本**：新接入建议锁 `mcp>=2.3,<3`（当前 2.3.0）；若要求与现有
   httpx 栈完全同源、避免 v2 迁移风险，可退 `mcp~=1.30`，但需接受 v1 的
   `streamablehttp_client`/三元组/`create_connected_server_and_client_session`
   旧形态。两者都支持 Python 3.12。升级 v2 会带来 starlette/pydantic 锁文件
   变动与约 49 MB 新依赖，需在 #20 实施时一次性 `uv lock` 验证。
2. **最小接入形态（建议）**：新增同步 `ToolClient` Protocol，端点/生成链路只依赖
   它；真实实现内部用 `asyncio.run()` 完成一次
   `Client(url)` → `call_tool` → 关闭（方案 A），远程 Streamable HTTP 优先。
   这样保持 answers 端点同步模型不变，也天然适配现有 Fake 测试；若实测握手
   开销不可接受，再升级为方案 B 的常驻会话。
3. **错误映射**：区分三类——传输/协议失败（`MCPError`，含 -32001/-32000）→ 映射
   为现有 502/503 风格的上游失败；工具执行失败（`is_error=true`）→ 作为「未取得
   有效搜索结果」降级，不抛 500；空 content/结构不符 → 视为工具结果无效。
4. **超时**：给 `call_tool` 显式 `read_timeout_seconds`（建议 10-30s，按工具实测
   调整），不要依赖 SDK 默认无限等待；HTTP 层再设连接/读取超时。
5. **测试**：单测只用 Protocol+Fake，不引入 Node/网络；真实 server 的进程内或
   stdio 测试放 `integration` 标记；若测真实 stdio，用临时目录与显式 `env=`，
   不把 npx/uvx 加入项目运行依赖。
6. **部署**：W7 若选免费托管，优先远程 HTTP MCP；stdio 方案要求宿主有 Node/uvx
   且允许子进程，免费托管常见「休眠/缩容」会使服务端会话丢失（404），需按
   每请求重建会话设计。此判断待 W7 宿主选定后实测。

## 6. 疑点与人工协助

- **疑点 1（未实测远程）**：本子题只实测了进程内与本地 stdio；远程 Streamable
  HTTP 的出网、代理、鉴权头、服务端会话超时未验证，留待子题 2/3 选定真实
  server 后实测。
- **疑点 2（宿主能力）**：W7 免费托管是否提供 Node/uvx、是否允许长驻子进程、
  是否支持长连接/SSE，均未选定宿主，无法断言；不据此排除 stdio 或 HTTP。
- **疑点 3（锁文件影响）**：临时 venv 只验证「可共装/可 import」，未在项目
  `uv.lock` 上实际解析；starlette 1.8.0→>=1.10、pydantic 2.14.1 是否触发其他
  传递依赖升级，需实施时验证。
- **疑点 4（协议代际）**：v2 默认 `mode="auto"` 会先试 2026-07-28 的
  `server/discover`，本项目未逐一验证第三方旧 server 的回退行为；接真实 server
  时应显式测一次 `mode="legacy"` 与 auto 的差异。
- **疑点 5（性能）**：npx/uvx 首次下载与冷启动耗时未测（需具体 server 与网络），
  因此方案 A/B 的取舍目前只有相对判断，无绝对延迟数据。
- **人工协助**：本子题无需人工验收项；上述疑点均可在 #20 实施/联调阶段自动
  取证。
