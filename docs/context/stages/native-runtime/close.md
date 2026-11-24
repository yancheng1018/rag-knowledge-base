# native-runtime · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = b580d676bfe3f220bd5a5c045501c214e122a892（`docs(archive): agent-qa-mode 收尾归档（000493c）+ v0.7.0 版本收口`）
- git status 文件集 = M: .env.example, .gitignore, README.md, docs/context/{api-contract,core-modules,current-work,dev-environment,project-spec,roadmap}.md, pyproject.toml, src/app/{config.py,core/rerank.py}, tests/{test_rerank,test_search_api,test_search_integration}.py, uv.lock; ??: docs/context/stages/native-runtime/（plan/stage/report/gate/close；fix.md 复审通过后已删除）, scripts/start_qdrant.py, tests/test_rerank_integration.py（本清单）
- 状态行原文（审查前）= `> native-runtime：无 Docker 原生启动 + fastembed 本地 rerank（实施中——审查不通过待修复；人工验收通过 2026-11-25）`
- 状态行（本次回写后）= `> native-runtime：无 Docker 原生启动 + fastembed 本地 rerank（审查通过，待人工验收）`
- report 成本节 = 「review 按会话 DB 修正」（实施 219 请求/25.01M）；plan 决策表 D1-D10 在位，D5 用户裁决 2026-11-24（接受 ~6s、阈值 8s）
- 用户人工验收宣告 = 实施会话末轮「通过，你把人工验收了记录进文档，我换会话review」（2026-11-25）；report 已记录私有文档上传 + 易混实体问答通过
- 审查发现与修复 = `build_rerank_client()` 每请求新建（违反 D3 进程内单例）；修复工作流 dwfrun-4e2c2388 改为 `lru_cache(maxsize=1)` + 2 回归用例；复审 unit 218 passed、singleton 探针 exit=0

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = b580d676...；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本标题=「review 按会话 DB 修正」；用户验收宣告在位 | 任一不符即停 |
| 2 | commit 实施产物 | `git add .env.example .gitignore README.md pyproject.toml uv.lock src/app/config.py src/app/core/rerank.py scripts/start_qdrant.py tests/test_rerank.py tests/test_search_api.py tests/test_rerank_integration.py tests/test_search_integration.py docs/context/api-contract.md docs/context/core-modules.md docs/context/dev-environment.md docs/context/project-spec.md docs/context/stages/native-runtime/plan.md docs/context/stages/native-runtime/stage.json docs/context/stages/native-runtime/gate.json`；`git commit -m "feat(native-runtime): #22 去 Docker 原生启动 + fastembed 本地 rerank" -m "Qdrant v1.20.2 原生二进制 + scripts/start_qdrant.py；TEI HTTP 客户端替换为进程内 fastembed ONNX（懒加载+Lock+lru_cache 进程内单例，默认开）；测试/文档同步；不做数据迁移/API 契约"` | 阶段实施产物 |
| 3 | commit 审查回写 | `git add docs/context/stages/native-runtime/report.md docs/context/stages/native-runtime/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(native-runtime): 审查通过 + 成本终值/状态回写（close）" -m "review 发现并修复 rerank 工厂非单例（lru_cache + 2 回归，218 unit）；report/gate 成本按会话 DB 修正（219/25.01M vs 100/12M）；agent/MCP DDG 202 列遗留"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## 2026-11-25 · native-runtime 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/native-runtime/close.md`；roadmap #22 状态→`已完成（2026-11-25）`；current-work 状态行→`> native-runtime：无 Docker 原生启动 + fastembed 本地 rerank（已完成并验收通过，2026-11-25）`（或按 finalize 约定切下一阶段）；v0.8.0 不收口（余 #23），不 bump/tag；`git add -A -- docs/context/archive.md docs/context/roadmap.md docs/context/current-work.md docs/context/stages/native-runtime/close.md`；`git commit -m "docs(archive): native-runtime 收尾归档（<feat-commit-sha>）"`（同填条目 2 sha） | 用户验收宣告后执行 |
| 5 | push | `git push`（条目 2/3/4 三个 commit）；不 tag | 清单内授权；用户验收通过即视为确认 |
| 6 | 版本 | 不 bump/tag（v0.8.0 余 #23） | roadmap v0.8.0 第 2 条未完成 |

## 证据摘要（review）
- review_session:sess_bf20256e-17ca-4f36-b081-ce6adc5315c3（本轮审查，含修复工作流 dwfrun-4e2c2388 子代理；01:06 DB 快照 117 请求/13.39M，上下文 227.1K）。
- 门禁复核（修后本会话实跑）：unit 218 passed/11 deselected；targeted 45 passed；ruff check+format 双绿；singleton `get_rerank_client() is get_rerank_client()` exit=0；契约 7 路由随 unit 绿；integration 修复后未复跑（Qdrant/Ollama 未起）→以 gate.json 修复前记录为准（8 passed/3 skipped，216 deselected）。
- 成本：实施+规划 session:sess_e8d6aee9-8784-402e-9565-2908e73b8367 8 轮/126 请求/21.84M + 子代理 5 个 93 请求/3.16M = 219 请求/25.01M vs 预算 100/12M（219%/208%）；review+fix 另计 117 请求/13.39M。report/gate 已按 DB 修正；超 100% 已记流程缺陷（规划+实施同会话、预算只按实施估），非返工。
- 代理/模型/裁决：实施 5 子代理（RUN1 1 + RUN2 4）+ 修复 1（均 low）；主会话 DB variant=max，匹配执行卡；D1-D10 按 plan，D5 用户裁决 2026-11-24 在位，无新增裁决；用户人工验收 2026-11-25 宣告。
- 未核/疑点：agent/MCP 外部搜索待 DDG 恢复复验（current-work 遗留）；integration 与 live smoke 未在修复后复跑（工厂缓存变更不改检索语义）；AGENTS.md:33、retrieval.py:23、storage.py:44 仍留 TEI 措辞（非本阶段写域，列遗留候选）；workflow 脚本在 .zcode（gitignore）本地存档，diff 三点对照一致但无 git 内存档。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：去 Docker 原生运行形态（Qdrant v1.20.2 原生二进制 + scripts/start_qdrant.py；rerank 由 TEI HTTP 改为 fastembed 进程内 ONNX `BAAI/bge-reranker-base`，默认开）；审查发现并修复工厂非进程单例（lru_cache + 2 回归）；决策 D1-D10 按 plan。
- 留下的契约与文件：rerank 契约见 docs/context/core-modules.md；启动/预热/坑见 docs/context/dev-environment.md；配置 `RERANK_ENABLED`/`RERANK_MODEL` 见 .env.example；report = docs/context/stages/native-runtime/report.md；commit = `<feat-commit-sha>`（review/close = `<review-commit-sha>`）。
- 验收情况：用户人工验收通过（2026-11-25，私有文档 + 易混实体问答）；AI 自检 = 218 unit + 8 integration（修复前）+ 契约 7 路由 + ruff 双绿 + singleton 探针（gate.json）；agent/MCP 外部搜索冒烟未绿（DDG 202 外部阻塞）；成本 219 请求/25.01M vs 预算 100/12M（219%/208%）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD b580d67；文件集一致；状态行/成本标题/验收宣告一致） |
| 2 | commit 实施产物 | 8469d76 |
| 3 | commit 审查回写 | 127e27a |
| 4 | 归档自删 | close.md 删除（本条检查点后再删）；archive commit 488819f |
| 5 | push | origin/main = 8edd3ff（488819f 归档 + 8edd3ff 本表回填） |
| 6 | 版本 | 不 bump/tag（v0.8.0 余 #23） |
