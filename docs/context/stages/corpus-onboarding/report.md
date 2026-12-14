# corpus-onboarding · RUN5 report（review 按会话 DB 修正）

- 结论：**pass**（allOk=true）。L1 floor 达成：xiyouji 8 项（含 http）全部达标（千分位舍入后等于/高于门槛），sanguo 7 项指标（另 http 10/10）逐项等于 RUN0 控制、未低于；L2 富化目标未达（MRR 0.429<0.6、answer_ok 0.3<0.7、R@5 0.6<0.8，仅目标注记，不作验收门）。#31 可进人工验收。
- 依据：最终轮确定性 check JSON（本收口直接消费，未重算）+ data/eval/{xiyouji-10q-recheck2,sanguo-10q-recheck4,sanguo-10q-control,run5-preflight}.json、data/run5-smoke.log；pytest/ruff/verify 退出码由 RUN5 执行记录提供，本收口未重跑。
## 门禁
| 项 | xiyouji 门槛→实测 | sanguo 门槛(RUN0)→实测 |
|---|---|---|
| http 200 | 10/10→10/10 ✅ | 10/10→10/10 ✅ |
| recall@10 | ≥0.9→0.9 ✅ | ≥1.0→1.0 ✅ |
| recall@5 | ≥0.6→0.6 ✅ | ≥1.0→1.0 ✅ |
| MRR@10 | ≥0.429→0.429（原值 0.429286，千分位舍入）✅ | ≥0.7→0.7 ✅ |
| avg_context_fact_coverage | ≥0.95→0.95 ✅ | ≥0.95→0.95 ✅ |
| citation_evidence_rate | ≥1.0→1.0 ✅ | ≥1.0→1.0 ✅ |
| avg_fact_coverage | ≥0.783→0.792（原值 0.791667，千分位舍入）✅ | ≥0.9→0.9 ✅ |
| answer_ok_rate | ≥0.3→0.3 ✅ | ≥0.8→0.8 ✅ |
- 元门禁：pytest/ruff check/ruff format/verify_xiyouji/verify_sanguo 均 exit=0；eval_set sha match；required_docs 两组 ok；public_docs 5/5；points 5147/5147；health=ok（按 status 判定）。
## 指标要点
- xiyouji overall：R@1/3/5/10=0.3/0.4/0.6/0.9；MRR 0.429；answer_ok 0.3；fact 0.792；context 0.95；citation 1.0。
- xiyouji 分类（R@5/MRR/answer_ok/fact/context）：alias 0.5/0.563/0/0.667/1.0；confusable 0.5/0.571/0.5/0.833/1.0；cross_chapter 1.0/0.2/0.5/0.625/0.75；detail 1.0/0.75/0.5/0.833/1.0；temporal 0/0.063/0/1.0/1.0。
- 两轮（修复 3 回退前→后）：xiyouji fact 0.758→0.792 为唯一 floor 差异，其余 L1 指标两轮相同；sanguo 两轮均与 RUN0 同值；smoke 13/14→14/14；耗时 xiyouji 689s→247s、sanguo 288s→226s。
- sanguo overall（RUN5/RUN0）：R@1 0.5/0.5；R@3 0.8/0.8；R@5 1.0/1.0；R@10 1.0/1.0；MRR 0.7/0.7；answer_ok 0.8/0.8；fact 0.9/0.9；context 0.95/0.95；citation 1.0/1.0——逐项不低于 RUN0（逐题也一致）。
## 索引与文档
- collection=public_kb；5 文档/5147 points（preflight 与 check 一致）：xiyouji.pdf 1121、xiyouji.txt 1110、sanguo-entity-cards.md 1035、sanguo.pdf 952、sanguo.txt 929；corpus 标签 xiyouji×2、default×3；本次未 re-seed。
## smoke（独立 demo 检查，不阻塞 L1）
- data/run5-smoke.log：RESULT: pass (14/14)；health/documents/search/answers-rag/answers-agent/write-403/delete-403/closed 全部 PASS，无 502。
## 残余与未覆盖
- xiyouji q05：主锚 rank5、facts 1/4、context 0.75（失败层 context）；q09：主锚未命中且 ordered=false（失败层 recall）；q10：主锚 rank8、ordered=false（失败层 generation）——时间序无章节元数据，另立阶段。
- sanguo q06 事实 0/2、context 0.5（失败层 context）；q10 ordered=false（失败层 generation）——与 RUN0 相同的既有残余。
- alias 缺组静默空表：显式 corpus 缺组返回 {} 不告警（query_expansion.py:158-166）；本次 xiyouji 组存在未触发。两条 low 复核遗留已随修复 1 回退作废。
- 未覆盖：L2 富化实测（实体卡/别名补强未做）；本收口未重跑 pytest/ruff/verify/评测。
## 证据
- 记录：docs/context/eval-record-xiyouji-10q-recheck2.md、docs/context/eval-record-sanguo-10q-recheck4.md；raw：data/eval/xiyouji-10q-recheck2.json、data/eval/sanguo-10q-recheck4.json、data/eval/sanguo-10q-control.json；首轮 raw：data/eval/xiyouji-10q-recheck2-attempt1.json、data/eval/sanguo-10q-recheck4-attempt1.json；preflight data/eval/run5-preflight.json；smoke data/run5-smoke.log；RUN2 fail 留档 stages/corpus-onboarding/{gate-run2-fail.json,report-run2-fail.md}。
- eval_set sha256：xiyouji 5a8c72bc…a9adf；sanguo/control 52960c01…9b2e（sha256sum 与 raw 一致，check 判 match）。

- session:sess_d12d6e19-14e0-404f-af2f-237baac61cde/total:8.69M/请求:66/上下文峰值:~203.0K（review 按会话 DB；收口快照 6.98M/58）；workflow 子代理合计:7.81M（RUN4 1.59M+RUN5 6.22M）
