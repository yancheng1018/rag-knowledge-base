# corpus-onboarding · RUN2 report

- 结论：**fail**（allOk=false）。xiyouji L1 未达标：http 10/10 与 citation 1.0 通过，其余 6 项（R@10 0.5、R@5 0.5、MRR 0.325、context 0.8、fact 0.733、answer_ok 0.3）低于门槛；其中 R@10（RUN3 基线 0.9）、context（基线 0.95）为已通过项回退。sanguo 对 RUN0 控制回退 2 项（MRR 0.667<0.7、answer_ok 0.7<0.8），不满足「逐项不低于 RUN0」。L1/L2 均不宣称达成。
- 依据：确定性 check JSON（本收口直接消费，未重算）+ data/eval/{xiyouji-10q-recheck,sanguo-10q-recheck3,sanguo-10q-control,run2-preflight}.json、data/run2-smoke.log；pytest/ruff/verify 退出码由 RUN2 执行记录提供，本收口未重跑。
## 门禁
| 项 | xiyouji 门槛→实测 | sanguo RUN0→实测 |
|---|---|---|
| http 200 | 10/10→10/10 ✅ | 10/10→10/10 ✅ |
| recall@10 | ≥0.9→0.5 ❌ | 1.0→1.0 ✅ |
| recall@5 | ≥0.7→0.5 ❌ | 1.0→1.0 ✅ |
| MRR@10 | ≥0.429→0.325 ❌ | 0.7→0.667 ❌ |
| avg_context_fact_coverage | ≥0.95→0.8 ❌ | 0.95→1.0 ✅ |
| citation_evidence_rate | ≥1.0→1.0 ✅ | 1.0→1.0 ✅ |
| avg_fact_coverage | ≥0.8→0.733 ❌ | 0.9→0.917 ✅ |
| answer_ok_rate | ≥0.6→0.3 ❌ | 0.8→0.7 ❌ |
- 静态/元门禁：pytest、ruff check、ruff format、verify_xiyouji、verify_sanguo 均 exit=0；required_docs 两组 ok；public_docs 5/5；points 5147/5147。health 门禁在 check JSON 为 pass=false（value 是 dict 字符串 "{'status': 'ok'}" 对 "ok"），preflight 实测 /health={"status":"ok"}，未改判。
## 指标要点
- xiyouji overall：R@1/3/5/10=0.2/0.4/0.5/0.5；MRR 0.325；answer_ok 0.3；fact 0.733；context 0.8；citation 1.0。
- xiyouji 分类（R@5/MRR/answer_ok/fact/context）：alias 0.5/0.5/0/0.5/0.833；confusable 1.0/0.625/0.5/0.833/1.0；cross_chapter 0.5/0.25/0.5/0.5/0.5；detail 0.5/0.25/0.5/0.833/0.667；temporal 0/0/0/1.0/1.0。
- sanguo overall（RUN2/RUN0）：R@1 0.4/0.5；R@3 1.0/0.8；R@5 1.0/1.0；R@10 1.0/1.0；MRR 0.667/0.7；answer_ok 0.7/0.8；fact 0.917/0.9；context 1.0/0.95；citation 1.0/1.0。q05 answer_ok ok→fail（fact 1.0→0.667）、q01/03/04/08 名次下移拉低 MRR；q06 fact 0→0.5、q10 名次 4→2 为改善但仍非 ok。
## 索引与文档
- collection=public_kb；5 文档/5147 points（preflight 与 check 一致）：xiyouji.pdf 1121、xiyouji.txt 1110、sanguo-entity-cards.md 1035、sanguo.pdf 952、sanguo.txt 929；corpus 标签 xiyouji×2、default×3；未 re-seed。
## smoke（独立 demo 检查，不阻塞 L1）
- data/run2-smoke.log：RESULT: pass (14/14)，exit=0 elapsed=116s；agent 类用例 HTTP 200，无 502。
## 残余与未覆盖
- q05：主锚未命中、facts 0/4；q09/q10：主锚未命中且 ordered=false（facts 均 1.0）——时间序无章节元数据，另立阶段。
- alias 缺组静默空表：显式 corpus 缺组返回 {} 不告警（query_expansion.py:199-204）；本次 xiyouji 组存在未触发。
- low 复核遗留：tests q02 精确断言未覆盖生产分组文件键序；次命中首现序无独立回归用例。
- 未覆盖：L2 富化实测（实体卡/别名补强，未做）；本收口未重跑 pytest/ruff/verify/评测。
## 证据
- 记录：docs/context/eval-record-xiyouji-10q-recheck.md、docs/context/eval-record-sanguo-10q-recheck3.md；raw：data/eval/xiyouji-10q-recheck.json、data/eval/sanguo-10q-recheck3.json、data/eval/sanguo-10q-control.json。
- eval_set sha256：xiyouji 5a8c72bc…a9adf；sanguo/control 52960c01…9b2e（取自各自 raw，check 判 match）。

- session:sess_b9d05ec3-5a67-4e93-b229-633aa533747b/total:6.16M/请求:57/上下文峰值:~181.1K（截至 RUN2 编排时）
