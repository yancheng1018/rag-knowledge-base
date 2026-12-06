# corpus-grouping · plan v2

plan_session:sess_0cfb02e8-fe0e-4c46-a602-a498f79979c1（v2 拍板；v1=sess_3ceeabb4-49cd-438a-aa7f-e67c4c748ceb）

## 目标
#27 多语料分组与检索筛选：上传可选 corpus 标签写入记录/payload；search/answers 可选 corpus 过滤（单集合 payload 过滤，旧数据缺标签按 default 兼容）；文档页/问答页提供语料控件；别名表支持按语料分组（旧扁平表归 default 组，私轨表只走 .env 路径）。

## 范围
- storage：`DocumentRecord` 增 `corpus: str = "default"`；`build_point_payload` 写入；`_record_from_payload` 用 `.get("corpus","default")` 兼容旧点；过滤仅 `search_documents_hybrid` 增可选 `corpus`（两个 prefetch 与顶层 `query_filter` 同 filter；default=should[match(default),is_empty(corpus)]，显式=must[match]，None=不带 filter）；Protocol/FakeStore 同步；非 hybrid 旧方法保持原状。
- retrieval：`retrieve(..., corpus=None)` 透传到 store；过滤在 rerank 前生效。
- API：POST /api/documents 可选 multipart `corpus`（handler 内 read_only 403 之后 strip；空→default；`len>64`→422）；search/answers 请求可选 `corpus`（before-validator strip 后 `max_length=64`；空→None）；DocumentRecord/SearchHit/Citation 字段规则见不变量。
- query_expansion：schema 严格二选一——顶层全 str=扁平→`{"default":{...}}`；顶层全 dict 且组内全 str=分组 `{corpus:{alias:canonical}}`；`{}`/空组合法；顶层混型、组值非 dict、组内非 str=整文件坏（一次 warning+空表）；`load_alias_groups(path)` 纯函数、`get_alias_groups()` 缓存一次、`get_alias_table(corpus=None)` 选择/并集；`expand_query` 不变；删除 `load_alias_table`；无过滤=全组并集按语料键排序后组覆盖前组；有过滤=仅该组，缺组=空表不回退；分组文件替换单路径，需自带 `default` 副本；加载日志只报组数/条数，无 `default` 组 warning（不打印组名）。
- 前端：documents.html 上传语料 input+datalist（maxlength=64）、列表语料列、详情语料；index.html 语料 select（GET /api/documents 去重，空=全部不传字段，fetch 失败静默回退全部）；标签输出走 escapeHtml；static_public 不动。
- docs：api-contract（documents/search/answers + 422/403 优先级）、core-modules（storage/retrieval/query_expansion/config；含无索引触发条件与 is_empty 边界）、project-spec 一句术语区分（语料=公/私轨，corpus=文档级标签）、.env.example（分组 schema + default 副本说明）；config.py 不改（无新键）。
- 不做：多 collection/多租户/权限、批量回填/重灌、文档改标签 API、别名编辑 UI、多别名文件叠加、public seed 标签/公开页筛选（#28）、corpus payload 索引（触发：Cloud 严格模式/大库实测）、#13 评测、多文件上传/进度条、README/录屏、新依赖/新配置键。

## 不变量
- 7 路由严格不变；SearchHit/Citation/AnswerResponse 字段不变；DocumentRecord 仅增 corpus（默认 default）。
- 无过滤路径行为与现状一致（全库检索、扁平表=default 组）；旧扁平别名表归 default；旧文档缺 corpus=default；`is_empty` 只覆盖键缺失/null/[]，空字符串不算 default。
- 过滤在 Qdrant 侧生效（两个 prefetch + 顶层都带 filter）；rerank 只处理过滤后候选；单集合，不拆 collection。
- 公开/私有隔离：私轨语料名/路径/标签/原文不写入任何入仓文件、测试、gate/report；不新增 corpus/ 文件；public seed 只含既有 3 个公版文件；私轨别名仅通过 .env 未入仓路径。
- 只读实例 403/文档页/公开静态页行为不变；错误映射不变（过滤无命=200 []，非法/超长=422）。
- 测试默认离线（integration 标记真 Qdrant）；新增/更新精确字段集合断言（payload 11 键、列表/详情含 corpus）不算放宽，断言保持严格相等；不引入新依赖。
- 文档先改后码；不改测试断言强度（仅按契约扩展精确集合）。

## 验收
- `uv run pytest -m "not integration" -q` 全绿；`uv run ruff check . && uv run ruff format --check .` 全绿。
- 新用例覆盖：payload/旧数据默认、default 过滤形态（should-only）、双 prefetch+顶层 filter、retrieval/端点透传、上传 trim/default/422/403 优先级、分组别名选择/坏表/缺组/并集、前端控件/public 不变。
- 真 Qdrant（integration，本机自建 uuid 临时 collection，finally 删除）：alpha/default 两语料 + 一条无 corpus 旧点（直接 client upsert）；过滤 alpha 只回 alpha；过滤 default 回 default 与旧点；无过滤回全部；unknown→200 []。
- 契约 7 路由严格等于；公开/私有隔离自查通过（git diff 白名单 + 无 data/corpus 私轨内容）。
- docs 四处同步（api-contract、core-modules、project-spec、.env.example）；public seed/static_public 无改动。

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | corpus 自由标签（trim、区分大小写、≤64，长度在 strip 后算）；上传空/缺省→default；查询空/缺省→None；不硬编码作品名 | 私轨标签不能入仓、#28 免改代码 |
| D2 | 旧数据只读兼容：payload 缺 corpus→default；default 过滤=should[match(default),is_empty(corpus)]（should-only，不写 must+should）；不批量回填/重灌 | 方向结论 + 零迁移风险；Qdrant 文档确认 is_empty 匹配键缺失 |
| D3 | 过滤下沉 Qdrant：两 prefetch 与顶层同 filter；暂不建 corpus 索引（未索引过滤正确但扫描；触发=Cloud 严格模式/大库实测） | 防 prefetch 绕过过滤；避免无实测证据的性能优化；索引可后补无迁移 |
| D4 | 无 corpus=全库，行为同现状；有=仅该语料；别名同规则 | 向后兼容、无私轨串扰 |
| D5 | 别名 schema 严格二选一（扁平→default；分组全 dict；混合/坏组/坏值=整文件坏→warning+空）；单文件替换，分组文件需自带 default 副本；缺组=空表不回退；无过滤并集按语料键排序后覆盖前；加载只报组数/条数 | 与现有 all-or-nothing 一致；私轨不继承公版别名；忘拷贝可被 warning 发现 |
| D6 | SearchHit/Citation 不增 corpus；DocumentRecord 增 | 最小契约面；filename 已可辨识 |
| D7 | 上传 >64 在 handler 内（read_only 403 之后）422；search/answers 用 before-validator strip 后 max_length=64 | 只读优先级不破；空白不计长度 |
| D8 | 前端下拉/datalist 从 GET /api/documents 推导，不新增路由/端点 | 7 路由契约 |
| D9 | public seed 与 static_public 不动；第二公版（#28）再标签+筛选 | 单公版无需筛选；不扩范围、私轨不进公轨 |
| D10 | 应用不做批量回填；已入库私轨可由用户本地 Qdrant set_payload 按 doc_id 打标签或重传带标签（运行时传参/路径/标签不入档） | 避免重嵌入成本；不写迁移代码 |
| D11 | project-spec 补一句术语区分（语料=公/私轨；corpus=文档级标签） | 文档目录声明语料口径在此，防混读 |
| D12 | 执行拆两 RUN：RUN1 后端、RUN2 前端+集成+门禁；仅 RUN2 产 gate.json；RUN1 写 handoff 供 RUN2 冷启动 | low 档上下文可控、写域清晰、单一门禁 owner |

## 执行卡
RUN1=实施工作流（implement→check→repair→report）；RUN2 同（check 前主会话确保 Qdrant 6333 可达；不可达=blocked，skip 不算通过）。先改 docs 契约再落码；repair 仅机械，涉语义停报。启动前按 stage.json.models 绑定（项目未声明档位表，沿用 models 键并记明）；每个 RUN 收尾在 report 记一行 `session:<id>｜total/请求｜上下文峰值`（workflow 子代理另列合计），RUN1 另写 handoff.md（≤25 行：状态/已裁决/下一步/产物）。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `docs/context/{api-contract,core-modules,project-spec}.md`；`.env.example`；`src/app/core/{storage,retrieval,query_expansion}.py`；`src/app/api/{documents,search,answers}.py`；`tests/{conftest,test_storage,test_retrieval,test_documents_api,test_search_api,test_answers_api,test_query_expansion}.py`；`docs/context/stages/corpus-grouping/{report.md,handoff.md}` | 45%/10 |
| RUN2 | low | 工作流子代理 | `src/app/static/{documents,index}.html`；`tests/{test_static_frontend,test_search_integration}.py`；`docs/context/stages/corpus-grouping/{gate.json,report.md}` | 45%/8 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| payload/旧数据 | 新 record 写 corpus；旧 payload 无 corpus 读回 default；payload 字段集合恰为 11 键；list/detail 回 corpus | tests/test_storage.py、test_documents_api.py |
| 过滤形态 | 显式=must match；default=should[match,is_empty] 且无 must；None 不带 filter；两 prefetch+顶层同 filter | tests/test_storage.py |
| 透传 | retrieve→store 带 corpus；search/answers 请求→retrieve；缺字段/空白=None；trim 后超长=422 | tests/test_retrieval.py、test_search_api.py、test_answers_api.py |
| 上传 | 带标签/缺省/空白→default；65 字→422；只读+超长→403 优先；HTML maxlength | tests/test_documents_api.py |
| 别名 | 扁平→default；分组按 corpus；无过滤并集排序后覆盖；有过滤仅该组；缺组空表；混合/坏组/坏值→整表空+warning；无 default 组 warning；加载日志不含组名 | tests/test_query_expansion.py |
| 前端 | documents 上传控件/datalist/列/详情；index select 与请求体 corpus；public 页无变化 | tests/test_static_frontend.py |
| 真 Qdrant | `test_corpus_filter_real_qdrant`：两语料+无 corpus 旧点的过滤矩阵 + unknown 空结果（integration） | tests/test_search_integration.py |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run pytest tests/test_storage.py tests/test_retrieval.py tests/test_documents_api.py tests/test_search_api.py tests/test_answers_api.py tests/test_query_expansion.py tests/test_static_frontend.py -q`
- `uv run pytest tests/test_search_integration.py -q -k corpus`（需本机 Qdrant；主会话启动 RUN2 前确保 6333 可达；缺失先 `uv run python scripts/start_qdrant.py`）

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 本地私轨真实分组 | 私轨路径/标签/原文不得入仓或入档，AI 不读私轨内容 | 私轨实例 http://127.0.0.1:8000（AI 起 Qdrant/Ollama/app 并预热）；用户自备私轨文件与自选标签 | 1 已入库则运行 AI 备好的按 doc_id set_payload 命令（传 doc_id/标签）；未入库则文档页上传并填标签 2 列表确认语料列 3 问答页选该标签提问 4 切「全部」同问 | 过滤时 citations 均属所选语料；全部时不报错且可含其他语料；无报错 | ≤8min |
