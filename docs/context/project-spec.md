# project-spec · 项目指导规格

> 本文件是本仓库的项目级指导规格：定位、技术栈、周计划、验收标准与范围边界。
> API 契约表单列于 docs/context/api-contract.md，改契约先改该表再动代码。

## 定位与形态

个人知识库 RAG 问答服务：用户上传文档（pdf/md/txt/epub）→ 解析分块 → embedding 入库 → 检索 → rerank → LLM 生成带引用来源的答案。另接 1 个 MCP 真实工具（如 web search）作为 Agent 能力展示。

### 语料（双轨口径）

语料层与 demo 叙事以真实长篇小说为素材（结构感知入库 + 实体卡双索引，回应朴素 RAG 全局聚合短板），双轨口径（2026-10-23 拍板）：

- 公开轨：公版《三国演义》——txt（维基文库古本纯文本）/ pdf（公版文本自制排版，规避现代点校版权）/ md（实体卡产出，天然覆盖第三格式）；第二部《西游记》——txt（维基文库古本纯文本）/ pdf（自制排版），实体卡 md 延后到独立「语料富化」任务；可进仓，提炼能力演示一律跑公开轨。
- 私有轨：《银河英雄传说》——本地部署，永不进仓。
- 红线：银英原文与长引文、RAG 提炼产物（实体卡 / 维基页 / 梗概）一律不公开。

术语区分（corpus-grouping）：**语料**指上述公/私轨内容口径；**corpus** 指文档级自由标签（payload 字段，默认 `default`），用于检索筛选，与轨道划分是两回事。

**L1/L2 验收契约（corpus-onboarding，2026-12-12；RUN2 失败后修订 v3）**

| 层级 | 判据 |
|---|---|
| L1 基础（floor，硬门） | http 10/10；xiyouji：R@10≥0.9、R@5≥0.6、MRR≥0.429、context≥0.95、citation≥1.0、fact≥0.783、answer_ok≥0.3；sanguo：R@10≥1.0、R@5≥1.0、MRR≥0.7、context≥0.95、citation≥1.0、fact≥0.9、answer_ok≥0.8（按 RUN3/RUN0 实测基线，千分位舍入；不回归即通过） |
| L2 富化（目标，不作验收门） | L1 全过 + 实体卡/别名补强（数据层）；目标 MRR@10≥0.6、answer_ok≥0.7、R@5≥0.8；未校准，仅作目标注记 |

- 输入件：txt+pdf；文档级 corpus 标签；alias 组（组名=corpus 标签，无别名建空组）；10q 集（5 类各 2）；required_docs；评测集 sha256 记入评测记录与阶段 gate。
- 说明：L1 是「基础入库可用、不回退」的 floor，不是质量目标；answer_ok/fact/时序排序等质量提升属 L2 或独立阶段，不以本契约宣称达成。组展开拼主句已被 RUN2 证伪，不纳入本契约。
- RUN5 实测（2026-12-14）：两集 L1 全部达成（sanguo 逐项等于 RUN0 控制）；证据 docs/context/stages/corpus-onboarding/{gate.json,report.md}；复评记录 docs/context/eval-record-xiyouji-10q-recheck2.md、docs/context/eval-record-sanguo-10q-recheck4.md。
- 2026-12-14 v0.11.0 诊断口径：可修订题面/事实并另记 hash，仅用于归因与 A/B；本表 L1 门与 #31/#28 旧 10q/hash 不变。

## 技术栈（锁定，不摇摆）

- Python 3.12 + FastAPI + uv
- 向量库：Qdrant 官方原生二进制（v1.20.2，无 Docker；`scripts/start_qdrant.py` 启动）
- rerank：fastembed 进程内本地 ONNX（`BAAI/bge-reranker-base`，无外部服务）
- Embedding + LLM：openai SDK 兼容层接国产 API（DeepSeek / 智谱，成本低）
- 部署（2026-12-05 定稿）：MVP 交付 = 完整录屏 + 快速开始（W8）；同时落地本机**公开只读实例**（独立 Qdrant/storage/collection + 公开轨双作品 5 文件 seed + 应用 403 + Qdrant RO key + 公开问答单页）作为曝光就绪。未来可选 Cloudflare Quick Tunnel 作为零代码入口，只映射应用 8001，不映射 Qdrant；本阶段不启动 Tunnel。约束不变：无公网 IP / 域名 / 服务器

## MVP 范围（8 周，约 10 月中 ~ 12 月初）

| 周 | 内容 |
|---|---|
| W1 | 需求定型、仓库建立（含 AGENTS.md）、FastAPI 骨架、CI |
| W2 | 文档解析 → 分块 → embedding → 入库 |
| W3 | 检索 → 生成核心链路跑通（命令行版） |
| W4 | API 化 + 最简前端 + 答案引用来源标注 |
| W5 | rerank + 混合检索（关键词 + 向量） |
| W6 | MCP 工具接入 + function calling Agent 模式 |
| W7 | 原生启动（qdrant 二进制 + 进程内 rerank）+ 部署上线（方案待定，见技术栈节） |
| W8 | 小评测集（10 问 recall@k）、README 架构图、录演示 |

## 验收标准（MVP，工程部分）

- 可访问 demo：录屏 + 快速开始（兜底）；本机公开只读实例就绪（Tunnel 未来可选）
- 10 个测试问题的评测记录（检索命中 + 答案质量）：评测集 `corpus/eval/sanguo-10q.json`（10 题，5 类各 2），记录 `docs/context/eval-record-sanguo-10q.md`（#13，2026-12-06）
- 第二部公版语料《西游记》10q 基线验收（v3 L1 floor，2026-12-14）：记录 docs/context/eval-record-xiyouji-10q.md（RUN3 基线）/docs/context/eval-record-xiyouji-10q-recheck2.md（RUN5 最终代码）；gate/report=docs/context/stages/second-corpus/{gate.json,report.md}；L2 富化目标未达，不宣称。
- README 含架构图与快速开始

## 加分项（MVP 全部完成才许碰）

多轮对话记忆入 PostgreSQL；评测扩展；前端美化。

## 明确不做

用户系统 / 多租户 / 模型微调 / 过度前端工程 / 风格模仿 / 衍生台本小说化（语料砍项，复活条件 = 本人日后有闲心）。

## 参考资源

- **RAG_Techniques**（github.com/NirDiamant/RAG_Techniques，29.6k★，活跃）：30+ 种 RAG 技术各配可跑 notebook——W2 分块、W5 混合检索/rerank、W8 评测设计前对照选型，本项目最直接的参考库
- **llm-course**（github.com/mlabonne/llm-course，83k★）：LLM 工程课树——RAG 与部署章节选读补理论，微调等超范围部分跳过
- **hello-agents**（github.com/datawhalechina/hello-agents，81k★，中文，活跃）：Agent 原理与实践——W6 MCP/function calling 前对照
