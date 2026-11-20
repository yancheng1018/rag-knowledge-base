# agent-qa-mode · report

session:sess_3ed7293a-2267-48a7-b8c0-275748e5ad7d

## 交付
- `src/app/core/agent.py`：Agent 编排（白名单工具、≤2 次调用、无 tools 收尾、意图纠正、DDG 来源解析/去重/上限、参数清洗、不可信分隔）
- `src/app/core/generation.py`：ToolCall/GenerationReply + generate_with_tools（generate 2 字段不变）
- `src/app/api/answers.py`：mode=rag/agent、external_sources、get_tool_client；rag 路径零变化
- `src/app/static/index.html`：Agent 开关 + 外部来源区（[W#]、链接、未核验标注）
- 配置 `agent_tool_allowlist`；.env.example / AGENTS 索引 / README / core-modules / api-contract / dev-environment 同步
- 测试：test_agent 23 用例、generation +7、answers API +6、前端锚点、agent integration 2；吸收 #20 D10 措辞修正与 D11 计时裁决

## 门禁（gate.json）
- unit：`uv run pytest -m "not integration" -q` → 219 passed, 10 deselected
- contract：路由仍 7 条；lint：ruff check / format pass
- integration：`AGENT_INTEGRATION=1 ... tests/test_agent_integration.py` → 2 passed（真实 Ollama tool_calls + MCP search）
- API smoke：rag 200 + 5 citations / external_sources=[]；agent 200 + [W1][W2][W4][W5] + 5 external_sources
- 浏览器走查：RAG 默认路径 + Agent 开关 + 外部来源区（[W1]–[W5] 链接/摘要/未核验标注）全绿

## 成本（review 按会话 DB 修正）
- `session:sess_3ed7293a-2267-48a7-b8c0-275748e5ad7d`：4 轮 / 176 请求 / 29.94M（input 29.79M 含 cache read 29.17M，output 155.2K；2026-11-20 review 按会话 DB 查询；含实施后验收/关服务交互）
- plan 预算 80/10M；实际 220% 请求 / 299% tokens。流程缺陷：规划+实施同会话、预算只按实施估、上下文超 200k 未停+handoff（事后记账）；非返工。
- 后续同类阶段：规划/实施分会话，计划预算按 ≥30M（或分会话后按实测）。

## 遗留/疑点
- DDG 长 URL 会被 server 缩成 `ref://` token；当前 external_sources 原样保留，前端仅 http(s) 渲染链接（ref:// 显示文本）；未接 expand_link（白名单外）。
- IAB 高层 click/check 在本页超时，走查用 fill/requestSubmit/evaluate；页面 JS 路径已实测。
- 旧 Qdrant 集合缺 chunk_text 索引时 hybrid 400；已用 ensure_collection 补索引，并记入 dev-environment §5。
- 人工验收待用户：Agent 答案观感/引用合理性（plan 唯一人工项，5min；现场 http://127.0.0.1:8000/，Ollama/Qdrant/TEI 已起，Agent 开关在问答框右侧）。

## 待办
- 下一步：新鲜会话跑 /review-spec（出 close.md）；用户验收后 /finalize
- 未 git add/commit/push（待用户确认）
