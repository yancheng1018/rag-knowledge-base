# mcp-tool-integration · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 54d2cb72ad98371270d2e0a738b808c0c707d161（`feat(mcp-tool-integration)`）
- git status 文件集 = M: docs/context/stages/mcp-tool-integration/plan.md, docs/context/stages/mcp-tool-integration/report.md, docs/context/current-work.md, docs/context/roadmap.md; ??: docs/context/stages/mcp-tool-integration/close.md（本清单）
- 状态行原文（审查前）= `> mcp-tool-integration：#20 MCP 真实工具接入（ToolClient+工具发现/单次调用/错误超时+CLI smoke，不改答案契约）（规划完成，待弱模型实施）`
- 状态行（本次回写后）= `> mcp-tool-integration：#20 MCP 真实工具接入（ToolClient+工具发现/单次调用/错误超时+CLI smoke，不改答案契约）（审查通过，待人工验收）`
- 阶段目录 plan/report/stage.json/gate.json 保留（已在 54d2cb7 入库）；research.mcp-client-protocol / mcp-integration-patterns / mcp-tool-selection 保留供 #21；仅 close.md 归档后自删

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 54d2cb7...；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本节标题=「review 按会话 DB 修正」；plan 决策表含 D10/D11 | 任一不符即停 |
| 2 | commit 审查回写 | `git add docs/context/stages/mcp-tool-integration/plan.md docs/context/stages/mcp-tool-integration/report.md docs/context/current-work.md docs/context/roadmap.md docs/context/stages/mcp-tool-integration/close.md`；`git commit -m "docs(mcp-tool-integration): 审查通过 + 成本终值/状态回写（close）" -m "report 成本按会话 DB 修正；plan 追加 D10/D11 用户裁决；current-work/roadmap 回写审查通过待验收；close 审查证据与 finalize 清单"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 3 | 归档自删 | 将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <执行日> · mcp-tool-integration 收尾` 节（`<review-commit-sha>` 填条目 2 的 sha）；`rm docs/context/stages/mcp-tool-integration/close.md`；`git add -A` 核对后 `git commit -m "docs(archive): mcp-tool-integration 收尾归档（54d2cb7）"` | 固定尾条目；用户已宣告验收通过 |
| 4 | push | `git push`（54d2cb7 + 条目 2 review commit + 条目 3 archive commit；均在清单内授权） | 同上，验收通过即视为确认 |
| 5 | 版本 | 不 bump/tag：v0.7.0 仍有 #21 预定·构想，版本收口判据未满足 | roadmap v0.7.0 节 |

## 证据摘要（review）
- review_session:sess_fb43e7ca-be75-4d2d-ba93-3f0c0b22d068（本轮审查；05:31 DB 快照 19 请求/1.06M，上下文 97.9K）。
- 门禁复核（本会话实跑）：unit 181 passed/8 deselected；ruff check + format 双绿；integration 1 passed（经 127.0.0.1:7890）；CLI 成功 exit 0（3 条相关中文结果，plan 人工项已自动验证）/失败 exit 1（Unknown tool）。
- 成本：实施 session:sess_9fa7f82a-94e4-4f97-8c15-d5d2315d8123 3 轮/72 请求/7.75M vs 预算 28/1.7M（257% 请求/456% tokens）；report 已按 DB 修正，超 100% 未停+handoff 已记流程缺陷。
- 代理/模型/裁决：0 子代理（直改，无工作流脚本）；DB 模型 deepseek-v4.1-flash（low 档模型串匹配，effort 未核）；D1-D9 按 plan；D10/D11 为 2026-11-20 用户裁决（文档措辞延后 #21 / 握手计时 #21 前补，见 plan 与 current-work）。
- 未核/疑点：D3 握手成本仅有 integration 5.8s 上限（未拆分）→ 已裁决 D11；core-modules「事件循环内调用会 RuntimeError」与适配器实际抛 ToolError(cause RuntimeError) 措辞不一致 → 已裁决 D10；effort 仍未核（DB 仅模型串）；无其他阻塞项。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：MCP 真实工具接入（ToolClient Protocol + mcp 2.3 stdio 适配器 + 工具发现/单次调用/错误超时 + CLI smoke），不改 /api/answers/API 契约；裁决 D1-D9 按 plan；D10/D11 延后 #21（文档措辞/握手计时）。
- 留下的契约与文件：tools 模块契约见 docs/context/core-modules.md；配置四键与代理口径见 .env.example/dev-environment.md；report = docs/context/stages/mcp-tool-integration/report.md；commit = 54d2cb7（review/close = <review-commit-sha>）；research.mcp-* 三份保留供 #21；D10/D11 见 plan 与 current-work。
- 验收情况：用户宣告验收通过（<执行日>）；AI 自检 = 181 unit + 1 integration + CLI 0/1 + ruff 双绿；成本 72 请求/7.75M vs 预算 28/1.7M（257%/456%）。
