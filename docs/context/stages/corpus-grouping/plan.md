# corpus-grouping · plan

plan_session:sess_3ceeabb4-49cd-438a-aa7f-e67c4c748ceb

## 目标
#27 多语料分组与检索筛选：上传可选 corpus 标签写入记录/payload；search/answers 可选 corpus 过滤（单集合 payload 过滤，旧数据缺标签按 default 兼容）；文档页/问答页提供语料控件；别名表支持按语料分组（旧扁平表归 default 组，私轨表只走 .env 路径）。

## 范围
- storage：`DocumentRecord.corpus`（默认 `default`）、payload 写入、旧 payload 缺省读取 `default`、corpus 过滤（显式 match；default=default∪字段缺失）；仅 `search_documents_hybrid` 增可选过滤（非 hybrid 旧方法不在请求链路，保持原状）
- retrieval：corpus 透传到 store（rerank 前过滤）
- API：POST /api/documents 可选 multipart `corpus`（trim；空→default；>64→422）；search/answers 请求可选 `corpus`（trim；空→不过滤）；DocumentRecord 增 corpus，SearchHit/Citation 不变
- query_expansion：分组表加载（全 str=旧扁平归 `default` 组；全 dict=按语料分组；坏文件 warning+该文件空表）；单一 `alias_table_path` 文件（分组文件可含多语料组，私轨文件不入仓）；无过滤=全组并集（按语料键排序、后覆盖前），有过滤=仅该组（同组冲突后覆盖前）
- 前端：documents.html 上传语料输入+datalist、列表语料列、详情语料；index.html 语料下拉（GET /api/documents 去重，空=全部、不传字段）；static_public 页面不动；标签输出沿用 escapeHtml
- docs：api-contract（documents/search/answers + 错误）、core-modules（storage/retrieval/query_expansion/config）、.env.example（分组 schema 说明）
- 不做：多 collection/多租户/权限、批量回填/重灌存量 payload、文档改标签 API、别名编辑 UI、多别名文件叠加（单文件可含多组）、public seed 标签/公开页筛选（#28）、corpus payload 索引（无实测证据，后续按需）、#13 评测、多文件上传/进度条、README/录屏、新依赖/新配置键

## 不变量
- 7 路由严格不变；SearchHit/Citation/AnswerResponse 字段不变；DocumentRecord 仅增 corpus（默认 default）
- 无过滤路径行为与现状一致（全库检索、全部别名）；旧扁平别名表归 default 组；旧文档缺 corpus=default
- 过滤在 Qdrant 侧生效（两个 prefetch + 顶层都带 filter），rerank 只处理过滤后候选；单集合 payload 过滤，不拆 collection
- 公开/私有隔离：私轨语料名/路径/标签/原文不写入任何入仓文件、测试、gate/report；不新增 corpus/ 文件；public seed 只含既有 3 个公版文件；私轨别名仅通过 .env 的未入仓路径
- 只读实例 403/文档页/公开静态页行为不变；错误映射不变（过滤无命=200 []，非法/超长=422）
- 测试默认离线（integration 标记真 Qdrant）；不改测试断言强度；文档先改后码；不引入新依赖

## 验收
- `uv run pytest -m "not integration" -q` 全绿；`uv run ruff check . && uv run ruff format --check .` 全绿
- 新用例覆盖：payload/旧数据默认、显式/default 过滤形态、双 prefetch+顶层 filter、retrieval/端点透传、上传校验、分组别名选择/坏表、前端控件
- 真 Qdrant（integration，本机自建临时 collection）：alpha/default 两语料文档 + 一条无 corpus 旧点；过滤 alpha 只回 alpha；过滤 default 回 default 与旧点；无过滤回全部
- 契约 7 路由严格等于；公开/私有隔离自查通过（git diff 白名单 + 无 data/corpus 私轨内容）
- docs 三处同步；public seed/static_public 无改动

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | corpus=自由标签（trim、区分大小写、≤64）；上传空/缺省→default；不硬编码作品名 | 私轨标签不能入仓、#28 免改代码 |
| D2 | 旧数据只读兼容：payload 缺 corpus→default；过滤 default=match(default) OR is_empty(corpus)；应用不批量回填/重灌 | 方向结论 + 零迁移风险 |
| D3 | 过滤下沉 Qdrant：两 prefetch 与顶层 query_filter 同 filter；暂不建 corpus 索引（无实测证据，过滤正确性不依赖索引，后续按需） | 防 prefetch 绕过过滤；避免无证据的性能优化 |
| D4 | 无 corpus 字段=全库，行为同现状；有=仅该语料；别名同规则（无过滤全组并集 vs 有过滤仅该组） | 向后兼容、无私轨串扰 |
| D5 | 别名表兼容双 schema：全 str=旧扁平归 `default`；全 dict=分组；单一文件；坏文件 warning+该文件空 | 不改公版 sanguo-aliases.json/提炼脚本；公版默认组，#28 再分组；私轨分组文件走 .env（可含公版组副本，不入仓） |
| D6 | SearchHit/Citation 不增 corpus；DocumentRecord 增 | 最小契约面；filename 已可辨识 |
| D7 | 上传 >64 在 handler 内（read_only 403 之后）422；search/answers Field(max_length=64) | 只读优先级不破 |
| D8 | 前端下拉/datalist 从 GET /api/documents 推导，不新增路由/端点 | 7 路由契约 |
| D9 | public seed 与 static_public 不动；第二公版（#28）再标签+筛选 | 单公版无需筛选；不扩范围、私轨不进公轨 |
| D10 | 应用不做批量回填；已入库私轨可由用户本地 Qdrant set_payload 按 doc_id 打标签或重传带标签（运行时传参/路径/标签不入档） | 避免重嵌入成本；不写迁移代码 |

## 执行卡
RUN1=实施工作流（implement→check→repair→report）；先改 docs 契约再落码；repair 仅机械，涉语义停报。启动前按 stage.json.models 绑定（项目未声明档位表，沿用 models 键并记明）；每个 RUN 收尾在 report 记一行 `session:<id>｜total/请求｜上下文峰值`（workflow 子代理另列合计）。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `docs/context/{api-contract,core-modules}.md`；`.env.example`；`src/app/config.py`；`src/app/core/{storage,retrieval,query_expansion}.py`；`src/app/api/{documents,search,answers}.py`；`src/app/static/{documents,index}.html`；`tests/{conftest,test_storage,test_retrieval,test_documents_api,test_search_api,test_answers_api,test_query_expansion,test_static_frontend,test_search_integration}.py`；`docs/context/stages/corpus-grouping/{gate.json,report.md}` | 45%/12 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| payload/旧数据 | 新 record 写 corpus；旧 payload 无 corpus 读回 default；payload 字段集合含 corpus | tests/test_storage.py |
| 过滤形态 | 显式 must match；default should(match,is_empty)；None 不带 filter；两 prefetch+顶层同 filter | tests/test_storage.py |
| 透传 | retrieve→store 带 corpus；search/answers 请求→retrieve；缺字段=None | tests/test_retrieval.py、test_search_api.py、test_answers_api.py |
| 上传 | 带标签/缺省/空白→default；65 字→422；只读+超长→403；list/detail 回 corpus | tests/test_documents_api.py |
| 别名 | 扁平归 default；分组按 corpus；无过滤并集；有过滤仅该组；坏 schema 空表；冲突确定 | tests/test_query_expansion.py |
| 前端 | documents 上传控件/列/详情；index 下拉与请求体 corpus；public 页无变化 | tests/test_static_frontend.py |
| 真 Qdrant | `test_corpus_filter_real_qdrant`：两语料+无 corpus 旧点的过滤矩阵（integration） | tests/test_search_integration.py |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run pytest tests/test_storage.py tests/test_retrieval.py tests/test_documents_api.py tests/test_search_api.py tests/test_answers_api.py tests/test_query_expansion.py tests/test_static_frontend.py -q`
- `uv run pytest tests/test_search_integration.py -q -k corpus`（需本机 Qdrant；缺失先 `uv run python scripts/start_qdrant.py`）

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 本地私轨真实分组 | 私轨路径/标签/原文不得入仓或入档，AI 不读私轨内容 | 私轨实例 http://127.0.0.1:8000（AI 起 Qdrant/Ollama/app）；用户自备私轨文件与自选标签 | 1 已入库则运行 AI 备好的 set_payload 命令（传 doc_id/标签）；未入库则文档页上传并填标签 2 列表确认语料列 3 问答页选该标签提问 4 切「全部」同问 | 过滤时 citations 均属所选语料；全部时不报错且可含其他语料；无报错 | ≤8min |
