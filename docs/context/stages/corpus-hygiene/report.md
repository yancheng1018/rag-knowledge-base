# corpus-hygiene · report（RUN1+RUN2；review 按会话 DB 修正）

## 结论
- RUN2 阻塞：复评未达门槛（不扩 #29、不降门槛）：after recall@5=0.7 recall@10=0.8 mrr@10=0.5 coverage=0.8
- 用户 2026-12-10 裁决 D14=A：接受当前改进，#30 部分达成收尾；四项门槛 + q5 不回退转 #29。
- RUN1 已完成：抽取/检索/评测实现；review 复跑 414 passed（原 gate 413；review 补真实 alias 表用例）+ ruff 双绿。

## 门禁
- preflight：pass（就绪；docs=sanguo.txt,sanguo.pdf,sanguo-entity-cards.md）
- unit：pass（414 passed, 12 deselected in 2.81s；ruff 双绿；review 复跑）
- extract：pass（RESULT: sections ok=120/120 cards(person,place,event)=511,278,234 aliases=183 conflicts=0 replaced=9 retained=1014 elapsed=1003.515s）
- validate：pass（RESULT: cards=1023 aliases=184 issues=0；review 补 鳳雛 后）
- ab：pass（AB recall5=0.700 recall10=0.800 mrr10=0.483 recall5_top10=0.600 http_ok=20/20）
- seed：pass（重灌完成并切回只读；docs=sanguo.txt,sanguo.pdf,sanguo-entity-cards.md）
- recheck：pass（[eval] 完成 10 题；recall@5=0.700 mrr@10=0.500 answer_ok=0.500；记录 docs/context/eval-record-sanguo-10q-recheck.md，原始 JSON data/eval/sanguo-10q-recheck.json）
- verify：pass（通过）
- thresholds：FAIL（after recall@5=0.7 recall@10=0.8 mrr@10=0.5 coverage=0.8；before recall@5=0.6 recall@10=0.8 mrr@10=0.475 coverage=0.75）
- recheck-appendix：pass（已追加且 --verify 通过）

## 数据运行
- 重抽：RESULT: sections ok=120/120 cards(person,place,event)=511,278,234 aliases=183 conflicts=0 replaced=9 retained=1014 elapsed=1003.515s
- validator：RESULT: cards=1023 aliases=184 issues=0（review 补 鳳雛 后）
- A/B：AB recall5=0.700 recall10=0.800 mrr10=0.483 recall5_top10=0.600 http_ok=20/20（baseline recall@5=0.6 / recall@10=0.8 / MRR@10=0.475）
- 复评：after recall@5=0.7 recall@10=0.8 mrr@10=0.5 coverage=0.8；before recall@5=0.6 recall@10=0.8 mrr@10=0.475 coverage=0.75
- 失败层：before=[null,null,"generation",null,"context","recall","recall",null,"context","generation"]；after=[null,null,null,null,"recall","context","recall",null,"context","generation"]

## 模型与成本
- 项目无 models.json；RUN1 实际耗用 agent 低档=deepseek-v4.1-flash$low（脚本另定义 high 升级修复员，未触发）；RUN2 全部 agent 低档=deepseek-v4.1-flash$low。
- session:sess_b17577f9-4497-414a-a295-de61ac27cfbf（RUN1）｜total 9,175,030/66 请求｜上下文峰值 205.9K；session:sess_20b82dbc-e5ec-4f70-8afe-6d94ac67c361（RUN2）｜total 15,405,094/97 请求｜上下文峰值 264.5K。
- workflow 子代理：RUN1 7 个活跃合计 9,671,196（升级/终审未触发）；RUN2 三次尝试合计 2,065,436，终跑 dwfrun-3438298f-67e1-42cc-91fc-745ffdcb5991=1,061,790。

## 裁决记录
- D1–D13：plan.v2 决策表（2026-12-09 拍板）；RUN1 4 个语义疑问按 D1/D2/D6/D7 落点；RUN1 workflow 报 blocked 后补 report/handoff。
- D14：用户 2026-12-10 裁决=A（接受当前改进，#30 部分达成收尾；四项门槛 + q5 不回退转 #29；不降门槛、不扩 #29）。
- review 修正：alias 表补「鳳雛」→「龐統」（183→184）；报告成本/计数；gate/handoff session；stage.json plan→plan.v2；alias_conflicts 在 alias-table 模式固定 []，跨卡冲突以 validator 0 为准。

## 未覆盖
- 人工验收：用户 D14=A 接受部分达成；alias 表 review 补 鳳雛；答案/target 卡主观抽检未单列。
- Qdrant RO key 隔离未核（本机无 key，loopback 无鉴权运行）；integration pytest 未跑。
