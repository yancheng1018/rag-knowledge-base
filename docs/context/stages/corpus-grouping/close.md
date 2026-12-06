# corpus-grouping · close

## 前提（执行前逐条校验，任一不符即停）
- HEAD = 405acc702e2772b599cd39d44ff96c5eda4a853d（`docs(archive): epub-ingest 收尾归档（4bacfac）`）
- git status 文件集 = M: .env.example, docs/context/{api-contract,core-modules,current-work,project-spec,roadmap}.md, src/app/api/{answers,documents,search}.py, src/app/core/{query_expansion,retrieval,storage}.py, src/app/static/{documents,index}.html, tests/{conftest,test_answers_api,test_documents_api,test_query_expansion,test_retrieval,test_search_api,test_search_integration,test_static_frontend,test_storage}.py；??: docs/context/stages/corpus-grouping/（plan.md/plan.v2.md/stage.json/gate.json/handoff.md/report.md/close.md）（本清单）
- 状态行原文（审查前）= `> corpus-grouping：多语料分组与检索筛选（实施中；v2 契约 RUN1/RUN2 完成，待审查）[2/3]`
- 状态行（本次回写后）= `> corpus-grouping：多语料分组与检索筛选（审查通过，待人工验收）[2/3]`
- report 成本行 = 「review 按会话 DB 修正」（实施会话 47 请求/6.16M/上下文峰值≈229.3K；workflow 子代理合计 6,262,073）
- 审查结论 = AI 自检全绿，无 fix.md；report 3 处疑点经核均符合 plan.v2（`{}`→default 组、集成测试仅驱动过滤链路、index 下拉按已出现语料），不阻塞；人工验收 1 项（私轨真实分组）待用户

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 前提校验 | `git rev-parse HEAD` = 405acc7…；`git status --short` 与上文件集一致；状态行=回写后原文；report 成本行=「review 按会话 DB 修正」 | 任一不符即停 |
| 2 | commit 实施产物 | `git add .env.example docs/context/api-contract.md docs/context/core-modules.md docs/context/project-spec.md docs/context/stages/corpus-grouping/plan.md docs/context/stages/corpus-grouping/plan.v2.md docs/context/stages/corpus-grouping/stage.json docs/context/stages/corpus-grouping/gate.json docs/context/stages/corpus-grouping/handoff.md src/app/api/answers.py src/app/api/documents.py src/app/api/search.py src/app/core/query_expansion.py src/app/core/retrieval.py src/app/core/storage.py src/app/static/documents.html src/app/static/index.html tests/conftest.py tests/test_answers_api.py tests/test_documents_api.py tests/test_query_expansion.py tests/test_retrieval.py tests/test_search_api.py tests/test_search_integration.py tests/test_static_frontend.py tests/test_storage.py`；`git commit -m "feat(corpus-grouping): #27 多语料分组与检索筛选" -m "DocumentRecord.corpus/payload/旧点 .get 兼容；hybrid 双 prefetch+顶层同 filter（显式 must match、default should[match,is_empty]、None 无 filter）；retrieval 透传；documents corpus（403→strip→default→422）、search/answers（before-validator strip→None,max_length=64）；query_expansion 分组 schema（扁平→default、分组按 corpus、坏表 warning+空、无过滤并集排序后覆盖）；前端 documents 上传控件/列/详情、index 语料下拉；docs api-contract/core-modules/project-spec/.env.example 同步；299 passed + 真 Qdrant alpha/default/旧点过滤矩阵"` | 阶段实施产物；D1-D12 |
| 3 | commit 审查回写 | `git add docs/context/stages/corpus-grouping/report.md docs/context/stages/corpus-grouping/close.md docs/context/current-work.md docs/context/roadmap.md`；`git commit -m "docs(corpus-grouping): 审查通过 + 成本按会话 DB 修正/状态回写（close）" -m "report 成本按会话 DB 修正（47 请求/6.16M/上下文 229.3K + workflow 6,262,073）；状态行/roadmap 回写审查通过待验收；close 列 commit/push 清单"` | 清单内授权（roadmap 2026-10-15 拍板） |
| 4 | 归档自删 | 用户宣告阶段验收通过后：将「固定尾条目」3 行追加至 `docs/context/archive.md` 的 `## <验收日期> · corpus-grouping 收尾` 节（`<feat-commit-sha>` / `<review-commit-sha>` 填条目 2/3 的 sha）；`rm docs/context/stages/corpus-grouping/close.md`；roadmap #27 状态→`已完成（<验收日期>）`；current-work 状态行→`> corpus-grouping：多语料分组与检索筛选（已完成并验收通过，<验收日期>）[2/3]`；收尾待办→`> 无`；不 bump 版本（v0.9.0 仍有 #13，版本收口时再统一 bump 0.9.0） | 用户验收通过；#27 功能线完成 |
| 5 | push | `git push`（条目 2/3 两个 commit；若 finalize 新增归档 commit 一并 push） | 清单内授权；用户验收通过即视为确认 |

## 人工验收
- 自动可验部分：合成文档逐语料+旧点过滤矩阵（gate `real_qdrant_filter` 1 passed；含 unknown→200 []）、299 单测、契约 7 路由严格等于——已自动验证，划掉。
- 待用户：本地私轨真实分组（plan.v2.md 人工验收表）——现场 http://127.0.0.1:8000（AI 起 Qdrant/Ollama/app 并预热）；用户自备私轨文件与标签；AI 不读私轨内容、不代填标签。已入库旧文档可按 doc_id 打标签（`<doc_id>`/`<标签>` 由用户填，不入档）：
  `uv run python -c "from qdrant_client import QdrantClient; from qdrant_client.models import Filter, FieldCondition, MatchValue; from app.config import settings; c=QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None); c.set_payload(collection_name=settings.qdrant_collection, payload={'corpus':'<标签>'}, points=Filter(must=[FieldCondition(key='doc_id', match=MatchValue(value='<doc_id>'))]))"`

## 证据摘要（review）
- review_session:sess_cd5ad44a-a179-4611-aff1-27e64372ccb4｜total≈3.66M/请求=47｜上下文峰值≈122.8K（截至 close 写入）；review 档=max，effort 未核。
- 门禁复核（本会话实跑）：`pytest -m "not integration"` 299 passed/12 deselected；ruff check+format 双绿；`pytest -k corpus`（真 Qdrant 6333）1 passed；契约 7 路由严格等于（含在 299）。
- 代理/模型：实施 workflow dwfrun-9db9c019… 共 8 子代理，4 个有产出（后端 4,154,282、前端与集成 1,936,897、门禁 26,560、报告 144,334；4 个修复员未实际运行），合计 6,262,073；逐 agent `model()` = flash$low（第 3 轮 repair flash$high），与 model-tiers low/high 一致；无 models.json；脚本 .zcode 本地存档（gitignore）。
- 裁决/报告：D1-D12 均为规划期定稿，无新增裁决；report 成本行按会话 DB 修正；report 3 疑点经核符合 plan.v2；无 fix.md。
- 未核/低危：上下文峰值为 DB 快照近似；stage.json `plan` 仍指 plan.md（实施依据 plan.v2.md），未改；端点级 embedding+LLM 端到端未跑；人工验收待用户。

## 固定尾条目（finalize 追加 archive 后自删本文件）
- 做了什么：多语料分组与检索筛选（#27）按 plan.v2 实施：DocumentRecord/payload corpus + 旧点 default 兼容 + hybrid 双 prefetch/顶层同 filter；documents 上传 corpus（403→strip→default→422）；search/answers corpus（strip→None/max_length=64）+ 别名按语料分组；前端 documents 控件/列/详情 + index 语料下拉；docs 四处同步；D1-D12 按 plan。
- 留下的契约与文件：API corpus 契约见 docs/context/api-contract.md；storage/retrieval/query_expansion 语义见 docs/context/core-modules.md；语料术语区分见 docs/context/project-spec.md；别名分组 schema 见 .env.example；report = docs/context/stages/corpus-grouping/report.md；commit = `<feat-commit-sha>`（review/close = `<review-commit-sha>`）。
- 验收情况：AI 自检 = 299 passed + ruff 双绿 + 真 Qdrant alpha/default/旧点过滤矩阵 1 passed/unknown 200 [] + 契约 7 路由严格等于（gate.json）；人工验收 = 本地私轨真实分组（<验收日期> 用户确认，标签/路径不入档）；成本 = 实施会话 47 请求/6.16M + workflow 子代理 6,262,073（review 另计）；裁决 ID = D1-D12。
