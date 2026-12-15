# readme-demo · handoff（2026-12-16，RUN2 已录待 review/验收）

- 状态：RUN1 README + RUN2 #26 本地演示录屏均完成，gate pass（见 gate.json）；未 commit；待 /review-spec 与用户审片验收。
- 已裁决勿再问：录屏=本地完整录屏兜底，AI 用 browser-use IAB tab recording 分段录 WebM 并 ffmpeg 剪辑/转 MP4 自检，用户只审片；不启动 Tunnel/不做公网；不演示 DDG/Agent 外搜；不改 src/tests/corpus/scripts；不碰私轨 data/qdrant-storage 与公开实例 data/public-qdrant-storage/public_kb；不覆盖 .env；不 git add/commit。
- 产物：`data/demo/rag-knowledge-base-demo.mp4`（64.44s、1280x720@25fps、H.264/yuv420p、1.5MB、sha256=7e9ced2e…f15484f）；`data/demo/segments/take1..6-*.webm`（6 源）；`data/demo/clips/`；`data/demo/frames/check/`（27 张抽帧）；`data/demo/logs/evidence.json` + logs；本地可选 `data/demo/readme-demo.gif`（12.25s、960x540、12fps、2.4MB，未入 README/未入仓）。
- 录制口径：6 take（10.50/8.45/18.80/26.98/33.31/52.17s，均 ≤60s，IAB 硬上限 90s）覆盖 5 内容段（上传/文档列表/检索/带引用问答/default 三国 + xiyouji 西游双书切换）；剪辑裁掉生成/检索等待并统一转码拼接。
- 偏差：IAB 不支持文件选择器/setInputFiles——上传段页面内 DataTransfer 填入样本同字节（944B）+ 真实上传按钮/API；检索段 `data/demo/` 临时只读页经同源代理 8011 调真实 POST /api/search；take6 首次 waitFor 30s 超时后改 wait 28s+waitFor 重录成功。
- 清理：Qdrant 6337/6338（storage=data/demo-qdrant-storage，cwd=data/demo，demo_kb）按录完停；seed app 8001 已停；demo app 8010/代理 8011 录后停；不碰私轨/public_kb/6335/.env；未改代码/语料/评测。
- 下一步：`/review-spec`（close.md）→ 用户播放 mp4 审片（≤5min，核对 5 段与双书引用不串）并宣告验收 → `/finalize`（commit 清单）；GIF 是否纳入 README 待用户定。
