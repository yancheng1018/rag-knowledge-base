# api-contract · API 契约与 stub 约定

> 任务场景：新增/修改端点、改契约表、动 stub 或契约测试时加载本文件。
> 事实来源：tests/test_api_contract.py、src/app/main.py、src/app/api/*。

## 契约表（MVP，7 条路由）

| 方法 | 路径 | 现状 |
|---|---|---|
| GET | /health | 已实现（返回 `{"status": "ok"}`，main.py 内联定义） |
| POST | /api/documents | 已实现（doc-management） |
| GET | /api/documents | 已实现（doc-management） |
| GET | /api/documents/{doc_id} | 已实现（doc-management） |
| DELETE | /api/documents/{doc_id} | 已实现（doc-management） |
| POST | /api/search | 已实现（search-retrieval） |
| POST | /api/answers | 已实现（answer-generation） |

- 契约锁定在 tests/test_api_contract.py 的 `EXPECTED_ROUTES`，断言**严格等于**——
  多路由、少路由、路径改动都会挂。
- 契约的项目级指导规格 = docs/context/project-spec.md（定位/技术栈/周表/验收标准）。
- 契约变更流程：先改规格 → 再动代码（AGENTS.md 约定）；一律 `/api` 前缀（/health 除外）。

## stub 端点固定写法

- 无请求参数、返回类型 `None`，函数体只 `raise HTTPException(501, detail="Not implemented")`
- 响应体断言固定为 `{"detail": "Not implemented"}`（test_stub_endpoints_return_501；
  STUB_ENDPOINTS 当前为空列表 0 条，常量与 stub 测试保留，未来新 stub 直接复用）
- 实现端点时整体替换函数体，**不删路由**——未实现端点保持 501 是契约约定，不是待清理项

## documents 端点行为（doc-management）

- POST /api/documents：multipart `file` 字段（必需）+ 可选 `corpus` 文本字段，201 + DocumentRecord
  （doc_id/filename/size_bytes/chunk_count/total_chars/uploaded_at/corpus）。
  流程 = 只读 403 守卫 → corpus 处理 → 读内容 → 大小检查 → 解析 → 分块 → embedding → 防御校验 → 入库。
  支持格式：pdf/md/txt/epub（扩展名大小写不敏感）。
  `corpus` 规则（corpus-grouping）：自由标签，handler 内 `strip()` 后判长度；空/缺省 → `"default"`；
  strip 后 `len > 64` → 422；区分大小写，不硬编码作品名。
- GET /api/documents：200 + `{"items": [...]}`，uploaded_at 降序（同时刻 doc_id 升序）；
  每项含 corpus（旧数据缺标签读回 `"default"`）。
- GET /api/documents/{doc_id}：200 + DocumentRecord（含 corpus），或 404 `{"detail": "文档不存在"}`。
- DELETE /api/documents/{doc_id}：204 无响应体，或 404。

错误映射（状态码与语义锁定，detail 文案可润色）：

| 场景 | 状态码 |
|---|---|
| 扩展名不支持（含无扩展名） | 415（detail 含「仅支持 pdf/md/txt/epub」） |
| md/txt 内容编码不受支持（md 仅 UTF-8；txt UTF-8 失败后尝试 GBK，双败） | 400 |
| PDF 解析失败（pypdf 异常） | 400 |
| EPUB 解析失败（zip/container/OPF/XHTML/解码/加密内容） | 400（detail=「EPUB 解析失败」） |
| 超过 max_upload_bytes | 413 |
| 解析分块后 0 chunk | 422 |
| corpus strip 后超 64 字符（POST /api/documents） | 422 |
| EmbeddingError / 向量条数·维度不符 | 502 |
| StorageError（Qdrant 不可用等） | 503 |
| doc_id 不存在（GET/DELETE） | 404 |
| 只读实例（`settings.read_only=true`）的 POST / DELETE | 403 |

- 只读守卫：`read_only=true` 时 POST /api/documents 与 DELETE /api/documents/{doc_id}
  在解析请求体/查库之前直接 403（不加认证）；GET 端点不受影响。
  `read_only` 默认 `false`，私有实例行为不变。只读 + corpus 超长同时成立时 **403 优先**。

## search 端点行为（search-retrieval）

- POST /api/search：JSON `{"query": str(非空), "top_k": int?(1-100，缺省取配置 retrieval_top_k=5),
  "corpus": str?(≤64，可选)}`，
  200 + `{"query", "results": [SearchHit...]}`；SearchHit = doc_id/filename/chunk_index/
  chunk_text/char_start/char_end/score（score：rerank 开=rerank 分，关=检索融合分——
  混合检索 RRF 分，越大越相关）。
  结果数 ≤ top_k，按相关性降序；结果为 **chunk 级命中，同一文档可占多条（不去重）**。
- `corpus` 过滤（corpus-grouping）：请求校验前 `strip()`，空串 → 不传过滤（全库检索）；
  显式值 → 仅该语料；`strip` 后超 64 字符 → 422。缺失/空串/全空白等价于不传。
  过滤在 Qdrant 侧生效（dense/BM25 两个 prefetch 与顶层查询同 filter），rerank 只处理过滤后候选；
  `default` 过滤额外匹配旧数据（payload 无 corpus 键/null/[]），空字符串不算 default。
  过滤无命中 → 200 + results=[]（不是 404/422）。
- 流程 = query embedding → Qdrant 混合检索 → rerank 重排（本地 fastembed 进程内 ONNX，rerank_enabled 控制，
  默认开）→ 截断 top_k。rerank 关时混合检索直接取 top_k；**rerank 开时候选池 =
  max(retrieval_candidates, top_k)**（请求 top_k 大于候选池配置时扩容至 top_k）。
  库空/无命中 → 200 + results=[]。

错误映射：

| 场景 | 状态码 |
|---|---|
| query 缺失/空串、top_k 越界、corpus strip 后超 64 字符 | 422 |
| EmbeddingError（query 向量化失败） | 502 |
| RerankError（rerank_enabled 且调用失败） | 502 |
| StorageError（Qdrant 不可用等） | 503 |

## answers 端点行为（answer-generation + agent-qa-mode）

- POST /api/answers：JSON `{"query": str(非空), "top_k": int?(1-100，缺省取配置 retrieval_top_k=5),
  "mode": "rag"|"agent"(缺省 rag), "corpus": str?(≤64，可选)}`。
  `corpus` 语义同 search（strip 后空 → 不过滤；超 64 → 422；过滤在检索层生效，
  citations 只来自所选语料；无命中时 rag 仍走 NO_CONTEXT_ANSWER 短路）。
- 200 + `{"query", "answer": str, "citations": [Citation...], "external_sources": [ExternalSource...]}`；
  Citation = doc_id/filename/chunk_index/chunk_text/char_start/char_end（无 score）；
  ExternalSource = tool/title/url/snippet。`external_sources` 恒在，rag 模式为 `[]`。
- citations = 送入生成的全部检索命中，顺序=检索序（与 prompt 中 [n] 编号一一对应）；
  工具结果不进入 citations。
- rag 流程 = query embedding → 混合检索 → rerank（配置控制，同 search）→ 0 命中短路
  （answer=「知识库中没有找到与问题相关的资料。」citations=[]，不调 LLM）→
  build_answer_messages → LLM 生成 → 组装返回。
- agent 流程（2026-11-20 起，契约扩展）：
  - 检索同上；**0 命中不短路**，交给模型决定是否调用白名单工具
    （`agent_tool_allowlist`，默认仅 `search`）。
  - 原生 OpenAI `tools`/`tool_calls`；最多 2 次工具调用，之后强制无 tools 收尾生成。
  - 工具结果按不可信外部数据处理：≤5 条、限长、剥控制符；回答中外部信息用 `[W1]`…
    编号，与 `external_sources` 顺序一致；文档引用仍用 `[n]`。
  - 工具失败/超时/isError/参数非法 → 降级为工具消息，不返回 502、不阻断答案；
    无 KB 命中且无外部来源 → NO_CONTEXT_ANSWER。
  - 未发现可用工具（`list_tools` 失败或白名单为空）→ 回退纯 RAG（有命中）或
    NO_CONTEXT_ANSWER（无命中）。
- 生成供方：OpenAI 兼容 chat 端点，默认本地 Ollama `qwen2.5:latest`
  （generation_base_url/model/api_key/timeout_seconds 四键，.env 可切云端）。
  模型档位修正（2026-10-30 用户拍板）：原定 `qwen3.5:9b` 实测推理超 60s 客户端超时且卡机
  （3070 Ti 8G 过重），降档为已装的 qwen2.5:latest。

错误映射：

| 场景 | 状态码 | detail |
|---|---|---|
| query 缺失/空串、top_k 越界、corpus strip 后超 64 字符 | 422 | FastAPI 默认 |
| EmbeddingError | 502 | embedding 服务调用失败 |
| RerankError | 502 | rerank 服务调用失败 |
| StorageError | 503 | 存储服务暂不可用 |
| GenerationError（LLM 调用失败/响应不符/空内容） | 502 | 生成服务调用失败 |

- 工具错误（ToolError / isError / 参数非法）不映射 HTTP 状态：agent 模式内部降级为
  工具消息后继续生成；仅 GenerationError 仍 502。

## 契约测试的路由收集机制（FastAPI ≥ 0.143 坑）

- `app.routes` 顶层会出现 `_IncludedRouter` 包装（include_router 的产物），直接遍历
  拿不到子路由——`_registered_routes()` 必须递归展开：prefix 取
  `route.include_context.prefix`，子路由取 `route.original_router.routes`
  （见 tests/test_api_contract.py `_registered_routes`）。
- 排除 FastAPI 自带 4 条默认路由：/docs、/docs/oauth2-redirect、/redoc、/openapi.json
  （`FASTAPI_DEFAULT_PATHS`）。
- HEAD 方法一律跳过（FastAPI 为 GET 自动补 HEAD）。
- 升级 FastAPI 版本时此 helper 可能失效：契约测试突然全挂、先怀疑这里，再怀疑路由真变了。

## 配置与测试边界（相关约定）

- 配置只走 .env（pydantic-settings，模板 .env.example），密钥永不入库。
- 测试不依赖外部服务；需真实 Qdrant/LLM 的测试标 `integration`，CI 跳过
  （本地跑法：`uv run pytest -m "not integration"`）。
