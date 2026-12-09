# corpus-hygiene · fix（review 2026-12-10）
review_session:sess_5e0b2947-7527-4bbe-b054-31e4b4c58329｜total 12.77M/79 请求｜上下文峰值 251.4K
处置：D14=A（用户 2026-12-10）；修复项 1–7 已执行；alias 表补 鳳雛（183→184）；复审通过，收口见 close.md。

## 前置裁决（D14，plan.v2 决策表）
- 阻断：thresholds FAIL —— after recall@5=0.7 / recall@10=0.8 / MRR@10=0.5 / avg_context_fact_coverage=0.8（门槛 0.8/0.9/0.6/0.85）；D8 要求不达停报、不扩 #29、不降门槛。
- 用户 2026-12-10 裁决 D14=A：接受当前改进，#30 部分达成收尾；四项门槛 + q5 不回退转 #29；不降门槛、不扩 #29。
- 观察（转 #29 验收）：逐题 before→after：q5 主锚 rank 8→未命中（recall@10 true→false），q6 未命中→rank 3，q3 事实覆盖 0→1；q9 上下文覆盖持平 0.667（事实覆盖 1.0、引用缺组）。聚合 recall@10 持平（0.8）；q5 是否属新卡/检索链路回归需结合答案抽检判断。
- 人工验收：用户以 D14=A 接受部分达成；alias 表 review 补 鳳雛；答案/target 卡主观抽检未单列。

## 修复清单
| # | 文件:行 | 现状 | 改法 | 验收 |
|---|---|---|---|---|
| 1 | report.md:5 | RUN1 写 412 passed，同文件 gate=413、实测 413 | 改为 final count（原 413；review 补测试后 414） | 与 gate unit/实测一致 |
| 2 | report.md（结论后缺裁决节） | 无裁决记录；handoff 仅「已裁决」无 ID/日期 | 补「## 裁决记录」：D1–D13（plan.v2 2026-12-09 拍板）+ RUN1 4 个语义疑问落点（D1/D2/D6/D7）+ RUN1 workflow 报 blocked 后补 report/handoff 的路径 + D14=A | 报告可按 ID 对 plan 决策表逐条对照 |
| 3 | corpus/sanguo-aliases.json:66 | 只有「凤雏」；「鳳雛」繁体缺失，未满足 plan.v2:25「繁简双写」 | 补「鳳雛」→「龐統」（RUN0 冻结表，用户已确认；补后跑 validator + query expansion 测试；未影响复评） | 表含 凤雏/鳳雛；validator 0 issue；复评指标不回退 |
| 4 | tests/test_entity_cards.py（缺真实表用例） | 真表仅 test_eval_set 覆盖卧龙/公瑾；required 全映射/known-bad/地名/双写未回归 | 加真实表用例：卧龙+臥龍→諸葛亮、公瑾→周瑜、凤雏+鳳雛→龐統；曹叡≠曹丕/典韋≠許褚/姜维≠諸葛亮/高览≠張郃；canonical 均在最终卡 | pytest 全绿；用例独立可跑 |
| 5 | docs/context/dev-environment.md:274 | 仍写「RUN2 待执行操作…执行后按实测回写」 | 改为「已于 2026-12-09 执行；结果见 recheck/gate」，并补本次 blocked 结论 | 文档与 recheck/gate 一致 |
| 6 | docs/context/stages/corpus-hygiene/stage.json:3 | plan 指针仍 plan.md（v1，含 merge-groups 旧口径） | 指向 plan.v2.md（或 plan.md 标 superseded） | 阶段 plan 指针与实施/审查口径一致 |
| 7 | src/app/core/extraction.py:561 + report.md:10/20 | alias-table 模式 alias_conflicts 固定 []，报告却写 conflicts=0 | 报告注明「curated 单值表无冲突；跨卡冲突由 validator 0 兜底」，或实现真实冲突检查 | 报告不宣称未计算的指标 |

## review 已修正（不再列修）
- report.md 成本行/标题/计数/裁决记录；gate.json unit/validate/session/notes；handoff session/条数；dev-environment 实测回写；stage.json plan→plan.v2；current-work/roadmap 状态；plan.v2 D14=A；close.md 收口。
- corpus/sanguo-aliases.json 补「鳳雛」→「龐統」（183→184）；tests/test_entity_cards.py 加真实表回归用例。

## 已核（不需修）
- unit：414 passed, 12 deselected；ruff check/format 双绿（review 独立复跑）。
- validator：cards=1023 aliases=184 issues=0；txt/pdf 指纹未变。
- A/B raw 复算：top5 recall5=0.700；top10 recall5=0.600/recall10=0.800/MRR=0.483；http 20/20，与 gate 一致。
- recheck --verify 通过；10 题记录含 before/after/上下文覆盖/失败层；alias 表新增 鳳雛 不影响 10 题（题面含 凤雏，已映射）。
- splice 结构对比：非 target 卡 mentions 全部不变（除旧 target「關、張」移除）；9 张 target 卡替换、曹叡新卡；1023 卡。
- 未核：Qdrant RO key 隔离、integration pytest（报告已标）。

## 执行顺序与禁止项（已按 A 执行）
1. D14=A 已裁决；已做 1/2/5/6/7（记录与文档）+ 3（alias 补丁）+ 4（回归测试）；pytest/ruff/validator/--verify 复跑通过，收口见 close.md。
2. 未做 B（#30 内继续修）；余项（四项门槛 + q5 不回退）转 #29。
3. 禁止：改评测题/baseline/断言强度；把 #29 检索/生成方案扩进 #30；碰私轨 6333/data/qdrant-storage；git add/commit；把人工验收项写成已通过。

## 复审
- 同会话复审上下文 251.4K/1M（25%），已复核；close.md 记录「#30 部分达成 + 余项 #29」及用户 D14=A。
- 复审证据：pytest/ruff/validator、run_eval --verify、report/gate 计数一致、D14 裁决已落 plan 表。
- #29 完成后按同一 10 题重跑，门槛 + q5 不回退作为通过条件。
