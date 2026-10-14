# rag-knowledge-base

个人知识库 RAG 问答服务：上传文档（pdf/md/txt）→ 解析分块 → embedding 入库 → 检索 → LLM 生成带引用来源的答案。

技术栈：Python 3.12 · FastAPI · uv · Qdrant · openai SDK 兼容层（国产 LLM API）。

## 快速开始

```bash
git clone https://github.com/yancheng1018/rag-knowledge-base.git
cd rag-knowledge-base
uv sync
uv run uvicorn app.main:app --reload
```

启动后访问 `http://127.0.0.1:8000/health`，返回 `{"status":"ok"}` 即为正常。

## 进度（8 周 MVP）

| 周 | 内容 | 状态 |
|---|---|---|
| W1 | 需求定型、仓库建立、FastAPI 骨架、CI | 进行中 |
| W2 | 文档解析 → 分块 → embedding → 入库 | 未开始 |
| W3 | 检索 → 生成核心链路（命令行版） | 未开始 |
| W4 | API 化 + 最简前端 + 引用来源标注 | 未开始 |
| W5 | rerank + 混合检索 | 未开始 |
| W6 | MCP 工具接入 + function calling Agent | 未开始 |
| W7 | Docker compose + 部署上线 | 未开始 |
| W8 | 评测集、架构图、演示录屏、简历条目 | 未开始 |

## API

契约已在 W1 一次锁定（详见 `project-b-spec.md` 契约表）；未实现端点返回 501。

| 方法 | 路径 | 实现周 |
|---|---|---|
| GET | /health | W1 |
| POST | /api/documents | W2 |
| GET | /api/documents | W2 |
| GET | /api/documents/{doc_id} | W2 |
| DELETE | /api/documents/{doc_id} | W2 |
| POST | /api/search | W3 |
| POST | /api/answers | W3 |
