# readme-demo · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 79a75b0138376df4c058a9b1c81ced4127a1dabd（`docs(archive): second-corpus 收尾归档（4ad8849,74e8aac）`）
- git status 文件集 = M: README.md、docs/context/current-work.md、docs/context/roadmap.md；??: docs/context/stages/readme-demo/（plan.md、stage.json、gate.json、report.md、handoff.md、fix.md、close.md（本清单））
- 状态行原文（审查前）= `> readme-demo：#25+26 README 架构图/快速开始（RUN1 已完成）+ #26 本地演示录屏（已录待 review/验收）（实施中）`
- 状态行（本次回写后）= `> readme-demo：#25+26 README 架构图/快速开始 + 本地演示录屏（审查通过，待人工验收）[2/2]`
- report 成本行 = 「review 按会话 DB 修正」：RUN1 session:sess_e9e6b24b-f504-4a4d-8bcd-d2bc9e9c3a3e/total:9.35M/请求:51/上下文峰值:306.4K；RUN1 workflow 子代理合计:2.62M；RUN2 session:sess_be25dfc5-0506-4a96-8ab1-ff989502bd9c/total:12.93M/请求:95/上下文峰值:257.4K（RUN2 直跑无子代理）
- 审查结论 = 首轮不通过（report 缺 D1–D10 裁决记录；README 录屏状态过期）→ fix.md 3 项 → low 修复工作流 `dwfrun-51e419b5-c2e6-4b11-90e3-a2f1f95501e8` 执行（84,198 tokens/23s；1 条 finding 为 review 检查串笔误，人工复核成本行/标题完好）→ 同会话复审通过；人工验收 1 项（审片）待用户
- 工作区无代码改动（`git status --porcelain -- src tests corpus scripts` 空）；`data/demo/**`、`data/readme-demo/**` 为 gitignored 本地证据，不 commit

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 79a75b0…；`git status --short` 与上文件集一致；状态行=回写后原文；`rg "RUN1 session:sess_e9e6b24b.*9.35M/请求:51/上下文峰值:306.4K" docs/context/stages/readme-demo/report.md` 命中且 `rg "workflow 子代理合计:2.62M"` 命中；`git status --porcelain -- src tests corpus scripts` 空 | 任一不符即停 |
| 2 | commit 实施产物 | `git add README.md docs/context/stages/readme-demo/plan.md docs/context/stages/readme-demo/stage.json docs/context/stages/readme-demo/gate.json docs/context/stages/readme-demo/handoff.md`；`git commit -m "feat(readme-demo): #25+26 README 重写 + 本地演示录屏" -m "README 更新版本/周表/测试/API/双书语料 + Mermaid 架构图 + 隔离实测快速开始 + 部署/公版/L1 floor 口径；RUN2 本地演示录屏 6 take/5 内容段→64.44s mp4（本地 data/demo 不入仓）+ ffprobe/抽帧自检；零代码/零评测改动；成片待人工审片验收。"` | 阶段实施产物；plan D1–D10；commit 须用户确认 |
| 3 | commit 审查回写 | `git add docs/context/stages/readme-demo/report.md docs/context/stages/readme-demo/fix.md docs/context/stages/readme-demo/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(readme-demo): 审查通过 + 成本按会话 DB 修正/状态回写（close）" -m "report 成本按会话 DB/工作流 DB 修正；fix 3 项（D1–D10 裁决记录、README 录屏状态事实回写）由 low 修复工作流 dwfrun-51e419b5 执行并同会话复审；状态行/roadmap #25+26→审查通过待验收；close 列 commit/归档/版本收口清单；不宣称 L2/公网/Tunnel，人工验收待用户。"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 + v0.10.0 收口 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · readme-demo 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/readme-demo/close.md`；roadmap #25+26 状态→`已完成（<验收日期>）`；v0.10.0 目标集 3/3 终态 → 版本收口按 roadmap 拍板：v0.10.0 节与终态版本调整记录移入 `docs/context/roadmap-archive.md`、`v0.11.0`【已规划】→【施工中】、roadmap 调整记录补一行「<验收日期> v0.10.0 收口：bump 1.0.0（tag 待用户）；v0.10.0 节移入 roadmap-archive，v0.11.0 升施工中」；`uv version --bump major`（0.9.1→1.0.0；tag 是否打由用户定）；current-work 状态行→`> readme-demo：#25+26 README 架构图/快速开始 + 本地演示录屏（已完成并验收通过，<验收日期>）[2/2]`；收尾待办→`> 无`；由 /finalize 执行 | 用户验收通过；#25+26 功能线完成；v0.10.0 3/3 终态 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档/版本 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 自动可验部分（已划掉）：gate 13 项（pytest 519 passed/12 deselected、ruff check+format 双绿、docs-only/run2 scope、README facts/architecture/links、quickstart RESULT pass、run2 precheck 6 docs 标签、recording 6 take≤60s、artifact sha256/decode、frame_check 27 张、scope diff）；本会话复核 mp4 sha256=7e9ced2e…f15484f、ffprobe 64.44s/1280x720/25fps/h264/yuv420p/1498561B、decode=ok；6 段源 sha256 与 evidence.json 一致；6 clips 时长合计 64.44s；关键帧抽看双书引用不串、无外部来源/Agent 未勾选；隔离 storage/.env/public 与 private 数据未动；README 事实/链接/无过期录屏表述。
- 待用户：演示录屏验收（plan 人工验收表）。AI 为何做不了=需用户观看成片并主观判定叙事/可读性，验收只能由用户宣告。现场=`data/demo/rag-knowledge-base-demo.mp4`（本地 gitignored，64.44s；AI 已抽帧/ffprobe 自检，场景见 report）。步骤：1 播放成片；2 核对 5 段（上传→文档列表→检索→带引用问答→三国/西游双书切换）；3 核对双书引用不串与无外部来源；4 顺带定高亮 GIF 是否纳入 README；5 宣告 readme-demo 验收通过。判定=认可成片并宣告验收通过。耗时≤5min。

## 证据摘要（review，≤5 行）
- review_session:sess_e3c05a0d-7073-4a60-bc12-ac1c9657bb44｜total 3.95M/请求=33｜上下文峰值 214.9K（截至 close 写入）；review 档=max（stage.json），effort 未核；修复工作流 `dwfrun-51e419b5-c2e6-4b11-90e3-a2f1f95501e8` 1 子代理 low/84,198 tokens/23s（1 条假阳性 finding 已人工核销）。
- 门禁复核（本会话实跑）：pytest 519 passed/12 deselected；ruff check+format 双绿；src/tests/corpus/scripts 空 diff；mp4/6 段/6 clips sha256 与时长一致、27 张抽帧存在且关键帧核对双书引用不串；README 事实/链接齐全、无 L2/公网/Tunnel/录屏入仓宣称；gate 13 项与证据一致。
- 代理/模型：RUN1 workflow 两次 run（dwfrun-658e3203 首跑 + dwfrun-b9b63c38 续跑）4 个活跃子代理（README 实施员 low 773K/独立审阅员 max 1.31M/机械修复员 low 442K/门禁与报告撰写员 low 98K；升档修复未启用），合计 2.62M；脚本 `.zcode/workflow-drafts/readme-demo-实施.dwf.ts` + run journal；model() 串与 stage.json/model-tiers 一致；RUN2 直跑无子代理（主会话 DB deepseek-v4.1-flash，effort 未核）。
- 裁决：plan D1–D10 逐条对照（report:33 由 fix 1 补入；D1/D7 用户明示 2026-12-15/16；D2 roadmap/project-spec/archive；D3/D4 README RUN1；D5 RUN1 gate 隔离偏差；D6/D8 2026-12-16 录屏/隔离实例；D9 新会话直跑；D10 人工仅审片 1 项），无新增 review 裁决 ID；README 录屏状态由 fix 2–3 回写。
- 未核/低危：完整运行时 prompt 不可得；RUN2 主会话 effort 未核；RUN2 precheck RAG/external_sources 由抽帧+日志佐证、无独立结构化响应留档；修复工作流确定性检查 1 条假阳性（review 检查串格式笔误，人工复核成本行/标题完好）。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：#25+26 README 重写（版本/周表/测试/API/双书语料/架构图/实测快速开始/部署/公版/L1 floor 口径）+ #26 本地完整演示录屏（6 take/5 内容段→64.44s mp4，本地 data/demo 不入仓；抽帧/ffprobe 自检）；人工审片通过后 v0.10.0 3/3 终态、1.0.0 版本收口。
- 留下的契约与文件：README 事实/链接/架构图；stage 证据=`docs/context/stages/readme-demo/{gate.json,report.md,plan.md,handoff.md}`；成片 `data/demo/rag-knowledge-base-demo.mp4`（本地）；commit=`<feat-commit-sha>`（review/close=`<review-commit-sha>`）；bump 1.0.0（tag 待用户）。
- 验收情况：AI 自检=pytest 519 passed + ruff 双绿 + gate 13 项 + ffprobe/sha/抽帧 + README 事实链接；人工验收=演示录屏审片（<验收日期> 用户宣告）；成本=RUN1 9.35M/51 + RUN2 12.93M/95 + workflow 2.62M + review ≈3.95M/33（+修复 84.2K）；裁决=plan D1–D10（无新增 ID）。
