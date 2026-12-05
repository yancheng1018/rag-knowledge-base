# deploy-rollout · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 14563901e3b75e7b3d4585a2c618d74bfb42c170（`docs(archive): native-runtime 收尾偏差纠偏（close 删除 + 执行表回填）`）
- git status 文件集 = M: .env.example, docs/context/{api-contract,core-modules,current-work,dev-environment,project-spec,roadmap}.md, scripts/start_qdrant.py, src/app/{api/documents.py,config.py,core/storage.py,main.py}, tests/{test_answers_integration,test_documents_api,test_static_frontend,test_storage}.py; ??: docs/context/research.deploy-{fallback,lowcost,public-isolation,tunnel}.md, docs/context/stages/deploy-rollout/（plan.md/plan.v2.md/stage.json/gate.json/report.md/close.md）, scripts/{seed_public_demo,smoke_public_demo}.py, src/app/static_public/（index.html）, tests/test_public_demo_scripts.py（本清单）
- 状态行原文（审查前）= `> deploy-rollout：公开只读实例 + 公开轨三格式 seed + 部署形态定稿（实施中；RUN2 gate 全绿，待 review）[2/2]`
- 状态行（本次回写后）= `> deploy-rollout：公开只读实例 + 公开轨三格式 seed + 部署形态定稿（审查通过，待人工验收）[2/2]`
- report 成本行 = 「review 按会话 DB 修正」（实施会话 54 请求/9.33M/上下文 292.1K；workflow 子代理合计 8.69M = RUN1 3.75M + RUN2 1.92M + 修订 3.02M）
- 用户人工验收宣告 = 已宣告（2026-12-06）：确认 3 个公开文件名（sanguo.txt / sanguo.pdf / sanguo-entity-cards.md）+ 公开实例仅含这 3 个文档；关键词项不适用（公开实例无私轨内容）
- 审查结论 = AI 自检全绿，无 fix.md；已知低危 2 条 + 1 条环境备注列 current-work 遗留，不阻塞

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 1456390...；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=「review 按会话 DB 修正」；用户验收宣告=已宣告（2026-12-06） | 任一不符即停 |
| 2 | commit 实施产物 | `git add .env.example docs/context/api-contract.md docs/context/core-modules.md docs/context/dev-environment.md docs/context/project-spec.md docs/context/research.deploy-fallback.md docs/context/research.deploy-lowcost.md docs/context/research.deploy-public-isolation.md docs/context/research.deploy-tunnel.md docs/context/stages/deploy-rollout/plan.md docs/context/stages/deploy-rollout/plan.v2.md docs/context/stages/deploy-rollout/stage.json docs/context/stages/deploy-rollout/gate.json scripts/start_qdrant.py scripts/seed_public_demo.py scripts/smoke_public_demo.py src/app/api/documents.py src/app/config.py src/app/core/storage.py src/app/main.py src/app/static_public/index.html tests/test_answers_integration.py tests/test_documents_api.py tests/test_static_frontend.py tests/test_storage.py tests/test_public_demo_scripts.py`；`git commit -m "feat(deploy-rollout): #23 公开只读实例 + 公开轨三格式 seed + 部署形态定稿" -m "read_only/qdrant_api_key + 写端点 403 + static_public + 关 docs；start_qdrant 端口/密钥扩展；seed/smoke 脚本与红线 helper；公开实例三格式 seed + RO key + 冒烟；测试/文档同步；D12 用户批准 integration 测试隔离修复"` | 阶段实施产物；D1-D12 |
| 3 | commit 审查回写 | `git add docs/context/stages/deploy-rollout/report.md docs/context/stages/deploy-rollout/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(deploy-rollout): 审查通过 + 成本终值/状态回写（close）" -m "report 成本按会话 DB 修正（54 请求/9.33M + workflow 8.69M）；D12 用户批准 integration 测试隔离修复；状态行/roadmap 回写审查通过待验收"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 + 版本收口 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · deploy-rollout 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/deploy-rollout/close.md`；roadmap #23 状态→`已完成（<验收日期>）`；v0.8.0 节整段移入 `roadmap-archive.md`（标题 `## v0.8.0 · 部署上线（W7）【已收口 <验收日期>】`，注「移入 <验收日期>（版本收口：#22/#23 已终态；bump+tag v0.8.0）」）；v0.9.0 标题【已规划】→【施工中】并加调整记录；current-work 状态行→`> v0.8.0 已收口（bump+tag v0.8.0，<验收日期>；无 Docker 原生启动 + 部署方案落地完成）。下一版 v0.9.0 · 评测与 MVP 收口已升施工中，动工前逐条确认升格`；移除 [deploy-rollout] 私轨关键词未核条目（已确认不适用）；`uv version --bump minor`（0.7.0→0.8.0）；`git tag v0.8.0`；`git add -A` 核对后 `git commit -m "docs(archive): deploy-rollout 收尾归档（<feat-commit-sha>）+ v0.8.0 版本收口"` | 用户验收通过 + v0.8.0 两条均终态（#22 已验收；#23 待本次验收） |
| 5 | push | `git push`（条目 2/3/4 三个 commit）+ `git push origin v0.8.0` | 清单内授权；用户验收通过即视为确认 |
| 6 | 版本 | bump minor + tag v0.8.0（已并入条目 4，不单列） | roadmap v0.8.0 节 |

## 人工验收（已完成，2026-12-06）
- 用户确认 3 个公开文件名（sanguo.txt / sanguo.pdf / sanguo-entity-cards.md）且公开实例仅含这 3 个文档；关键词项不适用（公开实例 `public_kb` 仅 3 个公开文档，无私轨内容；文件名白名单 + 独立 storage/collection 已自动核）。

## 证据摘要（review）
- review_session:sess_7ba31255-31ab-47b9-81f5-d455b3e2a011（本轮审查；01:21 DB 快照 32 请求/3.00M，上下文 156.4K；review 档=max，effort 未核）。
- 门禁复核（本会话实跑）：offline 248 passed/11 deselected；ruff check+format 双绿；契约 7 路由/只读 403/公开单页/docs 关闭/seed·smoke 护栏用例随 suite 绿；当前公开实例 health 200、/docs·/documents.html 404、6335/8001 仅 127.0.0.1、无 cloudflared（实查）。
- 成本/代理/模型：实施会话 sess_275bdcee 54 请求/9.33M/上下文 292.1K；workflow 子代理合计 8.69M（RUN1 1697cc14 3.75M + RUN2 20ef3dd6 1.92M + 修订 ae27463e 3.02M）；RUN1 4 子代理（代码/脚本文档/机械修复/报告）+ RUN2 1（实跑取证）+ 修订 1（测试修复，D12 批准）；写域均在 plan.v2/D12；脚本 .zcode 本地存档（gitignore），逐 agent 核对 model() 均为 deepseek-v4.1-flash$low（stage.json implement=low；无项目 models.json）。
- 裁决/报告：D1-D11 按 plan.v2；D12 用户 2026-12-06 批准 `tests/test_answers_integration.py` 临时 collection 隔离修复（保留 all 断言）；report 修复记录对齐 D12；成本行已按会话 DB 修正。
- 未核/疑点：私轨关键词项不适用（公开实例仅 3 个公开文档，用户 2026-12-06 确认；冒烟未提供 --private-keywords 为历史记录）；先文档后代码顺序未核（同一工作区）；api-contract 守卫时序低危（RUN1 探针 422 verified / RUN2 unconfirmed）、默认路径测试不 hermetic、私有 6333 bind 0.0.0.0（均列 current-work 遗留）；公网/Tunnel 未验证（本阶段不做）。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：部署形态定稿=录屏兜底（录屏/README 归 W8）+ 本机公开只读实例就绪（独立 Qdrant 6335/6336 + `data/public-qdrant-storage` + `public_kb` + 三格式 seed + 应用 403 + Qdrant RO key + 公开问答单页）；决策 D1-D12 按 plan.v2（D12 用户批准 integration 测试隔离修复）。
- 留下的契约与文件：`read_only`/`qdrant_api_key` 契约见 docs/context/api-contract.md、core-modules.md；公开实例启动/seed/冒烟/RO 直写/边界核对见 dev-environment.md §6；配置占位见 .env.example；report = docs/context/stages/deploy-rollout/report.md；commit = `<feat-commit-sha>`（review/close = `<review-commit-sha>`）。
- 验收情况：AI 自检 = offline 248 passed + ruff 双绿 + 公开 seed 3 文档/chunk>0 + smoke 11/11 + RO key 直写 3×403 + 私有 integration 8 passed（gate.json）；人工验收 = 用户 2026-12-06 确认 3 个公开文件名 + 公开实例仅 3 文档；关键词项不适用（无私轨内容）；成本 = 实施会话 54 请求/9.33M + workflow 8.69M（review 另计）。
