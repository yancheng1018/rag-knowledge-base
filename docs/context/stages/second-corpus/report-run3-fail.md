# second-corpus · RUN3 report

- 结论：**fail**（allOk=false）。xiyouji 10q 的 recall@5、MRR@10、answer_ok、avg_fact_coverage 未达门槛；公开 demo 最终 smoke 13/14 未达 14/14。本阶段未达验收门槛。
- 依据：RUN3 check JSON + data/run3-*.log；pytest/ruff 结果由 RUN3 记录提供，本收口子代理未重跑任何检查。
## 门禁
| 项 | 实测 | 门槛 | 结果 |
|---|---|---|---|
| recall@5 | 0.6 | 0.8 | ❌ |
| mrr@10 | 0.42928571428571427 | 0.6 | ❌ |
| answer_ok_rate | 0.3 | 0.7 | ❌ |
| avg_fact_coverage | 0.7833333333333333 | 0.8 | ❌ |
| smoke | RESULT: fail (13/14) | RESULT: pass (14/14) | ❌ |
| http_200 | 10/10 | 10/10 | ✅ |
| recall@10 | 0.9 | 0.9 | ✅ |
| avg_context_fact_coverage | 0.95 | 0.85 | ✅ |
| citation_evidence_rate | 1.0 | 0.9 | ✅ |
| verify_exit | 0 | 0 | ✅ |
| required_docs | xiyouji.txt,xiyouji.pdf | xiyouji.txt,xiyouji.pdf | ✅ |
| public_docs | 5 | 5 | ✅ |
| seed | RESULT: docs=5 seeded at http://127.0.0.1:8001 | RESULT: docs=5 seeded | ✅ |
| pytest / ruff check / ruff format | exit=0 / exit=0 / exit=0 | exit=0 | ✅ |

## 指标
- overall：recall@1/3/5/10=0.3/0.4/0.6/0.9；MRR@10=0.429；answer_ok=0.3；事实覆盖=0.783；上下文覆盖=0.95；引用证据=1.0。
- 分类：temporal 最弱（recall@5=0、recall@10=0.5、answer_ok=0）；alias answer_ok=0、事实 0.5；cross_chapter 上下文=事实=0.75；detail/confusable recall@5=0.5–1.0、answer_ok=0.5。
- 失败 7/10：01/03/04/07 事实缺失（generation）、05 事实缺失（context）、09 主锚未命中+有序不符（recall）、10 有序不符（generation）。

## 索引与文档
- collection=public_kb；points=5147（seed 日志 929+952+1035+1110+1121）；seed 前 reset 删除 3 个旧文档。
- 文档（check docs）：sanguo.txt 929/default、sanguo.pdf 952/default、sanguo-entity-cards.md 1035/default、xiyouji.txt 1110/xiyouji、xiyouji.pdf 1121/xiyouji；required_docs 校验通过。
- 证据：record docs/context/eval-record-xiyouji-10q.md；raw data/eval/xiyouji-10q.json；eval_set sha256 5a8c72bc237683855c578c31ec2f4d83960ad28fa2bf8c1480f8d454143a9adf。

## 首轮 smoke 与重试
- 首轮（data/run3-smoke.log）：answers-agent[default] 请求超时；search[xiyouji] HTTP 502、0 条；12/14 fail。
- 重启后（data/run3-smoke2.log）：search[xiyouji] 恢复 200，answers-agent[default] 仍 HTTP 502 answer 空；13/14 fail。最终以 smoke2 为准 → smoke 门禁仍 fail；派单称“smoke2 通过”与日志不符。

## 未覆盖
- 本阶段不做：实体卡 md/LLM 富化、全局繁简、q10 有序修复、sanguo 重抽、API 契约变更（stage.json out_of_scope）。
- 未核：人工双作品 demo 验收（plan.md 人工项）；本收口未重跑 seed/smoke/eval/pytest/ruff。
