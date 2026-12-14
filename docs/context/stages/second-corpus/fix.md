# second-corpus · fix（review 2026-12-14）

review_session:sess_fde59f41-81c9-410a-a061-453acc9eed54｜total 2.96M/34 请求｜上下文峰值 143.7K（写档快照）

处置：AI 自检首轮未全绿（report 缺「裁决记录」）；fix 1–2 已由 low 修复工作流 dwfrun-345b1d05 执行（5 请求/78.7K），确定性核对精确一致；同会话复审通过，收口见 close.md。成本行/标题由 review 按会话 DB 修正（见「review 已修正」）。

## 前置裁决（plan.v2 决策表）
- 无新增用户裁决。D1–D10 见 docs/context/stages/second-corpus/plan.v2.md（D1–D6/D8 用户明示 2026-12-14；D7/D9/D10 默认）；fix/report 只引用 ID，不承载裁决本体。
- 验收口径不变：v3 L1 floor 基线验收、不宣称 L2、零代码、不重跑评测/不 re-seed、不改评测集；修复只补报告记录，不改结论/阈值/状态。

## 修复清单
| # | 文件:行 | 现状 | 改法 | 验收 |
|---|---|---|---|---|
| 1 | report.md:5（「- 判定来源」行） | 无裁决记录；report 未按 D1–D10 与 plan.v2 决策表对照，违反 review-spec 证据审计 | 在该行末尾追加（不新增行）：「 裁决记录：D1–D10 按 plan.v2 决策表执行（D1–D6/D8 用户明示 2026-12-14；D7/D9/D10 默认），无新增/偏离。」 | `rg "D1–D10" report.md` 命中；`wc -l report.md` 仍为 40；报告结论/表格数值未变 |
| 2 | report.md:38（「残余/未覆盖」段） | RUN5 smoke 日志关键词项为「未核（未提供 --private-keywords）」，报告未记录该未核项 | 在「L2 富化未做；」之前插入（不新增行）：「RUN5 smoke 私轨关键词未核（未提供 --private-keywords；单测覆盖逻辑）；」 | `rg "私轨关键词未核" report.md` 命中；`wc -l` 仍为 40；smoke 14/14 行不变 |

## review 已修正（不再列修）
- report.md 标题→「review 按会话 DB 修正」；成本行按会话 DB/工作流 DB 填实：session 8.73M/77/216.7K、workflow 子代理 5.13M。
- 未改 gate.json、数值、阈值、结论、状态、src/tests/corpus/scripts；未 commit。

## 已核（不需修）
- gate 24 行逐项与四份 raw/floor 一致（http 10/10；xiyouji value/baseline 8 项≥floor；sanguo=control 7 项）；sha match；RUN3 fail 档字节=HEAD 原档；pytest 519 passed + ruff 双绿；docs-only/零代码；smoke 14/14；seed_index 5 docs/5147 由 RUN5 preflight 佐证。
- 检查缺口（不影响本档，已在本条记录）：workflow 脚本 checkMetric 未显式断言 baseline≥floor（值已由 review 对 raw 人工复核通过）；live smoke 未提供 --private-keywords，关键词隔离仅单测覆盖。
- 未核：workflow 脚本为 .zcode/workflow-drafts/second-corpus-run4.ts（gitignored）；完整 prompt 不可得。

## 执行顺序与禁止项
1. 修复工作流（low）只改 report.md：先执行修复 1、2；每项用 rg/wc 自检；不改其他文件。
2. 修复后同会话复审：重读 report/gate/plan；确认修复 1–2 命中、行数=40、成本行/标题保留、门禁数值与结论未变；git status 仅 docs/context；无 commit。
3. 禁止：改 gate/阈值/value/baseline/结论/状态/roadmap/current-work/plan；改 src/tests/corpus/scripts；git add/commit；把未核项写成已通过。

## 复审
- 同会话复审通过（2026-12-14）：report 两处插入、行数 40、成本行/标题保留；gate/handoff/current-work/roadmap/project-spec 未动；src/tests/corpus/scripts 空 diff；结论/阈值/状态未变。close.md 已写并回写状态。
