# agent-qa-mode · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = bc205e67c6d315edafefcce90ead4f143ddf7d40（`docs(mcp-tool-integration): 终态回写——#20 已完成并验收通过（2026-11-20）`）
- git status 文件集 = M: .env.example, AGENTS.md, README.md, docs/context/{api-contract,core-modules,current-work,dev-environment,roadmap}.md, src/app/api/answers.py, src/app/config.py, src/app/core/generation.py, src/app/static/index.html, tests/{conftest,test_answers_api,test_generation,test_static_frontend}.py; ??: docs/context/stages/agent-qa-mode/（plan/report/stage.json/gate.json/close.md）, src/app/core/agent.py, tests/{test_agent,test_agent_integration}.py（本清单）
- 状态行原文（审查前）= `> agent-qa-mode：function calling Agent 问答模式（规划完成，待弱模型实施）`
- 状态行（本次回写后）= `> agent-qa-mode：function calling Agent 问答模式（审查通过，待人工验收）`
- report 成本节 = 「review 按会话 DB 修正」（4 轮/176 请求/29.94M）；plan 决策表 D1-D10 在位，#20 D10/D11 由 D8/D7 吸收
- 用户验收宣告 = 实施会话 sess_3ed7293a-2267-48a7-b8c0-275748e5ad7d 末轮「验收了，关服务吧」（2026-11-20 16:35 本地）；finalize 可直接执行

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = bc205e6...；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本标题=「review 按会话 DB 修正」；用户验收宣告在位 | 任一不符即停 |
| 2 | commit 实施产物 | `git add .env.example AGENTS.md README.md docs/context/api-contract.md docs/context/core-modules.md docs/context/dev-environment.md src/app/api/answers.py src/app/config.py src/app/core/agent.py src/app/core/generation.py src/app/static/index.html tests/conftest.py tests/test_agent.py tests/test_agent_integration.py tests/test_answers_api.py tests/test_generation.py tests/test_static_frontend.py docs/context/stages/agent-qa-mode/plan.md docs/context/stages/agent-qa-mode/stage.json docs/context/stages/agent-qa-mode/gate.json`；`git commit -m "feat(agent-qa-mode): #21 function calling Agent 问答模式——/api/answers opt-in agent + MCP search + external_sources" -m "原生 tool_calls ≤2 次 + 无 tools 收尾；工具失败降级；external_sources [W#] 与 citations 分列；前端 Agent 开关+外部来源区；契约/模块/环境文档同步"` | 阶段实施产物 |
| 3 | commit 审查回写 | `git add docs/context/stages/agent-qa-mode/report.md docs/context/current-work.md docs/context/roadmap.md docs/context/stages/agent-qa-mode/close.md`；`git commit -m "docs(agent-qa-mode): 审查通过 + 成本终值/状态回写（close）" -m "report 成本按会话 DB 修正（176 请求/29.94M）；current-work/roadmap 回写审查通过待验收；close 审查证据与 finalize 清单"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 + 版本收口 | 将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## 2026-11-20 · agent-qa-mode 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/agent-qa-mode/close.md`；roadmap v0.7.0 节整段移入 `roadmap-archive.md`（标题 `## v0.7.0 · MCP Agent（W6）【已收口 2026-11-20】`，注「移入 2026-11-20（版本收口：#20/#21 已终态；bump+tag v0.7.0）」）；roadmap v0.8.0 标题【已规划】→【施工中】并加调整记录「2026-11-20 v0.7.0 收口：#20/#21 终态；v0.7.0 bump+tag；v0.8.0 升施工中（动工前须 /plan-research 部署选型）」；current-work 状态行→`> v0.7.0 已收口（bump+tag v0.7.0，2026-11-20；MCP Agent 两阶段完成）。下一版 v0.8.0 · 部署上线已升施工中，动工前须 /plan-research 部署选型并逐条确认升格`；`uv version --bump minor`（0.6.0→0.7.0）；`git tag v0.7.0`；`git add -A` 核对后 `git commit -m "docs(archive): agent-qa-mode 收尾归档（<feat-commit-sha>）+ v0.7.0 版本收口"` | v0.7.0 两条均终态（#20 已验收；#21 用户已宣告验收） |
| 5 | push | `git push`（条目 2/3/4 三个 commit）+ `git push origin v0.7.0` | 清单内授权；用户验收通过即视为确认 |
| 6 | 版本 | bump minor + tag v0.7.0（已并入条目 4，不单列） | roadmap v0.7.0 节 |

## 证据摘要（review）
- review_session:sess_4efc0744-d49e-4355-94f0-d5be42ad53b8（本轮审查；17:01 DB 快照 36 请求/2.87M，上下文 144.8K）。
- 门禁复核（本会话实跑）：unit 219 passed/10 deselected；contract 2 passed（路由仍 7）；ruff check+format 双绿；integration/API smoke/浏览器走查本会话未复跑（Ollama/代理不可达）→以 gate.json 07:00:40 记录为准（integration 2 passed / smoke 双路径 / 走查全绿），标未核。
- 成本：实施+规划 session:sess_3ed7293a-2267-48a7-b8c0-275748e5ad7d 4 轮/176 请求/29.94M vs 预算 80/10M（220%/299%）；report 已按会话 DB 修正；超 100% 未停+handoff 已记流程缺陷。
- 代理/模型/裁决：0 子代理（RUN1 直改，无工作流脚本）；DB 模型 deepseek-v4.1-flash（low 档匹配，effort 未核）；D1-D10 按 plan，#20 D10/D11 由 D8/D7 吸收；无新增用户裁决；用户已于 2026-11-20 16:35 宣告验收通过。
- 未核/疑点：意图纠正正则对否定句可能误触发、单响应多 tool_calls 未入单测（review 探针通过）→ 已记 current-work 遗留候选；DDG ref:// 长 URL 未展开、Qdrant 旧集合索引修复按 report 记录。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：function calling Agent 问答模式（/api/answers opt-in `mode=agent` + 原生 tool_calls ≤2 次 + MCP search + `external_sources`；工具失败降级；前端 Agent 开关+外部来源区）；决策 D1-D10 按 plan，#20 D10/D11 由 D8/D7 吸收。
- 留下的契约与文件：answers 契约见 docs/context/api-contract.md；agent/tools/generation 契约见 docs/context/core-modules.md；配置 `AGENT_TOOL_ALLOWLIST` 与代理口径见 .env.example/dev-environment.md；report = docs/context/stages/agent-qa-mode/report.md；commit = `<feat-commit-sha>`（review/close = `<review-commit-sha>`）。
- 验收情况：用户宣告验收通过（2026-11-20 16:35 实施会话）；AI 自检 = 219 unit + 2 integration + 契约 7 路由 + ruff 双绿（gate.json）；成本 176 请求/29.94M vs 预算 80/10M（220%/299%）。
