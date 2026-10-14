# rag-knowledge-base

个人知识库 RAG 问答服务：上传文档（pdf/md/txt）→ 分块 → embedding → Qdrant → 检索 → rerank → LLM 生成带引用答案。

## 常用命令

| 动作 | 命令 |
|---|---|
| 装依赖 | `uv sync` |
| 起服务 | `uv run uvicorn app.main:app --reload` |
| 测试 | `uv run pytest -m "not integration"` |
| Lint | `uv run ruff check . && uv run ruff format --check .` |

## 模块索引

| 路径 | 职责 | 状态 |
|---|---|---|
| src/app/main.py | app 工厂 + 路由挂载 + /health | W1 |
| src/app/config.py | 配置（pydantic-settings，.env） | W1 |
| src/app/api/documents.py | 文档上传/列表/详情/删除 | W2 |
| src/app/api/search.py | 仅检索端点 | W3 |
| src/app/api/answers.py | 问答端点（引用来源） | W3 |
| src/app/core/ | parsing/chunking/embedding/retrieval/generation 等领域模块 | W2 起逐周建 |

## 约定

- src layout；API 一律 `/api` 前缀；未实现端点返回 501，不删路由
- stub 端点固定写法：无请求参数、返回类型 `None`，函数体只 `raise HTTPException(501, detail="Not implemented")`
- 契约测试路由收集须递归展开 `_IncludedRouter`（FastAPI ≥0.143）并排除框架自带 4 条默认路由，断言保持严格等于契约表（见 tests/test_api_contract.py）
- 配置只走 .env（模板见 .env.example），密钥永不入库
- 测试不依赖外部服务；需真实 Qdrant/LLM 者标 `integration`，CI 跳过
- API 契约变更须先改规格再动代码（规格迁入本仓库后在此登记路径）
