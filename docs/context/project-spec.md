# project-spec · 项目指导规格

> 本文件是本仓库的项目级指导规格：定位、技术栈、周计划、验收标准与范围边界。
> API 契约表单列于 docs/context/api-contract.md，改契约先改该表再动代码。

## 定位与形态

个人知识库 RAG 问答服务：用户上传文档（pdf/md/txt）→ 解析分块 → embedding 入库 → 检索 → rerank → LLM 生成带引用来源的答案。另接 1 个 MCP 真实工具（如 web search）作为 Agent 能力展示。

## 技术栈（锁定，不摇摆）

- Python 3.12 + FastAPI + uv
- 向量库：Qdrant（docker 单容器）
- Embedding + LLM：openai SDK 兼容层接国产 API（DeepSeek / 智谱，成本低）
- 部署：docker compose 一键起 + 公网可访问 demo。方案待定（约束：无公网 IP / 域名 / 服务器）——候选：① 免费托管（HuggingFace Spaces / Render 类，零成本）② 轻量 VPS 租用（¥几十/月，兼得 VPS 运维经验）③ Cloudflare Tunnel；W7 前研究定，兜底 = 完整录屏 + 快速开始

## MVP 范围（8 周，约 10 月中 ~ 12 月初）

| 周 | 内容 |
|---|---|
| W1 | 需求定型、仓库建立（含 AGENTS.md）、FastAPI 骨架、CI |
| W2 | 文档解析 → 分块 → embedding → 入库 |
| W3 | 检索 → 生成核心链路跑通（命令行版） |
| W4 | API 化 + 最简前端 + 答案引用来源标注 |
| W5 | rerank + 混合检索（关键词 + 向量） |
| W6 | MCP 工具接入 + function calling Agent 模式 |
| W7 | Docker compose + 部署上线（方案待定，见技术栈节） |
| W8 | 小评测集（10 问 recall@k）、README 架构图、录演示 |

## 验收标准（MVP，工程部分）

- 可访问 demo（公网方案待定，见技术栈节；兜底 = 完整录屏 + 快速开始）
- 10 个测试问题的评测记录（检索命中 + 答案质量）
- README 含架构图与快速开始

## 加分项（MVP 全部完成才许碰）

多轮对话记忆入 PostgreSQL；评测扩展；前端美化。

## 明确不做

用户系统 / 多租户 / 模型微调 / 过度前端工程。

## 参考资源

- **RAG_Techniques**（github.com/NirDiamant/RAG_Techniques，29.6k★，活跃）：30+ 种 RAG 技术各配可跑 notebook——W2 分块、W5 混合检索/rerank、W8 评测设计前对照选型，本项目最直接的参考库
- **llm-course**（github.com/mlabonne/llm-course，83k★）：LLM 工程课树——RAG 与部署章节选读补理论，微调等超范围部分跳过
- **hello-agents**（github.com/datawhalechina/hello-agents，81k★，中文，活跃）：Agent 原理与实践——W6 MCP/function calling 前对照
