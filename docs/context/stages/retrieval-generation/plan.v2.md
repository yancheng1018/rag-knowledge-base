# retrieval-generation · plan v2
plan_session:sess_79cb5231-b258-4711-a32b-6d9529fb6260（v2 拍板；v1=sess_dddc4a69-e535-45da-b54c-d03437431068）

## 目标
#29：枚举子查询多查询 + 扁平 RRF + 最小提示词重构 + 6 处知识卡修正；复评达 #29 门槛；恢复 q5 的 recall@10（不宣称 q5 answer 通过）；q9/q10 排序正确。

## 范围
- 检索：`build_subqueries` 取末冒号（`：`/`:`）后 2–4 个顿号项；每项 trim 后 2–20 字、不含句子标点（`，。；：？！,.;:?!`）；任一项不合格或 >4 项 → `[]`；逐项 `expand_query` 后精确去重。API 传 `retrieve(expanded, subqueries=...)`；`retrieve` 用 `dedup([query,*subqueries])`，rerank 仍用主句；单 query 走旧 hybrid；candidates=20；API/schema 不变。
- 生成：`generation.py` 与 `agent.py` 去「第N块」；用户行 `[i] {filename}：{chunk_text}`；system 只加一句「列举/排序题：逐项回答，人名地名沿用资料原文；排序按回目或同一回内叙事先后，不得依据资料编号、块号或提问中的列举顺序。」；answer top_k 保持 5（本阶段不重测 8 块）。
- 卡片：三顾事件卡补 3 参与者、諸葛瑾卡加长兄/幕宾、孔融卡第八十回→第四十回、诸葛均卡改正关系、孫權/周瑜卡删同一假事实；逐条附原文；只重传 md，不全量重抽。
- 不做：全局 S2T/索引归一、candidates 调参、ordered_facts 口径、去重配额公式、全量重抽、换模型、第二语料、API 契约、私轨、前端、q6 专项、api-contract 去重表述修正（记遗留）。

## 不变量
- 7 路由与请求/响应 schema 不变；501 stub 不动；评测集 10 题与旧记录不改。
- 检索错误契约（Embedding/Rerank/Storage）不变；0 命中短路不变；响应 `query` 原文；citations=送入生成命中、序不变。
- 私轨零触碰；密钥/数据不入仓；不跳过测试、不放宽断言、不改题、不删旧 v1。

## 验收
- pytest 与 ruff 双绿；新增/更新用例全绿；`validate_entity_cards.py` 0 issue。
- 卡片回归：三顾卡 `博陵崔州平`；諸葛瑾卡 `長兄諸葛瑾`+`幕宾`；孔融卡 `第四十回` 且无 `第八十回`；诸葛均卡 `诸葛亮之弟` 且无 `徐庶的弟弟`；全局无 `孔融献歌`。
- RUN1 temp 复评（新代码、旧卡）对照 #30 recheck：q9/q10 answer_ok（ordered 真、facts 不降）；其余 8 题 answer_ok/fact coverage 不低于 recheck；不达停报。
- 复评 10/10 HTTP 200；门槛：answer_ok≥0.7、事实覆盖≥0.8、引用支撑≥0.9、recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、上下文覆盖≥0.85；不达停报。
- q5 恢复=recall@10 命中（answer_ok 另记观察）；检索三项不低于 #30 after（0.7/0.8/0.5），上下文覆盖不低于 0.8；report 列与 #30 after 的逐项 diff（含 citation 1.0）。
- q9/q10 结论在 report 人工核对；gate.json + report.md 产出；docs 同步。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 子查询：末冒号、2–4 项、2–20 字、无句子标点、全有或全无、逐项展开+去重；主句 rerank；单 query 旧 hybrid | q9/q10 均命中；避免部分枚举噪声 |
| D2 | 扁平 2N prefetch RRF 等权 k=2；storage 新增 multi 方法；空→[]、不等长→ValueError；旧方法保留 | 最简；单 variant 零风险 |
| D3 | prompt 最小改动：去块号+一句规则；generation+agent 同步；top_k=5 | 回归面最小；agent 同标签同风险 |
| D4 | 卡片 6 处，改写现有 bullet、附原文；回归+README；不重抽 | 同一缺陷修净；防未来重抽覆盖 |
| D5 | q5 验收=recall@10；baseline 四项=recall5/recall10/MRR/context；citation diff 记录 | baseline q5 answer 本失败；0.8 非检索 |
| D6 | 未留档探针数字标注；RUN1 用 temp run_eval 实测，不要求复现 22→4 | 证据可复现 |
| D7 | 执行=workflow；implement low、review max；stage_hard_m=5；2 RUN；RUN1 45%/9、RUN2 40%/10 | 与 #30 同构 |
| D8 | RUN2：RW 重传→RO 重启→q5/q7 search 探针→全量复评→verify；gate 单一 owner；不达硬停 | 防卡片/排序失败烧复评 |
| D9 | q6、api-contract:70、agent 其它提示词问题记遗留；本阶段不扩 | 范围纪律 |
| D10 | B′（2026-12-10 用户裁决，review 追加）：`build_subqueries` 先剥整段末尾句末标点（`。！？.!?`）再切「、」；q9/q10 单点复测；卡再修 4 处（劉備/曹丕/諸葛亮/赤壁地点卡），只改现有 bullet/新增 1 卡，不重抽；附原文 | RUN1 首轮 q9/q10 answer_ok 未达且发现多查询被句末「。」判废；执行记录 handoff-detail §17-18 |
| D11 | A′（2026-12-11 用户裁决，review 追加）：prompt 在列举/排序规则后追加「先写回目号再按回目号排序」一句；generation/agent 两处 payload 固定 `temperature=0`；q10 列观察项（不宣称通过），不换模型、不再调 prompt/数据；RUN2 用 temp=0 + server 300/client 360 | A′ 复测 q9 稳定过、q10 仍错；执行记录 handoff-detail §19-20 |
| D12 | RUN2 修订（2026-12-11 用户「按你推荐来」批准，review 追加）：删除 RW 重传/q5·q7 单题探针，改 10 题 retrieval-only 预检；主会话执行替代 D7 的 RUN2 工作流；绝对门槛、10 题全计、q10 不排除指标但不宣称通过、q6 如实写失败 | 预检四项 1.0/1.0/0.7/0.95 全过；卡片已重传（doc f168483d…/1035）；session:sess_d1bdc847 |

## 执行卡
RUN1=代码+测试+6 卡+文档；RUN1 temp 复评（新代码旧卡，只读）对照 recheck。RUN2=RW 重传 md→RO 重启→q5/q7 search 探针→全量复评→verify。repair 仅机械，涉语义停报。启动前按 stage.json.models 绑 model()；RUN 收尾 report 记 `session:<id>｜total/请求｜上下文峰值`。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | `src/app/core/{query_expansion,retrieval,storage,generation,agent}.py`；`src/app/api/{search,answers}.py`；`corpus/sanguo-entity-cards.md`；`corpus/README.md`；`tests/{test_query_expansion,test_retrieval,test_storage,test_generation,test_agent,test_search_api,test_answers_api,test_entity_cards}.py`；`docs/context/core-modules.md` | 45%/9 |
| RUN2 | low | 工作流子代理 | `docs/context/eval-record-sanguo-10q-recheck2.md`；`data/eval/**`；`docs/context/dev-environment.md`；`docs/context/stages/retrieval-generation/{gate.json,report.md}` | 40%/10 |

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 子查询解析 | 末冒号后 2–4 项 → 逐项展开；无冒号/1 项/>4/超长/含句子标点 → []；去重、顺序保持 | tests/test_query_expansion.py |
| 多查询编排 | 主句+1 子查询 → 4 prefetch、rerank 主句、top_n=20；单 query → 旧 hybrid；0 命中短路 | tests/test_retrieval.py |
| 存储 multi | vectors/texts 等长 → 2N prefetch、同 limit/filter；空 → []；不等长 → ValueError；缺 collection → [] | tests/test_storage.py |
| prompt | 无「第N块」；含 `[i] {filename}：`、`沿用资料原文`、`回目`；i 与 hits 序一致；agent 同步 | tests/test_generation.py、tests/test_agent.py |
| 端点 | citations 序=检索序；prompt 无块号；top_k 截断；subqueries 传入；query 原文 | tests/test_search_api.py、tests/test_answers_api.py |
| 卡片事实 | 6 处事实/否定断言；全局无「孔融献歌」；节数正确 | tests/test_entity_cards.py |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run python scripts/validate_entity_cards.py --cards corpus/sanguo-entity-cards.md --aliases corpus/sanguo-aliases.json --corpus corpus/sanguo.txt --audit corpus/sanguo-alias-dropped.json`
- RUN1：按 dev-environment §6.1 以新代码启动 8001（旧卡索引，只读）→ 预热 → `uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out "$TEMP/rg-run1.md" --raw-out "$TEMP/rg-run1.json" --top-k 10 --answer-top-k 5 --timeout 180`；与 recheck 逐题对照，不写项目。
- RUN2：按 §6.1 以 RW 启动 → GET /api/documents 取 md doc_id → DELETE → POST 新卡（multipart file）→ 断言 3 文档 → 切 RO + READ_ONLY=true 重启 → 预热。
- RUN2 探针：temp 脚本或 curl POST /api/search（q5/q7，top_k=10）断言 `博陵崔州平`、`長兄諸葛瑾` 在 top10；不达停报。
- 复评：`uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck2.md --raw-out data/eval/sanguo-10q-recheck2.json --top-k 10 --answer-top-k 5 --timeout 180`
- 校验：`uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck2.md --raw-out data/eval/sanguo-10q-recheck2.json --top-k 10 --answer-top-k 5 --timeout 180 --verify`
- 退出码非 0：只报失败用例/断言差异/最后 20 行；不静默跳过。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 复评答案/卡片/结论抽检 | 忠实度、卡片可读性、q9/q10 结论属主观/需拍板；自动指标只覆盖结构 | recheck2 记录 + `corpus/sanguo-entity-cards.md` | 1 读指标与 10 题答案/引用；2 抽读 6 处修改卡与 q9/q10 结论 | 指标达门槛；q5 recall@10 恢复；答案无明显编造/串人；你宣告是否接受 | ≤10min |
