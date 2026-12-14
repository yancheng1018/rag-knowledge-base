# corpus-onboarding · handoff
状态：RUN0 控制通过；RUN1 三项修复实施；RUN2 复评 fail（xiyouji 6 项未达旧 L1，sanguo MRR/answer_ok 回退）。用户 2026-12-12 裁决：止损回退修复 1、保留 2/3；L1 重定为基线 floor；质量目标移 L2/Backlog；换新对话实施。工作区改动未 commit。

## 已裁决（勿再问）
- 回退修复 1（组展开拼主句）；保留修复 2（多查询边界）与修复 3（提示词）。
- L1=输入件+基线不回归；L2=富化目标（MRR 0.6/answer_ok 0.7/R@5 0.8），仅注记。
- 不新增组展开变体（除非先 search-only A/B）；不做 corpus 特判；不换模型；不加章节元数据；不改评测集。
- #31 以「契约+部分修复」收口；#28 用基线推 demo。
- 2026-12-14 自审：不改 #31 范围；v0.11.0 #32 质量根因治理另立项（roadmap），与 #31 分开；#32 不预规划，1.0.0 收口后再启动。

## 下一步（新对话）
1. RUN4：按 plan.v3 回退修复 1 + 恢复两条旧断言 + 删组展开测试 + 回退 core-modules；pytest/ruff 绿。
2. RUN5：起公开只读实例复评双集 + verify + smoke；L1 floor 判定；先另存 RUN2 fail gate/report，再写新 gate/report、契约、current-work、roadmap。
3. commit 需用户确认；提交前 `git diff --stat` 核对写域。
4. 不要基于当前工作区（RUN2 失败代码）规划 #32；#32 在 1.0.0 收口后再 /plan-feature。

## 证据/产物
- plan.v3.md（active）、stage.json；RUN2 fail：gate.json/report.md；两份 recheck 记录；control 记录；audit。
- 修复 1 负结果：xiyouji q01/q04/q05 context 1.0→0.33/0.67/0.25；RUN2 R@10 0.5（RUN3 0.9）。
- 遗留：q05/q09/q10、章节元数据、answer_ok/fact 生成细节、alias 缺组静默空表、两条 low 测试覆盖。
