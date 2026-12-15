# readme-demo · RUN1+RUN2 report（review 按会话 DB 修正）

结论：RUN1 README 重写（现状/架构图/实测快速开始/部署/双书/评测口径）与 RUN2 #26 本地完整演示录屏均完成；隔离环境实测与成片抽帧/ffprobe 自检通过；门禁全绿。不宣称 L2 富化、公网部署/Tunnel；未改代码/语料/评测，未 commit。

## 交付清单

- `README.md`（RUN1 重写，本地已改、未 commit）
- `data/demo/rag-knowledge-base-demo.mp4`（RUN2 成片：64.44s、1280x720、25fps、H.264/yuv420p、1.5MB；本地 gitignored，不入仓）
- `data/demo/segments/take1..6-*.webm`（6 段原始录制源）、`data/demo/clips/`（规范化剪辑片段）、`data/demo/readme-demo.gif`（12.25s、960x540、12fps、2.4MB；本地可选高亮 GIF，未入 README/未入仓）
- 证据：`data/demo/logs/{qdrant,seed-app,seed,demo-app,search-proxy}.log`、`data/demo/logs/evidence.json`、`data/demo/frames/check/*.png`
- 临时本地资产：`data/demo/search-demo.html`、`data/demo/search_proxy.py`（同源代理 8011→8010）、`data/demo/env-cwd/.env`（复制自 `.env.example`，未覆盖仓库 `.env`）
- 阶段档：`docs/context/stages/readme-demo/{plan.md,gate.json,report.md,handoff.md}`、`docs/context/current-work.md`

## 门禁摘要（RUN1+RUN2，result=pass）

| 门禁 | 结果 | 明细 |
|---|---|---|
| pytest | 通过 | 519 passed, 12 deselected, 1 warning in 4.19s |
| ruff_check / ruff_format | 通过 | All checks passed! / 65 files already formatted |
| docs_only_diff / run2_scope_diff | 通过 | src/tests/corpus/scripts 无 diff；未改 .env、私轨与公开实例数据 |
| readme_facts / architecture / links | 通过 | missing=none stale=none / missing=none / LINKCHECK: ok |
| quickstart（RUN1 隔离） | 通过 | RESULT: pass |
| run2_demo_precheck | 通过 | 6 docs 标签正确（sanguo x3 + xiyouji x2 + 样本 default）；RAG 模式、external_sources=[]，无 DDG |
| run2_recording / artifact | 通过 | 6 take（10.50/8.45/18.80/26.98/33.31/52.17s，均 ≤60s）；成片 64.44s，decode ok，sha256=7e9ced2e…f15484f |
| run2_frame_check | 通过 | 抽帧 27 张覆盖 5 段；双书引用不串（default 仅 sanguo*/sample，xiyouji 仅 xiyouji.*）；无外部来源 |

## 证据与偏差

- RUN2 隔离：Qdrant `data/demo-qdrant-storage` 6337/6338（cwd=data/demo）、collection=`demo_kb`；seed 临时 app 8001（已停）；录屏 app 8010（录后停）；临时检索代理 8011；均不碰私轨/public_kb/6335。5 公开文件 seed 实测 ≈270s，日志见 `seed.log`。
- 录屏：IAB tab recording 分段（硬上限 90s）；上传段因 IAB 不支持文件选择器/setInputFiles，用页面内 DataTransfer 填入样本同字节（944B）再点真实上传按钮；检索段用 `data/demo/` 临时只读页同源代理调真实 `POST /api/search`；剪辑裁掉生成/检索等待并统一 1280x720/25fps 转码拼接。take6 首次 `waitFor` 30s 超时，改 wait 28s+waitFor 重录成功。
- 抽帧核对：上传（selected 文件名→上传成功→6 docs）→文档列表（双书标签）→检索（4 条结果/真 scores）→带引用问答（诸葛亮/徐庶，sanguo 引用）→default 三国问答（样本+sanguo 引用）→xiyouji 西游问答（xiyouji.txt/pdf 引用）；无 DDG/外部来源节。
- 未跑 integration（RUN1/RUN2）；代码无改动故 RUN2 未重跑 pytest/ruff；GIF 仅本地，未加入 README/未入仓；未 commit。
- 裁决记录：D1–D10 按 plan 决策表执行（D1 用户明示 2026-12-15/16；D2 依 roadmap/project-spec/archive；D3/D4 已落 README RUN1；D5 RUN1 gate 隔离偏差；D6/D7 录屏 6 take/5 段按 2026-12-16 上限；D8 隔离 demo 实例 6337/6338+demo_kb/8010；D9 新会话直跑；D10 人工仅审片 1 项），无新增/偏离。

## 残余与下一步

- `/review-spec` 审查本阶段 gate/report/README/plan 变更；用户审片（≤5min，播放 `data/demo/rag-knowledge-base-demo.mp4`，核对 5 段与双书引用不串）并宣告验收；是否把高亮 GIF 纳入 README 由用户定；验收后 `/finalize`（commit）。
- 成本：RUN1 session:sess_e9e6b24b-f504-4a4d-8bcd-d2bc9e9c3a3e/total:9.35M/请求:51/上下文峰值:306.4K；RUN1 workflow 子代理合计:2.62M（实施 773K/审阅 1.31M/机械修复 442K/报告撰写 98K；升档修复未启用）；RUN2 session:sess_be25dfc5-0506-4a96-8ab1-ff989502bd9c/total:12.93M/请求:95/上下文峰值:257.4K；RUN2 直跑无子代理（review 按会话 DB 修正）。
