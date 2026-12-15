# readme-demo · fix（review 2026-12-16）

review_session:sess_e3c05a0d-7073-4a60-bc12-ac1c9657bb44｜total 2.17M/23 请求｜上下文峰值 181.0K（写档快照）

处置：AI 自检首轮未全绿（report 缺「裁决记录」按 plan D1–D10 逐 ID 对照；README 仍称 #26 演示录屏暂缓/未做，与 RUN2 本地成片完成不符）；fix 1–3 由 low 修复工作流 dwfrun-51e419b5 执行（84,198 tokens/23s），同会话复审通过，收口见 close.md。成本行/标题由 review 按会话 DB 修正（见「review 已修正」）。

## 前置裁决（plan 决策表）
- 无新增用户裁决。D1–D10 见 docs/context/stages/readme-demo/plan.md；fix/report 只引用 ID，不承载裁决本体。
- 验收口径不变：本地完整录屏待用户审片；不宣称 L2/公网/Tunnel；不改代码/评测/语料；修复只补报告记录与 README 状态事实回写，不改结论/阈值/状态。

## 修复清单
| # | 文件:行 | 现状 | 改法 | 验收 |
|---|---|---|---|---|
| 1 | report.md:32（证据与偏差段末） | 无裁决记录；report 未按 plan D1–D10 逐 ID 对照（日期/范围），违反 review-spec 证据审计 | 在 `- 未跑 integration（RUN1/RUN2）；...未 commit。` 之后、`## 残余与下一步` 之前新增一行：`- 裁决记录：D1–D10 按 plan 决策表执行（D1 用户明示 2026-12-15/16；D2 依 roadmap/project-spec/archive；D3/D4 已落 README RUN1；D5 RUN1 gate 隔离偏差；D6/D7 录屏 6 take/5 段按 2026-12-16 上限；D8 隔离 demo 实例 6337/6338+demo_kb/8010；D9 新会话直跑；D10 人工仅审片 1 项），无新增/偏离。` | `rg "裁决记录：D1–D10" report.md` 命中；`wc -l report.md` = 38；结论/表格/成本行未变 |
| 2 | README.md:152（版本与进度段） | 仍写「#25 README 更新进行中，#26 演示录屏按用户 2026-12-16 指示**暂缓**（未做、未交付）」，与 RUN2 已完成本地成片冲突（事实过期） | 将「#25 README 更新进行中，#26 演示录屏按用户 2026-12-16 指示**暂缓**（未做、未交付）」替换为「#25 README 更新待人工验收，#26 本地演示录屏成片已完成（本地留存不入仓，待人工验收）」 | `rg "暂缓|未做、未交付" README.md` 无命中；`rg "本地演示录屏成片已完成" README.md` 命中；未宣称 L2/公网/Tunnel/录屏入仓 |
| 3 | README.md:163（W8 行） | W8 状态「README 更新待人工验收；演示录屏暂缓」与 RUN2 完成不符 | 将「README 更新待人工验收；演示录屏暂缓」替换为「README 更新与本地演示录屏待人工验收（成片不入仓）」 | `rg "演示录屏暂缓" README.md` 无命中；`rg "本地演示录屏待人工验收" README.md` 命中 |

## review 已修正（不再列修）
- report.md 标题→「review 按会话 DB 修正」；成本行按会话 DB/工作流 DB 填实：RUN1 session 9.35M/51/306.4K、RUN1 workflow 子代理合计 2.62M（实施 773K/审阅 1.31M/机械修复 442K/报告撰写 98K；升档修复未启用）、RUN2 session 12.93M/95/257.4K（直跑无子代理）。
- 未改 gate.json/plan/stage.json/current-work/roadmap/代码；未 commit。

## 已核（不需修）
- 门禁复核（本会话实跑）：pytest 519 passed/12 deselected；ruff check+format 双绿；`git status --porcelain -- src tests corpus scripts` 空；工作区仅 README/current-work/roadmap + stages/readme-demo；data/demo 本地 gitignored。
- RUN2 产物：mp4 sha256=7e9ced2e…f15484f 与 gate/evidence 一致；ffprobe 64.44s/1280x720/25fps/h264/yuv420p/1498561B；decode=ok；6 段源 sha256 与 evidence.json 一致；6 clips 时长合计 64.44s；27 张抽帧存在；抽看关键帧确认上传/检索/诸葛亮引用（sanguo.*）/default 三国（sample+sanguo.*）/xiyouji（xiyouji.*）双书不串、无外部来源/Agent 未勾选。
- 隔离与边界：data/demo/env-cwd/.env 未覆盖仓库 .env（mtime 12-14）；demo storage=data/demo-qdrant-storage；public-qdrant-storage mtime 12-14、private qdrant-storage mtime 12-06 未动；logs 显示 seed 8001/录屏 8010/代理 8011；evidence.json 6 docs 标签正确（sanguo x3 default + xiyouji x2 + sample default）。
- 工作流存档 `.zcode/workflow-drafts/readme-demo-实施.dwf.ts`：model() 绑定 low/high/max；5 子代理（README 实施员 low、独立审阅员 max、机械修复员 low、升档修复员 high 未启用、门禁与报告撰写员 low），写域与 plan 执行卡一致；run journal `.zcode/workflow-runs/dwfrun-b9b63c38-410f-4ea5-8de2-0425b8b750e5.mjs`；DB 子代理明细：actor#1 773.2K/actor#2 1.31M/actor#3 299.7K+142.4K/actor#5 97.7K，合计 2.62M。
- 模型：项目无 models.json，按用户级 model-tiers：implement/repair low=opencode-go-messages/deepseek-v4.1-flash$low、审阅 max=...$max、升档 high=...$high；主会话 DB RUN1/RUN2=deepseek-v4.1-flash（effort 不可见→未核）。
- 未核：完整运行时 prompt 不可得；RUN2 主会话 effort 未核；RUN2 precheck 的 RAG/external_sources 由抽帧与日志佐证、无独立结构化 API 响应留档。

## 执行顺序与禁止项
1. 修复工作流（low）只改 report.md + README.md：按修复清单 1–3 精确文本替换；用 rg/wc 自检；不改其他文件。
2. 修复后同会话复审：重读 report/README/plan/gate；确认 1–3 命中、report 行数 38≤40、成本行/标题保留、结论/门禁数值未变；git status 仅允许 README.md + docs/context/**；无 commit。
3. 禁止：改 gate/结论/数值/决策/状态/roadmap/current-work/plan/stage；改代码/语料/评测；git add/commit；宣称 L2/公网/Tunnel/录屏入仓。

## 复审
- 同会话复审通过（2026-12-16）：report.md 33 行新增裁决记录「D1–D10 按 plan 决策表执行…」、行数 38≤40；README.md 152/163 两处替换到位、无「暂缓/未做、未交付」、未宣称 L2/公网/Tunnel/录屏入仓；report 标题「review 按会话 DB 修正」与成本行（RUN1 9.35M/51/306.4K；workflow 2.62M；RUN2 12.93M/95/257.4K）完好；gate/plan/stage/handoff/current-work/roadmap 未动；src/tests/corpus/scripts 空 diff；无 commit。
- 修复工作流确定性检查报 1 条 finding（成本行/标题保留=false）系 review 检查串笔误（写 `9.35M/51/306.4K`，实际行格式为 `total:9.35M/请求:51/上下文峰值:306.4K`）；review 人工复核成本行与标题完整未改，不构成修复缺陷。close.md 已写并回写状态。
