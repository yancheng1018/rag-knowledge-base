# 评测真值表 · 2026-12-14（只读复核）

- 目的：用 RUN2 raw 重算「事实是否进 top10 / 引用 / 答案」，校正 `failure_layer` 主锚先行造成的误判；为 v0.11.0 #32 提供证据。
- 依据：`data/eval/xiyouji-10q-recheck.json`、`data/eval/sanguo-10q-recheck3.json`、`corpus/eval/*.json`；`scripts/eval_metrics.py` 的 `fact_groups_status`。
- 口径：top10 事实覆盖=expected_facts 组在 search hits 前 10 的覆盖；引用覆盖=`context_fact_coverage`；答案覆盖=`fact_coverage`；现分层=`scores.failure_layer`；真实问题=人工复核。
- 未起服务、未改评测集/索引/代码；xiyouji q02/q08 通过，sanguo 全部题 top10 事实覆盖=1.0。
- 基线提示：本表基于 RUN2 代码；#31 RUN4 回退后需用新 raw 重跑，数字可能变化；方向结论（failure_layer/answer_top_k）待复核。

| 题 | 主锚 | top10 事实覆盖 | 引用覆盖 | 答案覆盖 | 现分层 | 真实问题 |
|---|---|---|---|---|---|---|
| q01 | 未中 | 0.667 | 0.333 | 0.667 | recall | 检索/接地不足；“觔斗雲”题面没问，额外假阴性 |
| q03 | 1 | 1.000 | 1.000 | 0.667 | generation | 纯度量假阴性：“野猪模样”≠“母猪胎” |
| q04 | 未中 | 1.000 | 0.667 | 0.333 | recall | top5 截断：“八百”在 rank6 |
| q05 | 未中 | 0.750 | 0.250 | 0.000 | recall | 硬检索缺口：“假扇”不在 top10 |
| q06 | 2 | 0.750 | 0.750 | 1.000 | context | answer_ok 过但“善財童子”不在 top10，未接地通过 |
| q07 | 4 | 1.000 | 1.000 | 0.667 | generation | 真生成漏项：“披香殿”没写 |
| q09 | 未中 | 1.000 | 1.000 | 1.000 | recall | context 已全覆盖，真失败是排序 |
| q10 | 未中 | 1.000 | 1.000 | 1.000 | recall | context 已全覆盖，真失败是排序 |

## 结论

- q04/q01/q09 的事实块在 top10，但 `/api/answers` 只送 `answer_top_k=5` 进生成；`answer_top_k` 是比 query 改写更直接的杠杆。
- q09/q10 被 `failure_layer` 标成 `recall`，但 `context_fact_coverage=1.0`、`ordered_ok=false`；真实失败在排序/生成，阶段按 recall 修检索会打偏。
- q03 是纯度量假阴性；q01 的“觔斗雲”不是题面要求；q06 说明 `answer_ok` 不保证引用接地（grounded 应作为诊断位）。
- q05 是单题硬检索缺口，q07 是生成漏项；这两类不应用全局 query 改动或 prompt 硬追，留给 L2/模型 A/B。
- 20 题 top5 近重对=0（0.8 阈值），单格式 A/B 无依据；top10 事实覆盖大多 1.0，默认繁简/别名 query 改动也无依据。
- 决策含义：v0.11.0 首跑只做真值表+归因修正+`answer_top_k` A/B；模型 A/B 纳入；L1 旧 10q/hash 仍是 #31/#28 的门。
