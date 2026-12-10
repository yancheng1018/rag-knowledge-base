# retrieval-generation · handoff-detail（RUN1 阻塞，换会话续跑用）

> 本文件是 `handoff.md` 的详细附录；冷启动先读 `handoff.md` 的 25 行胶囊，再读本文件。
> 记录时间：2026-12-10；状态：RUN1 实施完成、门禁绿、临时复评 10/10，但 q9/q10 答错；RUN2 未启动；未 commit。
> 用户尚未在 B′（修 parser + 换生成模型）与 C（明确把 q9/q10 降为观察项）之间裁决。

## 1. 一句话现状

代码/测试/卡片/文档已按 plan.v2 落地，pytest 460 passed、ruff 双绿、validator 0 issue、6 处卡片回归通过；以新代码+旧卡索引跑完 10 题临时复评，10/10 HTTP 200，但 q9/q10 的 `answer_ok=false`、`ordered=false`（真实排序错误），其余 8 题不降。复核发现 **RUN1 的多查询路径从未真正触发**（`build_subqueries` 被句末「。」判废），所以 RUN1 检索改动对指标零效果；q9 的赤壁证据也不在上下文。下一步不是直接 RUN2，而是先裁决 B′/C。

## 2. 阶段目标与不可变量（plan.v2）

- 目标：#29 枚举子查询多查询 + 扁平 RRF + 最小提示词 + 6 处知识卡修正；复评达 #29 门槛；恢复 q5 recall@10。
- 不变量：7 路由与请求/响应 schema 不变；501 stub 不动；评测集 10 题与旧记录不改；检索错误契约不变；0 命中短路不变；响应 `query` 原文；citations=送入生成命中且序不变；私轨零触碰；不 skip/放宽测试；不 commit（用户未确认）。
- 规格文件：`docs/context/stages/retrieval-generation/plan.v2.md`（唯一权威；plan.md=v1 保留不动）。
- 卡片/测试/写域：plan.v2 执行卡（RUN1 写域见 §8）。

## 3. 已完成工作与门禁证据

### 3.1 代码实施（全部已落盘，未 commit）

- `src/app/core/query_expansion.py`：新增 `build_subqueries(query, alias_map)`：
  - 取最后一个「：」或「:」之后；按「、」切分并 strip；项数 2–4；每项 2–20 字；任一项含句子标点 `，。；：？！,.;:?!` 或越界 → `[]`；逐项 `expand_query` 后精确去重。
  - **缺陷见 §5.1：句末「。」会把末项判废，q9/q10 原句全部返回 `[]`。**
- `src/app/core/retrieval.py`：`retrieve(..., subqueries=None)`；`variants=dedupe([query,*subqueries])`；单 variant 走旧 `search_documents_hybrid`；多 variant 走 `search_documents_hybrid_multi`；rerank 仍只用主句；limit/top_n、近重去重、每 doc 配额、0 命中短路、错误上抛均未变。
- `src/app/core/storage.py`：`VectorStore` 新增第 7 方法 `search_documents_hybrid_multi(query_vectors, query_texts, limit, corpus=None)`；QdrantStore 实现每 variant 一对 dense+BM25 prefetch（2N 条）、`RrfQuery(rrf=Rrf())` 默认 k=2、同 limit/filter；空→`[]`；不等长→`ValueError`；缺 collection→`[]`；其他异常包 `StorageError`；旧 hybrid 方法未改。
- `src/app/core/generation.py` / `agent.py`：用户行从 `[i] {filename} 第N块：{text}` 改为 `[i] {filename}：{text}`；system 各追加一句「列举/排序题：逐项回答，人名地名沿用资料原文；排序按回目或同一回内叙事先后，不得依据资料编号、块号或提问中的列举顺序。」
- `src/app/api/search.py` / `answers.py`：`expand_query` 旁调用 `build_subqueries`，把 `subqueries` 传给 `retrieve`；响应 `query` 仍原文；citations/0 命中/错误映射/agent 分支不变。
- `corpus/sanguo-entity-cards.md`：6 处定向修正（三顾事件卡补博陵崔州平/诸葛均/黄承彦；諸葛瑾卡补長兄/幕宾并明确第三十七回諸葛均语+原文「幕賓」；孔融卡第八十回→第四十回；诸葛均卡「徐庶的弟弟」→「诸葛亮之弟」；孫權/周瑜卡删「孔融献歌」假事实）。卡头计数 26/12 已正确。
- `corpus/README.md`：新增「知识卡定向修正（retrieval-generation）」小节。
- `docs/context/core-modules.md`：同步 build_subqueries/retrieval/storage/prompt/agent 行为；明确 rerank 主句是 expanded 主句。
- `docs/context/current-work.md` 状态行已改为：`retrieval-generation：检索与生成优化（实施中，RUN1 阻塞：q9/q10 answer_ok 未达，待裁决；plan.v2）[1/2]`。

### 3.2 测试与门禁（最后一次修复轮）

- `uv run pytest -m "not integration" -q`：**460 passed, 12 deselected in 2.78s**。
- `uv run ruff check .` + `uv run ruff format --check .`：均 exit 0。
- `uv run python scripts/validate_entity_cards.py --cards corpus/sanguo-entity-cards.md --aliases corpus/sanguo-aliases.json --corpus corpus/sanguo.txt --audit corpus/sanguo-alias-dropped.json`：`RESULT: cards=1023 aliases=184 issues=0`。
- 卡片回归（独立 Python 检查）：6 处通过；全局无「孔融献歌」。
- 独立规格核对（$max）：上轮 7 项缺口全部通过；测试未 skip/放宽；`tests/conftest.py` 无改动；写域无越界。

## 4. 临时复评结果（新代码+旧卡索引，180s 超时）

### 4.1 环境

- 应用：`127.0.0.1:8001`，新代码，`READ_ONLY=true`，`QDRANT_URL=http://127.0.0.1:6335`，`QDRANT_COLLECTION=public_kb`，`ALIAS_TABLE_PATH=corpus/sanguo-aliases.json`，**进程级 `GENERATION_TIMEOUT_SECONDS=180`**（.env/代码未改）。
- 旧卡索引 3 文档：sanguo-entity-cards.md 1034 chunks / sanguo.pdf 952 / sanguo.txt 929；未 re-index/重传。
- Qdrant 6335 `public_kb` 无鉴权、仅 loopback；Ollama 11434 有 qwen2.5:latest / qwen3-embedding:0.6b。
- 当前注意：最后一次检查 `netstat :8001` 无监听（应用已退出/被回收）；Qdrant 6335 仍在；Ollama 模型可能已卸载（`/api/ps` 为空），下一次生成会重新加载。

### 4.2 复评命令

```bash
uv run python scripts/run_eval.py \
  --base-url http://127.0.0.1:8001 \
  --eval-set corpus/eval/sanguo-10q.json \
  --out C:/Users/Yucheng/AppData/Local/Temp/rag-run1/rg-run1.md \
  --raw-out C:/Users/Yucheng/AppData/Local/Temp/rag-run1/rg-run1.json \
  --top-k 10 --answer-top-k 5 --timeout 180
```

结果：`[eval] 完成 10 题；recall@5=0.700 mrr@10=0.500 answer_ok=0.500`。

### 4.3 逐题对照（vs `data/eval/sanguo-10q-recheck.json`，即 #30 recheck）

| 题 | answer_ok base→new | fact base→new | ordered new | recall@10 new |
|---|---|---|---|---|
| q1 wancheng | T→T | 1→1 | T | T |
| q2 bowangpo | T→T | 1→1 | T | T |
| q3 alias-wolong | T→T | 1→1 | T | T |
| q4 alias-gongjin | T→T | 1→1 | T | T |
| q5 three-visits | F→F | 0.333→0.333 | T | F |
| q6 chibi | F→F | 0→0 | T | T |
| q7 zhuge-jin | F→F | 0.5→0.5 | T | F |
| q8 xiahou-yuan | T→T | 1→1 | T | T |
| q9 temporal-battles | F→F | 1→1 | **F** | T |
| q10 enthronement | F→F | 1→1 | **F** | T |

全局 new = base：recall@1=0.3、@3=0.7、@5=0.7、@10=0.8、MRR@10=0.5、answer_ok=0.5、citation_evidence=1.0、avg_fact=0.7833、avg_context=0.8。结论：其余 8 题不降；q9/q10 未达；整体与 #30 recheck 逐项相同。

### 4.4 q9/q10 实际答案（temp JSON）

- q9：`1. 赤壁之战 2. 官渡之战 3. 猇亭之战`；解释称「赤壁之战发生在官渡之战之前」。正确：官渡（第 30 回）→赤壁（第 49 回）→猇亭（第 83 回）。
- q10：`1. 刘备称帝… 3. …曹丕…`；结论「刘备称帝在前，曹丕篡汉在后」。正确：曹丕篡汉（第 80 回前半）→刘备称帝（第 80 回后半/第 81 回）。
- 这是真实答案错误，不是 `ordered_facts` 被开头清单误伤的指标问题。

## 5. 复核发现（关键，换会话必读）

### 5.1 RUN1 多查询从未触发（确定性 bug）

`build_subqueries` 对 q9/q10 的原句返回 `[]`：

```python
build_subqueries("请按时间先后顺序排列以下三场战役：猇亭、官渡、赤壁。", {}) == []
build_subqueries("请按时间先后顺序排列：刘备称帝、曹丕篡汉。", {}) == []
# 去掉句末「。」后：
# q9 → ["猇亭", "官渡", "赤壁"]
# q10 → ["刘备称帝 劉備", "曹丕篡汉"]（经 alias 展开）
```

原因：末项「赤壁。」「曹丕篡汉。」含句子标点「。」；plan.v2 的「任一项不合格 → []（全有或全无）」把它判废。q1–q8 无冒号，本来就不走多查询；所以 **整个 RUN1 的多查询改动对 10 题复评零效果**，全局指标与 #30 recheck 完全相同。这是规格/实现共同漏掉的边界：句末句号是整句终止符，不是枚举项内部标点。

### 5.2 即使修掉句末「。」，q9 的赤壁证据仍进不了上下文

- 单查询 `"赤壁"` 经 `store.search_documents_hybrid(limit=30)`：第 49 回「望赤壁進發」chunk（sanguo.pdf chunk 389）排 **第 21**。
- 用 q9 去掉句号的 3 个子查询做 `search_documents_hybrid_multi(limit=20/25/30)` + 真实 reranker（主句）+ 近重去重/配额 top_k=5，模拟结果：top5 始终是官渡卡、第 30 回 txt、吳班/馬良/第 30 回 pdf 一类，**没有赤壁**。
- 结论：仅修 parser 或仅把 candidates 从 20 提到 25/30，**不足以**让 q9 通过；需要 per-subquery 覆盖保证（每个子查询至少 1 条进答案上下文）或别的检索策略。limit=20 时第 21 位只差一格，但 rerank 主句仍把赤壁压下去。

### 5.3 q10 是生成推理问题，不是检索缺失

q10 的 top5 citations 已包含第 80 回正确原文：

- `sanguo.pdf` chunk 631 / `sanguo.txt` chunk 616：曹丕自立为大魏皇帝 → 孔明等请汉中王即皇帝位；
- `sanguo.txt` chunk 613：第 80 回回目「曹丕廢帝篡炎劉　漢王正位續大統」。

模型仍答「刘备称帝在前」。plan.v2 的「去块号 + 一句排序规则」已生效（答案不再引用块号），但对 qwen2.5 不够；q10 需要更强生成模型（或明确降为观察项）。

## 6. 生成超时插曲（不是答案质量原因）

- 前两次 RUN1 临时复评在 q1、q6 遇到 502 `{"detail":"生成服务调用失败"}`。
- 根因：应用侧 `GENERATION_TIMEOUT_SECONDS=60` 撞上 Ollama 一次 59.99s 的 `/v1/chat/completions` 500（`C:/Users/Yucheng/AppData/Local/Ollama/server.log`，2026/12/10 04:16:04）；同一 q6 直连复现约 2.2s，属环境偶发卡顿/模型重载。
- 处置：第三次复评以进程级 `GENERATION_TIMEOUT_SECONDS=180` 启动，10/10 完成；`.env` 与代码未改。RUN2/recheck2 建议沿用 180s，或在 RUN2 时写进 dev-environment 由用户裁决。

## 7. 工作流运行记录（便于追溯/避免重跑）

- RUN1 实施：`dwfrun-1fe77d7b-c390-4172-a0fc-e4dd79a72637`（门禁绿，独立核对 7 项缺口 → 阻塞）。
- 修复+复评：`dwfrun-cf193064-63ff-4f9a-a76b-fbee98870b0e`（7 项修复 + 核对全过；eval q1 502）。
- 复评重跑：`dwfrun-fb875749-f88e-4249-8f8b-7442bc1897b0`（warmup 200；eval q6 502）。
- 第三次复评：`dwfrun-6eb22b0a-26dc-48d6-80aa-ea136492ebff`（180s；10/10；q9/q10 失败；报告误写「对照未取得」）。
- 修订运行：`dwfrun-40ef2059-35a1-42c3-b5d8-86ef17bc219c`（只修 compare 解析与报告；不重跑评测；最终报告正确）。
- 主会话曾手工做只读探针（越位，已停止）；后续取证/探针应交低档取证工作流。

## 8. 已裁决（勿再问）

- plan.v2 为唯一规格；D1–D9 已拍板；plan.md v1 保留不动。
- 检索：末冒号、2–4 项、2–20 字、无句子标点、全有或全无、逐项展开+精确去重；主句 rerank；单 query 旧 hybrid；candidates=20；answer top_k=5。
- storage：新增 multi；空→[]、不等长→ValueError；旧方法保留。
- prompt：generation+agent 去「第N块」；只加一句列举/排序规则；不加四类规则。
- 卡片：6 处定向修正；不重抽；逐条附原文；諸葛瑾引文归第三十七回諸葛均语、卡内保留「幕宾」+原文「幕賓」。
- q5 验收=recall@10；baseline=0.7/0.8/0.5/0.8；citation diff 记录。
- RUN2=D8：RW 重传→RO 重启→q5/q7 search 探针→全量复评→verify；gate.json 唯一 owner=RUN2。
- 测试不得 skip/xfail/放宽；conftest 未改；不 git add/commit（用户未确认）。
- 私轨零触碰；评测集/旧记录不改；不改 API/schema。
- 生成超时 180s 仅进程级覆盖；.env/代码未改。

## 9. 未解决的问题

1. **q9/q10 未达**：q9 缺赤壁证据 + q10 生成推理错；RUN1 门禁 `q9/q10 answer_ok true` 不达。
2. **多查询 parser bug**：q9/q10 原句返回 `[]`；不修则多查询永远不生效，后续任何 prompt/model 结论都不可信。
3. **q9 覆盖缺口**：赤壁 ch49 排第 21；rerank 主句把赤壁压出 top5；仅调 limit 不够。
4. **q10 推理**：上下文已有正确原文仍答反；prompt 已到极限。
5. **裁决未定**：B′（修 parser + 换模型）vs C（明确降为观察项）；用户尚未选。
6. **RUN2 未启动**：卡片重传/RO 重启/q5·q7 探针/全量复评/verify/gate.json 全未做；q5/q7 仍依赖重传卡，q6 未被 6 处卡片覆盖。
7. **最终门槛风险**：当前 answer_ok=0.5；若 RUN2 修好 q5/q7，最多 7/10=0.7（q6/q9/q10 仍可能失败）；recall@5 0.7<0.8、MRR 0.5<0.6、context 0.8<0.85 仍可能不达，需在 RUN2 前知道。
8. **180s 口径**：recheck2 沿用 180s 还是回 60s，未写进 dev-environment；建议 RUN2 时明确。
9. **stage.json**：仍是规划配置（plan=plan.v2），未回写实施态；非阻塞，finalize/review 处理。
10. **人工验收**：复评答案/卡片可读性/q9/q10 结论未做。
11. **环境**：8001 当前无监听；Qdrant 6335 在；Ollama 模型可能未驻留；重启前需预检+经应用链路预热。

## 10. 备选方案与可能解法

### A. 加强 prompt（不推荐，已证死）

- q9 缺赤壁证据，prompt 无法凭空补；q10 上下文已有正确原文仍答反，D3 那句已失败。继续加规则属过拟合，且不解决 q9。

### B′. 修 parser + 换生成模型（推荐，前提是有更强模型可用）

1. **修 parser（必做）**：`src/app/core/query_expansion.py` 的 `build_subqueries`，在切「、」前剥掉整段末尾的句子结束符：
   ```python
   segment = query[cut + 1 :].rstrip("。！？.!?")
   items = [item.strip() for item in segment.split(_SUBQUERY_DELIMITER)]
   ```
   只剥末端，不放过项内标点；5 项/1 项/内部逗号仍返回 `[]`。
2. **测试**：`tests/test_query_expansion.py` 用 q9/q10 原句做正例；加「5 项+句末句号→[]」「1 项+句末句号→[]」「项内逗号→[]」边界。
3. **单点复测 q9/q10**（不跑全量）：起 8001（新代码+旧卡+180s），POST `/api/answers` q9/q10 top_k=5，检查 citations 是否含 ch49 赤壁、答案是否排序正确。只读探针落 temp，由低档取证工作流跑。
4. **若 q9 仍缺赤壁**：先决定是否做 per-subquery 覆盖（见 D）；若不做，q9 只能走 C。
5. **若 q10 仍错**（大概率）：换生成模型后跑全量 recheck。模型选项需用户定：
   - 本地：qwen3:8b 等（需 ollama pull；8GB VRAM/速度/超时需实测，可能更慢）。
   - 云端：DeepSeek/GLM 等 OpenAI 兼容 API（需 key/成本；改 .env 四键；注意隐私与公版语料边界）。
   - 换模型后必须全量复评，检查其余 9 题不降；可能引入新的 502/超时，需保留 180s。
6. **成本/风险**：一次全量复评约 10 题×检索+生成；换模型可能改所有答案，需重新对照 #30 recheck；若只修 q9/q10 而回归其他题，回退。

### C. 明确降为观察项（高效、无新增资源；需用户拍板）

- 把 RUN1 的「q9/q10 answer_ok true」从硬门禁改为「观察项/人工核对」，在 plan.v2/stage.json 验收口径里明确写「q9/q10 未达成，不宣称通过」。
- 然后进 RUN2：卡片重传可能修好 q5/q7；最终 answer_ok 最多 7/10=0.7（刚好踩线），q6/q9/q10 仍失败；recall@5/MRR/context 门槛仍可能不达。
- 这是验收口径变更，不是技术修复；必须由用户明确批准，且报告不能把 q9/q10 写成通过。若用户要“没有漏洞”，C 只能作为“公开承认未达成”的收尾，不是“把失败改成通过”。

### D. 继续加检索机制（不推荐，过度设计）

- per-subquery 覆盖：每个子查询单独检索 top 1–3，union 到 rerank 结果，保证 final top_k 每个子查询至少 1 条；需改 retrieval 设计、加测试、处理去重/配额顺序。
- per-variant rerank：每个 variant 单独 rerank 再融合；更贵，改动更大。
- candidates 调参：实测 25/30 仍无赤壁进 top5，单独调不够。
- 补赤壁卡/时序卡：直接给答案，属过拟合/答案编码，不推荐。
- 只有用户明确要“把 q9 真正做对且不换模型”时才考虑；否则不要扩。

## 11. RUN2 计划（已废弃，保留历史）

> **已废弃（2026-12-11）**：卡片已重传（doc f168483d…/1035），RUN2 不重传；超时用
> server 300/client 360；以 §20/§21 为准。

前置：B′ 的 parser 修复 + 单点复测通过，或 C 已获用户批准。

命令/步骤（plan.v2:60-64、D8）：

1. 预检：Ollama 11434、Qdrant 6335 `public_kb`、应用 8001；经应用链路预热 q1/q6。
2. RW 重传：
   - 停 8001，起可写 seed 应用（`READ_ONLY=false`，180s）；
   - `GET /api/documents` 取 `sanguo-entity-cards.md` doc_id → `DELETE`；
   - `POST /api/documents` 新卡（multipart file）→ 断言 3 文档。
3. 切 RO：停 seed，起只读应用（`READ_ONLY=true`，180s），`GET /api/documents` 3 件。
4. q5/q7 探针：`POST /api/search`（q5/q7，top_k=10）断言 `博陵崔州平`、`長兄諸葛瑾` 在 top10；不达停报。
5. 全量复评：
   ```bash
   uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 \
     --eval-set corpus/eval/sanguo-10q.json \
     --out docs/context/eval-record-sanguo-10q-recheck2.md \
     --raw-out data/eval/sanguo-10q-recheck2.json \
     --top-k 10 --answer-top-k 5 --timeout 180
   ```
6. `--verify` 同参数（校验 hash/10 题/指标）。
7. gate.json（RUN2 唯一 owner）+ report.md 更新；docs 同步（dev-environment 记 180s 口径）。
8. 门槛：answer_ok≥0.7、fact≥0.8、citation≥0.9、recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、context≥0.85；q5 恢复=recall@10；检索三项不低于 #30 after（0.7/0.8/0.5）；context 不低于 0.8；不达停报。

## 12. 环境与命令（重启用）

- Qdrant 6335（公轨，无鉴权，仅 loopback）：
  ```bash
  uv run python scripts/start_qdrant.py --storage data/public-qdrant-storage \
    --host 127.0.0.1 --http-port 6335 --grpc-port 6336 --url http://127.0.0.1:6335
  ```
- 只读应用（新代码，180s）：
  ```bash
  QDRANT_URL=http://127.0.0.1:6335 QDRANT_COLLECTION=public_kb \
  ALIAS_TABLE_PATH=corpus/sanguo-aliases.json READ_ONLY=true \
  GENERATION_TIMEOUT_SECONDS=180 \
  uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
  ```
- 可写 seed 应用：同上但 `READ_ONLY=false`（seed 后切回 RO）。
- Ollama：`"/c/Users/Yucheng/AppData/Local/Programs/Ollama/ollama.exe" list` 会拉起服务；`/api/tags` 应有 qwen3-embedding:0.6b / qwen2.5:latest。
- 预热必须经应用链路（至少 q1/q6 各一次 `/api/answers` 200），不能只直连 Ollama；否则首题可能 502。
- 不碰私轨 6333 / `data/qdrant-storage`；不 re-index 旧卡（RUN1 temp 复评要求旧卡索引）。

## 13. 写域与红线

- RUN1 写域：`src/app/core/{query_expansion,retrieval,storage,generation,agent}.py`；`src/app/api/{search,answers}.py`；`corpus/sanguo-entity-cards.md`；`corpus/README.md`；`tests/{test_query_expansion,test_retrieval,test_storage,test_generation,test_agent,test_search_api,test_answers_api,test_entity_cards}.py`；`docs/context/core-modules.md`；阶段 report/handoff。
- RUN2 写域：`docs/context/eval-record-sanguo-10q-recheck2.md`；`data/eval/**`；`docs/context/dev-environment.md`；`docs/context/stages/retrieval-generation/{gate.json,report.md}`。
- 不改：`corpus/sanguo.txt`、`corpus/sanguo.pdf`、`corpus/sanguo-aliases.json`、`corpus/sanguo-alias-dropped.json`、评测集/旧记录、API 契约/schema、私轨、前端。
- 不 skip/xfail/放宽断言；不改评测题；不 git add/commit（用户确认前）；密钥/数据不入仓。
- 强模型只裁决/审查；取证/探针用低档只读工作流（临时目录），实现用低档工作流；repair 仅机械，涉语义停报。

## 14. 文件索引

- 规格/状态：`docs/context/stages/retrieval-generation/{plan.md,plan.v2.md,stage.json,report.md,handoff.md,handoff-detail.md}`。
- 报告：`report.md` 已含 RUN1 实施/门禁/复评/q9/q10 结论；结论行原「run1Done=true」已手工改为「RUN1 实施完成、临时复评未通过」。
- 评测：`docs/context/eval-record-sanguo-10q-recheck.md`（#30 after 基线）、`data/eval/sanguo-10q-recheck.json`（基线 raw）；本次 temp `C:/Users/Yucheng/AppData/Local/Temp/rag-run1/rg-run1.{md,json}`。
- 代码：`src/app/core/query_expansion.py`（build_subqueries）、`retrieval.py`（subqueries）、`storage.py`（multi）、`generation.py`/`agent.py`（prompt）、`api/search.py`/`answers.py`。
- 测试：`tests/test_query_expansion.py`（含 build_subqueries 用例）、`test_retrieval.py`（MultiStore）、`test_storage.py`（multi）、`test_generation.py`/`test_agent.py`/`test_answers_api.py`/`test_search_api.py`/`test_entity_cards.py`。
- 数据：`corpus/sanguo-entity-cards.md`、`corpus/README.md`、`docs/context/core-modules.md`。
- 工作流脚本：`.zcode/workflow-drafts/retrieval-generation-RUN1-*.dwf.ts`（实施/修复/复评/三跑）。

## 15. 成本/会话记录

- 规划/拷打：`sess_79cb5231-b258-4711-a32b-6d9529fb6260`（plan_session）。
- 主会话：`（review 按会话 DB 修正）`｜workflow 运行见 §7。
- 报告成本行仍为占位：「session:（review 按会话 DB 修正）｜workflow:（review 补）」；review 时按会话 DB 修正。
- 模型绑定：implement=`opencode-go-messages/deepseek-v4.1-flash$low`；review/核对=`$max`；升级修复=`$high`（未触发）。

## 16. 换会话后的前 5 步

1. 读 `handoff.md`（25 行胶囊）→ 本文件 §1/§5/§9/§10。
2. 让用户裁决：**B′**（修 parser + 单点复测；q10 仍错则换模型 + 全量复评）或 **C**（明确把 q9/q10 降为观察项；不得宣称通过）。用户未选前不写代码、不跑 RUN2。
3. 若 B′：起低档实施工作流修 `build_subqueries` 句末标点 + 测试；低档取证工作流单点复测 q9/q10（只读、temp）；强模型审结果。
4. 若 q9 仍缺赤壁：在 D（per-subquery 覆盖）与 C 之间让用户裁决；不要默认扩检索。
5. 裁决后按 §11 进 RUN2；gate.json 归 RUN2；不 commit。

## 17. B′ 执行记录（2026-12-10，本会话）

### 17.1 修复与门禁

- `src/app/core/query_expansion.py`：新增 `_SUBQUERY_TRAILING_PUNCTUATION = "。！？.!?"`；`segment = query[cut + 1 :].rstrip(...)` 后再切「、」；其余判定/展开/去重未动。
- `tests/test_query_expansion.py`：新增 6 组回归（q9/q10 原句、句末「？」、5项/1项/项内逗号+句末句号反例）；既有用例未改。
- `docs/context/core-modules.md`：build_subqueries 条目同步「先剥整段末尾句末标点再切，项内标点仍判废」。
- 门禁：`uv run pytest -m "not integration" -q` → **466 passed, 12 deselected in 2.39s**；`ruff check .`/`format --check .` 均 exit 0；工作流 `dwfrun-8d575975-f240-4ba8-be52-9f022acc32a3`（gateRounds=1、repairRounds=0）。
- 函数级直断：`uv run python -I -c` 对 q9/q10 原句断言 → `PARSE_OK`。

### 17.2 单点复测（工作流 dwfrun-12bedb6c-83fb-4055-851f-2da83e3b76b7）

- 环境：Qdrant 6335 初始不可达，取证员按 dev-environment §2 启动（storage data/public-qdrant-storage，binary tools/qdrant/qdrant.exe），约 2s 后 public_kb 就绪；本次实例保留运行。Ollama 11434 直接 200（qwen3-embedding:0.6b、qwen2.5:latest）。
- 应用：127.0.0.1:8001，工作树新代码，READ_ONLY=true，ALIAS_TABLE_PATH=corpus/sanguo-aliases.json，GENERATION_TIMEOUT_SECONDS=180；旧卡索引 3 文档未重传。
- 预热：q1 200/24.32s；q6 200/12.57s（各 5 citations）。
- q9 200/13.48s：答案「赤壁→猇亭→官渡」（应 官渡→赤壁→猇亭）；top5 citations = cards#582 官渡、txt#231 官渡、cards#359 孫桓、cards#360 馬良、pdf#238 官渡；**无第49回赤壁原文**。
- q10 200/16.44s：答案「刘备称帝在前，曹丕篡汉在后」（应 曹丕在前）；top5 已含 pdf#631（曹丕自立为大魏皇帝→孔明请汉中王即皇帝位）与 txt#616（曹丕受禅）；**上下文有正确原文仍答反**。
- 产物：`C:/Users/Yucheng/AppData/Local/Temp/rag-bprime/{probe.py,app.log,q1.json,q6.json,q9.json,q10.json,summary.json,probe.out,probe-report.md,qdrant-start.log}`；8001 已停止。
- 结论：parser 修复生效（多查询路径已触发），但 q9 检索覆盖仍不足、q10 生成推理仍错；与 §5.2/§5.3 预判一致。

## 18. B′ 卡数据修复与复测（2026-12-10，本会话）

### 18.1 修复内容

- 劉備卡：删 2 条重复「第八十回…被封為漢中王」+ 1 条「第一百二十回…受封汉中王」；补第73回「進位漢中王」、第80回「即皇帝位」；卡头 42→41 节。
- 曹丕卡：第80回「自立為魏王」→「自立為大魏皇帝」。
- 諸葛亮卡：第80回「輔佐劉備建立漢中王」→「輔佐劉備即皇帝位」。
- 新增「地点 · 赤壁」卡：第49回「七星壇諸葛祭風 三江口周瑜縱火」、第50回「諸葛亮智算華容 關雲長義釋曹操」；只列回目/出场，无排序结论。
- README 增补「B′ 数据修复补充（2026-12-10，经用户裁决）」，附原文行号；卡数 1023→1024，别名表未改。
- 门禁：pytest 466 passed、ruff 双绿、validator `cards=1024 aliases=184 issues=0`（工作流 dwfrun-1162b1ce-d109-45a4-ac63-902120f55bfc）。

### 18.2 重传与复测（工作流 dwfrun-ba800b0f-1959-408c-9c85-8a1c838e471f）

- 前序运行 dwfrun-794aa655… 在完成旧卡 DELETE（204）后，长任务在 agent ask 内超时/未提交结构化结果而 errored；随后 amend 为 world.run 执行临时脚本，重传+复测成功。现场 temp 见 `C:/Users/Yucheng/AppData/Local/Temp/rag-cardfix/`。
- 重传：旧卡已不在（失败运行删除了它）；POST 新卡 201，doc_id `11ea98de0661463087ca4d1678d7433d`、chunk 1035、corpus default；GET 文档 3 项（卡 1035 / pdf 952 / txt 929）。
- 预热：q1 200/48.25s；q6 200/77.38s。
- q9 200/102.62s：答案「1. 赤壁 [3] 2. 官渡 [1,4,5] 3. 猇亭 [2]」→ 仍错（应 官渡→赤壁→猇亭）；top5 已含 `sanguo-entity-cards.md#643 地点·赤壁`（第49/50回），另含官渡卡#582、吳班#361、txt#231、pdf#238。**检索缺口已补，剩余为生成排序推理错误。**
- q10 200/68.82s：答案「1. 曹丕篡汉 [3][5] 2. 刘备称帝 [1][2][4]」→ 正确；top5 含曹丕卡#12（自立為大魏皇帝）、許靖#337、糜竺#125、pdf#631、txt#616；错误卡条目「第八十回…被封為漢中王」已不在上下文。
- 环境：8001 已停；Qdrant 6335 在跑；Ollama 11434 在跑。

## 19. A′/temperature=0 与最终复测（2026-12-11，本会话）

### 19.1 变更

- A′：`ANSWER_SYSTEM_PROMPT` / `AGENT_SYSTEM_PROMPT` 在列举/排序规则后追加「排序前先写出每个事项对应的回目号，再按回目号从小到大排列（同一回内的按叙事先后）」；测试补断言；`PROMPT_OK`。
- temperature=0：`generate()` 与 `generate_with_tools()` payload 固定 `"temperature": 0`；测试补 payload 断言；core-modules 同步；`TEMP0_OK`。
- 卡：曹丕卡删第119回「承繼漢統，與司馬炎相較」（7→6）；重传 doc `f168483d…`、1035 chunks、3 文档。

### 19.2 复测（300s，q1 预热，只读，probe6）

- q9 200/13.0s：答案「1. 官渡 [1][4][5] 2. 赤壁 [3] 3. 猇亭 [2]」→ 正确；top5 含官渡卡#582、吳班#361、赤壁卡#643、txt#231、pdf#238。
- q10 200/10.6s：答案「1. 第八十回…许靖/糜竺请刘备为帝 2. 第八十回…曹丕自立为大魏皇帝」，结论「刘备在前」→ 错误；top5 含許靖#337、糜竺#125、曹丕#12（6 节）、pdf#631、txt#616。
- 环境：8001 已停；Qdrant `points_count=2916`；Ollama 在跑。
- 结论：temperature=0 使 q9 稳定正确；q10 为 qwen2.5 确定性推理上限（同回第80回叙事先后无法识别），数据/prompt 已无解。

### 19.3 抖动记录（A′ 期）

- A′ 复测 1（旧卡）：q9 212s 答对、q10 36s 答错（曹丕第119回误挂条目）。
- A′ 复测 2（删条+重传）：q9 10.8s 答错、q10 11.7s 答错。
- 说明：temp=0 前的单次结果不可靠；temp=0 后的结果可复现。

## 20. RUN2 执行清单（新会话直接照做；2026-12-11 交接）

### 20.1 当前状态（勿重复）

- 代码/测试/卡/文档已改未 commit；pytest 466 passed、ruff 双绿、validator 1024/184/0、TEMP0_OK/PROMPT_OK。
- 卡已重传：doc `f168483d…`、1035 chunks、3 文档（卡/pdf/txt）；Qdrant 6335 `public_kb` `points_count=2916`；无需再 DELETE/POST 卡片。
- 8001 未监听；Qdrant 6335、Ollama 11434 在跑；qwen2.5/qwen3-embedding 已驻留。
- 已裁决：q9 稳定过；q10 观察项；不换模型、不再调 prompt/数据；RUN2 用 temp=0 + 300s。

### 20.2 步骤

1. 预检：Qdrant 6335 `/collections` 200 且含 `public_kb`；Ollama 11434 `/api/tags` 有 `qwen3-embedding:0.6b`、`qwen2.5:latest`；8001 空闲。
2. 起 RO 应用（300s）：
   ```bash
   QDRANT_URL=http://127.0.0.1:6335 QDRANT_COLLECTION=public_kb \
   ALIAS_TABLE_PATH=corpus/sanguo-aliases.json READ_ONLY=true \
   GENERATION_TIMEOUT_SECONDS=300 \
   uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
   ```
   等 `/health` 200；`GET /api/documents` 断言 3 项（卡 1035 / pdf 952 / txt 929）。
3. q5/q7 search 探针（`POST /api/search`，`top_k=10`）：
   - q5 原句「刘备前两次到隆中拜访诸葛亮未遇，途中先后遇到了哪些与诸葛亮有关的人？」→ top10 含「博陵崔州平」；
   - q7 原句「诸葛瑾和诸葛亮是什么关系？诸葛瑾当时在孙权那里担任什么职务？」→ top10 含「長兄諸葛瑾」；
   - 不达停报。
4. 全量复评：
   ```bash
   uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 \
     --eval-set corpus/eval/sanguo-10q.json \
     --out docs/context/eval-record-sanguo-10q-recheck2.md \
     --raw-out data/eval/sanguo-10q-recheck2.json \
     --top-k 10 --answer-top-k 5 --timeout 300
   ```
5. `--verify` 同参数；校验 hash/10 题/指标。
6. gate.json（RUN2 唯一 owner）+ report.md 更新（≤40 行）：写明 q10 观察项、temp=0/300s 配置、与 #30 baseline 温度不同不可完全对比；docs 同步 dev-environment 300s 口径。
7. 门槛：answer_ok≥0.7、fact≥0.8、citation≥0.9、recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、context≥0.85；q5 恢复=recall@10；检索三项不低于 #30 after（0.7/0.8/0.5）；不达停报。
8. 停 8001；不 commit（用户未确认）；不碰私轨 6333 / `data/qdrant-storage`。

### 20.3 备注

- 全量复评可能因 temp=0 使部分答案与 #30 recheck（默认温度）不同；门槛为绝对阈值，baseline 对比仅作参考，报告必须注明。
- q6 仍可能 false（不在本轮修复范围）；q10 观察项；最终 answer_ok 由报告如实统计。
- 若 q5/q7 探针失败或指标不达，停下汇报，不要自行改 prompt/卡/模型。

## 21. RUN2 执行记录（2026-12-11）

- 首轮 q2 502：Ollama 日志 4m50s/500，token 0.30–0.38 tok/s，GPU 7809/8192 MiB，
  prompt cache 3 条约 400MB；根因=显存挤压，不是应用/评测代码。
- 修复：Ollama 重启 `OLLAMA_KEEP_ALIVE=0s` + `OLLAMA_MAX_LOADED_MODELS=1`；5/5 稳定性
  回路 15.7–18.4s；重跑全量 10/10 200。
- recheck2：answer_ok .8、fact .9、citation 1.0、recall@5 1.0、recall@10 1.0、MRR .7、
  context .95；verify pass；q9 过、q10 仍错（观察项）、q6 context 失败（范围外）。
- held-out：h2 过；h1 漏「三顾茅庐」并重复官渡；h3 核心原因对但有无依据推断。
- 产物：docs/context/eval-record-sanguo-10q-recheck2.md、data/eval/sanguo-10q-recheck2.json、
  gate.json；8001 已停；Ollama 已恢复默认托盘/服务运行。
