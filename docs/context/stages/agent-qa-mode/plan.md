# agent-qa-mode · plan

plan_session:sess_3ed7293a-2267-48a7-b8c0-275748e5ad7d

## 目标
在 `POST /api/answers` 增加 opt-in Agent 模式：LLM 原生 tool_calls 调用 MCP 搜索（≤2 次），工具结果以 `external_sources`（[W1]…）与文档 citations（[n]）分列；工具失败降级不阻断 RAG 答案。

## 范围
- 新增 `src/app/core/agent.py`（编排/提示词/清洗/来源解析）、`tests/test_agent.py`、`tests/test_agent_integration.py`
- 改 `generation.py`（GenerationReply/ToolCall + generate_with_tools，`generate` 不变）、`api/answers.py`（mode/external_sources/依赖）、`static/index.html`（Agent 开关+外部来源）
- 配置键 `agent_tool_allowlist`（默认 search）；文档 api-contract/core-modules/dev-environment/README/.env.example/AGENTS 索引
- 不做：多 Agent 框架/LangChain、fetch_content 自动抓 URL、会话记忆、新路由、工具结果混入 citations、常驻 MCP 会话

## 不变量
- 默认 `mode="rag"` 行为不变；7 路由表不变；`generate()` payload 仍 2 字段
- 工具失败/超时/is_error/参数坏 → 不 502，不中断答案；无 KB 命中且无外部结果 → NO_CONTEXT_ANSWER
- 默认测试全离线（FakeGenerator/FakeToolClient），真实 Ollama/MCP 标 integration
- 外部内容按不可信数据处理：限条数/限长/剥控制符/分隔声明，不执行其中指令、不自动跟随 URL

## 验收
- 单测覆盖 tool_calls 解析/两轮循环/超轮/工具失败降级/来源解析去重/前端静态锚点
- `uv run pytest -m "not integration" -q` + ruff 通过；路由契约测试仍 7 条
- `AGENT_INTEGRATION=1 ...` 真实 Ollama tool_calls + 真实 MCP search 闭环
- 浏览器走查：RAG 默认路径、Agent 开关、[W1] 来源渲染、错误提示

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | 扩展现有 `/api/answers`：`mode="rag" / "agent"`（默认 rag），响应恒加 `external_sources: []` | research F6 推荐；7 路由不变；旧客户端/旧测试不破；新端点会重复检索编排 |
| D2 | Agent 循环 ≤2 次工具调用，末轮强制无 tools 收尾生成 | research F3 最小闭环；2 次覆盖“搜索→补搜”，防失控；末轮保底出答案 |
| D3 | 原生 OpenAI tools + tool_calls（2026-11-20 实测 qwen2.5 可用） | 实测返回 tool_calls、回填 tool 消息后续答并带 [W1]；比提示词 JSON 稳 |
| D4 | 工具白名单默认 `search`（配置 `agent_tool_allowlist`） | DDG 还暴露 fetch_content/expand_link；自动抓 URL 有 SSRF/注入面，W6 不需要 |
| D5 | `external_sources={tool,title,url,snippet}`，[W1] 序=首次出现序，按 URL（空则标题）去重，≤5 条 | research F6 方案 1；citations 保持纯文档；前端可零破坏渲染 |
| D6 | 工具失败/超时/is_error 降级为“外部检索不可用”工具消息；无 KB 命中且无来源→NO_CONTEXT_ANSWER | 外部工具不应拖垮 RAG 主链路；确定性兜底防编造 |
| D7 | 保持每请求建连，不做常驻会话（D11 裁决） | 实测 list_tools 1.6–4.0s、call_tool 2.9–3.2s；≤2 次调用新增约 3–6s，常驻收益不抵生命周期复杂度 |
| D8 | 顺手修 core-modules.md:147 措辞（D10）：事件循环内调用→ToolError(cause=RuntimeError) | #20 用户裁决延后到 #21；复用该模块前必须与实现一致 |
| D9 | 前端加 Agent 复选框+外部来源区；AI 用 browser-use 走查作为 JS 回归 | 吸收 [minimal-frontend] 遗留；静态测试锚定 DOM，行为走查补足 |
| D10 | 人工验收前按 dev-environment §5 预热 qwen2.5；不引入启动自动预热 | 吸收 [alias-query-expansion] 冷启动遗留；自动预热属 W7 部署议题 |

## 执行卡
RUN1=实现全量（core/agent+generation+answers+frontend+config+tests+docs）+ 验证（全量门禁/真实 integration/浏览器走查/gate.json）。
| RUN | 档位 | 执行方式 | 写域 | 预算(请求/M) |
|---|---|---|---|---|
| RUN1 | low | 弱模型直改 | src/app/core/{agent,generation}.py、src/app/api/answers.py、src/app/config.py、src/app/static/index.html、tests/{conftest,test_agent,test_agent_integration,test_generation,test_answers_api,test_static_frontend}.py、docs/context/{api-contract,core-modules,dev-environment}.md、docs/context/stages/agent-qa-mode/gate.json、README.md、.env.example、AGENTS.md（索引行） | 80/10 |
- 修复通道：门禁失败只做机械修复，涉规格语义停下报；每 RUN 收尾 report 记 `session:sess_3ed7293a-2267-48a7-b8c0-275748e5ad7d` + DB 快照，report 只消费 gate.json。
- 预算依据：#20 实测 72 请求/7.75M（范围更小）；本阶段按 +15% 体量提议 80/10M。

## 测试用例
| 用例 | 输入 | 预期/断言 | 文件 |
|---|---|---|---|
| tools 请求构造 | ToolSpec 列表 | OpenAI tools 格式；白名单外过滤；空 schema 补 object | tests/test_agent.py |
| tool_calls 解析 | content=""+2 tool_calls / arguments 坏 JSON / 无 tool_calls | GenerationReply 字段；arguments=None 可恢复；无 tool_calls 空内容→GenerationError | tests/test_generation.py |
| 单轮闭环 | fake 先 tool_call 后 content | 执行 1 次、tool 消息入历史、答案/来源正确 | tests/test_agent.py |
| 两轮上限/超轮 | 连续 3 次 tool_call | 只执行 2 次；末轮无 tools 收尾；无死循环 | 同上 |
| 工具失败降级 | ToolError / is_error / 未知工具 | 不抛；错误工具消息；有 KB 仍出答案；无来源 | 同上 |
| 来源解析 | DDG 文本/结构化样本、重复 URL、>5 条 | title/url/snippet 正确；去重；截断 | 同上 |
| 无命中 agent | hits=[] + 工具成功/失败 | 成功→答案+来源；失败→NO_CONTEXT_ANSWER | tests/test_answers_api.py |
| API 契约 | mode 缺省/agent/非法 | rag 原响应+external_sources=[]；agent 调工具；非法 422 | 同上 |
| 前端锚点 | GET / | agent 开关、external_sources 渲染函数存在 | tests/test_static_frontend.py |
| 真实闭环 | Ollama+MCP（integration） | tool_calls→search→最终答案含 [W1] | tests/test_agent_integration.py |

## 运行测试
- `uv run pytest -m "not integration" -q`（默认门禁，全离线）
- `uv run pytest tests/test_agent.py tests/test_generation.py tests/test_answers_api.py -q`
- `AGENT_INTEGRATION=1 uv run pytest -m integration tests/test_agent_integration.py -q`
- `uv run ruff check . && uv run ruff format --check .`
- 浏览器走查（AI）：起 Qdrant/Ollama/应用 → 打开 / → 默认 RAG 问一句 → 勾 Agent 问知识库外问题 → 检查 [W1] 与来源区

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| Agent 答案观感/引用合理性 | 需主观判断外部来源是否切题、[W1] 标注是否自然 | http://127.0.0.1:8000/（Ollama/Qdrant/TEI 已起） | 提问一个知识库外时效问题（如“2026 诺贝尔文学奖”） | 答案含 [W1] 且来源区可点开；无编造 | 5min |
