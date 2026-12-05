# deploy-rollout · plan v2（精简版）

plan_session:sess_a0da4051-09f3-4de5-bfb4-cbe139c8d0f9

## 目标
#23 部署方案落地：MVP 形态=录屏兜底（录屏/README 归 W8）；同时落地公开只读实例（独立 Qdrant/storage/collection + 公开轨三格式 seed + 应用 403 + Qdrant RO key + 公开问答单页），作为未来 Quick Tunnel 的零代码入口。本阶段不启动 Tunnel。

## 范围
- 配置/契约：`read_only`（默认 false）、`qdrant_api_key`（默认空）；api-contract 增公开只读 403 行（先改文档后改代码）
- 代码：POST/DELETE 只读守卫；`QdrantStore`/`build_qdrant_store` 传 api_key；`main.py` 在 read_only 时用 `static_public/`、关 /docs、/redoc、/openapi.json；`static_public/` 只放问答单页（无 documents 页/上传/删除入口）
- 脚本：`start_qdrant.py` 增 host/http-port/grpc-port/api-key/read-only-api-key，探测带 key；新增 `seed_public_demo.py`（HTTP API、三格式、`--reset` 需确认、仅允许 127.0.0.1:8001）、`smoke_public_demo.py`（应用面冒烟+红线）
- 文档：dev-environment 公开实例/seed/冒烟/未来 Tunnel；project-spec 部署节定稿；core-modules storage/config 注记；.env.example 新键
- 实跑：public Qdrant 6335/6336 + app 8001 可写 seed → 停 seed app → 重启 Qdrant 仅 RO key + app 只读 → 预热 → 冒烟 → 一次性 RO key 直写 curl；gate.json 证据
- 不做：实际 Tunnel/公网、allowed-mail/token、录屏/README 快速开始（W8）、流式、Docker/VPS/PaaS、私轨数据迁移、多租户/UI 改版、README 状态表（W8）、公开 documents 页、smoke 内 Qdrant 直写检查

## 不变量
- 7 路由严格等于不变；私有实例默认行为不变（read_only=false、无 key、原 static、docs 开）
- 公开实例操作只碰 `data/public-qdrant-storage`；绝不复制/读取/写 `data/qdrant-storage`；seed 默认拒绝非 8001 目标，`--reset` 需显式确认
- 公开 app 显式 `ALIAS_TABLE_PATH=corpus/sanguo-aliases.json`；密钥只走进程 env/参数，不入仓；gate/report 不落关键词原值/完整命令
- 不启动 cloudflared；public Qdrant 仅 bind 127.0.0.1；seed 后 Qdrant 重启为仅 RO key（写通道物理关闭）
- 现有单测默认路径全绿；不放宽断言；seed 失败/超时停下上报；Qdrant RO key 行为不符预期时停下上报
- 冒烟前预热 embedding/generation/rerank；三模型未预热不得判冒烟失败

## 验收
- 离线单测+ruff 全绿；契约 7 路由；只读 403 用例通过
- 三格式 seed：3 文档、chunk_count>0、记录每文件耗时/chunk_count/按 batch 估算的 embedding 批次数
- 只读冒烟：health/documents/search/answers(rag+agent) 200；写 403；/docs+/openapi.json+/documents.html 404；返回项文件名全在公开白名单；chunk_text 无私轨关键词（关键词未提供则标「未核」）
- 一次性 RO key 直写：PUT collection/points/delete 均 403（curl 输出进 gate）
- public Qdrant 6335 仅 127.0.0.1 监听；无 cloudflared 进程
- 私有实例回归：非 agent integration 全绿（agent/MCP DDG 202 按既有遗留记录）

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | 部署形态=录屏兜底；公开只读实例曝光就绪；本阶段不启动 Tunnel | 用户 2026-12-05 裁决 |
| D2 | 公开实例=独立 Qdrant + `data/public-qdrant-storage` + 6335/6336 + `public_kb` + app 8001 | storage 进程级；避免 dashboard 列私轨集合 |
| D3 | 只读=应用 403 + Qdrant RO key（seed 后仅 RO key）+ 公开单页；不加认证 | 用户裁决；Quick 无 CF Access |
| D4 | `read_only` 默认 false；true 时用 `static_public/` 并关 docs；私有零变化 | 一个开关驱动曝光面 |
| D5 | 公开静态页=问答单页，不复制 documents.html；只读态该路径 404 | 引用已显示文件名；避免两份页面漂移 |
| D6 | seed 走 HTTP API、三格式、`--reset` 显式确认；只允许 127.0.0.1:8001 | 不复制业务逻辑；防误删私轨 |
| D7 | public Qdrant bind 127.0.0.1；6335 不对外；未来 Tunnel 只映射 8001 | 研究 F5；Qdrant 不进公网 |
| D8 | 红线=文件名白名单+用户关键词（参数传入，不入仓；未提供标「未核」） | 混合检索无阈值（F9） |
| D9 | `start_qdrant.py` 扩展而非新建；探测带 key；只启动不下载；cloudflared 只写文档 | 复用已验证脚本；本阶段不 tunnel |
| D10 | README/录屏归 W8；本阶段只更 docs/context/* 与 .env.example | 用户裁决；避免范围膨胀 |
| D11 | 执行=1 个实施 workflow（原 RUN1+RUN2 合并，含 repair）+ 1 个实跑子代理；预算 10M；stage.json 于 finalize 同步 budget/gates | 写域不相交；顺序取证无需 workflow 包装 |
| D12 | 用户 2026-12-06 批准：`tests/test_answers_integration.py` 临时 collection 隔离修复（保留 all-citations 断言；不改产品代码/契约）；RUN2 修订追加「测试修复」子代理 | 私有库已有语料令原断言不可靠；隔离实验 1 passed；改测试经用户批准 |

## 执行卡
RUN1=实施工作流（implement→check→repair→report），RUN2=本机实跑取证（单子代理，原样运行）；repair 仅机械修复，涉语义停报。启动前按 model-tiers 逐 agent 绑 model()，未绑不得启动。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `src/app/{config,main}.py`、`api/documents.py`、`core/storage.py`、`static_public/index.html`、`scripts/{start_qdrant,seed_public_demo,smoke_public_demo}.py`、`tests/{test_documents_api,test_static_frontend,test_storage,test_public_demo_scripts}.py`、`docs/context/{api-contract,dev-environment,project-spec,core-modules}.md`、`.env.example` | 45%/10 |
| RUN2 | low | 单子代理（原样运行） | `docs/context/stages/deploy-rollout/{gate.json,report.md}`、`data/public-qdrant-storage/`（运行产物） | 50%/8 |

## 测试用例
| 用例 | 输入 | 预期/断言 | 文件 |
|---|---|---|---|
| 只读上传 403 | read_only=true，POST /api/documents | 403；GET 200 | tests/test_documents_api.py |
| 只读删除 403 | read_only=true，DELETE /{id} | 403 | 同上 |
| 默认可写回归 | read_only=false | 现有上传/删除 2xx | 同上 |
| 公开单页 | read_only=true | `/` 有问答、无 documents 入口；`/documents.html` 404 | tests/test_static_frontend.py |
| 私有页回归 | read_only=false | `/documents.html` 含 upload-form/删除按钮 | 同上 |
| 公开模式关 docs | read_only=true | /docs、/openapi.json 404；私有 200 | 同上 |
| 契约不变 | 应用路由 | 严格 7 条 | tests/test_api_contract.py |
| 红线判定 | 白名单内/外、含/不含关键词 | 仅白名单+无关键词通过；空结果不算通过 | tests/test_public_demo_scripts.py |
| seed 目标护栏 | base-url=8000/非 8001 | 拒绝；`--reset` 无确认拒绝 | 同上 |
| seed 幂等 | 已有 3 文档，无/有 --reset | 无 reset 拒绝；有 reset 后仍 3 文档 | RUN2 实跑 |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run pytest tests/test_api_contract.py tests/test_documents_api.py tests/test_static_frontend.py tests/test_public_demo_scripts.py -q`
- `uv run pytest -m integration -q -rs --ignore=tests/test_agent_integration.py --ignore=tests/test_tools_integration.py`（私有回归，需 Qdrant+Ollama）
- 公开实跑：start public qdrant（6335/6336、127.0.0.1、RW+RO key）→ app 8001 可写 seed → `seed_public_demo.py` → 停 seed app → 重启 Qdrant 仅 RO key → app 8001 只读 → 预热 → smoke → 一次性 RO key curl
- `uv run python scripts/smoke_public_demo.py --base-url http://127.0.0.1:8001 --private-keywords "$PRIVATE_KEYWORDS"`（未提供则省略；gate 标「未核」）

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 私轨关键词 | 需用户记忆；AI 不得读私轨原文 | 对话 | 给 3 个敏感词 + 确认 3 个公开文件名 | 可脚本化；不给则只做文件名白名单并标「未核」 | ≤2min |
