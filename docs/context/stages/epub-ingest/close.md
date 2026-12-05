# epub-ingest · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = d6e0fb83abd713dd3fce12ca256863eb5d2c64db（`docs(archive): deploy-rollout 收尾归档（b6a1287）+ v0.8.0 版本收口`）
- git status 文件集 = M: .gitignore, docs/context/{api-contract,core-modules,current-work,project-spec,roadmap}.md, src/app/api/documents.py, src/app/core/{parsing,storage}.py, src/app/static/documents.html, tests/{conftest,test_documents_api,test_parsing,test_static_frontend,test_storage}.py; ??: docs/context/stages/epub-ingest/（plan.md/stage.json/gate.json/report.md/hotfix-gate.json/hotfix.md/close.md）（本清单）
- 状态行原文（审查前/热修前）= `> epub-ingest：epub 格式支持入库（实施中）[1/3]`
- 热修期间状态 = `> epub-ingest：epub 格式支持入库（实施中，人工验收热修）[1/3]`
- 状态行（本次回写后）= `> epub-ingest：epub 格式支持入库（审查通过，待人工验收）[1/3]`
- report 成本行 = 「review 按会话 DB 修正」（实施会话 72 请求/8.94M/上下文 241.9K；workflow 子代理合计 1.83M = 实施员 1.69M + 门禁记录 25.7K + 报告 116.4K）
- 审查结论 = AI 自检全绿，无 fix.md；D9 人工验收热修（分批 upsert）已通过门禁/5000 chunks/独立复核；人工验收：私轨上传+问答成功（2026-12-06 用户确认）；已知低危：h1–h6 内 `<br/>` 标题前缀分裂 + 热修残余风险（hotfix.md §5），不阻塞

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = d6e0fb8...；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=「review 按会话 DB 修正」 | 任一不符即停 |
| 2 | commit 实施产物 | `git add .gitignore docs/context/api-contract.md docs/context/core-modules.md docs/context/project-spec.md docs/context/stages/epub-ingest/plan.md docs/context/stages/epub-ingest/stage.json docs/context/stages/epub-ingest/gate.json docs/context/stages/epub-ingest/hotfix-gate.json src/app/api/documents.py src/app/core/parsing.py src/app/core/storage.py src/app/static/documents.html tests/conftest.py tests/test_documents_api.py tests/test_parsing.py tests/test_static_frontend.py tests/test_storage.py`；`git commit -m "feat(epub-ingest): #14 epub 格式支持 + D9 大文档分批 upsert" -m "parse_epub 标准库 zip→container→OPF spine；EpubParseError→400；415 文案/前端 accept；三份 docs 同步；storage 500 点/批+失败按 doc_id 补偿删除；合成单测 + 真实公版样本 gate（126 spine/622777 chars/245 heading chunks/css_leak=false）+ 5000 chunks 临时 collection upsert（count=5000）"` | 阶段实施产物；D1-D9 |
| 3 | commit 审查回写 | `git add docs/context/stages/epub-ingest/report.md docs/context/stages/epub-ingest/hotfix.md docs/context/stages/epub-ingest/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(epub-ingest): 审查通过 + 人工验收热修/成本终值/状态回写（close）" -m "report 成本按会话 DB 修正（72 请求/8.94M + 实施 workflow 1.83M）；热修 workflow 1.03M；状态行/roadmap 回写审查通过待验收；<br/> 标题边界/UI 上传体验列遗留"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · epub-ingest 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/epub-ingest/close.md`；roadmap #14 状态→`已完成（<验收日期>）`；current-work 状态行→`> epub-ingest：epub 格式支持入库（已完成并验收通过，<验收日期>）[1/3]`；收尾待办→`> 无`；不 bump 版本（v0.9.0 仍有 #27/#13，版本收口时再统一 bump 0.9.0） | 用户验收通过；#14 功能线完成 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 公版真实 epub 解析：已由 gate `real_epub_probe` + 本轮 review 复核（chars=622777 / chunks=1071 / heading_chunks=245 / css_leak=false）自动验证，划掉。
- 私轨真实 epub 解析/入库：**已完成（2026-12-06 用户确认）**——文档页上传成功、问答页成功。

## 证据摘要（review）
- review_session:sess_a1118688-db93-4106-81cc-b3ed62c702a9（本轮审查+热修编排；03:39 DB 快照 68 请求/8.11M，上下文 241.4K；review 档=max，effort 未核）。
- 门禁复核（本会话实跑）：offline 268 passed/11 deselected；ruff check+format 双绿；真实公版样本复核 chars=622777/chunks=1071/heading_chunks=245/css_leak=false；D9 热修 gate（hotfix-gate.json）5000 chunks 合成 upsert count=5000；编排 E2E 合成 4118 chunks 上传 201/删除 204（points 169→4287→169）。
- 成本/代理/模型：实施会话 sess_f730143a 72 请求/8.94M/上下文 241.9K；实施 workflow 9f4a5261 1.83M；热修 workflow 76f28dbd 1.03M（实施 621.4K+独立复核 223.9K+门禁记录 26.2K+报告 163.0K）；写域按 plan RUN1/RUN2；逐 agent model() 低档（第 3 轮 repair 高档备用，未启用）；无 models.json；脚本 .zcode 本地存档（gitignore）。
- 裁决/报告：plan D1-D8 无变更，D9 用户 2026-12-06 批准热修（分批 upsert+补偿删除）；report 成本行按会话 DB 修正；hotfix.md/hotfix-gate.json 记录根因/门禁/复核；无 fix.md。
- 未核/低危：私轨上传+问答已由用户确认成功；h1–h6 内 `<br/>` 标题边界列遗留；上传进度条/多文件上传列 documents-ui 遗留；热修残余风险（清理 best-effort、首批失败清理成功未单测、空 chunks 行为差异）见 hotfix.md §5。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：epub 格式支持（parse_epub：标准库 zip→META-INF/container.xml→OPF manifest/spine 按序抽取 XHTML；跳 head/style/script、块级换行、h1–h6→`#`～`###`；EpubParseError 单出口→400）；415 文案与前端 accept 同步；三份 docs 同步；D9 大文档分批 upsert（500 点/批 + 失败按 doc_id 补偿删除）；合成单测 + 真实公版样本 gate + 5000 chunks 探针；D1-D9 按 plan。
- 留下的契约与文件：API 契约 415/400 见 docs/context/api-contract.md；parsing 语义见 core-modules.md；定位格式见 project-spec.md；report = docs/context/stages/epub-ingest/report.md；hotfix = docs/context/stages/epub-ingest/hotfix.md；commit = `<feat-commit-sha>`（review/close = `<review-commit-sha>`）。
- 验收情况：AI 自检 = 268 passed + ruff 双绿 + 真实样本 126 spine/622777 chars/245 heading chunks/css_leak=false（gate.json）+ 5000 chunks upsert count=5000（hotfix-gate.json）；人工验收 = 私轨真实 epub 上传+问答成功（2026-12-06 用户确认）；成本 = 实施会话 8.94M + 实施 workflow 1.83M + 热修 workflow 1.03M（review 另计）。
