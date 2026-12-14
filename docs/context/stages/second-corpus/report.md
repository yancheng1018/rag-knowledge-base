# second-corpus · RUN4 report（#28 收口；review 按会话 DB 修正）

- 结论：**pass**（基线验收）。xiyouji 8 项 L1 floor 达成（http 10/10 + 7 项指标，千分位舍入后逐项 ≥ floor）；sanguo 7 项逐项 = RUN0 控制值（非回归）；RUN5 demo smoke 14/14（非阻塞）。L2 富化未达（MRR 0.429<0.6、answer_ok 0.3<0.7、R@5 0.6<0.8），仅目标注记，**不宣称 L2**。
- 时间线/口径：RUN3（2026-12-11）为 xiyouji 历史基线，旧门槛（R@5≥0.8/MRR≥0.6/answer_ok≥0.7/fact≥0.8）已随 #31 v3 契约（2026-12-12）作废；RUN5（2026-12-14）为最终代码复评。判定以 RUN5 为准、RUN3 为历史基线；本档为 2026-12-14 快照，不随后续重跑更新；零代码、未重跑评测、未 re-seed、未改评测集。
- 判定来源：`docs/context/stages/second-corpus/gate.json`（result=pass，RUN4）；本报告只消费 gate，数值与 gate 一致、不自行改数。 裁决记录：D1–D10 按 plan.v2 决策表执行（D1–D6/D8 用户明示 2026-12-14；D7/D9/D10 默认），无新增/偏离。

| 层 | 项 | 门槛 | baseline | value | 结果 |
|---|---|---|---|---|---|
| meta | pytest / ruff_check / ruff_format | exit=0 | — | exit=0 | pass |
| meta | docs_only_diff | clean | — | clean（src/tests/corpus/scripts 空 diff） | pass |
| meta | eval_set_sha xiyouji / sanguo | match | — | match（5a8c72bc…a9adf / 52960c01…9b2e） | pass |
| meta | evidence_files | ok | — | ok（record/raw/gate/report/smoke 均在） | pass |
| meta | seed_index | 5 docs/5147 points | — | 5 docs/5147 points | pass |
| meta | demo_smoke | RESULT: pass (14/14) | — | RESULT: pass (14/14)，blocking=false，source=RUN5 | pass |
| xiyouji | http_200 | 10/10 | 10/10 | 10/10 | pass |
| xiyouji | recall@10 | 0.9 | 0.9 | 0.9 | pass |
| xiyouji | recall@5 | 0.6 | 0.6 | 0.6 | pass |
| xiyouji | mrr@10 | 0.429 | 0.42928571428571427 | 0.42928571428571427 | pass |
| xiyouji | avg_context_fact_coverage | 0.95 | 0.95 | 0.95 | pass |
| xiyouji | citation_evidence_rate | 1.0 | 1.0 | 1.0 | pass |
| xiyouji | avg_fact_coverage | 0.783 | 0.7833333333333333 | 0.7916666666666666 | pass |
| xiyouji | answer_ok_rate | 0.3 | 0.3 | 0.3 | pass |
| sanguo | recall@10 | 1.0 | 1.0 | 1.0 | pass |
| sanguo | recall@5 | 1.0 | 1.0 | 1.0 | pass |
| sanguo | mrr@10 | 0.7 | 0.7 | 0.7 | pass |
| sanguo | avg_context_fact_coverage | 0.95 | 0.95 | 0.95 | pass |
| sanguo | citation_evidence_rate | 1.0 | 1.0 | 1.0 | pass |
| sanguo | avg_fact_coverage | 0.9 | 0.9 | 0.9 | pass |
| sanguo | answer_ok_rate | 0.8 | 0.8 | 0.8 | pass |

## 证据

- 记录：`docs/context/eval-record-xiyouji-10q.md`（RUN3 基线）/`docs/context/eval-record-xiyouji-10q-recheck2.md`（RUN5 最终代码）；`docs/context/eval-record-sanguo-10q-recheck4.md`；上游 #31 `docs/context/stages/corpus-onboarding/{gate.json,report.md}`；xiyouji baseline=RUN3 `data/eval/xiyouji-10q.json`、value=RUN5 `data/eval/xiyouji-10q-recheck2.json`；sanguo baseline=RUN0 `data/eval/sanguo-10q-control.json`、value=RUN5 `data/eval/sanguo-10q-recheck4.json`。
- `data/eval/*.json` 与 `data/run5-smoke.log` 均为 **本地留档，未入仓**（gitignored）；入仓证据 = 评测记录 + 本 report 与 gate.json。RUN3 fail 原档另存 `docs/context/stages/second-corpus/{gate-run3-fail.json,report-run3-fail.md}`（原值可查，未删改）。

## 残余/未覆盖

- xiyouji q05（主锚 rank5、事实 1/4、context 0.75）、q09（主锚未命中、ordered=false）、q10（主锚 rank8、ordered=false）；sanguo q06（事实 0/2、context 0.5，与 RUN0 同）、q10（同回目排序仍错，ordered=false）——保持遗留，未逐题修补。章节元数据（时间排序）未做、alias 缺组静默空表未修；RUN5 smoke 私轨关键词未核（未提供 --private-keywords；单测覆盖逻辑）；L2 富化未做；未重跑评测/未 re-seed；Tunnel/公网 demo/录屏归 #25+26，不宣称 demo 已公网；#28 未标已完成，待 review/人工验收。

- 成本：session:sess_1a485424-e7f2-4e37-a6d2-8fed6a8037d6/total:8.73M/请求:77/上下文峰值:~216.7K；workflow 子代理合计:5.13M（首跑 2.08M + 修订实跑 3.05M；实施 1.60M/复核 3.54M；机械修复未启用）。
