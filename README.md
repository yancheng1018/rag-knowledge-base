# rag-knowledge-base

个人知识库 RAG 问答服务：上传文档（pdf/md/txt）→ 解析分块 → embedding 入库 → 检索 → LLM 生成带引用来源的答案。

技术栈：Python 3.12 · FastAPI · uv · Qdrant 原生二进制 · fastembed 本地 ONNX rerank · openai SDK 兼容层（国产 LLM API）。

## 快速开始

```bash
git clone https://github.com/yancheng1018/rag-knowledge-base.git
cd rag-knowledge-base
uv sync
uv run uvicorn app.main:app --reload
```

启动后访问 `http://127.0.0.1:8000/health`，返回 `{"status":"ok"}` 即为正常。

## 语料

双轨语料：公开轨 = 公版《三国演义》三格式语料（txt / pdf / 实体卡 md，见 [corpus/](corpus/README.md)）；私有轨 = 本地部署、不入仓。

**为什么放公版书**：一是版权安全——公版书无点校权风险，可公开、可复现、可随仓分发；二是长篇真实语料——120 回章节结构天然适配结构感知分块与实体卡双索引，正好回应朴素 RAG 对全书型问题的全局聚合短板。

红线：私有轨原文与提炼产物不公开。详见 [corpus/README.md](corpus/README.md)。

## 进度（8 周 MVP）

| 周 | 内容 | 状态 |
|---|---|---|
| W1 | 需求定型、仓库建立、FastAPI 骨架、CI | 完成 |
| W2 | 文档解析 → 分块 → embedding → 入库 | 完成 |
| W3 | 检索 → 生成核心链路（命令行版） | 完成 |
| W4 | API 化 + 最简前端 + 引用来源标注 | 部分完成（API 化与引用标注已提前完成；最简前端规划 v0.5.0） |
| W5 | rerank + 混合检索（关键词 + 向量） | 部分完成（rerank 已完成；混合检索规划 v0.6.0） |
| W6 | MCP 工具接入 + function calling Agent 模式 | 实现完成（#20 已验收；#21 Agent 模式已实现，待验收） |
| W7 | 原生启动（qdrant 二进制 + 进程内 rerank）+ 部署上线 | 未开始（v0.8.0） |
| W8 | 小评测集、README 架构图、录演示 | 未开始（v0.9.0） |

> v0.6.0 混合检索 + 别名查询改写已完成（2026-11-12）；当前施工版本 v0.7.0 MCP Agent
> （#20 已验收；#21 Agent 模式已实现，待验收），详见 docs/context/roadmap.md。

## API

契约已在 W1 锁定，7 条路由现已全部实现。

| 方法 | 路径 | 实现周 |
|---|---|---|
| GET | /health | W1 |
| POST | /api/documents | W2 |
| GET | /api/documents | W2 |
| GET | /api/documents/{doc_id} | W2 |
| DELETE | /api/documents/{doc_id} | W2 |
| POST | /api/search | W3 |
| POST | /api/answers | W3 |

`POST /api/answers` 支持 `mode: "agent"`（缺省 `"rag"`）：模型可调用 MCP 搜索补充外部
信息，响应额外返回 `external_sources`（`[W1]…`，与文档 `citations` 分列）；详见
[docs/context/api-contract.md](docs/context/api-contract.md)。
