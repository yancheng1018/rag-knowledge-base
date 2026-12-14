# second-corpus · plan v2（#28 收口：按 #31 v3 L1 floor 基线验收）

plan_session:sess_1a485424-e7f2-4e37-a6d2-8fed6a8037d6

## 背景与前提
- RUN3（commit 0173439）按旧门槛 fail：R@5 0.6<0.8、MRR 0.429<0.6、answer_ok 0.3<0.7、fact 0.783<0.8、smoke 13/14；旧门槛已随 #31 v3 契约（2026-12-12 用户裁决）作废。
- #31 已完成并验收（2026-12-14，HEAD 6bce99d，工作区 clean）：xiyouji 基线逐项等于 v3 L1 floor；RUN5 最终代码复评同值（fact 0.792≥0.783）、sanguo 逐项=RUN0、smoke 14/14。
- 收口口径=基线验收（v3 L1 floor 达成），不宣称 L2；零代码、不重跑评测、不 re-seed、不改评测集。

## 目标
#28 按 v3 L1 floor 收口：留档 RUN3 fail → 跑文档级门禁 → 用 RUN3 基线 + RUN5 复评证据重写 gate/report → 三处回写 → review → 人工验收 → finalize。

## 范围
- 留档：先 `cp` 再 `cmp` 校验字节一致：`gate.json`→`gate-run3-fail.json`、`report.md`→`report-run3-fail.md`；RUN3 基线另有 tracked 记录 `docs/context/eval-record-xiyouji-10q.md`（不改）。
- 新 gate.json：结构沿用 #31 RUN5；行字段 `layer/name/value/threshold/pass`，xiyouji/sanguo 行另带 `baseline`；run=RUN4；result 按 floor 判定；smoke 只列 RUN5 14/14 一行（`blocking=false`，source=RUN5），RUN3 13/14 只入 notes。
- 证据映射（不新跑）：xiyouji `value`=recheck2 raw、`baseline`=gate-run3-fail 原值；sanguo `value`=recheck4 raw、`baseline`=RUN0 control raw；数值一律从 JSON 取、不手抄，floor 以 project-spec L1 表为准；demo=`data/run5-smoke.log`；上游=`stages/corpus-onboarding/{gate.json,report.md}`。
- 证据性质：`data/eval/*.json`、`data/run5-smoke.log` 在 `data/` 本地留档（gitignored，未入仓），gate/report 逐条标注；入仓证据=records + gate/report。
- 新 report.md：时间线（RUN3 2026-12-11 基线 / RUN5 2026-12-14 最终代码）；结论=基线验收 pass；判定以 RUN5 最终代码为准、RUN3 为历史基线；旧门槛作废依据；L2 未达仅目标注记；残余保持遗留；快照性质（不随后续重跑更新）；成本一行。
- 回写：project-spec「验收标准」只补一条「西游记 10q 基线验收按 v3 L1 floor（2026-12-14；记录=eval-record-xiyouji-10q.md/recheck2，gate=stages/second-corpus/{gate,report}；L2 未达不宣称）」，不动 L1/L2 表；current-work 状态行改「实施中」、背景/交接（原 RUN3 证据路径改为 {gate-run3-fail.json,report-run3-fail.md}）；roadmap #28 只追加收口要点（状态保持进行中，终态/归档留 finalize）；handoff 顶部追加「2026-12-14：按 plan.v2 收口；HEAD 6bce99d（收口文档未 commit）；RUN3 fail 已改判，勿按旧门槛」（不改 RUN1–3 历史）；已存在条目只校正不重复追加。
- 禁改（RUN4 写域外）：src/tests/corpus/scripts、既有 eval-record-*、#31 任何档、plan.v2/stage.json（发现矛盾停报，不自行改）。
- 不做：重跑评测/seed、改题/阈值、L2 富化、实体卡、Tunnel/录屏（归 #25+26）、API/模型变更。

## 不变量
- 评测集/题面/hash 不变；不 re-seed（public_kb 5 文档/5147 points）；7 路由/schema、corpus 过滤、read_only、私轨、密钥边界不变。
- 不宣称 L2；不逐题修补；不放宽断言/不跳测试；RUN3 fail 证据不删除，原档由 `*-run3-fail.*` 保留。
- gate 为 2026-12-14 快照，不冒充后续基线；后续复评另立记录。

## 验收
- 门禁顺序：留档（cmp=0）→ pytest/ruff 绿 → 写 gate → 写 report → 回写；diff 仅 docs/context/**。
- xiyouji 8 项（RUN5）逐项≥floor、RUN3 baseline 8 项≥floor；sanguo 7 项=RUN0；两组 sha match；证据路径存在且标注入仓状态。
- 新 gate result=pass；report 与 gate 一致（只消费 gate）；RUN3 fail 档原值可查。
- 三处回写口径一致：v3 floor、不宣称 L2、顺序 #28→#25+26→1.0.0→#32。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 验收判据改判为 #31 v3 L1 floor（xiyouji 8 项 + sanguo 7 项非回归）；RUN3 旧门槛作废 | 用户明示（2026-12-14 已定） |
| D2 | 不新跑评测/不 re-seed/不改评测集；gate 判定值取 RUN5 最终代码、RUN3 记 baseline | 用户明示；最终代码=交付态 |
| D3 | RUN3 fail gate/report 另存 `*-run3-fail.*` 后覆盖，cmp 校验 | 用户明示；沿用 #31 RUN2 先例 |
| D4 | demo 就绪=RUN5 smoke 14/14，独立、不阻塞 L1；Tunnel/录屏归 #25+26 | 用户明示；v3 契约 |
| D5 | 人工验收仅「基线验收/收口确认」一项（≤5min） | 用户明示 |
| D6 | 执行方式=工作流（implement→check→repair→report；repair 限机械、涉语义停报） | 用户明示（2026-12-14「用工作流跑吧」）；写域与门禁不变 |
| D7 | pytest/ruff 由 RUN4 实跑一次作 meta 门禁；失败复跑一次仍败停报，不改代码 | 我的默认：HEAD 绿需本阶段自证；零代码 RUN 不修代码 |
| D8 | L2/残余（q05/q09/q10、sanguo q06/q10、章节元数据、alias 缺组）保持遗留，不吸收 | 用户明示残留保持遗留 |
| D9 | handoff 只追加一行更新（未 commit/#31 待验收按 git 修正），不改 RUN1–3 历史；corpus-enrichment 遗留原文保留（1.0.0 前不立项） | 我的默认：旧状态与 git 矛盾会误导冷启动；遗留不扩范围 |
| D10 | roadmap #28 保持「进行中」至 finalize；验收后由 finalize 改「已完成(2026-12-14)」并归档；bump/tag 留 1.0.0 | 我的默认：承 roadmap 收口判据 |

## 执行卡
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN4 | low | 工作流（implement→check→repair→report；docs-only） | `docs/context/stages/second-corpus/{gate-run3-fail.json,report-run3-fail.md,gate.json,report.md,handoff.md}`；`docs/context/{project-spec,current-work,roadmap}.md` | 40%/6 |

- 门禁失败：文档类机械修复；floor 不达/口径矛盾→停报（不调阈值、不改题）；pytest/ruff/校验失败复跑一次仍败→停报，不改代码。
- 单一门禁 owner=RUN4 gate.json；report 只消费；gate/report 记 `$ZCODE_SESSION_ID`；RUN 收尾 report 记成本一行（无 DB 记未核，review 修正）。
- 不 commit；review 出 close.md（commit 清单含本轮规划文档），用户宣告验收后 finalize 才 commit+push。

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 留档一致 | cmp gate/report 与 `*-run3-fail.*` → exit=0；原 RUN3 值可查 | stages/second-corpus/*-run3-fail.* |
| xiyouji floor | RUN5 8 项 vs v3 floor；RUN3 baseline 8 项 vs floor → 逐项 ≥（千分位舍入） | stages/second-corpus/gate.json |
| sanguo 非回归 | recheck4 vs control RUN0 → 7 项逐项相等 | 同上 |
| 证据可追溯 | 两组 sha 不变；record/raw/smoke 存在；data/ 证据标注未入仓 | 同上 |
| 零代码 | `git status --porcelain -- src tests corpus scripts` 空；diff 仅 docs/context | 同上 |
| demo 记录 | run5-smoke.log 含 `RESULT: pass (14/14)`；gate 标 blocking=false | 同上 |
| 文档一致 | project-spec/current-work/roadmap 三处 floor/不宣称 L2/顺序一致 | 三个文档 |

## 运行测试
- `uv run pytest -m "not integration" -q`；`uv run ruff check . && uv run ruff format --check .`
- `cmp -s gate.json gate-run3-fail.json && cmp -s report.md report-run3-fail.md`（覆盖前，须 exit=0）
- sha256 对照 `stages/corpus-onboarding/gate.json` evidence 的完整值（不手抄截断）；`rg "RESULT: pass \(14/14\)" data/run5-smoke.log`
- `git status --porcelain -- src tests corpus scripts`（须空）；`git diff --stat`（变更仅 docs/context）
- 退出码非 0：只报失败用例/断言差异/最后 20 行，不静默跳过。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 基线验收/收口确认 | 验收口径需用户宣告 | stages/second-corpus/{gate.json,report.md}、project-spec L1/L2 | 审阅 floor 逐项与「不宣称 L2」口径 | 确认基线验收通过 | ≤5min |
