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
| src/app/api/answers.py | 问答端点（RAG 默认 / opt-in Agent 模式，引用+外部来源） | W3 |
| src/app/core/ | parsing/chunking/embedding/retrieval/generation/tools/agent 等领域模块 | W2 起逐周建 |
| src/app/static/ | 静态前端页面（问答页/文档管理页，自包含 HTML） | W4 |

## 按需加载索引

| 任务场景 | 读取文件 |
|---|---|
| 新增/修改端点、改契约表、动 stub 或契约测试 | docs/context/api-contract.md |
| 改动 parsing/chunking/embedding/generation/tools/agent 模块、embedding 错误契约、供方切换、storage 模块 | docs/context/core-modules.md |
| 查项目定位、技术栈锁定、语料口径、8 周周表、MVP 验收标准、范围边界（明确不做/加分项）、参考资源 | docs/context/project-spec.md |
| 人工验收备环境：起 Qdrant/TEI/Ollama/应用、模型预热、冒烟 | docs/context/dev-environment.md |

## 约定

- src layout；API 一律 `/api` 前缀；未实现端点返回 501，不删路由（详见 docs/context/api-contract.md）
- stub 端点固定写法：无请求参数、返回类型 `None`、函数体只 `raise HTTPException(501, detail="Not implemented")`（详见 docs/context/api-contract.md）
- 契约测试路由收集须递归展开 `_IncludedRouter`（FastAPI ≥0.143）、排除框架自带 4 条默认路由，断言保持严格等于契约表（详见 docs/context/api-contract.md）
- 配置只走 .env（模板见 .env.example），密钥永不入库（详见 docs/context/api-contract.md）
- 测试不依赖外部服务；需真实 Qdrant/LLM 者标 `integration`，CI 跳过（详见 docs/context/api-contract.md）
- API 契约变更须先改规格再动代码（契约表见 docs/context/api-contract.md；项目定位/技术栈/周表/验收标准见 docs/context/project-spec.md）
- 环境能力断言：探测失败只报「X 在 <路径/端口> 不可达」的探测事实，禁推「本机没有/无法 X」；断「未安装」前核查常见安装位置（Program Files、AppData\Local\Programs，Docker Desktop 等 GUI 式安装不进 PATH），断「服务起不了」前先试拉起既有容器/二进制
- 性能相关默认值（模型档位/超时/批大小）：定稿须有一次贴近真实用法的实测佐证，「已装/在列表」≠「跑得动」

## 用户级工作流绑定

供用户级命令（~/.zcode/commands/）解析本项目上下文用：
- 当前状态入口：docs/context/current-work.md
- 项目 roadmap 文件：docs/context/roadmap.md
- 项目 roadmap 归档：docs/context/roadmap-archive.md
- 文档目录：docs/context/ —— {{stage}}.spec/.fix/.report/.close 与 research.* 均在此
- 归档文件：docs/context/archive.md
- 模块知识索引：即上方「按需加载索引」表
