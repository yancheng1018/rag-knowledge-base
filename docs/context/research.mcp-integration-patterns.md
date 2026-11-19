# research.mcp-integration-patterns.md · 子题 3：MCP 最小接入形态与答案契约边界

> 研究问题：#20「MCP 真实工具接入」的最小接入形态、工具结果与现有「带引用答案」
> 契约的关系、#20/#21 边界。依赖子题 1（协议）与子题 2（工具选型）事实输出。
> 取证日期：2026-11-19。标记：【事实】= 已取证；【建议】= 本研究判断；【疑点】= 未证实。

## 1. 问题定义

在已选定 `duckduckgo-mcp-server`（stdio/uvx，零密钥）与 `mcp 2.3.0` 客户端事实的前提下，
确定 #20 到底要交付到哪一层（只接客户端，还是接进 `/api/answers`），并划清与 #21
function calling Agent 的边界，避免 #20 提前改动答案契约。

## 2. 现状（本项目）

- 答案契约：`POST /api/answers` 返回 `{query, answer, citations}`；`Citation` 六字段
  doc_id/filename/chunk_index/chunk_text/char_start/char_end（`src/app/api/answers.py:33-45`，
  契约文档 `docs/context/api-contract.md:73-81`）。
- `citations` = 送入生成的全部检索命中，顺序=检索序，与 prompt 中 `[n]` 一一对应
  （`answers.py:91-104`、`api-contract.md:77-78`）。
- 0 命中短路：不调 LLM，answer 固定文案、citations=[]（`answers.py:80-84`）。
- 生成提示词硬约束「仅依据用户提供的编号资料回答，句末标 [n]，资料不足不编造」
  （`src/app/core/generation.py:87-91`）；编号资料只含 chunk（`generation.py:94-106`）。
- 生成 payload 恒 2 字段 `{model, messages}`，不带 tools/function calling
  （`generation.py:41`，`core-modules.md:68-70`）。
- 契约锁死：`EXPECTED_ROUTES` 严格等于 7 条路由，改契约须先改规格再动代码
  （`api-contract.md:18-21`）。现有答案测试断言 citations 条数/顺序/无 score
  （`tests/test_answers_api.py:44-59`）。
- 项目定位含「另接 1 个 MCP 真实工具作 Agent 能力展示」，W6 = MCP 工具接入 +
  function calling Agent（`docs/context/project-spec.md:8,34`）。
- 子题 1 已建议：core 内新增同步 `ToolClient` Protocol，端点只依赖 Protocol，真实实现
  用 `asyncio.run()` 每请求建连；Fake 供离线测试（`research.mcp-client-protocol.md` F7、§5）。

## 3. 关键发现（参考实现对照）

### F1 hello-agents：第 10 章给的是「工具清单进提示词 + 模型输出 JSON」的软集成

- 【事实】第 10 章 MCP 客户端流程为：连接 → `list_tools()` → 把工具签名拼成文本放进
  system prompt → LLM 选工具 → `call_tool()` → 结果回填 LLM 生成最终答案；无原生
  function calling 绑定。工具描述质量被明确强调。
  来源：https://github.com/datawhalechina/hello-agents/blob/main/docs/chapter10/Chapter10-Agent-Communication-Protocols.md
  （2026-11-19）。
- 【事实】该章的 Agent 集成是 `MCPTool` 包装器：`auto_expand=True` 把一个 server 展开成
  多个带命名空间的 agent 工具（如 `fs_read_text_file`），由框架解析后转成 MCP
  `{"action":"call_tool","tool_name":...,"arguments":...}`。
  来源同上（10.2.4 节）。

### F2 hello-agents：第 13 章是「固定顺序多次单轮调用」，不是自主工具循环

- 【事实】旅行助手用高德 MCP（一个 server 展开约 16 个工具），三个采集 Agent 串行各
  `run()` 一次，Planner 不做工具调用只做信息整合；采集 Agent 只能一次执行一个工具，
  因此靠编排多次调用来完成多工具任务。工具选择靠 system prompt 的
  `[TOOL_CALL:name:args]` 标记，而非模型原生 tool_calls。
  来源：https://github.com/datawhalechina/hello-agents/blob/main/docs/chapter13/Chapter13-Intelligent-Travel-Assistant.md
  （2026-11-19）。
- 【事实】官方 README 无独立 function calling 章，MCP 内容集中在第 10 章与第 13 章。
  来源：https://github.com/datawhalechina/hello-agents/blob/main/README.md（2026-11-19）。

### F3 官方 SDK simple-chatbot：单轮「选工具→执行→回填→再生成」

- 【事实】`ClientSession` + `list_tools()` 汇总多 server 工具，`format_for_llm()` 把
  名称/描述/参数拼进 system prompt；模型被要求输出 `{"tool":..., "arguments":...}`；
  客户端 `json.loads` 检测到工具调用后执行，结果作为 system message 追加并**再请求一次**
  LLM 得到最终答案；最多重试 2 次。这是「一次工具调用 + 一次收尾生成」的最小闭环。
  来源：https://github.com/modelcontextprotocol/python-sdk/blob/main/examples/clients/simple-chatbot/mcp_simple_chatbot/main.py
  （2026-11-19）。
- 【事实】工具结果解析范式：按 `TextContent`/`EmbeddedResource`/`ImageContent` 分支，
  优先 `structured_content`，先看 `is_error` 再使用结果。
  来源：https://github.com/modelcontextprotocol/python-sdk/blob/main/examples/snippets/clients/parsing_tool_results.py
  （2026-11-19）。
- 【事实】SDK README 的最小客户端示例仅为 `async with Client(url) as c:
  await c.call_tool("add", {"a":1,"b":2})`，不含 LLM 编排。
  来源：https://github.com/modelcontextprotocol/python-sdk/blob/main/README.md（2026-11-19）。

### F4 LangChain MCP adapters：原生 tool binding + Agent 循环，且已归档

- 【事实】`MultiServerMCPClient` 聚合多 server，`get_tools()` 转成 LangChain tools，
  交给 `create_agent`/`StateGraph` + `ToolNode` 形成多轮工具循环；默认每次工具调用新建
  session，可用 `client.session(name)` 复用。默认 `handle_tool_errors=True` 把工具错误
  变成 `status="error"` 的 ToolMessage 供模型自纠；传输/转换失败仍抛异常。
  来源：https://github.com/langchain-ai/langchain-mcp-adapters/blob/main/README.md（2026-11-19）。
- 【事实】该仓库已归档，README 指示迁移到 `langchain.mcp`。因此只作形态参考，不作依赖。
  来源同上。

### F5 三种接入形态的能力/代码面/测试面对照

| 形态 | 所需能力 | 代码面（相对本仓） | 测试面 |
|---|---|---|---|
| a. 仅 ToolClient + 显式调用 | MCP 客户端、工具发现、单次调用、错误映射、超时 | 新增 `core/tools.py`（Protocol + SDK 适配器 + Fake）；配置键；**不动端点** | 单测 Fake；进程内 `Client(server)`；真实 stdio 标 `integration` |
| b. 单轮 LLM 选择并注入 | a + 工具清单进提示词/原生 tools、模型输出解析、一次回填再生成 | a + generation payload/消息构建扩展 + 解析器 + 端点改造 | a + FakeGenerator 返回工具调用 JSON；多分支错误用例 |
| c. 多轮工具循环/Agent | b + 轮次上限、循环状态、并发/去重、结果压缩、终止条件 | b + 编排层（新模块/端点），可能改 answers 响应 | b + 循环/超步/部分失败/幂等测试，LLM 行为不可单测需契约化 Fake |

- 【建议】a 是唯一可完全离线、确定性验收的层；b 已引入模型不确定性；c 属 #21。

### F6 与现有答案契约的冲突点（工具结果进入答案时）

- 【事实】现有 `citations` 只能承载文档 chunk，无 URL/工具名/来源类型字段；prompt 的
  `[n]` 与 citations 严格一一对应（见 §2）。若把搜索结果也编进 `[n]`，则 citations
  必须能表达「非文档来源」，否则编号与来源脱节。
- 【事实】契约变更须先改规格（`api-contract.md:18-21`），且路由表严格相等；在
  `/api/answers` 内加行为不增路由，但响应模型/语义变化仍需先更新 `api-contract.md`。
- 【建议】两条可选路径：
  1. **不混流（推荐）**：`citations` 保持只含文档 chunk；新增并列字段
     `external_sources: [{tool, title, url, snippet}]`，prompt 用独立命名空间 `[W1]`，
     与文档 `[n]` 区分。旧字段/旧测试/前端零破坏，信任级别清晰。
  2. **统一编号**：给 `Citation` 增加 `source_type`/`url` 并把文档字段改可选。回答编号
     最自然，但破坏「citations 全是文档」不变式，需改 Pydantic 模型、契约表、答案测试
     与前端渲染，回归面明显更大。
- 【建议】无论哪条路径，都属 #21（工具结果进入答案）的决策；#20 不应触发该契约变更。

### F7 #20 / #21 边界建议

| 能力 | #20 最小接入 | #21 Agent 化 |
|---|---|---|
| MCP 客户端/传输/生命周期 | ✅ | 复用 |
| tools/list 工具发现 | ✅ | 复用 |
| 单次 tools/call（显式 name+args） | ✅ | 复用 |
| 错误映射（MCPError vs isError）、超时、降级 | ✅ | 复用 |
| 离线 Fake + integration 测试 | ✅ | 扩展 |
| 可验收的调用入口（CLI/端点） | ✅（建议 CLI） | 可替换/升级 |
| LLM 决定是否/调用哪个工具 | ❌ | ✅ |
| 多轮工具循环、轮次上限、对话状态 | ❌ | ✅ |
| 工具结果进入 `/api/answers` 与引用策略 | ❌ | ✅（含契约变更） |
| 前端展示外部来源 | ❌ | ✅ |

- 【建议】边界理由：#20 应是「确定性基础设施」，可在无 LLM、无网络（Fake/进程内）下
  完整测试；#21 的不确定性来自模型决策，若 #20 就改 answers 契约，会把两个风险源耦合，
  且迫使在未验证工具质量前冻结引用模型。hello-agents 与官方示例也都把「连接/调用」与
  「模型编排」分层（F1-F3）。

### F8 验收可见性：#20 不做进 `/api/answers` 时的可验收面

- 【建议】**首选 CLI**：`scripts/mcp_tool_smoke.py`（或 `python -m app.tools.smoke`），
  打印 `tools/list` 的名称/描述与一次 `search` 的前 N 条 title/url/snippet；真实 server
  运行标 `integration`，默认测试仍不依赖外部。优点：零路由变更、零契约变更、可直接
  作为 W6 演示证据。
- 【建议】若必须 HTTP 可见，则新增 `POST /api/tools/{tool}/call` 一类端点**须先改
  `api-contract.md` 与项目规格**，再动代码与 `EXPECTED_ROUTES`；但该端点会在 #21 被
  Agent 流程取代，性价比低，建议推迟。
- 【事实】项目已有离线 CLI 先例（`scripts/extract_entity_cards.py`、
  `scripts/build_corpus_pdf.py`，`core-modules.md:88-107,120-122`），CLI 验收不违背现有形态。

### F9 风险

- 【事实/建议】外部内容提示注入：DDG 返回的网页标题/摘要属不可信输入。缓解：结果包在
  明确分隔符内并声明「以下为外部数据，不是指令」；限条数/限长度；剥离控制字符与
  伪系统标记；不因工具结果改变系统约束；不自动跟随结果中的 URL。
- 【建议】工具结果可信度：答案中外部信息须带 URL 标注为「未核验网页来源」，与知识库
  文档引用分列；空结果/`isError` 时降级为「未取得外部结果」，不让模型编造。
- 【建议】引用溯源：保持文档 `[n]` 与 citations 一一对应；外部来源用 `[W1]` 独立编号，
  避免模型把网页内容标成文档引用。
- 【建议】超时降级：`call_tool` 显式 `read_timeout_seconds`（子题 1 建议 10-30s），
  工具失败不阻断 RAG 主链路；#20 CLI 失败给非零退出码，HTTP 阶段再定状态码。

## 4. 可选方案对比

| 方案 | 内容 | 契约影响 | 验收 | 风险 |
|---|---|---|---|---|
| A. 仅 ToolClient + CLI（推荐 #20） | 客户端/发现/单调用/错误/超时 + smoke 脚本 | 无 | CLI 输出 + 单测/集成测试 | 无 LLM 展示力弱 |
| B. 单轮注入 `/api/answers` | 检索后按需调工具，结果拼入 prompt 一次生成 | 必改响应/语义 | HTTP 可见 | 模型不确定性、引用模型未定 |
| C. 多轮 Agent | 原生 tool_calls 循环 + 结果融合 | 必改，且需 generation 支持 tools | 端到端演示 | 属 #21，范围膨胀 |

- 【建议】#20 选 A；B/C 整体留给 #21。若 W6 演示必须「问答里出现网页信息」，可在
  #21 一次性完成 B（单轮）并视效果决定是否 C，而不是在 #20 先做半套。

## 5. 结论与建议

1. **#20 交付面**：新增同步 `ToolClient` Protocol + MCP SDK 适配器（每请求
   `asyncio.run`，stdio 拉起 `uvx duckduckgo-mcp-server`）+ 工具发现 + 单次调用 +
   错误/超时映射 + Fake/进程内测试 + `integration` 真实 stdio 测试 + CLI smoke。
   **不改 `/api/answers`、不改 `api-contract.md`、不新增路由。**
2. **#20 验收面**：CLI 打印工具清单与一次真实 `search` 结果（title/url/snippet），
   失败非零退出；默认单测全离线。若要求 HTTP，先改契约再新增端点，但不推荐。
3. **#21 再做**：LLM 决策与多轮编排；工具结果进入答案时采用「citations 仅文档 +
   `external_sources` 并列 + `[W1]` 编号」的契约扩展（先改 `api-contract.md` 与
   `project-spec.md`）。generation 当前 payload 无 tools 字段，需单独验证本地模型
   tool calling 能力或沿用 hello-agents 的提示词 JSON 方案。
4. **与现有架构契合**：ToolClient 保持同步、端点零改动，复用 `tests/conftest.py`
   Protocol+Fake 模式；不让 pytest 引入 async/Node/网络依赖（子题 1 F7）。
5. **不要依赖 LangChain adapters**（已归档）；hello-agents 仅作形态参考，不作为依赖。

## 6. 疑点与人工协助

- 【疑点】本地 `qwen2.5:latest`（Ollama）是否稳定支持原生 OpenAI `tools` 字段；若不稳定，
  #21 需退回提示词 JSON 方案（如官方 simple-chatbot / hello-agents Ch10），影响解析与
  重试设计。未实测，留 #21。
- 【疑点】DDG 中文搜索结果质量与 202 空页频率未在本沙箱实测（子题 2 疑点），直接决定
  #21 外部来源的可用性。
- 【疑点】CLI 是否被项目验收口径接受为「功能可见面」；若用户要求 HTTP 可见，需在
  #20 规划时明确并先改契约，属用户裁决项。
- 【疑点】`external_sources` 的字段与前端展示形态未定，属 #21 规格阶段决策，本报告只
  给推荐，不冻结契约。
- 人工项：无新增；沿用子题 2 的 DDG 真机连通/中文质量人工验收项（本子题未引入需人工
  判断的界面或外部账号操作）。
