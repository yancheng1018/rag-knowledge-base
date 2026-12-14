# corpus-onboarding · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 0173439133747a09aec90232aebc0eaf36527031（`feat(second-corpus): #28 西游记接入与 10q 评测基线（RUN3 未达门槛）`）
- git status 文件集 = M: docs/context/{core-modules,current-work,project-spec,roadmap}.md、docs/context/stages/second-corpus/handoff.md、src/app/core/query_expansion.py、tests/test_query_expansion.py；??: docs/context/eval-record-{sanguo-10q-control,sanguo-10q-recheck3,sanguo-10q-recheck4,truth-table-2026-12-14,xiyouji-10q-audit,xiyouji-10q-recheck,xiyouji-10q-recheck2}.md、docs/context/stages/corpus-onboarding/（plan.md/plan.v2.md/plan.v3.md/stage.json/handoff.md/gate.json/report.md/report-run2-fail.md/gate-run2-fail.json/close.md（本清单））
- 状态行原文（审查前）= `> corpus-onboarding：多语料 onboarding 契约 + 通用缺陷（插入修复）（审查通过待人工验收；L1 floor 达成，RUN5 pass）[2/2]`
- 状态行（本次回写后）= `> corpus-onboarding：多语料 onboarding 契约 + 通用缺陷（插入修复）（审查通过，待人工验收）[2/2]`
- report 成本行 = 「review 按会话 DB 修正」（session 收口快照 6.98M/58 → review 时 8.69M/66；补 workflow 子代理合计 7.81M）
- 审查结论 = AI 自检全绿，无 fix.md；人工验收 1 项（L1 floor/收口确认）待用户
- 工作区另含 #32 规划产物（project-spec 2026-12-14 诊断口径行、eval-record-truth-table-2026-12-14.md、current-work/roadmap v0.11.0 段），非本阶段实施，commit 时按用户口径处理

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 0173439…；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=「review 按会话 DB 修正」 | 任一不符即停 |
| 2 | commit 实施产物 | `git add src/app/core/query_expansion.py tests/test_query_expansion.py docs/context/core-modules.md docs/context/project-spec.md docs/context/stages/second-corpus/handoff.md docs/context/stages/corpus-onboarding/plan.md docs/context/stages/corpus-onboarding/plan.v2.md docs/context/stages/corpus-onboarding/plan.v3.md docs/context/stages/corpus-onboarding/stage.json docs/context/stages/corpus-onboarding/handoff.md docs/context/stages/corpus-onboarding/gate.json docs/context/stages/corpus-onboarding/report-run2-fail.md docs/context/stages/corpus-onboarding/gate-run2-fail.json docs/context/eval-record-xiyouji-10q-audit.md docs/context/eval-record-sanguo-10q-control.md docs/context/eval-record-xiyouji-10q-recheck.md docs/context/eval-record-sanguo-10q-recheck3.md docs/context/eval-record-xiyouji-10q-recheck2.md docs/context/eval-record-sanguo-10q-recheck4.md`；`git commit -m "feat(corpus-onboarding): #31 多语料 onboarding 契约 v3 + 止损回退修复 1" -m "回退修复 1（expand_query canonical-only）并保留多查询边界修复 2；修复 3 按 plan.v3 floor 触发条件回退（首轮 fact 0.758<0.783，复评 0.792）；L1 floor 双集达成（xiyouji 8 项、sanguo 逐项同 RUN0），smoke 14/14；RUN2 fail 证据留档；L2 仅目标注记，q05/q09/q10 入遗留"` | 阶段实施产物；plan.v3 决策 4 条 + RUN5 触发条款；commit 须用户确认 |
| 3 | commit 审查回写 | `git add docs/context/stages/corpus-onboarding/report.md docs/context/stages/corpus-onboarding/close.md docs/context/current-work.md docs/context/roadmap.md docs/context/eval-record-truth-table-2026-12-14.md`；`git commit -m "docs(corpus-onboarding): 审查通过 + 成本按会话 DB 修正/状态回写（close）" -m "report 成本按会话 DB 修正并补 workflow 子代理合计；状态行/收尾待办回写；close 列 commit/归档清单；无 fix.md；附 #32 真值表（引用完整性，非本阶段证据）"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · corpus-onboarding 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/corpus-onboarding/close.md`；roadmap #31 状态→`已完成（<验收日期>）`；current-work 状态行→`> corpus-onboarding：多语料 onboarding 契约 + 通用缺陷（插入修复）（已完成并验收通过，<验收日期>）[2/2]`；收尾待办→`> 无`；#28 继续推进（v0.10.0 未收口，不升版本） | 用户验收通过；#31 功能线完成 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 自动可验部分（已划掉）：gate 28 项（23 项本会话自算逐项一致 + 5 项执行记录门禁复核绿）；pytest 519 passed/12 deselected；ruff check+format 双绿；`--verify` xiyouji/sanguo 双 exit=0；required_docs/边界 0 越界；sanguo overall+逐题=RUN0 control；eval_set sha256 match；RUN2 fail 留档与 RUN2 raw 一致；smoke 14/14（log 无 502）。
- 待用户：L1 floor/收口确认（plan.v3 人工验收表）。AI 为何做不了=验收口径裁决。现场=`docs/context/stages/corpus-onboarding/{gate.json,report.md}`。步骤：1 读 report 结论与门禁表；2 读残余（q05/q09/q10、L2 未达、alias 缺组静默空表）；3 宣告是否接受 L1 floor 达成与 #31 部分收口。判定=确认 L1 floor 达成、接受 L2 仅目标注记且残余入 Backlog；指标/测试/verify 已自动验证/划掉。耗时≤5min。

## 证据摘要（review）
- review_session:sess_96b36963-3e29-4e56-9772-db825124d4ec｜total≈3.78M/请求=41｜上下文峰值未核（末次输入≈145.7K，截至 close 写入）；review 档=max（stage.json），effort 未核。
- 门禁复核（本会话实跑）：pytest 519 passed/12 deselected；ruff check+format 双绿；verify_xiyouji/sanguo exit=0；gate 23 项自算与 gate.json 逐项一致（另 5 项执行记录门禁复核绿）；required_docs/边界 0 越界；sanguo overall+逐题=control。
- 代理/模型：RUN4 `dwfrun-675a8b35-6fb1-4eb4-81ff-6d185a0bb1da` 3 子代理/54 steps/1.59M（实施者+修复者 low、独立核对者 max）；RUN5 `dwfrun-b9ed803f-da16-490a-8571-c411e24f242e` 5 子代理/32 steps/6.22M（双集评测员+RUN5 收口员 max，证据留存/修复 3 回退/收口机械修复 low）；脚本存档 `.zcode/workflow-drafts/{run4-revert-fix1,run5-recheck-close}.ts`；effort 未核。
- 裁决：plan.v3 决策 4 条（止损回退 fix1 并保留 fix2、L1 floor/L2 目标契约、质量拆 L2/#32、不做组展开变体/特判/换模型/改评测集）+ RUN5 触发条款（fix3 按 floor 触发回退）逐条落实；无新增 review 裁决 ID；stage.json「fix 2/3 retained」与 plan.v3 触发条款不一致，按 plan.v3+用户指示以最终态（fix2 保留、fix3 回退）为准；复核发现 RUN5 收口删除了既有 q10 同回目排序遗留（writer 指令为不得删遗留），已恢复并补记 sanguo q06（RUN5 report 已载）。
- 未核/低危：上下文峰值 ~203.0K（DB 仅显容量 220.5K）；RUN4 实施者 4 条 concerns 未展开（独立核对者 findings=0）；RUN5 回退 fix3 的临时写域超出执行卡写域列（触发条款授权，最终无残留 diff）；report 成本行已按 DB 修正并补 workflow 合计。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：corpus-onboarding（#31）多语料 onboarding 契约 v3 + 止损回退 fix1（触发回退 fix3）；L1 floor 双集达成（xiyouji R@10/R@5/MRR/context/citation/fact/answer_ok=0.9/0.6/0.429/0.95/1.0/0.792/0.3；sanguo 逐项同 RUN0），smoke 14/14；L2 未达仅目标注记；q05/q09/q10 残余另阶段。
- 留下的契约与文件：project-spec L1/L2 v3 契约；query_expansion 保留多查询边界修复（fix1 已回退）；report=`docs/context/stages/corpus-onboarding/report.md`；commit=`<feat-commit-sha>`（review/close=`<review-commit-sha>`）。
- 验收情况：AI 自检=pytest 519 passed + ruff 双绿 + verify 双绿 + gate 28 项（23 自算一致）+ 边界 0 + sanguo=control；人工验收=L1 floor/收口确认（<验收日期> 用户宣告）；成本=session 8.69M/66 + workflow 7.81M（RUN4 1.59M+RUN5 6.22M）+ review ≈3.78M/41；裁决=plan.v3 决策 4 条 + RUN5 触发条款（无 ID）。
