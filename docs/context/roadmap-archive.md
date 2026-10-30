# Roadmap Archive · rag-knowledge-base 终态归档

> 只追加。自 roadmap.md 移入的终态版本集/条目原样保留表格形态，注明移入日期；
> 活跃 roadmap 不留终态内容。

## v0.1.0 · 骨架与契约（W1）【已完成】

> 主题：FastAPI 骨架 + API 契约 stub + 契约测试 + CI。建立于 2026-10-15（建册追认），
> 移入 2026-10-15。
> 注：本版本系工作流模板落地前完成，未走 /review-spec 收口与人工验收门禁；完成情况以
> git log（bc71d08、755ae99，2026-10-15）为准，追认待用户。

| 顺序 | # | 条目 | 状态 | 方向结论要点 | 来源 |
|------|---|------|------|-------------|------|
| 1 | 1 | FastAPI 骨架（app 工厂 + 路由挂载 + /health）与配置（pydantic-settings + .env） | 已完成(2026-10-15) | src layout；配置只走 .env（模板 .env.example），密钥永不入库 | AGENTS.md 模块索引 W1 |
| 2 | 2 | API 契约 stub（6 端点返回 501）+ 契约测试 + CI | 已完成(2026-10-15) | 契约表 7 路由严格锁定（含 /health）；stub 固定写法与路由收集机制见 docs/context/api-contract.md | AGENTS.md 约定 / 契约测试 |

## v0.2.0 · 文档接入（W2）【已完成 2026-10-23】

> 主题：上传文档 → 解析 → 分块 → embedding → Qdrant 入库，文档管理端点落地。
> 移入 2026-10-23（#3、#4 收口移入）。

| 顺序 | # | 条目 | 状态 | 方向结论要点 | 来源 |
|------|---|------|------|-------------|------|
| 1 | 3 | parsing / chunking / embedding 领域模块（src/app/core/） | 已完成(2026-10-23) | pdf/md/txt 解析、字符窗口分块、OpenAI 兼容 embedding 客户端（默认本地 Ollama qwen3-embedding:0.6b）；模块契约见 docs/context/core-modules.md；实施=工作流 GLM-5.3-Flash 2026-10-23，/review-spec 审查通过待人工验收 | AGENTS.md 模块索引 W2 |
| 2 | 4 | 文档管理端点落地（POST/GET/GET id/DELETE /api/documents） | 已完成(2026-10-23) | 依赖 #3；501 stub 已在位，逐个替换实现，不删路由（契约机制见 api-contract.md） | AGENTS.md 模块索引 W2 |

## v0.3.0 · 检索问答（W3）【已完成 2026-10-30】

> 主题：检索 → rerank → LLM 生成带引用答案。建立于 2026-10-15；共 2 条，按表序施工；
> 版本号建议 minor。前置=v0.2.0（Qdrant 内有数据才有检索问答）。
> 移入 2026-10-30（#5、#6 收口移入）。

| 顺序 | # | 条目 | 状态 | 方向结论要点 | 来源 |
|------|---|------|------|-------------|------|
| 1 | 5 | 检索链路与端点落地（POST /api/search：Qdrant 检索 + rerank） | 已完成（2026-10-30） | 依赖 v0.2.0 入库数据；需真实 Qdrant 的测试标 `integration`，CI 跳过 | AGENTS.md 模块索引 W3 |
| 2 | 6 | 问答链路与端点落地（POST /api/answers：生成带引用来源） | 已完成（2026-10-30） | 依赖 #5；generation 模块随本条建立，答案须附引用来源 | AGENTS.md 模块索引 W3 |

