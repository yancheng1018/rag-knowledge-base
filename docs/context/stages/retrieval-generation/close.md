# retrieval-generation · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 22af4f9703286dc04eb50c163090c60fcd94c234（`docs(archive): corpus-hygiene 收尾归档（80c8aec）`）
- git status 文件集 = M: corpus/{README,sanguo-entity-cards}.md、docs/context/{core-modules,current-work,dev-environment,roadmap}.md、src/app/api/{answers,search}.py、src/app/core/{agent,generation,query_expansion,retrieval,storage}.py、tests/{test_agent,test_answers_api,test_entity_cards,test_generation,test_query_expansion,test_retrieval,test_search_api,test_storage}.py；??: docs/context/eval-record-sanguo-10q-recheck2.md、docs/context/stages/retrieval-generation/（plan.md/plan.v2.md/stage.json/gate.json/report.md/handoff.md/handoff-detail.md/close.md（本清单））
- 状态行原文（审查前）= `> retrieval-generation：检索与生成优化（实施中，RUN2 完成、7 项门槛通过；q9 过、q10 已知上限；待 review）[2/2]`
- 状态行（本次回写后）= `> retrieval-generation：检索与生成优化（审查通过，待人工验收）[2/2]`
- report 成本行 = 「review 按会话 DB 修正」（plan v1/v2、RUN1、B′/A′、RUN2 + workflow 16 run 18.54M）
- 审查结论 = AI 自检全绿，无 fix.md；人工验收 1 项（复评答案/卡片/结论抽检）待用户

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 22af4f9…；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=「review 按会话 DB 修正」 | 任一不符即停 |
| 2 | commit 实施产物 | `git add corpus/README.md corpus/sanguo-entity-cards.md docs/context/core-modules.md docs/context/dev-environment.md docs/context/eval-record-sanguo-10q-recheck2.md docs/context/stages/retrieval-generation/plan.md docs/context/stages/retrieval-generation/plan.v2.md docs/context/stages/retrieval-generation/stage.json docs/context/stages/retrieval-generation/gate.json docs/context/stages/retrieval-generation/handoff.md docs/context/stages/retrieval-generation/handoff-detail.md src/app/api/answers.py src/app/api/search.py src/app/core/agent.py src/app/core/generation.py src/app/core/query_expansion.py src/app/core/retrieval.py src/app/core/storage.py tests/test_agent.py tests/test_answers_api.py tests/test_entity_cards.py tests/test_generation.py tests/test_query_expansion.py tests/test_retrieval.py tests/test_search_api.py tests/test_storage.py`；`git commit -m "feat(retrieval-generation): #29 检索与生成优化 + 知识卡定向修正" -m "枚举子查询（末冒号 2–4 项、逐项别名展开、精确去重）+ 多 variant 扁平 2N RRF；generation/agent 去「第N块」+ 列举/排序规则 + temperature=0；answer top_k=5；知识卡 6 处 + B′ 4 处（劉備/曹丕/諸葛亮/赤壁）；复评 10/10 200，7 项门槛通过（answer_ok .8/fact .9/citation 1.0/recall@5 1.0/recall@10 1.0/MRR .7/context .95）；q5 recall@10 恢复、q9 通过、q10 已知上限、q6 范围外；D10-D12 见 plan.v2"` | 阶段实施产物；D1-D12 |
| 3 | commit 审查回写 | `git add docs/context/current-work.md docs/context/roadmap.md docs/context/stages/retrieval-generation/report.md docs/context/stages/retrieval-generation/plan.v2.md docs/context/stages/retrieval-generation/close.md`；`git commit -m "docs(retrieval-generation): 审查通过 + 成本按会话 DB 修正/状态回写（close）" -m "report 成本按会话 DB 修正（plan v1/v2、RUN1、B′/A′、RUN2 + workflow 16 run 18.54M）；补 D10-D12 裁决记录与基线逐项 diff；状态行/roadmap 回写审查通过待验收；close 列 commit/push/归档清单；无 fix.md"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · retrieval-generation 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/retrieval-generation/close.md`；roadmap #29 状态→`已完成（<验收日期>）`；current-work 状态行→`> retrieval-generation：检索与生成优化（已完成并验收通过，<验收日期>）[2/2]`；收尾待办→`> 无`；v0.9.1 目标集 2/2 终态，版本收口按 roadmap 拍板 `uv version --bump`（0.9.1，patch；是否 tag 由用户定）并激活 v0.10.0，由 /finalize 执行 | 用户验收通过；#29 功能线完成 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档/版本 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 自动可验部分（已划掉）：复评 7 项门槛/gate.json、`--verify`、pytest 466 passed、ruff 双绿、validator 1024/184/0、6 处卡片回归、q5 recall@10、q9 ordered、citation 10/10——本会话实跑/复核通过。
- 待用户：复评答案/卡片/结论抽检（plan.v2 人工验收表）。AI 为何做不了=答案忠实度、卡片可读性、q9/q10 结论接受属主观/需拍板。现场=`docs/context/eval-record-sanguo-10q-recheck2.md` + `corpus/sanguo-entity-cards.md`。步骤：1 读指标与 10 题答案/引用；2 抽读 6 处修改卡与 B′ 4 处卡；3 读 q9/q10 结论；4 宣告是否接受（含 q10 已知上限）。判定=答案无明显编造/串人、卡片可读、q9 通过且你接受 q10 不宣称通过；指标达门槛、q5 recall@10 恢复、citation 10/10 已自动验证/划掉。耗时≤10min。

## 证据摘要（review）
- review_session:sess_f4beb338-0982-4499-9ed1-1fb408392906｜total≈6.39M/请求=57｜上下文峰值≈180.0K（截至 close 写入）；review 档=max，effort 未核。
- 门禁复核（本会话实跑）：pytest 466 passed/12 deselected；ruff check+format 双绿；validator cards=1024 aliases=184 issues=0；`run_eval.py --verify` 通过（hash/10 题/指标齐全）；gate 7 项门槛与 report 一致。
- 代理/模型：plan v2 3 个只读取证子代理（事实收集）；RUN1 workflow `dwfrun-1fe77d7b…` 10 子代理/18 steps/10.27M，脚本 `.zcode/workflow-drafts/retrieval-generation-RUN1-实施.dwf.ts`；B′/A′/temp0 workflows 脚本存档；RUN2 主会话（D12）+ 4 个只读取证子代理（60 req/2.54M，无写项目文件）；逐 agent `model()`=LOW/HIGH/MAX，与 model-tiers 一致；无 models.json。
- 裁决：D10（B′ parser/4 卡）、D11（A′ prompt/temp0/q10 观察项）、D12（RUN2 修订/主会话）由 review 追加至 plan.v2 决策表；report 裁决行引用。
- 未核/低危：plan/RUN2/review 的 effort 未核；RUN2 子代理完整 prompt 未核；私轨零触碰未从 DB 直接核验；B′ 4 卡无单测回归、temperature=0 硬编码已列遗留。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：retrieval-generation（#29）检索与生成优化：枚举子查询多查询 + 扁平 2N RRF、提示词去块号/排序规则、temperature=0、6+4 处知识卡修正；复评 10/10 HTTP 200，7 项门槛通过（answer_ok .8/fact .9/citation 1.0/recall@5 1.0/recall@10 1.0/MRR .7/context .95）；q5 recall@10 恢复、q9 通过、q10 仍错列已知上限、q6 范围外失败。
- 留下的契约与文件：检索多 variant 接口与 storage multi 方法；generation/agent 去块号+排序规则+temp0；卡数据与 README；report=`docs/context/stages/retrieval-generation/report.md`；commit=`<feat-commit-sha>`（review/close=`<review-commit-sha>`）。
- 验收情况：AI 自检=466 passed + ruff 双绿 + validator 0 + gate 7 项 + verify；人工验收=复评答案/卡片/结论抽检（<验收日期> 用户宣告）；成本=plan v1/v2 13.89M + RUN1 25.73M + B′/A′ 34.69M + RUN2 9.53M + workflow 18.54M（review 另计 6.39M）；裁决 ID=D1-D12（D10-D12 review 追加）。
