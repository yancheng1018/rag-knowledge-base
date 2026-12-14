> 2026-12-14 更新：按 plan.v2 收口（v3 L1 floor 基线验收）；HEAD 6bce99d（收口文档未 commit）；RUN3 fail 已改判，勿按旧门槛。
# second-corpus · handoff

状态：RUN1/RUN2 完成；RUN3 实跑未达门槛（gate result=fail），`gate.json`/`report.md` 已生成；工作区未 commit；公开 app/Qdrant 已停、临时 key 已删。当前止于「待裁决修复」，未做任何调参/改题。
- 2026-12-12 #31 RUN2 fail：用户裁决止损回退修复 1、保留 2/3；#28 继续暂停待 #31 收口；#32 v0.11.0 质量根因治理另立项（roadmap），不与 #28 混合。

## 已裁决（勿重复问）
- #28 范围：西游 txt/pdf + 手维护别名 + 10q + 公开 demo；实体卡/LLM 富化拆出，不做。
- 别名：平表为源，`corpus/aliases.json` 分组 default=sanguo / xiyouji；config 默认切分组文件。
- seed 5 文件：sanguo.txt/pdf/entity-cards + xiyouji.txt/pdf；xiyouji 不产实体卡。
- RUN3 执行方式：长命令（seed/eval）独立跑 + 工作流收口；不 amend 旧 run。
- RUN3 失败后按 plan 停报：未改题、未放宽断言、未调模型/参数。

## RUN3 证据
- 未达：recall@5=0.6<0.8、MRR@10=0.429<0.6、answer_ok=0.3<0.7、avg_fact=0.783<0.8；smoke 13/14（`answers-agent[default]` 502）。
- 达标：recall@10=0.9、context=0.95、citation=1.0、HTTP 10/10、verify=0、pytest/ruff 绿。
- 注意：RUN3 workflow 返回的 verified 有「smoke2 14/14」自报错误；以 `gate.json`/`report.md`/日志的 13/14 为准。

## 已裁决（2026-12-11）
- 已开 #31 corpus-onboarding（插入修复）：诊断归因 → L1/L2 分级验收候选 → 通用修复 → 双集回归；西游不精修。基线 commit 0173439；详见 ../corpus-onboarding/plan.md。
- 产物：`plan.md`、`stage.json`、`gate.json`、`report.md`、`docs/context/eval-record-xiyouji-10q.md`、`data/eval/xiyouji-10q.json`、`data/run3-*.log`。
- 运行 ID：RUN1 `dwfrun-07f42e75`；RUN1 补丁+RUN2 `dwfrun-e2282f3a`；RUN3 收口 `dwfrun-35d59225`（session `sess_97511849-9a2a-4f96-8692-916feddc7964`）。
