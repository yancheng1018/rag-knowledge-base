# corpus-hygiene · plan

plan_session:sess_9d4ce6d6-66e2-4738-8658-8f515701c57b

## 目标
#30 修复 eval-10q 暴露的数据/检索缺陷：同文去重 + 按文档配额；别名/繁简归一；别名表与实体卡高置信重建。复评达门槛，不达停报裁决。

## 范围
- 数据：并卡只按 curated 同人组合并（未列组合不并，跨人名别名直接剔除）；新增 `corpus/sanguo-merge-groups.json` 与 curated `corpus/sanguo-aliases.json`（人物别名白名单，含繁简双写；canonical=卡名）；`extract_entity_cards.py` 增 `--merge-groups/--alias-table`，用 curated 表过滤卡别名且不再自动生成别名表；全量重抽卡片+报告（txt/pdf 不动）；新增 `scripts/validate_entity_cards.py`（章节存在性/跨卡冲突/占位别名/主人物分卡/curated 表一致性）。
- 检索：`retrieval.py` rerank 全候选后近重复去重（空白无关 4-gram Jaccard≥0.8，留排名高者）+ 每文档配额 ceil(top_k/2)（不足 top_k 用剩余去重候选回填）；配置 `retrieval_dedup_enabled`；API/schema 不变。
- 评测：`eval_metrics` 增上下文事实覆盖（expected_facts 在 citations 的覆盖率）与失败层（召回/上下文/生成/引用）；复评记录 `docs/context/eval-record-sanguo-10q-recheck.md`，基线不动。
- 文档：core-modules（extraction/retrieval/config）、dev-environment（重抽/重灌/复评）、corpus/README（recipe/指纹/curated 表口径）。
- 不做：#29 多查询/RRF/上下文组装/prompt；第二语料 #28；换 embedding/生成模型；API 契约；全局整句繁简转换/索引侧归一（归 #29，见 D3）；私轨数据。

## 不变量
- 7 路由与请求/响应 schema 不变；501 stub 不动。
- 评测集 10 题冻结；基线 `eval-record-sanguo-10q.md` 不改；txt/pdf 指纹不变。
- 去重只在检索链路；响应 `query` 仍原文；citations=送入生成的命中，序不变。
- 私轨零触碰；密钥/数据不入仓；不跳过测试、不放宽断言、不改题。

## 验收
- pytest 与 ruff 双绿；新增用例全绿。
- 校验器：0 跨卡冲突、0 章节缺失、0 占位/泛称别名；主人物分卡：典韋/許褚、曹叡/曹丕、姜維/诸葛亮、高覽/張郃、張飛/關羽；别名表无已知错映射、含 卧龙→诸葛亮/公瑾→周瑜/凤雏→庞统、繁简双写。
- 检索单测：近重复对只留 1、配额+回填、top_k 截断；e2e：复评 10/10 HTTP 200，新记录含上下文覆盖/失败层。
- 门槛：recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、avg_context_fact_coverage≥0.85；不达停报。
- gate.json + report.md 产出；docs 同步。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 数据修复=全量重抽（修正规则后一 CLI），非逐人物定向补抽 | 受影响人物覆盖 >2/3 章节；定向补抽需加卡解析/替换，代码更多、一致性更差；主人物分卡在校验闸单列 |
| D2 | 并卡=仅 curated 同人组合并；未列组合一律不并，跨人名别名剔除 | 自动并卡是本次误并根因；同人组由人复核，零 T/S 推断 |
| D3 | 繁简/异名=curated 别名表人物级白名单（含繁简双写、簡→繁 canonical）；全局整句转换/索引侧归一不做 | 旧库探针：整句转繁 per-question 有升有降（recall@5 0.6→0.9 但 MRR 仍 0.553<0.6），不足以过门槛；#29 已列繁简双写/多查询 |
| D4 | 别名表=curated 文件为 app 唯一源；抽取用同表过滤卡别名；不再自动生成别名表 | 高置信、可复核；现 261 条自动表噪声大 |
| D5 | 去重=rerank 全候选近重复 Jaccard≥0.8 留排名高者；配额 ceil(top_k/2)/doc，不足回填 | 探针：top10 跨格式近重对 1–3/题；q6 主锚 15→10/11，q10 8→6 |
| D6 | 评测诊断=新增 context_fact_coverage + failure_layer；基线保留，新增 recheck 记录 | 路线图分层诊断；基线可比 |
| D7 | 复评=重灌公轨 3 文档（新卡 md），RO 通道按 dev-environment §6.1；私轨不碰 | 公轨红线；seed 脚本 3 文档断言 |
| D8 | 门槛=recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、上下文覆盖≥0.85；不达停报 | 路线图 #30 |
| D9 | 执行=workflow；implement low、review max；stage_hard_m=5；项目无档位表，按用户级 model-tiers 记明；2 RUN | 简化：无 OpenCC/A-B/三新模块 |
| D10 | 私轨两本不删不灌，留待管线定稿后统一重灌 | roadmap 2026-12-07 记录 |

## 执行卡
RUN1=实施（implement→check→repair→report）：数据规则/curated 表/校验器/检索去重/评测指标/测试/文档；RUN2=重抽+校验+重灌+复评（check→repair→report）。repair 仅机械，涉语义停报。启动前按 stage.json.models 绑 model()（无档位表记明）；RUN 收尾 report 记 `session:<id>｜total/请求｜上下文峰值`。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `src/app/core/{extraction,retrieval}.py`；`src/app/api/{search,answers}.py`（仅 dedup 开关）；`src/app/config.py`；`.env.example`；`scripts/{extract_entity_cards,validate_entity_cards}.py`；`corpus/{sanguo-merge-groups.json,sanguo-aliases.json}`；`tests/{test_extraction,test_entity_cards,test_retrieval,test_eval_metrics,test_query_expansion,test_config}.py`；`docs/context/{core-modules,dev-environment}.md` | 45%/9 |
| RUN2 | low | 工作流子代理 | `corpus/sanguo-{entity-cards.md,aliases.json,extraction-report.json}`；`corpus/README.md`；`docs/context/eval-record-sanguo-10q-recheck.md`；`data/**`；`docs/context/stages/corpus-hygiene/{gate.json,report.md}` | 40%/10 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 并卡组 | 許褚别名典韋+典韋卡 → 不并、别名剔除；姜维/姜維 在同人组 → 并 | tests/test_extraction.py |
| 别名过滤 | 曹叡→曹丕、黃忠翼德、朕/将军/占位 → 卡别名剔除；curated 双写保留 | tests/test_entity_cards.py |
| 卡校验 | 缺章节/跨卡同名/占位别名/主人物未分卡 → issues 非空；修后 0 | tests/test_entity_cards.py |
| 近重复去重 | 空白差异 pdf/txt 对 Jaccard≥0.8 → 留 1；相邻块/异章 → 全留 | tests/test_retrieval.py |
| 配额回填 | 单 doc 10 命中 + 他 doc 10，top_k=5 → 单 doc ≤3，不足回填 | tests/test_retrieval.py |
| 上下文覆盖/失败层 | facts 在 citations 全覆盖=1；缺组/无引用/生成失败分层正确 | tests/test_eval_metrics.py |
| 评测集别名 | 卧龙→诸葛亮、公瑾→周瑜仍成立 | tests/test_eval_set.py（沿用） |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python scripts/validate_entity_cards.py --cards corpus/sanguo-entity-cards.md --aliases corpus/sanguo-aliases.json --corpus corpus/sanguo.txt --merge-groups corpus/sanguo-merge-groups.json`
- `uv run python scripts/extract_entity_cards.py --input corpus/sanguo.txt --outdir corpus --merge-groups corpus/sanguo-merge-groups.json --alias-table corpus/sanguo-aliases.json`（需 Ollama；截断输出，失败报 tail）
- 公轨重灌/复评（dev-environment §6.1/§7）：`seed_public_demo.py --reset --confirm-reset`；`run_eval.py ... --out docs/context/eval-record-sanguo-10q-recheck.md --raw-out data/eval/sanguo-10q-recheck.json`
- 退出码非 0：只报失败用例/断言差异/最后 20 行；不静默跳过

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 复评答案与重抽卡抽检 | 卡片事实忠实度/答案流畅度属主观判断；自动指标只覆盖结构 | `docs/context/eval-record-sanguo-10q-recheck.md` + `corpus/sanguo-entity-cards.md` | 1 读指标与 10 题答案/引用；2 抽读 8 张主人物卡 | 指标达门槛；答案无明显编造/串人；卡片无跨人物内容；你宣告是否接受 | ≤10min |
