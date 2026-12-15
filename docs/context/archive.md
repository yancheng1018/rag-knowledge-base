# archive · rag-knowledge-base 归档

> 只追加。条目格式：`- ## 日期 + 标题`，写「做了什么 / 留下的契约与文件 / 验收情况」，
> 不复述过程——事实以代码与 git log 为准。条目由 /finalize 收尾执行时写入。

## 2026-10-23 · core-ingest 收尾

- 做了什么：parsing / chunking / embedding 三领域模块 + 配置/依赖/测试按 spec.v2 实施并审查通过（用户追认 2 项规格内偏差：空 key 裸 Bearer、顶层非 dict 兜底），人工验收通过后收尾。
- 留下的契约与文件：模块契约 docs/context/core-modules.md（AGENTS.md 已登记索引）；commit 检索键 `feat(core)` = f60e1e5（含建册产物入库，已推送 origin/main）；roadmap #3 移入 roadmap-archive.md。
- 验收情况：用户宣告验收通过（2026-10-23）；自动化证据 = 25 单元 + 1 集成（真实 Ollama）全绿、ruff 双检绿、工作流脚本独立复跑四项退出码 0。

## 2026-10-23 · doc-management 收尾

- 做了什么：documents 4 端点（上传入库/列表/详情/删除）+ core/storage Qdrant 存储层落地，人工验收通过后收尾；v0.2.0 收口（版本 0.2.0，roadmap 节移入 roadmap-archive.md，v0.3.0 升施工中）。
- 留下的契约与文件：documents 端点行为与错误映射见 docs/context/api-contract.md，storage 模块契约见 docs/context/core-modules.md；commit 检索键 `feat(doc-management)` = 88957a4（tag v0.2.0 已推送 origin）。
- 验收情况：用户宣告验收通过（2026-10-23）；自动化证据 = 单元 40 passed + 集成 1 passed（真实 Qdrant v1.20.0 + Ollama，验收准备时执行）+ ruff 双检绿 + 活服务 HTTP 冒烟 11 步全中预期。

## 2026-10-30 · search-retrieval 收尾

- 做了什么：POST /api/search 检索链路与 rerank 落地（core/rerank + core/retrieval + storage search_documents），人工验收通过后收尾；roadmap #5 → 已完成，v0.3.0 尚余 #6 问答端点故不 bump。
- 留下的契约与文件：search 端点行为与错误映射见 docs/context/api-contract.md，rerank/retrieval/storage 契约与 TEI 部署实测口径见 docs/context/core-modules.md；commit 检索键 `feat(search-retrieval)` = caff63a。
- 验收情况：用户宣告验收通过（2026-10-30）；自动化证据 = 单元 72 passed + ruff 双检绿 + 集成 1 passed（真实 Qdrant + Ollama + TEI rerank 全链路，rerank 开启 TEI 分 0.93/0.0 降序）。

## 2026-10-30 · answer-generation 收尾

- 做了什么：POST /api/answers 问答链路与生成模块落地（core/generation + answers 端点 + generation_* 四键 + conftest Fake 四件套统一），人工验收通过后收尾；v0.3.0 收口（版本 0.3.0 minor，roadmap 节移入 roadmap-archive.md，v0.4.0 升施工中）；教训定约入 AGENTS.md（环境能力断言、性能默认值实测两条），lessons.md 不保留独立文件。
- 留下的契约与文件：answers 端点行为与错误映射见 docs/context/api-contract.md，generation 模块契约与 qwen2.5:latest 档位修正见 docs/context/core-modules.md；commit 检索键 `feat(answer-generation)` = 87fdab6（tag v0.3.0 已推送 origin）。
- 验收情况：用户宣告验收通过（2026-10-30）；自动化证据 = 单元 98 passed + 集成 5 passed（真实 Qdrant + Ollama qwen2.5:latest + TEI rerank 全链路）+ ruff 双检绿。

## 2026-11-08 · corpus-foundation 收尾

- 做了什么：语料策略落档（project-spec 双轨口径小节 + 砍项入明确不做）+ txt 级联解码（UTF-8→GBK，md 仍仅 UTF-8）+ 结构感知分块（章回标题切节、节内复用滑窗）按规格实施并审查通过（实施=工作流 GLM-5.3-Flash，8 条收尾全部执行成功）。
- 留下的契约与文件：语料双轨口径见 docs/context/project-spec.md「语料（双轨口径）」，txt 级联与结构感知分块契约见 docs/context/core-modules.md，错误映射行（md/txt 编码不受支持 400）见 docs/context/api-contract.md；commit 检索键 `feat(corpus-foundation)` = fe62ee3。
- 验收情况：用户宣告验收通过（2026-11-08）；自动化证据 = 单元 111 passed + ruff 双绿（report 转述，2026-11-07 实跑）。

## 2026-11-08 · entity-card-extraction 收尾

- 做了什么：实体卡提炼 pass（core/extraction + CLI）+ 别名抽取按 spec.v2 实施并审查通过（D9 并卡 / D10 统一中止 / D11 超长跳过 / M1~M6 全落实；实施=工作流 GLM-5.3-Flash），人工验收通过后收尾。
- 留下的契约与文件：extraction / chunking md 切节 / generation 复用契约见 docs/context/core-modules.md；零 API 契约变更、零新增配置键；产物红线=落 data/ 不进仓（公开轨入仓留 #11）；commit 检索键 `feat(entity-card-extraction)` = 4996b85。
- 验收情况：用户宣告验收通过（2026-11-08）；自动化证据 = 单元 138 passed + ruff 双绿（2026-11-08 实跑）+ integration 冒烟 1 passed（真实 Ollama qwen2.5，17.7s）+ CLI 小样本 RESULT 3/3 节成功产三产物（人工验收现场）。

## 2026-11-08 · corpus-dual-track 收尾

- v0.4.0 语料层三阶段：corpus-foundation（#8#9 语料策略+结构感知分块/编码检测）→
  entity-card-extraction（#10 实体卡+别名表）→ corpus-dual-track（#11 双轨语料落地：
  corpus 六件 + corpus_pdf 模块/CLI + 7 回归；R1 全量 1,044 卡、R2 三格式入库冒烟通过）；
  全部验收通过。
- 做了什么：公开轨《三国演义》三格式语料进仓（sanguo.txt 维基 epub 一次性转换 606,953 字
  繁体原样 / sanguo.pdf 自制排版 576 页 / 实体卡三件套）+ corpus_pdf 纯函数模块与 CLI
  （STSong-Light CID，回环保真）+ corpus/README.md（来源/公版依据/指纹/再生）+ 主 README
  语料小节与进度表刷新（实施=工作流 GLM-5.3-Flash）。
- 留下的契约与文件：corpus_pdf 契约见 docs/context/core-modules.md；转换 recipe 与语料
  指纹唯一权威源=corpus/README.md；零 API 契约变更、零新增配置键。
- 验收情况：用户宣告验收通过（2026-11-08，人工项 0 条——H2 Qdrant 启动已被 AI 解除）；
  自动化证据 = 单元 145 passed + ruff 双绿 + 指纹/120 回/首末行独立复核 + R2 冒烟
  （929+952+1053 块，繁简检索命中、问答带引用）；遗留=非直白问题回答质量差（见
  current-work 待处理遗留）。
- 收尾执行：corpus-dual-track / 10 条全部执行成功 / feat=85d5966 + archive=24a3060，
  tag v0.4.0 已 push / v0.4.0 收口（bump minor），v0.5.0 升施工中。

## 2026-11-08 · minimal-frontend

- 摘要：minimal-frontend / 7 条全部执行成功 / feat=b28920f，archive=本条所在收尾提交（检索键
  `git log --oneline --grep "minimal-frontend 收尾归档"`）/ v0.5.0 最简前端三件落地——
  StaticFiles 兜底挂载（/health 后）+ 问答页 + 文档管理页（自包含 HTML，消费既有 7 条 API），
  4 条静态服务回归；零 API 契约变更、零新增配置键；实施=工作流 GLM-5.3-Flash（1 轮过门禁）。
- 验收情况：用户宣告验收通过（2026-11-08，人工项=两页观感与真实链路走查，现场 AI 已备）；
  自动化证据 = 全量 pytest + ruff 双绿（工作流门禁）+ API 级问答/列表实测（答案带 [n] 引用、
  3 件 2934 chunk 对账 Qdrant）；页面点击自动化 3 次尝试未落，留人工完成。
- 收尾执行：规格书/报告/工作流存档按裁决删除（workflow.md 已随 feat 提交留档 b28920f）；
  契约候选「mount 须在 include_router 与 /health 之后」驳回（回归测试已自守）；
  v0.5.0 收口（bump minor + tag v0.5.0），#15/#16/#17 全部已完成。

## 2026-11-12 · alias-query-expansion

- alias-query-expansion / 5 条执行结果 / commit 352a937（已推送 origin，含此前未推的
  b28920f、056ba7e）/ 一句结论：#12 别名查询改写落地——expand_query 纯函数（长别名优先
  去重追加句尾）+ 四类失败容错空表 + 惰性缓存，search/answers 端点检索前展开（API 契约
  零变更），160 passed + lint 双绿，人工验收通过（2026-11-12，问答页「孔明是谁」带引用
  答案；首问 502 为 Ollama 冷启动超时，已立遗留）。
- 文档：core-modules.md 增 query_expansion 节 + alias_table_path 配置键；新增
  dev-environment.md 本机服务环境档案（AGENTS.md 索引行同步）。

## 2026-11-12 · hybrid-retrieval

- hybrid-retrieval / 9 条执行结果 / commit 33690a4（已推送 origin）/ 一句结论：#18 混合检索
  落地——Qdrant full-text BM25（MULTILINGUAL tokenizer，scoring=True bool 形态）+ 双
  prefetch（dense+TextQuery，limit 同值）+ 服务端 RRF 默认 k=2，检索返回结构不变、API
  契约零变更、零新依赖零回填；T1-T9 全绿（166 passed + integration 冒烟 1 passed）+ lint
  双绿，人工验收通过（2026-11-12，无强制人工项，主观检索质量归 #19/v0.9.0 评测）。
- 文档：core-modules.md storage 节落六方法契约 + QueryResponse(.points) 桩形状约定 +
  hybrid 检索机制段（score 关=RRF 融合分口径）；api-contract score 注记与两处流程行
  统一「混合检索」口径。规格/研究/工作流存档/report 按裁决删除（结论已承接）。
- v0.6.0 未收口：#19 去重裁决待真实查询数据，动工时凭数据定去留（D5）。

## 2026-11-20 · mcp-tool-integration 收尾

- 做了什么：MCP 真实工具接入（ToolClient Protocol + mcp 2.3 stdio 适配器 + 工具发现/单次调用/错误超时 + CLI smoke），不改 /api/answers/API 契约；裁决 D1-D9 按 plan；D10/D11 延后 #21（文档措辞/握手计时）。
- 留下的契约与文件：tools 模块契约见 docs/context/core-modules.md；配置四键与代理口径见 .env.example/dev-environment.md；report = docs/context/stages/mcp-tool-integration/report.md；commit = 54d2cb7（review/close = ae8e15d）；research.mcp-* 三份保留供 #21；D10/D11 见 plan 与 current-work。
- 验收情况：用户宣告验收通过（2026-11-20）；AI 自检 = 181 unit + 1 integration + CLI 0/1 + ruff 双绿；成本 72 请求/7.75M vs 预算 28/1.7M（257%/456%）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 54d2cb7；文件集 4M+1?? 一致；状态行/成本标题/D10-D11 一致） |
| 2 | commit 审查回写 | ae8e15d |
| 3 | 归档自删 | close.md 删除；本条 archive commit |
| 4 | push | 执行后核对 origin/main |
| 5 | 版本 | 不 bump/tag（v0.7.0 余 #21） |

## 2026-11-20 · agent-qa-mode 收尾

- 做了什么：function calling Agent 问答模式（/api/answers opt-in `mode=agent` + 原生 tool_calls ≤2 次 + MCP search + `external_sources`；工具失败降级；前端 Agent 开关+外部来源区）；决策 D1-D10 按 plan，#20 D10/D11 由 D8/D7 吸收。
- 留下的契约与文件：answers 契约见 docs/context/api-contract.md；agent/tools/generation 契约见 docs/context/core-modules.md；配置 `AGENT_TOOL_ALLOWLIST` 与代理口径见 .env.example/dev-environment.md；report = docs/context/stages/agent-qa-mode/report.md；commit = 000493c（review/close = 2d46001）。
- 验收情况：用户宣告验收通过（2026-11-20 16:35 实施会话）；AI 自检 = 219 unit + 2 integration + 契约 7 路由 + ruff 双绿（gate.json）；成本 176 请求/29.94M vs 预算 80/10M（220%/299%）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD bc205e6；文件集一致；状态行/成本标题/验收宣告一致） |
| 2 | commit 实施产物 | 000493c |
| 3 | commit 审查回写 | 2d46001 |
| 4 | 归档自删 + 版本收口 | close.md 删除；本条 archive commit |
| 5 | push | 执行后核对 origin/main + tag v0.7.0 |
| 6 | 版本 | v0.7.0 bump+tag（并入条目 4） |

## 2026-11-25 · native-runtime 收尾

- 做了什么：去 Docker 原生运行形态（Qdrant v1.20.2 原生二进制 + scripts/start_qdrant.py；rerank 由 TEI HTTP 改为 fastembed 进程内 ONNX `BAAI/bge-reranker-base`，默认开）；审查发现并修复工厂非进程单例（lru_cache + 2 回归）；决策 D1-D10 按 plan。
- 留下的契约与文件：rerank 契约见 docs/context/core-modules.md；启动/预热/坑见 docs/context/dev-environment.md；配置 `RERANK_ENABLED`/`RERANK_MODEL` 见 .env.example；report = docs/context/stages/native-runtime/report.md；commit = 8469d76（review/close = 127e27a）。
- 验收情况：用户人工验收通过（2026-11-25，私有文档 + 易混实体问答）；AI 自检 = 218 unit + 8 integration（修复前）+ 契约 7 路由 + ruff 双绿 + singleton 探针（gate.json）；agent/MCP 外部搜索冒烟未绿（DDG 202 外部阻塞）；成本 219 请求/25.01M vs 预算 100/12M（219%/208%）。
- 执行偏差（强模型裁决 2026-11-25）：finalize 首次归档 commit 漏 archive.md（8edd3ff 补）；close 自删与「执行结果表」冲突，曾恢复 close（3b38e42），最终以本表为准并删除 close（本表回填 commit）；roadmap 重复列已在 488819f 前修正。内容无丢失，不回滚已推历史。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD b580d67；文件集一致；状态行/成本标题/验收宣告一致） |
| 2 | commit 实施产物 | 8469d76 |
| 3 | commit 审查回写 | 127e27a |
| 4 | 归档自删 | archive commit 488819f；执行表回填 8edd3ff；close 恢复 3b38e42（偏差）；cleanup 删除 close（本表回填 commit） |
| 5 | push | cleanup commit 推送后核对 origin/main 一致（含 8469d76/127e27a/488819f/8edd3ff/3b38e42 + 本 cleanup） |
| 6 | 版本 | 不 bump/tag（v0.8.0 余 #23） |
| 7 | 偏差纠偏 | 强模型裁决：不重写已推历史；删除 close.md + 本表回填（cleanup commit）；roadmap 重复列已修正 |

## 2026-12-06 · deploy-rollout 收尾

- 做了什么：部署形态定稿=录屏兜底（录屏/README 归 W8）+ 本机公开只读实例就绪（独立 Qdrant 6335/6336 + `data/public-qdrant-storage` + `public_kb` + 三格式 seed + 应用 403 + Qdrant RO key + 公开问答单页）；决策 D1-D12 按 plan.v2（D12 用户批准 integration 测试隔离修复）。
- 留下的契约与文件：`read_only`/`qdrant_api_key` 契约见 docs/context/api-contract.md、core-modules.md；公开实例启动/seed/冒烟/RO 直写/边界核对见 dev-environment.md §6；配置占位见 .env.example；report = docs/context/stages/deploy-rollout/report.md；commit = b6a1287（review/close = 6f94920）。
- 验收情况：AI 自检 = offline 248 passed + ruff 双绿 + 公开 seed 3 文档/chunk>0 + smoke 11/11 + RO key 直写 3×403 + 私有 integration 8 passed（gate.json）；人工验收 = 用户 2026-12-06 确认 3 个公开文件名 + 公开实例仅 3 文档；关键词项不适用（无私轨内容）；成本 = 实施会话 54 请求/9.33M + workflow 8.69M（review 另计）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 1456390；文件集一致；状态行/成本行/验收宣告一致） |
| 2 | commit 实施产物 | b6a1287 |
| 3 | commit 审查回写 | 6f94920 |
| 4 | 归档自删 + 版本收口 | close.md 删除；本条 archive commit；v0.8.0 bump+tag |
| 5 | push | 执行后核对 origin/main + tag v0.8.0 |
| 6 | 版本 | v0.8.0 bump+tag（并入条目 4） |

## 2026-12-06 · epub-ingest 收尾

- 做了什么：epub 格式支持（parse_epub：标准库 zip→META-INF/container.xml→OPF manifest/spine 按序抽取 XHTML；跳 head/style/script、块级换行、h1–h6→`#`～`###`；EpubParseError 单出口→400）；415 文案与前端 accept 同步；三份 docs 同步；D9 大文档分批 upsert（500 点/批 + 失败按 doc_id 补偿删除）；合成单测 + 真实公版样本 gate + 5000 chunks 探针；D1-D9 按 plan。
- 留下的契约与文件：API 契约 415/400 见 docs/context/api-contract.md；parsing 语义见 core-modules.md；定位格式见 project-spec.md；report = docs/context/stages/epub-ingest/report.md；hotfix = docs/context/stages/epub-ingest/hotfix.md；commit = 4bacfac（review/close = 77195b0）。
- 验收情况：AI 自检 = 268 passed + ruff 双绿 + 真实样本 126 spine/622777 chars/245 heading chunks/css_leak=false（gate.json）+ 5000 chunks upsert count=5000（hotfix-gate.json）；人工验收 = 私轨真实 epub 上传+问答成功（2026-12-06 用户确认）；成本 = 实施会话 8.94M + 实施 workflow 1.83M + 热修 workflow 1.03M（review 另计）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD d6e0fb8；文件集一致；状态行/成本行/验收宣告一致） |
| 2 | commit 实施产物 | 4bacfac |
| 3 | commit 审查回写 | 77195b0 |
| 4 | 归档自删 | close.md 删除；archive/roadmap/current-work 回写；本期 archive commit（条目 4 未列 commit 命令，按条目 5「若 finalize 新增归档 commit」补） |
| 5 | push | 执行后核对 origin/main |

## 2026-12-06 · corpus-grouping 收尾

- 做了什么：多语料分组与检索筛选（#27）按 plan.v2 实施：DocumentRecord/payload corpus + 旧点 default 兼容 + hybrid 双 prefetch/顶层同 filter；documents 上传 corpus（403→strip→default→422）；search/answers corpus（strip→None/max_length=64）+ 别名按语料分组；前端 documents 控件/列/详情 + index 语料下拉；docs 四处同步；D1-D12 按 plan。
- 留下的契约与文件：API corpus 契约见 docs/context/api-contract.md；storage/retrieval/query_expansion 语义见 docs/context/core-modules.md；语料术语区分见 docs/context/project-spec.md；别名分组 schema 见 .env.example；report = docs/context/stages/corpus-grouping/report.md；commit = fb2b41d（review/close = aadba7b）。
- 验收情况：AI 自检 = 299 passed + ruff 双绿 + 真 Qdrant alpha/default/旧点过滤矩阵 1 passed/unknown 200 [] + 契约 7 路由严格等于（gate.json）；人工验收 = 本地私轨真实分组（2026-12-06 用户确认，标签/路径不入档）；成本 = 实施会话 47 请求/6.16M + workflow 子代理 6,262,073（review 另计）；裁决 ID = D1-D12。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 405acc7；文件集一致；状态行/成本行/验收宣告一致） |
| 2 | commit 实施产物 | fb2b41d |
| 3 | commit 审查回写 | aadba7b |
| 4 | 归档自删 | close.md 删除；archive/roadmap/current-work 回写；本期 archive commit（条目 4 未列 commit 命令，按条目 5「若 finalize 新增归档 commit」补） |
| 5 | push | 执行后核对 origin/main |

## 2026-12-07 · eval-10q 收尾

- 做了什么：eval-10q（#13）公开轨《三国演义》10 问（5 类各 2）评测集与只读评测工具落地；公轨 6335/8001 实跑 10/10 HTTP 200，记录 recall@5=0.600/MRR@10=0.475/answer_ok=0.400；按 D7/D9 只测不修，失败题原样保留，改进定位归 #29。
- 留下的契约与文件：评测集 `corpus/eval/sanguo-10q.json`；记录 `docs/context/eval-record-sanguo-10q.md`；复现/环境见 `docs/context/dev-environment.md` §7；report=`docs/context/stages/eval-10q/report.md`；commit=`a83179e`（review/close=`bfcdd19`）。
- 验收情况：AI 自检=366 passed + ruff 双绿 + 公轨实跑 10/10 + `--verify` exit 0（gate.json）；人工验收=评测记录质量复核（2026-12-07 用户宣告）；成本=实施会话 86 请求/11.89M + workflow 子代理 5,393,051（review 另计）；裁决 ID=D1-D10。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 65d077b；文件集一致；状态行/成本行/验收宣告一致） |
| 2 | commit 实施产物 | a83179e |
| 3 | commit 审查回写 | bfcdd19 |
| 4 | 归档自删 + 版本收口 | close.md 删除；archive/roadmap #13/current-work 回写；v0.9.0 节移入 roadmap-archive，v0.10.0 升施工中；`uv version --bump minor`（0.8.0→0.9.0）；tag 未打（close 注明由用户定）；本条 archive commit |
| 5 | push | 执行后核对 origin/main |

## 2026-12-10 · corpus-hygiene 收尾

- 做了什么：#30 语料/别名/实体卡卫生 + 检索去重/繁简归一按 plan.v2 实施（RUN1+RUN2）：extraction parse/splice 与 9 张 target 卡定向替换、retrieval 近重去重 + 按文档配额（`retrieval_dedup_enabled`，默认开）、eval_metrics 覆盖/失败层分层、实体卡 validator 脚本、别名表白名单重建（184 条，剔除跨人物误并：典韋/曹叡/姜维/高览）；繁简/异名归一取别名级 query 扩展口径；API/schema 不变。
- 留下的契约与文件：retrieval 去重/配额与 expand_query、extraction target/splice 语义见 docs/context/core-modules.md；新配置 `retrieval_dedup_enabled` 见 .env.example；复评记录 `docs/context/eval-record-sanguo-10q-recheck.md`；report = `docs/context/stages/corpus-hygiene/report.md`；commit = `80c8aec`（实施/数据/阶段产物；review/close = `a40817d` 审查回写 + report/fix）。
- 验收情况：AI 自检 = 414 passed + ruff 双绿 + extract 120/120 sections / 1023 卡 / validator issues=0 + A/B http 20/20 + recheck `--verify` 通过（gate.json）；复评 after recall@5=0.7 / recall@10=0.8 / MRR@10=0.5 / coverage=0.8，thresholds FAIL；用户 2026-12-10 裁决 D14=A 接受部分达成收尾（四项门槛 + q5 不回退转 #29）；成本 = RUN1 session 9,175,030/66 + workflow 9,671,196，RUN2 session 15,405,094/97 + workflow 2,065,436，review 12.77M/79；裁决 ID = D1-D14（D1-D13 见 plan.v2）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 3af0ede；git status 文件集与 close 前提一致；状态行已为 close 后形态） |
| 2 | 条目表执行 | 无命令/改文件条目（实现/测试/数据/检索 A/B/复评/裁决/记录各条均为 review 已完成的结果陈述），逐条核对一致 |
| 3 | 归档自删 | close.md 删除（未跟踪文件，内容已并入本条目 + report/fix）；archive 追加本条目；current-work 收尾待办清空随审查回写提交（a40817d） |
| 4 | commit | close 条目表无 commit 项（fix.md 禁 review 期提交）；经用户 2026-12-10 裁决授权补提交并按约定式切分：`80c8aec` 实施、`a40817d` 审查回写、本条为归档提交 |
| 5 | push | 经用户裁决授权（原话=按最简方案自行处置）；提交后推送 origin/main 并核对 |

## 2026-12-11 · retrieval-generation 收尾

- 做了什么：retrieval-generation（#29）检索与生成优化：枚举子查询多查询 + 扁平 2N RRF、提示词去块号/排序规则、temperature=0、6+4 处知识卡修正；复评 10/10 HTTP 200，7 项门槛通过（answer_ok .8/fact .9/citation 1.0/recall@5 1.0/recall@10 1.0/MRR .7/context .95）；q5 recall@10 恢复、q9 通过、q10 仍错列已知上限、q6 范围外失败。
- 留下的契约与文件：检索多 variant 接口与 storage multi 方法；generation/agent 去块号+排序规则+temp0；卡数据与 README；report=`docs/context/stages/retrieval-generation/report.md`；commit=`291fc8a`（review/close=`94cf519`）。
- 验收情况：AI 自检=466 passed + ruff 双绿 + validator 0 + gate 7 项 + verify；人工验收=复评答案/卡片/结论抽检（2026-12-11 用户宣告）；成本=plan v1/v2 13.89M + RUN1 25.73M + B′/A′ 34.69M + RUN2 9.53M + workflow 18.54M（review 另计 6.39M）；裁决 ID=D1-D12（D10-D12 review 追加）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 22af4f9；git status 文件集一致；状态行=回写后；验收宣告=已验收） |
| 2 | commit 实施产物 | 291fc8a |
| 3 | commit 审查回写 | 94cf519 |
| 4 | 归档自删 + 版本收口 | close.md 删除；archive/roadmap #29/current-work 回写；v0.9.1 节与终态版本调整记录移入 roadmap-archive，v0.10.0 升施工中；`uv version --bump patch`（0.9.0→0.9.1）；tag 未打（close 注明由用户定）；本条 archive commit |
| 5 | push | 执行后核对 origin/main |

## 2026-12-14 · corpus-onboarding 收尾

- 做了什么：corpus-onboarding（#31）多语料 onboarding 契约 v3 + 止损回退 fix1（触发回退 fix3）；L1 floor 双集达成（xiyouji R@10/R@5/MRR/context/citation/fact/answer_ok=0.9/0.6/0.429/0.95/1.0/0.792/0.3；sanguo 逐项同 RUN0），smoke 14/14；L2 未达仅目标注记；q05/q09/q10 残余另阶段。
- 留下的契约与文件：project-spec L1/L2 v3 契约；query_expansion 保留多查询边界修复（fix1 已回退）；report=`docs/context/stages/corpus-onboarding/report.md`；commit=`1e37114`（review/close=`f888c9c`）。
- 验收情况：AI 自检=pytest 519 passed + ruff 双绿 + verify 双绿 + gate 28 项（23 自算一致）+ 边界 0 + sanguo=control；人工验收=L1 floor/收口确认（2026-12-14 用户宣告）；成本=session 8.69M/66 + workflow 7.81M（RUN4 1.59M+RUN5 6.22M）+ review ≈3.78M/41；裁决=plan.v3 决策 4 条 + RUN5 触发条款（无 ID）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 0173439；git status 文件集与 close 前提一致；状态行=回写后；验收宣告=已验收） |
| 2 | commit 实施产物 | `1e37114` |
| 3 | commit 审查回写 | `f888c9c` |
| 4 | 归档自删 | close.md 删除；archive/roadmap #31/current-work 回写；#28 继续，不升版本；本条 archive commit |
| 5 | push | 推送 origin/main（含 0173439 基线 + 上述 3 commit） |

## 2026-12-14 · second-corpus 收尾

- 做了什么：#28 第二部公开轨《西游记》接入收口：txt/pdf 入库 + 手维护别名 + 10q + 公开 demo；按 #31 v3 L1 floor 基线验收（xiyouji 8 项、sanguo 逐项=RUN0、smoke 14/14），零代码/不重跑评测；L2 未达仅目标注记，q05/q09/q10、sanguo q06/q10 残余保留。
- 留下的契约与文件：project-spec 验收标准补西游记基线验收条；gate/report=`docs/context/stages/second-corpus/{gate.json,report.md}`；RUN3 fail 留档 `*-run3-fail.*`；commit=`4ad8849`（review/close=`74e8aac`）。
- 验收情况：AI 自检=pytest 519 passed + ruff 双绿 + gate 24 行逐项一致 + sha match + RUN3 档留档 + smoke 14/14；人工验收=基线验收/收口确认（2026-12-14 用户宣告）；成本=session 8.73M/77 + workflow 5.13M + review ≈6.22M/51（+修复 78.7K）；裁决=plan.v2 D1–D10（无新增 ID）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 6bce99d；git status 文件集与 close 前提一致；状态行=回写后；验收宣告=已验收） |
| 2 | commit 实施产物 | `4ad8849` |
| 3 | commit 审查回写 | `74e8aac` |
| 4 | 归档自删 | close.md 删除；archive/roadmap #28/current-work 回写；#28 功能线完成，不升版本（1.0.0 留 #25+26 后）；本条 archive commit |
| 5 | push | 推送 origin/main（本阶段 2 commit + 本条 archive commit） |

## 2026-12-16 · readme-demo 收尾

- 做了什么：#25+26 README 重写（版本/周表/测试/API/双书语料/架构图/实测快速开始/部署/公版/L1 floor 口径）+ #26 本地完整演示录屏（6 take/5 内容段→64.44s mp4，本地 data/demo 不入仓；抽帧/ffprobe 自检）；人工审片通过后 v0.10.0 3/3 终态、1.0.0 版本收口。
- 留下的契约与文件：README 事实/链接/架构图；stage 证据=`docs/context/stages/readme-demo/{gate.json,report.md,plan.md,handoff.md}`；成片 `data/demo/rag-knowledge-base-demo.mp4`（本地）；commit=`dae9d3b`（review/close=`3796ae2`）；bump 1.0.0（tag 待用户）。
- 验收情况：AI 自检=pytest 519 passed + ruff 双绿 + gate 13 项 + ffprobe/sha/抽帧 + README 事实链接；人工验收=演示录屏审片（2026-12-16 用户宣告）；成本=RUN1 9.35M/51 + RUN2 12.93M/95 + workflow 2.62M + review ≈3.95M/33（+修复 84.2K）；裁决=plan D1–D10（无新增 ID）。

## 执行结果
| # | 动作 | 结果 |
|---|---|---|
| 1 | 前提校验 | 通过（HEAD 79a75b0；git status 文件集与 close 前提一致；状态行=回写后；验收宣告=已验收） |
| 2 | commit 实施产物 | `dae9d3b` |
| 3 | commit 审查回写 | `3796ae2` |
| 4 | 归档自删 + v0.10.0 收口 | close.md 删除；archive/roadmap #25+26/current-work 回写；v0.10.0 节与终态版本调整记录移入 roadmap-archive，v0.11.0 升施工中；`uv version --bump major`（0.9.1→1.0.0）；tag 未打（close 注明由用户定）；本条 archive/版本 commit |
| 5 | push | 执行后核对 origin/main |
