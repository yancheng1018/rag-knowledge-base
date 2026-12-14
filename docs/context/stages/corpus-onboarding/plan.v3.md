# corpus-onboarding · plan v3（RUN2 失败后修订）
plan_session:sess_b9d05ec3-5a67-4e93-b229-633aa533747b（2026-12-12 裁决；实施换新对话，按 handoff 冷启动）

## 背景与实测
- RUN0 sanguo 控制（旧代码，同条件）：10/10 HTTP 200；points 5147；R@10 1.0、R@5 1.0、MRR 0.7、context 0.95、citation 1.0、fact 0.9、answer_ok 0.8。
- RUN1 三项修复落地（目标/全量 pytest + ruff 绿，独立复核通过）。
- RUN2 复评（RUN1 代码）：xiyouji R@10 0.5（RUN3 0.9）、R@5 0.5（0.6）、MRR 0.325（0.429）、context 0.8（0.95）、fact 0.733（0.783）、answer_ok 0.3（0.3）；sanguo MRR 0.667（RUN0 0.7）、answer_ok 0.7（0.8）；smoke 14/14。
- 归因：修复 1（组展开拼主句）净负；q01/q04/q05 无子查询仍回退（context 1.0→0.33/0.67/0.25），提示词不影响检索；修复 3 未提升 answer_ok。旧 L1 的 R@5/fact/answer_ok 门槛在该杠杆下不可达，审计预期被证伪。
- 证据：stages/corpus-onboarding/{gate.json,report.md}（RUN2 fail）；eval-record-{xiyouji-10q-recheck,sanguo-10q-recheck3}.md；data/eval/*.json。

## 决策（用户 2026-12-12）
- 止损：回退修复 1（expand_query 恢复 canonical-only）；保留修复 2（多查询边界）与修复 3（提示词）。
- 契约：L1 降为「输入件 + 基线不回归」floor；L2 保留富化目标；旧 L1（R@5≥0.7/answer_ok≥0.6/fact≥0.8）作废。
- 质量提升（answer_ok/fact、时序章节元数据）拆出 Backlog/新阶段；#31 只收口契约 + 部分修复；#28 用基线推 demo。
- 不新增组展开变体（除非先 search-only A/B）；不做 corpus 特判；不换模型；不改评测集。

## L1/L2 契约（v3）
| 层级 | 判据 |
|---|---|
| L1 基础（floor，硬门） | http 10/10；xiyouji：R@10≥0.9、R@5≥0.6、MRR≥0.429、context≥0.95、citation≥1.0、fact≥0.783、answer_ok≥0.3；sanguo：R@10≥1.0、R@5≥1.0、MRR≥0.7、context≥0.95、citation≥1.0、fact≥0.9、answer_ok≥0.8（按 RUN3/RUN0 实测基线，千分位舍入） |
| L2 富化（目标，不作验收门） | L1 全过 + 实体卡/别名补强（数据层）；MRR@10≥0.6、answer_ok≥0.7、R@5≥0.8；未校准，仅目标注记 |
| Demo 就绪（独立） | smoke 14/14；环境性 502 如实记录，不阻塞 L1/L2 |
- 输入件：txt+pdf、corpus 标签、alias 组（组名=corpus 标签；无别名建空组）、10q（5 类各 2；sha256 记记录/gate）、required_docs。

## 范围
- 回退修复 1：src/app/core/query_expansion.py 的 expand_query 恢复旧行为（子串命中、长别名优先去重叠、按首现序追加 canonical；匹配不含 canonical）；tests/test_query_expansion.py 删除组展开/次命中 canonical 用例（保留多查询边界用例）；tests/test_eval_set.py、tests/test_eval_set_xiyouji.py 两条旧精确断言恢复原值；docs/context/core-modules.md 回退组展开描述（保留边界与提示词说明）。
- 保留修复 2/3 及其测试；不得改评测集/锚/expected_facts；src 无 corpus 分支。
- 复评：重启公开只读实例（RO key、points 5147、5 文档、.env 模型、300s），xiyouji 与 sanguo 各一次 + --verify；smoke 独立记录。
- 收口：RUN2 fail 的 gate/report 先另存（report-run2-fail.md / gate-run2-fail.json，避免被覆盖）；再写新 gate.json/report.md；project-spec 契约块替换为 v3；current-work 状态/残余；roadmap #31 收口、#28 恢复。
- 不做：组展开变体、search-only A/B（用户未选）、换模型、章节元数据、改评测集、放宽阈值。

## 执行卡
| RUN | 档位 | 执行方式 | 写域 | 检查点 |
|---|---|---|---|---|
| RUN4 | low | 工作流（回退 + 测试；check→repair→report） | query_expansion.py、tests/{test_query_expansion,test_eval_set,test_eval_set_xiyouji}.py、core-modules.md | 40%/6 |
| RUN5 | max | 工作流（复评 + 收口） | stages/corpus-onboarding/{gate.json,report.md,report-run2-fail.md,gate-run2-fail.json}、project-spec、current-work、roadmap、两份 recheck 记录 | 40%/6 |
- RUN4 门禁：目标测试 + 全量 pytest + ruff 绿；修复 2/3 测试仍过；diff 仅写域。
- RUN5：起停 6335/8001、预热 .env 模型；xiyouji/sanguo 复评 + verify；L1 floor 判定；若 floor 项回退且检索指标达标、answer/fact 回退 → 先回退修复 3 再复评一次；仍回退停报，不特判/不静默改数。
- 单一门禁 owner=RUN5 的 gate.json；report 只消费；RUN5 收尾记 session:<id>|total/请求|上下文峰值。

## 运行测试
- 复用 plan.v2 公共参数（GENERATION_TIMEOUT_SECONDS=300、--top-k 10 --answer-top-k 5 --timeout 360、评测各 --verify、smoke 14/14 独立）。
- xiyouji：--eval-set corpus/eval/xiyouji-10q.json --out docs/context/eval-record-xiyouji-10q-recheck2.md --raw-out data/eval/xiyouji-10q-recheck2.json --corpus xiyouji --required-docs xiyouji.txt,xiyouji.pdf
- sanguo：--eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck4.md --raw-out data/eval/sanguo-10q-recheck4.json --corpus default --required-docs sanguo.txt,sanguo.pdf,sanguo-entity-cards.md

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| L1 floor/收口确认 | 验收口径裁决 | gate.json/report.md | 审阅 floor 与残余 | 确认部分达成 | ≤5min |
