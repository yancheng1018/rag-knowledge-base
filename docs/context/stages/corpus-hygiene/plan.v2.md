# corpus-hygiene · plan v2
plan_session:sess_ecfa3ba9-a050-4270-a9aa-945e2f325e46（v2 拍板；v1=sess_9d4ce6d6-66e2-4738-8658-8f515701c57b）

## 目标
#30 修复 eval-10q 暴露的数据/检索缺陷：单一 alias 表 + 目标人物卡定向替换；检索近重去重/按文档配额；复评分层诊断；达门槛，不达停报裁决。

## 范围
- 别名：`corpus/sanguo-aliases.json` 为唯一源（alias→canonical）；auto 261 底表 − 已知错/跨卡冲突/泛称/职称/单字/类型不符 + 同人组 remap + curated 必保/繁简双写/高置信地名；不确定项单列用户拍板、其余保留；`corpus/sanguo-alias-dropped.json` 记 dropped/uncertain/target（app 不读）。不再有 merge-groups 文件/自动别名表。
- 抽取：`extract_entity_cards.py` 增 `--alias-table/--base-cards/--targets`；全量抽 120 节，单节有界重试（最多 4 次尝试）后仍失败才计入 failed；只替换目标主人物卡（關羽/張飛/許褚/典韋/曹丕/曹叡/諸葛亮/姜維/劉備；高覽/張郃仅表修正），其余卡按表归一/并卡（mentions 原样）、别名行按表重渲染，旧合并卡按分段前缀兜底识别；`extraction.py` 增 parse/splice 纯函数（不新建模块）；脚本不再写 alias 表。新增 `scripts/validate_entity_cards.py`（章节引用/跨卡冲突/占位别名/主人物分卡/表-卡一致/audit 完整）。
- 检索：开关开时 `top_n=limit(20)` → 空白归一 4-gram Jaccard≥0.8 近重去重（留排名高）→ 每 doc_id 配额 `ceil(top_k/2)` → top_k 截断，不足用剩余去重候选回填；开关 `retrieval_dedup_enabled` 默认 true，关=现 `top_n=top_k`；API/schema 不变。
- 评测：`eval_metrics.py` 增 `avg_context_fact_coverage`（答案 citations 的 expected_fact 组覆盖，10 题平均）+ 单主失败层（召回→上下文→生成；引用问题保留在引用证据率/失败理由）；现有指标保留；不做多标签。
- 文档：core-modules（extraction/retrieval/config/alias 单源）、dev-environment（重抽/替换/重灌/复评/服务预检）、corpus/README（alias 表/dropped/target/指纹）。
- 不做：#29 多查询/RRF/上下文组装/prompt；#28 第二语料；换 embedding/生成模型；API 契约；全局整句繁转/索引侧归一；私轨；全卡重写；261 条全量审计。

## 不变量
- 7 路由与请求/响应 schema 不变；501 stub 不动。
- 评测集 10 题冻结；baseline `eval-record-sanguo-10q.md` 不改；txt/pdf 指纹不变。
- alias 表唯一源：卡别名、并卡、query expansion、validator 同表；不再信任/过滤 LLM 别名；不自动生成 alias 表。
- 去重只在检索链路；响应 `query` 仍原文；citations=送入生成的命中，序不变。
- 私轨零触碰；密钥/数据不入仓；不跳过测试、不放宽断言、不改题。
- 120 节全部处理（单节最多 4 次尝试；sections_failed=0）；validator 的「章节存在性」按卡引用回目存在，不要求 120 回全覆盖。

## 验收
- pytest 与 ruff 双绿；新增用例全绿。
- 校验器：0 已知错/跨卡冲突/占位泛称；canonical 均在最终卡；主人物分卡 典韋/許褚、曹叡/曹丕、姜維/诸葛亮、高覽/張郃、張飛/關羽；target 卡已替换、其余卡内容未变；audit 每条有理由；alias 表含 卧龙→諸葛亮/公瑾→周瑜/凤雏→龐統、繁简双写、高置信地名。
- 检索单测：近重复对只留 1、相邻/异章全留、配额+回填、top_n=limit、关闭=现行为。
- 候选 A/B：search top5/top10 对 baseline record；quota 使 recall@5 下降即停报；不达再按需加 isolation（quota off/dedup only），不预排矩阵。
- e2e：复评 10/10 HTTP 200；`eval-record-sanguo-10q-recheck.md` 含 before（离线 0.750）/after、上下文覆盖、失败层；baseline 不动。
- 门槛：recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、avg_context_fact_coverage≥0.85；不达停报，不扩 #29、不降门槛。
- gate.json + report.md 产出；docs 同步；stage.json models/gates/budget 不变（RUN0 非工作流）。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 数据=全量抽取一遍，只替换目标主人物卡；其余卡内容不动、别名行按表重渲染；parse/splice 放 extraction.py 纯函数 | 已知污染集中主人物；全量改写 1,044 张无人验收；按回目筛省调用有限 |
| D2 | 并卡/别名=最终 alias 表单一源（alias→canonical）；抽取按表归一/并卡、卡别名按表渲染、query expansion/validator 同表；无 merge-groups 文件 | 消除双源；curated 表即同人组；少一文件/flag/一致性校验 |
| D3 | alias 表=auto 261 − 已知错/冲突/泛称/职称/单字/类型不符 + 同人组 remap + curated 必保/双写/地名；不确定项用户拍板、其余保留；dropped/uncertain/target 入 audit | 覆盖率不缩、只清已知错；卡片无 ground truth，261 全审收益低 |
| D4 | 主人物 canonical=繁体卡名（諸葛亮/劉備/關羽）；保留项 canonical=最终卡名；人物+高置信地名双写；本次 default 组，未来 #28 分组；不改入库 | 语料繁体、利于字面匹配；入库不读 alias 表 |
| D5 | 去重=Rerank 全候选（top_n=limit）后空白归一 4-gram Jaccard≥0.8 留排名高；配额 ceil(top_k/2)/doc_id，不足回填；单开关默认 true | 回填需候选；roadmap 要求配额；关闭保留现行为 |
| D6 | 评测=新增 avg_context_fact_coverage（citations 事实组）+ 单主失败层；现有指标保留；不做多标签 | roadmap 分层诊断；最小指标面 |
| D7 | 复评=baseline 不动；现有 raw 离线算 before 0.750；reset 前 candidate 检索 A/B（top5/top10 vs baseline），不达按需 isolation；after 写 recheck | 不额外跑旧库全量 eval；A/B 防长链路返修 |
| D8 | 门槛=recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、覆盖≥0.85；不达停报，不扩 #29/不降门槛 | roadmap #30 |
| D9 | 执行=RUN0 主会话数据定稿（alias 表/audit/target，用户确认冻结）→ RUN1 代码（low workflow）→ RUN2 数据运行（low workflow）；RUN1→RUN2 一个 handoff；gate 唯一 owner=RUN2；服务不可达=blocked | 语义数据强模型、实现弱模型；单门禁 |
| D10 | 不做 #29/#28/模型切换/API/全局繁转/私轨；不改 eval 题/基线/断言强度 | roadmap 分层；防范围膨胀 |
| D11 | 120 节全部处理（sections_failed=0；偶发 LLM 失败重跑；39/49 实测 4.9k/5.4k 字，未超 15k，旧「超长跳过」前提作废）；未识别错别名保留（status quo）；旧索引不可用 A/B 记 blocked | 避免误报返修/静默跳过 |
| D12 | 抽取报告描述最终卡集（替换 target/保留数/39/49/模型时间/alias 数冲突）；report 记 session/请求/上下文峰值 | 证明链可核 |
| D13 | 抽取单节有界重试=首次+3 次（最多 4 次尝试）；连续 3 节耗尽重试仍失败才中止；报告不新增字段 | 两次全量各 4–5 节偶发失败、单节复跑均成功；盲重跑不可靠 |
| D14 | 门槛未达（after recall@5=0.7/recall@10=0.8/MRR@10=0.5/coverage=0.8，vs 0.8/0.9/0.6/0.85）：用户 2026-12-10 裁决=A，接受当前改进、#30 部分达成收尾；四项门槛 + q5 不回退转 #29；不降门槛、不扩 #29 | review 2026-12-10；用户裁决 2026-12-10 |

## 执行卡
RUN0=主会话（plan 档，非工作流）分类现表+写 alias 表/audit/target，用户确认后冻结；RUN1=实施（implement→check→repair→report）：parse/splice/validator/检索去重/评测指标/测试/文档；RUN2=数据运行（check→repair→report）：抽卡+替换+校验→旧索引 candidate A/B→seed reset→复评→gate/report。repair 仅机械，涉语义停报。启动前按 stage.json.models 绑定（plan=max/implement=low/review=max；无 models.json 记明）；RUN1 写 handoff；RUN2 产唯一 gate.json；报告记 `session:<id>｜total/请求｜上下文峰值`。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN0 | max | 主会话（非工作流） | `corpus/{sanguo-aliases.json,sanguo-alias-dropped.json}` | 用户确认即止 |
| RUN1 | low | 工作流子代理 | `src/app/core/{extraction,retrieval}.py`；`src/app/config.py`；`scripts/{extract_entity_cards,validate_entity_cards,eval_metrics}.py`；`.env.example`；`tests/{test_extraction,test_entity_cards,test_retrieval,test_eval_metrics,test_query_expansion,test_eval_set,test_answers_api,test_search_api}.py`；`docs/context/{core-modules,dev-environment}.md`；`docs/context/stages/corpus-hygiene/{report.md,handoff.md}` | 45%/9 |
| RUN2 | low | 工作流子代理 | `corpus/{sanguo-entity-cards.md,sanguo-extraction-report.json}`；`corpus/README.md`；`data/**`；`src/app/core/extraction.py`；`tests/test_extraction.py`；`docs/context/eval-record-sanguo-10q-recheck.md`；`docs/context/stages/corpus-hygiene/{gate.json,report.md}` | 40%/10 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| alias 表 | 已知错/冲突/泛称/单字剔除；同人组 remap；双写/地名保留；canonical 在最终卡；audit 完整 | tests/test_entity_cards.py |
| target 替换 | 旧 target 卡移除、新卡插入、非 target 卡 mentions 不变（同 canonical 并卡）、别名行按表重渲染 | tests/test_extraction.py |
| 卡校验 | 缺章节/跨卡同名/占位/主人物未分卡/表卡不一致 → issues 非空；修后 0；39/49 不误报 | tests/test_entity_cards.py |
| 近重复去重 | 空白差异 pdf/txt 对 J≥0.8 → 留 1；相邻块/异章 → 全留；top_n=limit；默认 true、关闭=现行为 | tests/test_retrieval.py |
| 配额回填 | 单 doc 10 命中 + 他 doc 10，top_k=5 → 单 doc ≤3，不足回填 | tests/test_retrieval.py |
| 覆盖/失败层 | facts 在 citations 全覆盖=1；缺组/无引用/生成失败分层正确；10 题平均 | tests/test_eval_metrics.py |
| 评测集别名 | 卧龙→諸葛亮、公瑾→周瑜仍成立（繁体目标） | tests/test_eval_set.py |

## 运行测试
- `uv run pytest -m "not integration" -q && uv run ruff check . && uv run ruff format --check .`
- `uv run python scripts/validate_entity_cards.py --cards corpus/sanguo-entity-cards.md --aliases corpus/sanguo-aliases.json --audit corpus/sanguo-alias-dropped.json --corpus corpus/sanguo.txt`
- `uv run python scripts/extract_entity_cards.py --input corpus/sanguo.txt --outdir corpus --alias-table corpus/sanguo-aliases.json --base-cards corpus/sanguo-entity-cards.md --targets 關羽,張飛,許褚,典韋,曹丕,曹叡,諸葛亮,姜維,劉備`（需 Ollama；截断输出，失败报 tail）
- 候选 A/B（RUN2，一次性探针）：旧公轨 `/api/search` top5/top10 各 10 题，最终表+dedup+quota vs baseline record；原始入 `data/eval/`；不新增 CLI。
- 重灌/复评（dev-environment §6.1/§7）：`seed_public_demo.py --reset --confirm-reset`；先 `run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck.md --raw-out data/eval/sanguo-10q-recheck.json`，再同命令加 `--verify`（只校验记录，不发请求）。
- 退出码非 0：只报失败用例/断言差异/最后 20 行；不静默跳过；服务不可达=blocked。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| alias 表 dropped/uncertain/curated 确认 | 语义取舍/别名正确性需用户拍板 | `corpus/sanguo-aliases.json` + `sanguo-alias-dropped.json` | 1 读 dropped/uncertain 2 读 curated 必保/双写/地名 3 确认/改删 | 已知错清零、无静默缩表、可疑项已裁决 | ≤10min |
| 复评答案与 target 卡抽检 | 卡片事实忠实度/答案流畅度属主观判断 | recheck 记录 + `corpus/sanguo-entity-cards.md` | 1 读指标与 10 题答案/引用 2 抽读 8 张 target 卡 | 指标达门槛；无明显编造/串人；你宣告是否接受 | ≤10min |
