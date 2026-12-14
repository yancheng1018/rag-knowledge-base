# second-corpus · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 6bce99df2be79bc818eb772993db56b6ef72b39c（`docs(archive): corpus-onboarding 收尾归档（1e37114,f888c9c）`）
- git status 文件集 = M: docs/context/{current-work,project-spec,roadmap}.md、docs/context/stages/second-corpus/{gate.json,handoff.md,report.md,stage.json}；??: docs/context/stages/second-corpus/{fix.md,close.md,gate-run3-fail.json,plan.v2.md,report-run3-fail.md}
- 状态行原文（审查前）= `> second-corpus：#28 西游记接入收口（v3 L1 floor 基线验收，零代码）（实施中）[4/4]`
- 状态行（本次回写后）= `> second-corpus：#28 西游记接入收口（v3 L1 floor 基线验收，零代码）（审查通过，待人工验收）[4/4]`
- report 成本行 = `session:sess_1a485424-e7f2-4e37-a6d2-8fed6a8037d6/total:8.73M/请求:77/上下文峰值:~216.7K；workflow 子代理合计:5.13M`
- 审查结论 = 首轮不通过（report 缺「裁决记录」）→ fix.md 2 项 → low 修复工作流 `dwfrun-345b1d05` 执行（78.7K）→ 同会话复审通过；人工验收 1 项（基线验收/收口确认）待用户
- 工作区无代码改动（`git status --porcelain -- src tests corpus scripts` 空）；`data/eval/*` 与 `data/run5-smoke.log` 为 gitignored 本地留档，不 commit

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 6bce99d…；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=上值；`git status --porcelain -- src tests corpus scripts` 空 | 任一不符即停 |
| 2 | commit 实施产物 | `git add docs/context/stages/second-corpus/gate.json docs/context/stages/second-corpus/handoff.md docs/context/stages/second-corpus/plan.v2.md docs/context/stages/second-corpus/stage.json docs/context/stages/second-corpus/gate-run3-fail.json docs/context/stages/second-corpus/report-run3-fail.md docs/context/project-spec.md`；`git commit -m "feat(second-corpus): #28 西游记接入收口（v3 L1 floor 基线验收，零代码）" -m "按 #31 v3 L1 floor 收口：gate=pass（RUN4），xiyouji RUN5 8 项≥floor、RUN3 基线可查、sanguo 逐项=RUN0、smoke 14/14 非阻塞；RUN3 fail 档另存 *-run3-fail.*；L2 未达仅目标注记，不宣称；未重跑评测/未 re-seed/未改评测集。"` | 阶段实施产物；plan.v2 D1–D10；commit 须用户确认 |
| 3 | commit 审查回写 | `git add docs/context/stages/second-corpus/report.md docs/context/stages/second-corpus/fix.md docs/context/stages/second-corpus/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(second-corpus): 审查通过 + 成本按会话 DB 修正/状态回写（close）" -m "report 成本按会话 DB/工作流 DB 修正；fix 2 项（D1–D10 裁决记录、smoke 关键词未核）由 low 修复工作流执行并复审；状态行/收尾待办/roadmap #28→审查通过待验收；close 列 commit/归档清单；不宣称 L2，人工验收待用户。"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · second-corpus 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/second-corpus/close.md`；roadmap #28 状态→`已完成（<验收日期>）`；current-work 状态行→`> second-corpus：#28 西游记接入收口（v3 L1 floor 基线验收，零代码）（已完成并验收通过，<验收日期>）[4/4]`；收尾待办→`> 无`；#28 功能线完成；不升版本（1.0.0 留 #25+26 后） | 用户验收通过；#28 功能线完成 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 自动可验部分（已划掉）：gate 24 行逐项与四份 raw/floor 一致（http 10/10；xiyouji value/baseline 8 项≥floor；sanguo=control 7 项）；pytest 519 passed/12 deselected；ruff check+format 双绿；eval_set sha256 match；RUN3 fail 档字节=HEAD 原档；seed_index 5 docs/5147 由 RUN5 preflight 佐证；smoke 14/14；docs-only/零代码；成本行按会话 DB 修正。
- 待用户：基线验收/收口确认（plan.v2 人工验收表）。AI 为何做不了=验收口径需用户宣告。现场=`docs/context/stages/second-corpus/{gate.json,report.md}`、project-spec L1/L2。步骤：1 读 report 结论与门禁表；2 读残余（q05/q09/q10、sanguo q06/q10、L2 未达、smoke 关键词未核、alias 缺组）；3 宣告是否接受 L1 floor 基线验收且不宣称 L2。判定=确认基线验收通过、接受 L2 仅目标注记与残余遗留；指标/测试/证据已自动验证/划掉。耗时≤5min。

## 证据摘要（review，≤5 行）
- review_session:sess_fde59f41-81c9-410a-a061-453acc9eed54｜total≈6.22M/51 请求｜上下文峰值≈210.0K（写入 close 快照）；review 档=max（stage.json），DB variant=max；修复工作流 `dwfrun-345b1d05` 1 子代理 low/5 请求/78.7K。
- 门禁复核（本会话实跑）：pytest 519 passed/12 deselected；ruff check+format 双绿；gate 24 行逐项与四份 raw/floor 一致；eval_set sha match；RUN3 fail 档字节=HEAD；seed_index 5 docs/5147 由 RUN5 preflight 佐证；smoke 14/14；docs-only/零代码。
- 代理/模型：RUN4 首跑 `dwfrun-bcbd40d4` 2 活跃（实施 low 0.74M、复核 max 1.34M；机械修复未启用）+ 修订 `dwfrun-7133eab7` 2 活跃（实施 low 0.85M、复核 max 2.20M；机械修复未启用），合计 5.13M；脚本存档 `.zcode/workflow-drafts/second-corpus-run4.ts`；model() 串与 stage.json/model-tiers 一致，DB variant=low/max。
- 裁决：plan.v2 D1–D10 逐条对照（D1–D6/D8 用户明示 2026-12-14，D7/D9/D10 默认）——D1 v3 floor、D2 不重跑、D3 留档 cmp、D4 smoke 非阻塞、D5 人工 1 项、D6 工作流、D7 pytest/ruff、D8 残余遗留、D9 handoff 追加、D10 roadmap 进行中→review 态；report 裁决记录由 fix 1 补入；无新增 review 裁决 ID。
- 未核/低危：live smoke 私轨关键词未提供 --private-keywords（单测覆盖逻辑）；workflow checkMetric 未显式断言 baseline≥floor（raw 人工复核通过）；完整运行时 prompt 不可得；seed_index 取自 RUN5 preflight（gate local_only 未列）；stage.json 由规划会话改（RUN4 写域外），RUN4 未触碰。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：#28 第二部公开轨《西游记》接入收口：txt/pdf 入库 + 手维护别名 + 10q + 公开 demo；按 #31 v3 L1 floor 基线验收（xiyouji 8 项、sanguo 逐项=RUN0、smoke 14/14），零代码/不重跑评测；L2 未达仅目标注记，q05/q09/q10、sanguo q06/q10 残余保留。
- 留下的契约与文件：project-spec 验收标准补西游记基线验收条；gate/report=`docs/context/stages/second-corpus/{gate.json,report.md}`；RUN3 fail 留档 `*-run3-fail.*`；commit=`<feat-commit-sha>`（review/close=`<review-commit-sha>`）。
- 验收情况：AI 自检=pytest 519 passed + ruff 双绿 + gate 24 行逐项一致 + sha match + RUN3 档留档 + smoke 14/14；人工验收=基线验收/收口确认（<验收日期> 用户宣告）；成本=session 8.73M/77 + workflow 5.13M + review ≈6.22M/51（+修复 78.7K）；裁决=plan.v2 D1–D10（无新增 ID）。
