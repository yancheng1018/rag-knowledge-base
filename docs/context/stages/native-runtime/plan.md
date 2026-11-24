# native-runtime · plan

plan_session:sess_e8d6aee9-8784-402e-9565-2908e73b8367

## 目标
去 Docker 化运行形态（#22，含 #7 冒烟）：Qdrant 改官方原生二进制；rerank 由 TEI HTTP 容器改为进程内 fastembed 本地 ONNX（`BAAI/bge-reranker-base`，同款模型）。两项先探针，通过才落地。

## 范围
- 探针 RUN1：qdrant v1.20.2 原生二进制启动 + 原生环境 `pytest -m integration` 全绿；fastembed CPU 延迟实测（不改仓库源码/pyproject）
- 改 `src/app/core/rerank.py`（FastEmbedRerankClient 替换 TEIRerankClient；`RerankClient`/`RerankError`/`RerankResult` 保留）、`src/app/config.py`（增 `rerank_model`、删 `rerank_base_url`/`rerank_timeout_seconds`、`rerank_enabled` 默认 true）
- 增 `scripts/start_qdrant.py`（启动+健康等待）；`pyproject.toml` 增 `fastembed>=0.9.1,<1`；`.gitignore` 增 `tools/`
- 测试：重写 `tests/test_rerank.py`（fake encoder）、增 `tests/test_rerank_integration.py`、改 `tests/test_search_integration.py`（去 TEI 探活/改名）
- 文档：core-modules rerank 节、api-contract 措辞、dev-environment（服务/启动/预热/坑）、project-spec 技术栈+部署+W7、README W7、.env.example
- 不做：API 契约表/路由/前端/embedding/generation；旧 Docker 卷数据迁移；#23 部署选型（另阶段）

## 不变量
- 7 路由与响应字段不变；score 双语义不变；`RerankError→502` 映射不变
- 默认测试全离线；单测不下载/不加载模型
- 旧 Docker 容器/卷/镜像不删除（仅停止；数据不自动迁移，重传/seed 重建）
- 探针失败即停并上报：qdrant→升级 research/Qdrant Cloud；rerank→SiliconFlow/关闭（重规划，不硬推）

## 验收
- 探针：原生 qdrant `GET /collections` 200；`RERANK_ENABLED=false pytest -m integration` 全绿（记录 skip）；fastembed 20×800 字 warm rerank ≤8s、加载 ≤180s（下载另计，记中位/最大）
- 单测+ruff 全绿；真实 fastembed 判序 integration 通过；路由契约仍 7 条
- 原生冒烟（#7）：health/上传/检索（rerank 分降序）/问答 rag/agent/MCP smoke 全绿
- 人工：真实语料问答观感 + 首调用冷启动体感

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | 删除 TEIRerankClient 与 httpx 实现，不保留 provider 开关；`RerankClient` Protocol 不变 | 目标运行时已无 Docker/TEI，单供方最简；git 可回溯 |
| D2 | `rerank_enabled` 默认改 true；增 `rerank_model`；删 `rerank_base_url`/`rerank_timeout_seconds` | 进程内无外部依赖，rerank 是 #13 易混实体考察点；旧 .env 多余键被 extra=ignore 忽略 |
| D3 | fastembed 懒加载 + 进程内单例 + `threading.Lock`；首次调用下载/加载（约 1GB） | 启动零成本、CI 离线；并发首调用只加载一次 |
| D4 | `start_qdrant.py` 只启动不下载；二进制 `tools/qdrant/`（gitignore），storage=`data/qdrant-storage` | 脚本确定性、无网络逻辑；与旧 Docker 卷隔离 |
| D5 | 探针阈值：20×800 字 warm rerank ≤8s（记中位/最大）；加载 ≤180s（下载另计） | 2026-11-24 探针实测 6.74/7.07/6.67s（加载 9.4s），用户裁决接受（保 20 候选、不动召回）；失败仍按不变量兜底 |
| D6 | 旧 Docker 卷不迁移不删除；探针/验收用新 storage 重传语料 | roadmap 明示；删除不可逆 |
| D7 | 分数序列：fastembed 按输入序返分→客户端排序降序+截断 top_n（对齐旧协议） | retrieval 不改；index 仍指输入下标 |
| D8 | `rerank_model` 默认 `BAAI/bge-reranker-base`；缓存走 fastembed 默认，镜像用 `HF_ENDPOINT` | 同款模型零质量跳变；不新增缓存配置键 |
| D9 | 探针用 `uv run --with fastembed`（不写 pyproject），实施 RUN 才正式加依赖 | 探针失败仓库零残留 |
| D10 | Qdrant 固定 v1.20.2（release asset 已核对），脚本不自带更新 | 可复现；升级另议 |

## 执行卡
RUN1=前置探针，失败即停；RUN2=实施+全量验证。工作流子代理串 implement→check→repair→report；repair 仅机械修复，涉语义停报。
| RUN | 档位 | 执行方式 | 写域 | 预算(请求/M) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理（只读源码+原样运行命令+项目外探针脚本） | `tools/qdrant/`、`data/qdrant-storage/`、`/tmp` 探针；不改源码/pyproject；gate.json probe 段 | 25/3 |
| RUN2 | low | 工作流子代理（实施→门禁→repair→report） | src/app/{config.py,core/rerank.py}、scripts/start_qdrant.py、pyproject.toml、.gitignore、tests/{test_rerank,test_rerank_integration,test_search_integration}.py、docs/context/{core-modules,api-contract,dev-environment,project-spec}.md、README.md、.env.example、stages/native-runtime/{gate.json,report.md} | 75/9 |
- 预算依据：代码量小于 #20/#21（1 模块替换+1 脚本），探针为新增；总 100/12M。
- RUN1 数值（加载/中位/最大）写 gate.json，RUN2 开工前确认 probe 全绿；每 RUN 收尾 report 记本会话 id + DB 快照，report 只消费 gate.json。
- RUN1 集成跑 `RERANK_ENABLED=false`（旧 TEI 链路不在探针范围）；rerank 真实链路归 RUN2 全量 integration。

## 测试用例
| 用例 | 输入 | 预期/断言 | 文件 |
|---|---|---|---|
| 排序与截断 | fake encoder 分 [0.1,0.9,0.5]，top_n=2 | index 1,2 序；score 降序；len=2 | tests/test_rerank.py |
| 并列稳定 | 同分 3 条 | 保持输入序 | 同上 |
| 空文档 | documents=[] | [] 且不触发 encoder | 同上 |
| 推理异常 | encoder 抛 RuntimeError | RerankError 含原因 | 同上 |
| 分数坏形状 | 条数不符 / 非数值 | RerankError | 同上 |
| 编排回归 | FakeReranker | score 替换、空短路、原序不变 | tests/test_retrieval.py（不改） |
| API 502 | FakeReranker 抛错 | /api/search 502 | tests/test_search_api.py（回归） |
| 真实模型判序 | 3 文档，相关项居中，top_n=2 | 相关项升至第一 | tests/test_rerank_integration.py（新） |
| 原生检索/问答 | 真 qdrant+ollama+fastembed | 上传/检索/问答全绿，score 降序 | tests/*_integration.py（改 TEI skip） |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run pytest tests/test_rerank.py tests/test_retrieval.py tests/test_search_api.py -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run pytest -m integration -q -rs`（原生 qdrant + Ollama + fastembed 已缓存）
- 原生冒烟：`uv run python scripts/start_qdrant.py` → 上传/检索/问答/MCP smoke

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 真实语料问答观感 + 首次加载体感 | 需用户私有轨语料与主观相关性判断；冷启动可接受度属个人体感 | http://127.0.0.1:8000/（原生 qdrant+Ollama 已起，模型已预下载） | 上传 1 份私有文档→问 2 个问题（含 1 个易混实体） | 答案引用切题、排序合理；首问等待可接受（记录秒级） | 5min |
