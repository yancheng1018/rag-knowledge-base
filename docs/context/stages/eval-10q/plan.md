# eval-10q · plan

plan_session:sess_29922fba-ff93-4e90-9b25-93cdad232cc3

## 目标
#13 10 问评测集（recall@k）：公开轨《三国演义》10 问（5 类各 2），标注金标锚/事实/章节；只读评测脚本跑检索+rag 答案；产出 MVP 验收记录（检索命中+答案质量）。

## 范围
- 评测集：`corpus/eval/sanguo-10q.json`；detail/alias/cross_chapter/confusable/temporal 各 2；每题 query/source_chapters/evidence_anchor/supporting_anchors/expected_facts/ordered_facts/reference_answer/notes。
- 工具：`scripts/eval_metrics.py` 纯函数（加载/校验/锚匹配/事实判定/指标/记录渲染）；`scripts/run_eval.py` HTTP 只读（GET /health、GET /api/documents、POST /api/search top_k=10、POST /api/answers rag top_k=5；loopback 限制；JSON+Markdown 输出）。
- 测试：`tests/test_eval_metrics.py`（纯逻辑/CLI 护栏）；`tests/test_eval_set.py`（10 问形状、主锚在 structure-aware 分块内且 ≤3 chunks、章节存在、别名题展开、required_docs）。
- 记录：`docs/context/eval-record-sanguo-10q.md`（逐题指标/答案/引用/环境/hash/复现命令）；原始 JSON `data/eval/`（gitignore）。
- docs：`corpus/README.md`（评测集/校验）、`dev-environment.md` §7（公轨实例→预热→评测→停止）、`project-spec.md` 验收指针；current-work/roadmap 状态。
- 不做：检索/别名/模型/提示词修复（#29 触发）、私轨题/记录入仓、#28 第二语料、#25+26 README/录屏、API/schema/config/依赖变更、LLM 评委、rerank 关对照、评测扩展。

## 不变量
- 7 路由与请求/响应 schema 不变；不改 `src/app/**`、config、.env、`corpus/sanguo*`、别名表。
- 评测集冻结：RUN2 前记录 sha256；运行后不改题/锚/事实/参考答案；题面缺陷须停下报告并按新版本重跑，不静默替换。
- 指标：问题级 recall@k=主锚命中 top-k；MRR@10；锚覆盖/类别分组另报；答案 ok=事实组全覆盖+有序事实+citations 非空+非 NO_CONTEXT。
- 只读：脚本只 GET/POST search/answers，不 POST documents/DELETE；base-url 仅 loopback。
- 公轨红线：评测集/记录/测试/gate 只含三国公版内容；不读/不写私轨实例或 data/ 私轨文件。
- 失败不静默：环境不可达/5xx/超时=blocked；单题低分/空答案如实记录；不跳过题目、不放宽断言。

## 验收
- 10 问通过 schema/锚/章节/别名/文件存在校验；每题 1 主锚 + 0-2 支撑锚，主锚 ≤3 chunks。
- `uv run pytest -m "not integration" -q` 与 ruff 双绿；新增用例全绿。
- 公轨实例实跑：10/10 search 与 answers 均 200；记录含指标、逐题答案、引用、环境、eval set hash、复现命令；原始 JSON 落 data/eval/。
- 记录中 recall@5/MRR@10/答案 ok 率/类别分组可见；失败项如实列出，不修。
- 记录 hash 与当前 eval set 文件 hash 一致；运行后 eval set 无改动。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 评测集=公开轨《三国演义》10 问，入仓；私轨评测不在本阶段 | 用户拍板 2026-12-06；红线/可复现 |
| D2 | 5 类各 2 题；题面/金标先冻结，运行后不改 | 路线图 #13；防结果导向调题 |
| D3 | 主锚=corpus txt 内精确串；structure-aware 分块内 ≤3 chunks；recall@1/3/5/10、MRR@10；支撑锚只报覆盖 | 可复现、免人工标注；测试兜底 |
| D4 | 答案质量=事实组全覆盖+有序事实+引用非空+非 NO_CONTEXT；无 LLM 评委；记录交人工复核 | 用户拍板；避免自评循环 |
| D5 | 评测对象=本机公开实例 8001/public_kb（3 docs/2934 chunks，已 seed）；HTTP 只读 | 公轨安全、无需重灌、贴近公开 demo |
| D6 | 记录入仓 `docs/context/eval-record-sanguo-10q.md`；原始 JSON 入 `data/eval/`（gitignore） | MVP 验收件；公轨可入仓 |
| D7 | 只评测不修复；召回/别名/生成缺陷入 current-work 遗留或触发 #29 | 用户拍板；#29 独立立项 |
| D8 | 不改 API/schema/config/依赖/别名表/语料；评测代码只新增 scripts/tests | 契约锁定；最小写域 |
| D9 | 环境失败/5xx/超时=停下报 blocked；单题失败/低分如实记录；不重试到通过、不改题 | 证据真实；失败不粉饰 |
| D10 | 执行=workflow；implement low、review max；stage_hard_m=4；无档位表按用户级 model-tiers 记明；答案只跑 rag 模式 | 与既有阶段一致；成本可控 |

## 执行卡
RUN1=实施工作流（implement→check→repair→report）；RUN2=实跑工作流（check→repair→report）。先改文档（dev-environment/project-spec/corpus README）再落码；repair 只修机械项，不得改题/锚/事实/记录结论；涉语义停报。启动前按 stage.json.models 用用户级 model-tiers 解析（项目无档位表，记明）；RUN 收尾在 report 记一行 `session:<id>｜total/请求｜上下文峰值`（workflow 子代理另列合计）。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `corpus/eval/**`；`scripts/{eval_metrics,run_eval}.py`；`tests/{test_eval_metrics,test_eval_set}.py`；`corpus/README.md`；`docs/context/{dev-environment,project-spec}.md`；`stages/eval-10q/report.md` | 45%/8 |
| RUN2 | low | 工作流子代理 | `docs/context/{eval-record-sanguo-10q.md,stages/eval-10q/{gate.json,report.md}}`；`data/eval/**`（未入仓） | 40%/6 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| eval-set 形状 | 10 题；5 类各 2；id 唯一；必填字段/参考答非空；required_docs=3 | tests/test_eval_set.py |
| 锚有效性 | 每题主锚在 structure-aware chunk 内；主锚 chunk 数 ≤3；source_chapters 在文中存在 | tests/test_eval_set.py |
| 别名 | alias 题 query 经 `load_alias_groups`/`expand_query` 追加 canonical（卧龙→诸葛亮、公瑾→周瑜） | tests/test_eval_set.py |
| 指标 | fake hits：命中 rank 2 → recall@1=0、@3=1、MRR=1/2；未命中=0；空白归一化；锚覆盖 | tests/test_eval_metrics.py |
| 事实判定 | 变体组全覆盖=ok；缺一组/有序事实倒序/无 citations/NO_CONTEXT=not ok；繁简/空白变体 | tests/test_eval_metrics.py |
| 记录渲染 | 10 行、指标表、hash、环境、逐题答案/引用/失败标记；不含私轨词 | tests/test_eval_metrics.py |
| CLI 护栏 | 非 loopback base-url 拒绝；非法 eval set 报错退出非 0 | tests/test_eval_metrics.py |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run pytest tests/test_eval_metrics.py tests/test_eval_set.py -q`
- 实跑（RUN2，公轨实例；输出截断）：
- `uv run python scripts/start_qdrant.py --storage data/public-qdrant-storage --host 127.0.0.1 --http-port 6335 --grpc-port 6336 --url http://127.0.0.1:6335`
- `QDRANT_URL=http://127.0.0.1:6335 QDRANT_COLLECTION=public_kb ALIAS_TABLE_PATH=corpus/sanguo-aliases.json READ_ONLY=true uv run uvicorn app.main:app --host 127.0.0.1 --port 8001`（后台）
- 预热三模型（dev-environment §4）；`uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q.md --raw-out data/eval/sanguo-10q.json`
- 退出码非 0：只报失败题/HTTP 状态/最后 20 行；不静默跳过。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 评测记录质量复核 | 流畅/忠实/是否达到 MVP 质量属主观判断；自动事实覆盖不能替代 | `docs/context/eval-record-sanguo-10q.md`（静态记录）；如需试问，AI 按 dev-environment §7 起 8001 | 1 读指标与类别分组 2 逐题读答案/引用 3 标记可接受或列问题 4 决定是否触发 #29 | 记录完整、10 题均有答案/引用/判定；质量问题已列；你宣告是否接受 | ≤10min |
