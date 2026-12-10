# retrieval-generation · plan

plan_session:sess_dddc4a69-e535-45da-b54c-d03437431068

## 目标
#29 检索与生成优化：枚举子查询多查询 + RRF 融合 + 提示词重构 + 知识卡定向补全；复评达 #29 门槛，并恢复 #30 后回退的 q5。

## 范围
- 检索：query variants（别名展开原句 + 冒号后顿号列表子查询）→ Qdrant 多 prefetch RRF → rerank（原句展开）→ 近重去重/配额；单 variant 走原 hybrid；`retrieval_candidates` 保持 20；API/schema 不变。
- 生成：`build_answer_messages` 去掉「第N块」标签；system 加固原文关键词/枚举/回目与叙事排序规则；answer top_k 保持 5（8 块实测超 qwen2.5 有效上下文，生成退化）。
- 知识卡：4 处定向补全/纠错（三顾事件参与者、諸葛瑾长兄/幕宾、孔融假第八十回、诸葛均关系），逐条附原文；只重传 md，不全量重抽。
- 不做：全局繁简（S2T）转换/索引侧归一（列后续候选）、candidates 调参、ordered_facts 口径改动（列后续候选；report 人工核对 q9/q10）、全量重抽、换模型、第二语料、API 契约、私轨、前端。

## 不变量
- 7 路由与请求/响应 schema 不变；501 stub 不动；评测集 10 题与旧记录不改。
- 检索错误契约（Embedding/Rerank/Storage）不变；0 命中短路不变；响应 `query` 原文；citations=送入生成命中、序不变。
- 私轨零触碰；密钥/数据不入仓；不跳过测试、不放宽断言、不改题。

## 验收
- pytest 与 ruff 双绿；新增用例全绿；`validate_entity_cards.py` 0 issue。
- 复评 10/10 HTTP 200；门槛：answer_ok≥0.7、事实覆盖≥0.8、引用支撑≥0.9、recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、上下文覆盖≥0.85；不达停报。
- q5 恢复通过（#30 前=通过、后=recall 失败）；检索指标不低于 #30 after（0.7/0.8/0.5/0.8）。
- 4 处 curated 卡事实有回归断言；q9/q10 结论在 report 人工核对。
- gate.json + report.md 产出；docs 同步。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 多查询=别名展开原句+枚举子查询；Qdrant 多 prefetch RRF；rerank 原句；单 variant 走原 hybrid | 探针：q9 赤壁 hybrid 22→4、q10 主锚 6→4；q5/q7 由卡片兜底，无需 candidates/繁简 |
| D2 | candidates 保持 20；不做 S2T/全局繁简转换 | 卡表已含人物繁简映射；q5/q7 由卡、q9 由同名子查询；30 只对 q6 東風/原始文本有用且 +4s，非门槛 |
| D3 | answer top_k 保持 5 | 8 块实测 q5 编题、q6 跑题（超 qwen2.5 有效上下文）；5 块内靠卡片与检索精度 |
| D4 | prompt 去 chunk_index，加原文关键词/回目/叙事排序 | q10 把「第616块」当时间序、q9 缺回目；去块号+规则后 q9 实测通过 |
| D5 | 知识卡 4 处定向补全/纠错，不重抽 | 事件卡缺参与者、諸葛瑾卡缺长兄/幕宾、孔融卡假章节、诸葛均卡错关系；均 #30 余项，附原文；四卡非 target，重抽不覆盖 |
| D6 | ordered_facts 口径加固不做，列后续候选；report 人工核对 q9/q10 结论 | 首现口径可被开头清单影响（probe_prompt2 复现，prompt3 未复现）；改口径需单独规格+基线重算，不属本阶段门槛 |
| D7 | 执行=workflow；implement low、review max；stage_hard_m=5；2 RUN | 项目无档位表，按用户级 model-tiers 记明；与 #30 同构 |
| D8 | 不做全量重抽/换模型/第二语料/API 契约/去重配额调参 | 范围边界；复评后 answer_ok 不达再裁决换生成模型 |

## 执行卡
RUN1=代码+卡（query variants/多 prefetch/prompt/4 处卡+回归/文档）；RUN2=重传 md+复评+人工核对+gate/report。repair 仅机械，涉语义停报。启动前按 stage.json.models 绑 model()；RUN 收尾 report 记 `session:<id>｜total/请求｜上下文峰值`。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `src/app/core/{query_expansion,retrieval,storage,generation}.py`；`src/app/api/{search,answers}.py`；`corpus/sanguo-entity-cards.md`；`tests/{test_query_expansion,test_retrieval,test_storage,test_generation,test_search_api,test_answers_api,test_entity_cards}.py`；`docs/context/core-modules.md`；`corpus/README.md` | 45%/9 |
| RUN2 | low | 工作流子代理 | `docs/context/eval-record-sanguo-10q-recheck2.md`；`data/eval/**`；`docs/context/dev-environment.md`；`docs/context/stages/retrieval-generation/{gate.json,report.md}` | 40%/10 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 枚举子查询 | 冒号后 2–4 个顿号项 → 每项展开；无冒号/单项/超长 → [] | tests/test_query_expansion.py |
| 多查询编排 | 2 variants → multi 4 prefetch、rerank 原句、top_n=20；单 variant 走 hybrid；0 命中短路 | tests/test_retrieval.py |
| 存储 multi | vectors/texts 等长 → 2N prefetch、limit、corpus filter；空/不等长 → []/ValueError | tests/test_storage.py |
| prompt | 无「第N块」；有 [i] 来源/关键词/排序规则；i 与 hits 序一致 | tests/test_generation.py |
| 端点 | citations 序=检索序；prompt 无块号；top_k 截断；variants 传入 | tests/test_search_api.py、tests/test_answers_api.py |
| 卡片事实 | 三顾卡含博陵崔州平/诸葛均/黄承彦；諸葛瑾卡含「長兄諸葛瑾」「幕宾」；孔融卡无第八十回、含第四十回；诸葛均卡含「诸葛亮之弟」且无「徐庶的弟弟」 | tests/test_entity_cards.py |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python scripts/validate_entity_cards.py --cards corpus/sanguo-entity-cards.md --aliases corpus/sanguo-aliases.json --corpus corpus/sanguo.txt --audit corpus/sanguo-alias-dropped.json`
- RUN1 只读探针（temp）：q9 多查询 rank/上下文（q5/q7/q10 由 RUN2 重传卡后复评验证；探针不写项目）
- 按 dev-environment §6.1 以新代码重启 8001（env 不变）、预热；GET 文档 → DELETE 旧 md → POST 新卡（multipart file）；断言 3 文档
- 复评：`uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck2.md --raw-out data/eval/sanguo-10q-recheck2.json --top-k 10 --answer-top-k 5 --timeout 180`
- `run_eval.py` 同参数加 `--verify`（校验记录 hash/10 题/指标齐全）
- 退出码非 0：只报失败用例/断言差异/最后 20 行；不静默跳过

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 复评答案/卡片/结论抽检 | 答案忠实度、卡片可读性、q9/q10 结论属主观/需拍板；自动指标只覆盖结构 | recheck2 记录 + `corpus/sanguo-entity-cards.md` | 1 读指标与 10 题答案/引用；2 抽读 4 处修改卡与 q9/q10 结论 | 指标达门槛；q5 恢复；答案无明显编造/串人；你宣告是否接受 | ≤10min |
