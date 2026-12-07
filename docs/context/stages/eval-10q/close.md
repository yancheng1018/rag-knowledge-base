# eval-10q · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 65d077bcedd53bd0c9005f6bfc86e881b30b5a9a（`docs(archive): corpus-grouping 收尾归档（fb2b41d）`）
- git status 文件集 = M: corpus/README.md、docs/context/{current-work,dev-environment,project-spec,roadmap}.md；??: corpus/eval/sanguo-10q.json、docs/context/eval-record-sanguo-10q.md、docs/context/stages/eval-10q/（plan.md/stage.json/gate.json/report.md/close.md）（本清单）、scripts/{eval_metrics,run_eval}.py、tests/{test_eval_metrics,test_eval_set}.py
- 状态行原文（审查前）= `> eval-10q：10 问评测集（实施中）[3/3]`
- 状态行（本次回写后）= `> eval-10q：10 问评测集（审查通过，待人工验收）[3/3]`
- report 成本行 = 「review 按会话 DB 修正」（实施会话 86 请求/11.89M/上下文峰值≈266.4K；workflow 子代理合计 5,393,051）
- 审查结论 = AI 自检全绿，无 fix.md；人工验收 1 项（评测记录质量复核）待用户

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 65d077b…；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=「review 按会话 DB 修正」 | 任一不符即停 |
| 2 | commit 实施产物 | `git add corpus/README.md corpus/eval/sanguo-10q.json docs/context/dev-environment.md docs/context/project-spec.md docs/context/eval-record-sanguo-10q.md docs/context/stages/eval-10q/plan.md docs/context/stages/eval-10q/stage.json docs/context/stages/eval-10q/gate.json scripts/eval_metrics.py scripts/run_eval.py tests/test_eval_metrics.py tests/test_eval_set.py`；`git commit -m "feat(eval-10q): #13 公开轨 10 问评测集与只读评测" -m "5 类各 2 题 + 金标锚/事实/章节；eval_metrics 纯函数（校验/锚/rank/事实/指标/渲染/verify）；run_eval 只读 CLI（loopback、preflight 3 文档、search top_k=10 + answers rag top_k=5、fail fast）；两个测试文件；公轨 6335/8001 实跑记录（recall@5=0.600/MRR@10=0.475/answer_ok=0.400）；docs 同步；只测不修，失败项如实保留，改进归 #29"` | 阶段实施产物；D1-D10 |
| 3 | commit 审查回写 | `git add docs/context/stages/eval-10q/report.md docs/context/stages/eval-10q/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(eval-10q): 审查通过 + 成本按会话 DB 修正/状态回写（close）" -m "report 成本按会话 DB 修正（86 请求/11.89M/上下文峰值 266.4K + workflow 5,393,051）；状态行/roadmap 回写审查通过待验收；close 列 commit/push/归档清单；无 fix.md"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · eval-10q 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/eval-10q/close.md`；roadmap #13 状态→`已完成（<验收日期>）`；current-work 状态行→`> eval-10q：10 问评测集（已完成并验收通过，<验收日期>）[3/3]`；收尾待办→`> 无`；v0.9.0 目标集 3/3 终态，版本收口按 roadmap 拍板 `uv version --bump`（0.9.0，minor；是否 tag 由用户定）与归档由 /finalize 执行 | 用户验收通过；#13 功能线完成 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档/版本 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 自动可验部分：schema/10 题/5 类各2/锚 ≤3 chunks/章节存在/别名展开/指标/记录 hash/`pytest -m "not integration"` 366 passed/ruff 双绿/`run_eval.py --verify` exit 0/记录 CR=0——已自动验证，划掉。
- 待用户：评测记录质量复核（plan 人工验收表）——现场 `docs/context/eval-record-sanguo-10q.md`（静态记录）；如需试问，AI 按 dev-environment §7 起 8001。步骤：1 读指标与类别分组 2 逐题读答案/引用 3 标记可接受或列问题 4 决定是否触发 #29。判定：记录完整、10 题均有答案/引用/判定；质量问题已列；你宣告是否接受。耗时 ≤10min。

## 证据摘要（review）
- review_session:sess_0af5f25c-5c44-423e-a8ac-80d62c17857c｜total≈2.98M/请求=36｜上下文峰值≈140.2K（截至 close 写入）；review 档=max，effort 未核。
- 门禁复核（本会话实跑）：`pytest -m "not integration"` 366 passed/12 deselected；ruff check+format 双绿；`run_eval.py --verify` exit 0；记录 CR=0、hash `52960c01…` 与当前 eval set 一致。
- 代理/模型：实施 workflow `dwfrun-e65e5735…` 共 7 子代理（评测集作者/评测工具实现员/机械修复员/公轨评测执行员/复核员/门禁记录员/报告撰写员），27 steps，合计 5,393,051；逐 agent `model()`=`opencode-go-messages/deepseek-v4.1-flash$low`（DB resolved=deepseek-v4.1-flash），与 model-tiers low 一致；无 models.json；脚本/工件存 .zcode（gitignore）。
- 裁决/报告：D1-D10 均为规划期定稿（D1/D4/D7 用户拍板 2026-12-06），无新增裁决；report 成本行按会话 DB 修正；无 fix.md。
- 未核/低危：review effort 未核；`run_eval.py --verify` 对非对象 raw JSON 会 AttributeError（低危，正常生成路径不触发）；默认 `--base-url` 8000 为应用默认口（plan RUN2 显式 8001）——不影响本次记录与验收。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：eval-10q（#13）公开轨《三国演义》10 问（5 类各 2）评测集与只读评测工具落地；公轨 6335/8001 实跑 10/10 HTTP 200，记录 recall@5=0.600/MRR@10=0.475/answer_ok=0.400；按 D7/D9 只测不修，失败题原样保留，改进定位归 #29。
- 留下的契约与文件：评测集 `corpus/eval/sanguo-10q.json`；记录 `docs/context/eval-record-sanguo-10q.md`；复现/环境见 `docs/context/dev-environment.md` §7；report=`docs/context/stages/eval-10q/report.md`；commit=`<feat-commit-sha>`（review/close=`<review-commit-sha>`）。
- 验收情况：AI 自检=366 passed + ruff 双绿 + 公轨实跑 10/10 + `--verify` exit 0（gate.json）；人工验收=评测记录质量复核（<验收日期> 用户宣告）；成本=实施会话 86 请求/11.89M + workflow 子代理 5,393,051（review 另计）；裁决 ID=D1-D10。
