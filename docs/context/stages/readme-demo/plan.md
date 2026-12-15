# readme-demo · plan（#25 README 架构图/快速开始 + #26 演示录屏）

plan_session:sess_e9e6b24b-f504-4a4d-8bcd-d2bc9e9c3a3e

## 目标
完成 #25+26：RUN1 README 重写（已完成、gate pass）+ RUN2 本地完整演示录屏（#26；AI 自动录制并自检，用户只审片）。不宣称公网 demo/L2。

## 范围
- RUN1（已完成 2026-12-16）：README 更新版本/周表/测试/API/双书语料、Mermaid 架构图（前端→API→解析分块/embedding→Qdrant→检索/rerank→生成 + Agent/MCP 分支）、从零快速开始（.env/Qdrant/Ollama 或云端/启动/health/上传或 seed）、部署口径（6335/8001/public_kb/RO/只读页/Tunnel 不启动）、公版口径、L1 floor 不宣称 L2、integration 判据 8 passed+DDG 不计门禁；隔离快速开始实测通过。
- RUN2（#26）：隔离 demo 实例（仅公开轨 5 文件 + 小样本上传）按 5 内容段/6 take（每段 ≤60s，IAB 单次录制硬上限 90s）录制，ffmpeg 剪辑去等待+规范化拼接并自检（ffprobe/抽帧）；产 `data/demo/rag-knowledge-base-demo.mp4`（保留分段 WebM、本地高亮 GIF，均本地不入仓）；应用无 search UI 且 /docs 依赖外网 CDN 不可达，检索段用 `data/demo/` 本地临时只读演示页调真实 `POST /api/search`（不入仓、不改 src）。
- 不做：改代码/评测/语料/公开实例数据；公网部署/Tunnel；补 L2；新增功能；碰私轨；commit。

## 不变量
- 只改 `README.md`、`docs/context/**`（阶段档/状态回写）与本地 `data/**`（gitignored）；`src tests corpus scripts`、既有 eval 记录/评测集不动。
- 不覆盖 `.env`、不打印/提交密钥；不碰 `data/qdrant-storage`（私轨）与 `data/public-qdrant-storage`/`public_kb`（公开实例数据）；RUN1/RUN2 均只用隔离 storage/端口/collection；Qdrant 进程 cwd 放 `data/` 下防仓库根 `.qdrant-initialized`。
- 事实口径以 project-spec/current-work/roadmap/现有证据为准；不放宽断言、不跳测试、不夸大 L2/公网 demo/录屏。

## 验收
- RUN1（已达成）：README 内容齐全无过期状态；隔离快速开始实测通过（临时 .env 模板 + Qdrant 6337/6338/app 8010：health 200/上传/search/answers 200+citations）；pytest 519 passed/12 deselected、ruff 双绿、docs-only diff、事实/架构图/链接门禁通过。
- RUN2：隔离 demo 5 公开 docs（sanguo default×3 + xiyouji×2）标签正确；小样本上传入列表；按 corpus 检索/问答不串作品；无 DDG；视频覆盖 5 段≤10min、可播放、ffprobe/抽帧自检通过。
- 软件门禁：diff 仅 README.md + docs/context/**（RUN2 另含 data/ 本地证据）；gate.json 单一 owner、report 只消费；不 commit。
- 人工仅：用户审片并宣告验收（≤5min）；README 终审随 review/验收。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 范围=README（RUN1 已完）+ AI 本地录屏（RUN2）；不做代码/评测/公网/Tunnel/补 L2/新增功能 | 用户明示（2026-12-15/16） |
| D2 | README 口径：v0.10.0 施工中（#31/#28 完成、#25+26 进行中）、W1–W8 实际、双书、7 路由+agent/corpus/read_only、L1 floor 不宣称 L2、核心链 8 passed+DDG 不计门禁、公开只读实例口径、公版口径承 #11 | roadmap + project-spec/archive |
| D3 | 架构图=README 内 Mermaid flowchart | 已落 README（RUN1） |
| D4 | 快速开始=prereqs→.env 模板→Qdrant→app(8000)→health→可选上传/seed；公开只读实例单列部署节 | 已落 README（RUN1） |
| D5 | RUN1 实测隔离已定：独立 storage/端口/collection+临时 .env；app 8010（8000 被占用）；偏差记 gate | RUN1 gate 已记 |
| D6 | RUN2 录屏=AI browser-use IAB tab recording 分段（≤60s/段，硬上限 90s；无正常 stop 靠 maxDurationMs 到点）→ ffmpeg 修剪等待/规范化同参数 H.264→拼接 MP4 + 抽帧/ffprobe 自检；产物落 `data/demo/`（本地不入仓），gate/report 记路径/时长/sha256/覆盖；用户只审片 | 用户要求 AI 尽量做；工具 90s 限制（2026-12-16 用户确认调整） |
| D7 | 录屏 5 内容段/6 take（每段 ≤60s，后期剪等待，总长≤10min）：上传（`data/sample-sanguo-small.txt`，default）→文档列表（双书标签）→检索（data/demo 临时只读页调真实 POST /api/search；/docs CDN 不可达）→带引用 RAG 问答→default 问三国→xiyouji 问西游（双书不串）；不演示 DDG/Agent 外搜 | 用户明示 + 90s 分镜调整 |
| D8 | RUN2 demo 隔离实例：`data/demo-qdrant-storage` 6337/6338 + `demo_kb`；临时 seed app 8001（seed 脚本固定端口，完成后停）→录屏 app 8010（`READ_ONLY=false`、`ALIAS_TABLE_PATH=corpus/aliases.json`）；不碰 public_kb/6335；录屏后停 demo | seed 脚本护栏/dev-environment；RUN1 发现 8000 占用 |
| D9 | RUN2 由新会话直跑（主会话 browser-use/ffmpeg）；gate.json/report.md/current-work 回写；不 commit，review 出 close.md，用户审片验收后 finalize | 用户指示换会话录制；用户级协议 |
| D10 | 人工验收仅 1 项：审看录屏并宣告（≤5min） | 用户级 #11/#12；用户要求 AI 尽量做 |

## 执行卡
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流（已完成 2026-12-16） | `README.md`、`docs/context/stages/readme-demo/{gate.json,report.md}`、`docs/context/current-work.md`；`data/readme-demo/**` | 40%/6 |
| RUN2 | low | 直跑（新会话主会话 browser-use 录制/ffmpeg，非工作流） | `data/demo/**`（录屏/临时页/日志，不入仓）；`docs/context/stages/readme-demo/{gate.json,report.md}`（追加 RUN2 证据）；`docs/context/current-work.md`（背景/交接） | 40%/6 |

- RUN2 顺序：起隔离 demo/预检 → 预热三模型 → dry-run（选择器/耗时/上传清理）→ 6 take 分段录制 → ffmpeg 剪等待/规范化拼接 + 本地高亮 GIF → ffprobe/抽帧自检 → 更新 gate/report/current-work → 停 demo；失败只修环境/重录，不改代码/规格；语义/口径矛盾停报。
- 成本：RUN1 待 review 按 session DB 回填；RUN2 report 记 `session:<id>｜total/请求｜上下文峰值`（workflow 子代理另列合计）；不 commit；review 出 close.md，用户审片验收后 finalize。

## 测试用例
| 用例 | 输入 → 预期（断言点） | 目标 |
|---|---|---|
| RUN1 门禁 | README 事实/架构/链接；pytest/ruff/docs-only diff；快速开始隔离实测 | 已过，见 gate.json |
| demo 预检 | 5 公开 docs 标签正确；小样本上传入列表；按 corpus 检索/问答文件名前缀不串；无 DDG | `data/demo/*.log` + gate |
| AI 录屏 | 视频存在可播放；ffprobe 时长/sha256；抽帧核对 5 段（上传/列表/检索/引用问答/双书切换，6 take 剪等待拼接）；无 DDG | `data/demo/*` + gate |

## 运行测试
- RUN1 已跑：`uv run pytest -m "not integration" -q`、`uv run ruff check . && uv run ruff format --check .`、`git status --porcelain -- src tests corpus scripts`。
- RUN2 demo：隔离 Qdrant(6337/6338, cwd 在 data/demo 下) → 临时 app 8001(`demo_kb`, READ_ONLY=false) → `uv run python scripts/seed_public_demo.py --base-url http://127.0.0.1:8001` → 停 seed app → demo app 8010 同配置 → 预热 embedding/chat/rerank → dry-run → browser-use 局部分段录制 6 take（≤60s/段）→ ffmpeg 剪等待/规范化拼接 + 本地 GIF + ffprobe + 抽帧核对；不调用 DDG。
- 退出码非 0：只报失败用例/断言差异/最后 20 行；不静默跳过。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 演示录屏验收 | 需用户观看成片并主观判定叙事/可读性，验收只能由用户宣告 | `data/demo/rag-knowledge-base-demo.mp4`（AI 已抽帧自检；场景见 report） | 播放成片核对 5 段与双书引用不串 | 认可成片并宣告验收 | ≤5min |
