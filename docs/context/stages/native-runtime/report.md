# native-runtime · report

session:sess_e8d6aee9-8784-402e-9565-2908e73b8367

## 交付
- pyproject.toml / uv.lock：`uv add "fastembed>=0.9.1,<1"` 成功（fastembed==0.9.1，onnxruntime 等 16 包，无需代理）
- src/app/core/rerank.py：删除 TEIRerankClient/httpx，保留 RerankError/RerankResult/RerankClient Protocol；新增 FastEmbedRerankClient（懒加载 import + threading.Lock 双检单例、encoder 可注入、空 documents 直接 []、encoder 分同序→稳定降序+top_n 截断、条数不符/非数值/加载/推理全包 RerankError）、build_rerank_client() 读 settings.rerank_model，并以 lru_cache(maxsize=1) 返回进程内单例（每请求依赖复用同一客户端）
- src/app/config.py：新增 rerank_model="BAAI/bge-reranker-base"，删除 rerank_base_url/rerank_timeout_seconds，rerank_enabled 默认 True
- scripts/start_qdrant.py（新）：仅 stdlib+argparse；--binary 按平台默认 tools/qdrant/qdrant[.exe]、--storage data/qdrant-storage、--url http://localhost:6333；已在运行 exit 0、二进制缺失打印 v1.20.2 release URL 并 exit 1、QDRANT__STORAGE__STORAGE_PATH + DETACHED_PROCESS/CREATE_NEW_PROCESS_GROUP（非 win32 用 start_new_session）分离启动、轮询 /collections 60s、成功打印一行；.gitignore 增 tools/
- tests/test_rerank.py：重写为 FakeEncoder（排序截断、并列保输入序、空文档不触发 encoder、空文档不加载模型、encoder 异常含原因、分数条数不符、非数值含 bool）——8 用例全绿（含工厂进程内单例）；tests/test_search_api.py +1（get_rerank_client 复用）
- tests/test_rerank_integration.py（新）：pytestmark=integration；3 文档相关项居中，build_rerank_client() 真实模型 top_n=2 断言 index==1 且 score 降序；tests/test_search_integration.py 删 TEI 探活与 rerank_base_url，改名 test_search_rerank_real_fastembed
- docs/context/core-modules.md + api-contract.md：rerank 节重写（进程内 ONNX、懒加载+Lock、排序截断、RerankError、缓存/HF_ENDPOINT、首调用约 8s、旧 TEI 退役）；score/流程/502 措辞改 fastembed、默认开
- docs/context/dev-environment.md：服务清单/启动序列改原生 qdrant + 进程内 rerank；新增 v1.20.2 下载、start_qdrant.py、fastembed 预热、旧容器 stop 不删、storage 重建；保留 Ollama/编码/MCP 坑
- project-spec.md + README.md + .env.example：技术栈 Qdrant 原生 + fastembed；部署去 compose（倾向 Tunnel）；W7 行；RERANK_ENABLED=true + RERANK_MODEL，删 BASE_URL/TIMEOUT
- 自检：`uv run pytest -m "not integration" -q` → 218 passed, 11 deselected；`uv run ruff check .` → All checks passed；`uv run ruff format --check .` → 55 files already formatted
- 脚本分支实证：`uv run python scripts/start_qdrant.py`（qdrant 已在 6333 运行）→ 打印「qdrant 已在运行」EXIT=0；`--url http://localhost:6399 --binary does/not/exist` → 打印缺失路径+v1.20.2 URL EXIT=1

修复通道：review 发现工厂未做进程内单例（每请求重建客户端→重复加载 ONNX），已改 `lru_cache(maxsize=1)` 并补 2 个回归用例（tests/test_rerank.py、tests/test_search_api.py，2026-11-25）。

## 门禁（gate.json）
- unit: uv run pytest -m "not integration" -q -> exit=0 218 passed, 11 deselected in 0.98s；singleton: get_rerank_client() is get_rerank_client() -> exit=0
- lint: uv run ruff check . / ruff format --check . -> exit=0
- integration round1: exit=0 8 passed, 3 skipped, 216 deselected in 24.78s（修复前；修复后未复跑）
- agent integration exit=1（DDG 202 无来源）；mcp smoke exit=0 但无结果（DDG 202）
- live smoke: health 200 / upload 201 / search 200（1 条，rerank 6.147）/ answers 200（[1]，1 citation）

## 探针
- 原生 qdrant 1.20.2；RERANK_ENABLED=false pytest -m integration 全绿
- fastembed：loadMs=9423；warm runsMs=[6735,7066,6672]；中位 6735ms / 最大 7066ms；topIndexes=[9,0,1]

## 人工验收
- 2026-11-25 用户宣告通过：私有文档上传 → 具体事实题 + 别名问法；答案引用 [1][2] 切题、无编造；首次 rerank 加载等待可接受；citations 5 条含未被引用候选，符合契约。

## 成本（review 按会话 DB 修正）
- `session:sess_e8d6aee9-8784-402e-9565-2908e73b8367`（规划+实施编排同会话，max）：8 轮/126 completed 请求/21.84M（DB 128 行含 2 cancelled 0-token；input 21.69M 含 cache read 20.61M，output 150.7K）；子代理 5 个（RUN1 1 + RUN2 4，low）93 请求/3.16M；合计 219 请求/25.01M vs 预算 100/12M（219%/208%，超线）；流程缺陷=规划+实施同会话/预算只按实施估，非返工；2026-11-25 review 按 DB。

## 遗留/疑点
- RUN2 首轮 integration 因 qwen2.5 冷加载/60s 超时失败；预热后全量 integration 8 passed（非代码缺陷）。
- DuckDuckGo 经代理返回 HTTP 202 空页：agent/MCP 冒烟外部阻塞，待 DDG 恢复后复验。
- 真实 uvicorn 起服已由 live smoke 覆盖；浏览器走查由用户人工验收完成（2026-11-25）。
