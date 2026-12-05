# research.deploy-public-isolation · 公开实例隔离与只读防护

> 子题：deploy-rollout 组 §4（顺序 2）| 研究日期：2026-11-25 | 性质：只读取证，不含实现
> 服务对象：roadmap v0.8.0 #23「部署方案落地」；上游口径见 docs/context/roadmap.md:37、:106-107
> 取证边界：未改 data/、corpus/、.env；Qdrant 探针只用项目外临时目录 + 临时端口（16333/16335），用完即删

## 1. 问题定义

公开实例要做到「私轨零暴露」并能被公网只读查询，需要同时回答四件事：数据隔离边界放在哪一层（进程/存储/集合）、只读在哪个层级拦截（应用/反代/Tunnel/Qdrant）、前端如何在没有模板引擎的静态页里隐藏写操作入口、以及公开轨 demo seed 与部署后红线复核怎么落地和判定。

## 2. 现状（代码/配置/数据/测试）

### 2.1 数据面

- Qdrant 访问参数仅 3 个：`qdrant_url`（默认 `http://localhost:6333`）、`qdrant_collection`（默认 `knowledge_base`）、`embedding_dimensions`（`src/app/config.py:21-22`、`:16`）。无 API key、无超时、无独立 storage 键。
- 存储层构造 `QdrantClient(url=url)`，**不传 `api_key`**（`src/app/core/storage.py:97-105`）；集合惰性创建 + `chunk_text` 全文索引（`storage.py:111-135`）。
- 启动脚本只覆盖 storage 路径，端口/集合走默认值：`env["QDRANT__STORAGE__STORAGE_PATH"]=storage`（`scripts/start_qdrant.py:38-40`），默认 storage=`data/qdrant-storage`、url=`http://localhost:6333`（`scripts/start_qdrant.py:69-70`）；已在运行则直接 exit 0（`:74-76`）。
- 本机现状：`data/qdrant-storage/collections/` 下唯一集合 `knowledge_base`；当前 6333/6334/8000 均无监听（`netstat` 实测，2026-11-25）；`.env` 仅 1 行 `RERANK_ENABLED=true`，未覆盖 QDRANT_*。
- 私轨位置：口径是「本地部署、永不进仓」（`docs/context/project-spec.md:15`、`README.md:20`、`corpus/README.md:49-51`），`data/` 被 `.gitignore` 忽略（`.gitignore:8-9`）。本工作区 `find` 未出现任何「银河/银英」命名的文件；`data/qdrant-storage` 内容**未启动查询、未核**（红线约束不允许改动现有 storage）。
- payload 冗余：每个 point 存 `filename`/`chunk_text`/`doc_id` 等（`storage.py:78-92`）；读接口原样回吐（`storage.py:38-42` SearchHit；`src/app/api/answers.py:38-40` Citation）。

### 2.2 写面与前端

- 写端点：`POST /api/documents`（`src/app/api/documents.py:31-79`）、`DELETE /api/documents/{doc_id}`（`:100-106`）；无任何认证/授权依赖。
- 契约：7 路由严格等于（`docs/context/api-contract.md:6-21`；`tests/test_api_contract.py:3-11,36-37`）；documents 错误表已锁 413/415/400/422/502/503/404（`api-contract.md:39-50`），无 403。
- 静态页：`StaticFiles(directory=STATIC_DIR, html=True)` 整目录挂载（`src/app/main.py:24`），无模板引擎、无配置注入端点。文档管理页内嵌上传表单与删除按钮（`src/app/static/documents.html:82-86`、`:190-191`），上传 fetch `:212`、删除 fetch `:276-278`，均无「只读」判断；问答页导航硬链文档管理（`src/app/static/index.html:83`）。
- 前端测试断言：`/` 含 `documents.html`（`tests/test_static_frontend.py:12`）、`/documents.html` 含 `id="upload-form"` 与 `/api/documents`（`:15-22`）。

### 2.3 测试面

- 指定三文件实跑：`uv run pytest -p no:cacheprovider tests/test_documents_api.py tests/test_static_frontend.py tests/test_api_contract.py -q` → **20 passed in 0.37s**（2026-11-25 本会话）。
- documents 单测用 `FakeStore` + dependency_overrides（`tests/test_documents_api.py:70-78`），所有写用例默认要求 2xx（如 `:90-107`、`:291-306`）——即设置若默认开启只读，现有用例会挂；默认值必须为「可写」。

## 3. 关键发现

**F1｜独立 data dir ⇒ 必须独立 Qdrant 进程。** Qdrant 的 `storage.storage_path` 是进程级配置（官方 config.yaml `storage.storage_path: ./storage`），一个进程只能有一个 storage。要「公开实例独立 data dir」，只能起第二个 Qdrant 实例（另一个 storage + 另一对端口），不能靠同进程换 collection 实现。来源：qdrant v1.20.2 `config/config.yaml`（raw.githubusercontent.com/qdrant/qdrant/v1.20.2/config/config.yaml，抓取 2026-11-25）storage 段。

**F2｜同进程不同 collection 属高危弱隔离。** 应用只有 `QDRANT_COLLECTION` 一个字符串区分库（`config.py:22`，默认 `knowledge_base`）；环境变量漏配/拼错即静默回落到私轨集合；且 Qdrant 自带 Web UI/REST 会列出同 storage 下的全部集合（UI 默认路径 `:6333/dashboard` 属产品常识，本次未单独实测，仅作加重风险的旁证）。红线场景下不可接受。

**F3｜Qdrant OSS（v1.20.2）原生支持 read-only API key，已实测。** `config.yaml` service 段提供 `api_key` 与 `read_only_api_key`（`read_only_api_key: your_secret_read_only_api_key_here`，注释称「Set an api-key for read-only operations」）。临时实例实测（v1.20.2 二进制，临时 storage，端口 16333/16335）：

| 场景 | 结果 |
|---|---|
| 无 key `GET /collections` | 401 |
| `api-key: rwkey` `PUT /collections/probe` | 200 |
| `api-key: rokey` `GET /collections` / `POST points/query` | 200 / 200 |
| `api-key: rokey` `PUT collection` / `PUT points` / `POST points/delete` | 403 `Forbidden: Global manage access is required` |
| 只设 `read_only_api_key`（不设 `api_key`）：rokey 读 200、建集合 403 | 写入通道整体关闭 |

→ 公开实例可做到「Qdrant 层物理拒写」，作为应用层 403 之后的第二道防线；seed 阶段必须用读写 key，对外服务用只读 key。代价是应用需新增 `qdrant_api_key` 配置键并把它传入 `QdrantClient`（当前 `storage.py:105` 未传）。

**F4｜应用层只读守卫是语义层，不可由 Qdrant key 替代。** 若仅靠只读 key，上传失败会以 `StorageError` 走到 `502/503`（`documents.py:75-78` 映射 503），语义不是「公开实例只读」；契约要求的 403 必须在应用层产生。落点建议：新增 `settings.read_only: bool = False`（`config.py:5-46` 已有集中扩展点），对 `POST /api/documents`、`DELETE /api/documents/{doc_id}` 挂一个依赖/守卫 `raise HTTPException(403, detail=...)`。路由表不变 → `tests/test_api_contract.py` 不破；只需在 `api-contract.md:39-50` 增 403 行（契约注记，先改规格）。

**F5｜Qdrant 默认 bind 0.0.0.0，第二个实例会顺带暴露到局域网。** 官方 config `service.host: 0.0.0.0`、`http_port: 6333`、`grpc_port: 6334`。公开实例应设 `QDRANT__SERVICE__HOST=127.0.0.1`，且 HTTP/gRPC 两端口都必须显式改（`start_qdrant.py` 目前一个都不改，直接起第二个实例会与现有 6333/6334 冲突）。来源同 F1；冲突依据为 config 默认值，未做「同端口二次启动」实测。

**F6｜前端隐藏有零契约成本的路径，新增 config 路由会破契约。** 三种可行形态的成本对比：

| 形态 | 改动 | 契约成本 | 风险 |
|---|---|---|---|
| A. 独立公开静态目录（新 `static_dir` 配置键，`main.py:10,24` 改读 settings） | 复制/精简 index.html（去 nav，`index.html:83`）+ 只读文档页 | 0（仍是同一个 Mount，不新增 Route） | 两份静态页漂移 |
| B. 响应头 + JS 隐藏 | 中间件给响应加 `X-Read-Only: 1`；两页 JS 读头后隐藏表单/按钮 | 0（不新增路由） | 页面源码仍含入口，属观感级隐藏 |
| C. 新增 `/api/config` 或 `/api/capabilities` | 新路由 + 前端 fetch | **破 7 路由严格相等**（`api-contract.md:6-21`、`tests/test_api_contract.py:36-37`），须改规格 + 契约表 + 更新 contract test | 需用户裁决 |
| D. 模板注入 | 引入 Jinja2 + 用 Route 取代 StaticFiles | 新增 `GET /` 会进路由集，同样破契约 | 依赖与改动最大 |

FastAPI 官方中间件文档给的是「`@app.middleware("http")` + `await call_next` + 改 `response.headers`」；「不调 `call_next` 直接返回 Response 短路」在该页**未文档化**（属 Starlette 行为），故方案 B 的头注入有文档依据，短路守卫仍建议用依赖实现。来源：fastapi.tiangolo.com/tutorial/middleware/（2026-11-25）。

**F7｜seed 走 API 是唯一不复制业务逻辑的路径，幂等必须显式处理。** 上传链 = 解析→结构感知分块→embedding→维度校验→upsert（`documents.py:37-79`），直写 Qdrant 需自行复刻 chunking/embedding/payload/全文索引，风险高。但 `doc_id=uuid4().hex`（`documents.py:68`），而 point id 是 `uuid5(doc_id, chunk_index)`（`storage.py:71-76`）→ **重跑 seed 会整份重复入库**，不会覆盖。可行幂等方案（均不改业务代码）：① seed 前 `GET /api/documents` 列出 → 逐个 `DELETE` 清空 → 再传三件；② 直接用全新 storage 目录重建（最可复现，适合录屏/演示前一次性准备）。Qdrant 侧支持按 `doc_id` 过滤删除（`storage.py:277-288`）。

**F8｜公开轨三格式 seed 的量级（本地实测，非估算）。** 按当前 `chunk_size=800/overlap=120`（`config.py:19-20`）对 `corpus/` 三件跑真实解析+分块：

| 文件 | 字节 | 解析字符 | chunk 数 | embedding 批次数（batch=32） |
|---|---|---|---|---|
| corpus/sanguo.txt | 1,804,939 | 606,953 | 929 | 30 |
| corpus/sanguo.pdf | 1,824,656 | 617,179 | 952 | 30 |
| corpus/sanguo-entity-cards.md | 237,697 | 103,193 | 1053 | 33 |
| 合计 | — | — | **2934** | **93** |

每次 upsert 是「单文档一次批量写」（`storage.py:145-166`）；按 1024 维 float32 约 4KB/point，单文档请求约 4MB，低于 Qdrant 默认 `max_request_size_mb: 32`。**embedding 实际耗时未实测**（本机 11434 当前无监听，未启 Ollama）；已知冷启动首次调用为秒级（`docs/context/dev-environment.md:51-52`），故 93 次批量调用的总耗时须在实施阶段做一次计时实测（遵守 AGENTS「性能默认值须实测」）。

**F9｜「私轨零命中」不能写成 `results == []`。** 混合检索没有分数阈值，任意 query 在非空集合上都会返回至多 `top_k` 条（`storage.py:194-229`，双路 prefetch + RRF）。因此红线复核必须断言「返回项的 `filename` ∈ 公开白名单」且「`chunk_text` 不含私轨敏感关键词/标识」，而不是断言结果为空。answers 的 `citations` 同源同判据。

**F10｜必须隔离的读面清单（公开实例可达面）。** ① `/api/documents`、`/api/documents/{id}` 的 `filename`；② `/api/search` 与 `/api/answers` 的 `filename`+`chunk_text`；③ Qdrant payload（`storage.py:78-92`）与 dashboard/REST；④ 别名表 `alias_table_path`（默认指向公开轨 `corpus/sanguo-aliases.json`，`config.py:29`；若私轨别名表在 `data/` 下，公开实例绝不能把该键指过去）；⑤ 日志（`data/qdrant-native.log`、`data/uvicorn-*.log` 可能含文件名/问句）——不在静态挂载内，但任何对外转发/截图前须排除；⑥ `.env` 无需改动但含生成服务密钥，不能随静态目录分发。

**F11｜隔离后的资源增量很小，端口是唯一硬冲突。** 公开实例 2934 chunk × 1024 维 → 向量+索引合计 < 50MB（引用既有研究 `research.qdrant-dimension-impact.md:45-48`，不重证）；第二个 Qdrant 进程 + 第二个 uvicorn 的内存开销远低于生成模型。冲突面只有端口（默认 6333/6334/8000）。

**F12｜批处理/启动顺序决定只读是否真的生效。** `settings` 在模块导入时实例化（`config.py:46`），`read_only` 翻转需重启进程；`app.state.store` 在 `create_app()` 内构造（`main.py:18`）。因此推荐顺序：起公开 Qdrant（新 storage/端口/只读 key）→ 以「可写 + 读写 key」起一次 seed 实例（或直接调同一 app 的写端点）→ 灌三件并核对 → 停 seed 实例 → 以「只读 + 只读 key」起对外实例 → 跑冒烟。

## 4. 方案对比

### 4.1 隔离形态

| 方案 | 隔离强度 | 资源 | 风险 | 结论 |
|---|---|---|---|---|
| 同进程 + 同 storage + 换 collection | 弱 | 0 | 漏配即回落私轨集合；dashboard 列全部集合 | 排除 |
| 同进程 + 同 storage + collection 前缀约定 | 弱 | 0 | 同上，靠命名纪律不可验收 | 排除 |
| **独立进程 + 独立 storage + 独立端口 + 独立 collection** | 强（文件系统级） | 一个 Qdrant 进程 | 需新启动参数/端口编排 | **推荐** |
| 独立机器/VPS | 最强 | 成本 | 归子题 3 | 本子题不评 |

### 4.2 只读实现

| 方案 | 语义 | 契约影响 | 测试影响 | 结论 |
|---|---|---|---|---|
| **应用层 `settings.read_only` + 写端点依赖 403** | 精确 403 | 路由不变；`api-contract.md` 错误表加 403 行 | 现有 20 条全绿不受影响（默认 False）；新增 2 条 403 用例 | **推荐（主）** |
| ASGI 中间件短路（按 method+path 返 403） | 精确 403 | 同上 | 需自测响应形状；短路行为官方文档未覆盖 | 备选 |
| Qdrant `read_only_api_key` | 写失败但应用映射成 503 | 加 `qdrant_api_key` 配置键 | 无 | **推荐（纵深防御）** |
| 反代/Tunnel 规则 | 依平台 | 0 | 0 | Quick Tunnel 无 Access/WAF，不可依赖（详见子题 1，未重证） |

### 4.3 前端隐藏

| 方案 | 成本 | 契约 | 观感 | 结论 |
|---|---|---|---|---|
| A. 独立公开静态目录（`static_dir` 配置键） | 维护两份页 | 0 | 最干净（入口不存在） | **推荐** |
| B. 响应头 + JS 隐藏 | 改两页 JS + 一个中间件头 | 0 | 入口在源码中 | 备选（不想复制页面时） |
| C. 新增 config 路由 | 前后端都改 | 破 7 路由 | 干净 | 需用户裁决，不推荐 MVP |
| D. 模板注入 | 新依赖 + 路由 | 破契约 | 干净 | 不推荐 |

### 4.4 seed 路径

| 方案 | 复刻风险 | 幂等 | 成本 | 结论 |
|---|---|---|---|---|
| **HTTP 上传三件（先清空或全新 storage）** | 无（走完整业务链） | 显式「清空→上传」或重建 storage | 2934 chunk / 93 次 embedding 调用 | **推荐** |
| 直写 Qdrant（脚本复刻分块+embedding+payload+索引） | 高 | 自行实现 | 同上 + 维护双份逻辑 | 排除 |
| 复制现有 storage 目录 | 中（会带上私轨） | 天然一致 | 0 | **红线禁止** |

### 4.5 认证层

本子题只定位「只读」；认证是否启用交 #23/用户（大纲 §4.6）。事实约束：Quick Tunnel 无 Access/WAF 可配，应用层当前零认证（`documents.py` 无 auth 依赖），真正防滥用需应用层 token 或反代层，均属新增范围。细节以子题 1 为准，此处不重证。

## 5. 结论与建议

**推荐落点（隔离 + 只读 + seed + 复核，均为契约注记级改动）：**

1. **隔离**：公开实例 = 第二个 Qdrant 进程（新 storage dir，如 `data/public-qdrant-storage`，不入仓）+ 新 HTTP/gRPC 端口（如 6335/6336）+ `QDRANT__SERVICE__HOST=127.0.0.1` + 独立 collection（如 `public_kb`）+ 第二个 app 进程（端口如 8001），用环境变量注入 `QDRANT_URL`/`QDRANT_COLLECTION`/`ALIAS_TABLE_PATH`，不改 `.env`。**绝不复制现有 `data/qdrant-storage`。**
2. **只读（三层）**：应用层 `read_only` 守卫 → 403（语义主层，契约加 403 注记）；Qdrant `read_only_api_key`（物理兜底，需新增 `qdrant_api_key` 配置键并在 `storage.py:105` 传入）；前端用独立公开静态目录（零路由成本）或响应头 + JS 隐藏。
3. **seed**：seed 脚本（位置建议 `scripts/seed_public_demo.py`，实施阶段新建）用写权限实例：`GET /api/documents` → 逐个 DELETE → `POST` 三件 → 断言 3 条且 `chunk_count>0`；或演示前重建 storage。三格式口径待用户拍板（大纲 §4.6）。
4. **红线复核**：`GET /api/documents` 文件名集合 == 公开白名单；对私轨关键词发起 `search`/`answers`，断言所有命中 `filename` 在白名单内且 `chunk_text` 不含关键词；Qdrant 6335 不对公网开放；日志与 `data/` 不出现在任何对外路径。

**契约/测试影响汇总**：路由表 0 变化（7 条不变）；`api-contract.md:39-50` 增加「公开只读模式 → 403」一行并在 documents 行为节注明开关；新增配置键 3 个（`read_only`、`qdrant_api_key`、可选 `static_dir`）；新增测试建议 2–4 条（只读 403 ×2、公开静态目录 ×1、可选启动参数解析）；现有 20 条相关测试默认路径不受影响（本次已实跑基线）。

**验收判据（部署后冒烟，命令见 §7）**：`/health` 200；`/api/search` 200 且命中文件名全在白名单；`/api/answers` 200 且 `citations` 同判据、`external_sources` 为 `[]` 或仅外部 URL；`mode=agent` 200 且答案非空（DDG 202 时不得判失败，见 `docs/context/current-work.md:21-23`）；上传/删除 403 且前端无入口；重启后 `GET /api/documents` 仍为同一 3 条；Qdrant 6335 从外网不可达。

## 6. 疑点与人工协助

| # | 事项 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|---|
| 1 | 私轨敏感标识口径（文件名/关键词白名单） | 需用户记忆与确认，且 AI 不得读取私轨原文来生成清单 | 对话即可 | 用户给出「公开白名单文件名 3 个 + 私轨关键词 ≥3 个（如作品名/主角名）」 | 能给出可脚本化的关键词列表 | ≤5 分钟 |
| 2 | seed 语料范围（三格式 vs 仅 txt） | 影响演示效果与时长的取舍 | 对话即可 | 看到 F8 的 2934 chunk/93 次调用量级后拍板 | 明确「三格式 / txt+md / 仅 txt」 | ≤2 分钟 |
| 3 | 认证是否启用、采用哪一层 | 属 #23 规格裁决 | 先看子题 1 的 Access 可行性结论 | 拍板「不做 / 应用层 token / 反代」 | 给出选项 | ≤5 分钟 |
| 4 | 本机现有 `knowledge_base` 是否含私轨 | 需启动 Qdrant 查询现有 storage，违反本次「不动 data」约束；日志中亦无文件名 | 需用户回忆是否曾上传私轨 | 用户确认「曾否把私轨传入当前库」 | 若曾传过 → 公开实例严禁复用该 storage（建议默认按「含私轨」处理） | ≤2 分钟 |

> 第 4 项不阻塞方案：本报告结论已默认「现有集合不复用」，用户确认只影响风险陈述措辞。

## 7. 附录：实测命令与输出摘要

**A. 测试基线（2026-11-25 本会话实跑）**

```bash
uv run pytest -p no:cacheprovider tests/test_documents_api.py tests/test_static_frontend.py tests/test_api_contract.py -q
# 20 passed in 0.37s
```

**B. 公开轨 seed 量级（本地真实解析+分块，无外部服务）**

```bash
uv run python -c "...parse_document + chunk_text_structure_aware(800/120) for corpus 三件..."
# sanguo.txt  chars=606953 chunks=929 embed_calls=30
# sanguo.pdf  chars=617179 chunks=952 embed_calls=30
# sanguo-entity-cards.md chars=103193 chunks=1053 embed_calls=33
```

**C. Qdrant v1.20.2 只读 key 探针（项目外临时目录，端口 16333/16335，已删临时目录并 taskkill）**

```bash
QDRANT__STORAGE__STORAGE_PATH=$TMP/storage QDRANT__SERVICE__HTTP_PORT=16333 \
QDRANT__SERVICE__GRPC_PORT=16334 QDRANT__SERVICE__API_KEY=rwkey \
QDRANT__SERVICE__READ_ONLY_API_KEY=rokey tools/qdrant/qdrant.exe
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:16333/collections            # 401（无 key）
curl -s -o /dev/null -w "%{http_code}" -X PUT .../collections/probe -H "api-key: rwkey" ...  # 200
curl -s -o /dev/null -w "%{http_code}" .../collections -H "api-key: rokey"           # 200
curl -s ... -X PUT .../collections/probe2 -H "api-key: rokey" ...                    # 403 Forbidden: Global manage access is required
curl -s ... -X POST .../points/delete -H "api-key: rokey" ...                        # 403
# 仅设 read_only_api_key：无 key 401、rokey 读 200、建集合 403
```

**D. 环境事实（2026-11-25）**：`netstat` 无 6333/6334/8000/11434 监听；`.env` 仅 `RERANK_ENABLED=true`；`tools/qdrant/qdrant.exe --version` → `qdrant 1.20.2`；`qdrant-client` 1.20.0（构造签名含 `api_key`）。

**E. 外部来源**：qdrant v1.20.2 `config/config.yaml`（service/storage 段，抓取 2026-11-25）；fastapi.tiangolo.com/tutorial/middleware/（抓取 2026-11-25，仅头注入有文档依据）。
