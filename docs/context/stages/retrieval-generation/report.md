# retrieval-generation · report（RUN2 完成；review 按会话 DB 修正）

## 结论
- RUN2 全量复评 10/10 HTTP 200，7 项门槛全部通过；q9 通过，q10 仍答错并明确列为已知模型上限（不宣称通过）；q6 仍 context 失败（不在本轮范围）。
- `--verify` 通过（hash/10 题/指标齐全）；首轮复评因 Ollama 显存退化在 q2 502，修复后重跑成功。
- 裁决：D10（B′ parser/4 卡）、D11（A′ prompt/temp0/q10 观察项）、D12（RUN2 修订/主会话）由 review 按会话 DB/交接记录追加至 plan.v2 决策表。

## 门禁（recheck2 vs 门槛）
- answer_ok=0.800≥0.7；fact=0.900≥0.8；citation=1.000≥0.9；recall@5=1.000≥0.8；recall@10=1.000≥0.9；MRR@10=0.700≥0.6；context=0.950≥0.85；10/10 HTTP 200；verify=pass。
- 基线 #30 recheck 检索四项 0.7/0.8/0.5/0.8、citation 1.0 → 本记录 1.0/1.0/0.7/0.95、citation 1.0，均不回退；绝对门槛验收，温度=0 与 #30 默认温度不完全可比。

## RUN2 环境与索引
- temp=0；server `GENERATION_TIMEOUT_SECONDS=300`，client `--timeout 360`，eval 进程同导出 300s（record environment 已记 300）。
- 3 文档：卡 f168483d…/1035、pdf 97fb031c…/952、txt efab7a32…/929；Qdrant public_kb points=2916；卡 sha256 649a3e93…。
- git HEAD 22af4f9；运行前工作树 21 项，新增 recheck2 记录/stage 目录未 commit；未碰私轨 6333，未重传/删除文档。

## 运行事件（根因与修复）
- 首轮：q2 `/api/answers` 502；Ollama 日志 4m50s/500，token 0.30–0.38 tok/s，GPU 7809/8192 MiB，prompt cache 3 条约 400MB——显存挤压导致 runner 退化，非应用/评测代码缺陷。
- 修复：Ollama 重启为 `OLLAMA_KEEP_ALIVE=0s` + `OLLAMA_MAX_LOADED_MODELS=1`（每请求卸载/清缓存）；5/5 稳定性回路 15.7–18.4s；随后全量 10/10 200。
- 生产默认 60s / 默认 keep_alive 未改；长期须决定超时与常驻策略（记遗留）。

## 逐题结论
- q5 recall@10 命中（rank1），answer_ok=true；q7 answer_ok=true；q9 ordered=true。
- q10 ordered=false，答案仍「刘备在前」——qwen2.5 同回目内叙事顺序上限；不宣称通过。
- q6 fact=0/context=.5，answer_ok=false；检索 top5 有借箭、无东风（东风 rank7），不在本轮范围。
- 逐题：answer_ok 8/10；fact 9/10 题满覆盖；citation 10/10。

## held-out 抽检（3 题，不参与门槛）
- h2（孙策/孙权）通过；h1（官渡/三顾/赤壁）漏「三顾茅庐」并重复官渡；h3（华容道）核心原因对但夹带无依据推断——泛化与忠实度缺口，转后续。

## 实施摘要（沿用）
- 检索：build_subqueries（句末标点先剥、2–4 项、全有或全无）；多 variant 2N prefetch RRF k=2；主句 rerank；candidates=20；单 variant 旧 hybrid。
- 生成：去块号、`[i] {filename}：{text}`、列举/排序规则+先列回目号；generation/agent 同步；top_k=5；payload temperature=0。
- 卡片：6 处 + 劉備/曹丕/諸葛亮/赤壁卡修正；卡 1024/184/0；466 passed、ruff 双绿（B′/A′ 轮）。
- 多查询启发式只认「末冒号+顿号枚举」，属评测形状；长期加意图门槛/LLM 分解（P2）。

## 未覆盖 / 成本
- 未跑 integration；未做人工验收；未 commit。
- 成本（review 按会话 DB）：session:sess_7c0a557b｜total=25.73M/请求=131｜上下文峰值≈377.5K（RUN1）；session:sess_69fcaa6f｜34.69M/140/414.9K（B′/A′）；session:sess_d1bdc847｜9.53M/67/234.3K（RUN2；子代理 4/60/2.54M）；session:sess_79cb5231｜2.75M/29/153.9K（plan v2；v1 sess_dddc4a69 11.14M/72/296.0K）；workflow 16 run 合计 18.54M。
