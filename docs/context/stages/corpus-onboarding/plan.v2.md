# corpus-onboarding · plan v2
plan_session:sess_207899a7-e490-4481-8fe6-8f792a1a6aee；grill: v1→v2（2026-12-12；阈值/别名/时间排序/RUN0/提示词/契约落点已拍板）
## 目标
#31 多语料 onboarding 契约 + 通用缺陷修复：L1 基础入库可用 / L2 富化可选；西游只作回归样本，不逐题修补。
## 前提
- 归因已落档：docs/context/eval-record-xiyouji-10q-audit.md（#28 RUN3 逐题对照，未改题/未起服务）。
- xiyouji 基线 RUN3（0173439）与本次同条件：5 文档/5147 points/qwen2.5-8k/--corpus xiyouji/required docs；context 0.95、citation 1.0、R@10 0.9、R@5 0.6、fact 0.783、answer_ok 0.3、MRR 0.429。
- sanguo #29 recheck2 是 2916 points/3 文档/qwen2.5:latest/无 corpus 过滤，与本次不同条件，仅历史参考；本阶段以 RUN0 同条件控制为 no-regression 基线。
- public_kb 5147 points 为历史值，RUN0/RUN2 前置现场核对；不 re-seed、不换模型、不改评测集/锚/expected_facts、不加章节元数据/API 字段。

## 范围
- 修复 1 别名单组反向展开：匹配入口含 canonical；按「长别名优先、重叠丢弃」保留命中；只取最长保留命中所在组（同长取组内称呼最多，再取最左）并全展开，其他保留命中仅追加其 canonical（不展开整组，按 query 首现序）；query 已含项按子串跳过，精确去重，组内按文件序；不做类型/简繁过滤、不加 cap、不做 LLM。动机 q04/q07/q09。
- 修复 2 多查询边界：先剥 segment 两端空白/句末标点/引号括号，再按现有「末冒号+顿号枚举」解析；项内逗号仍判废；不扩到无冒号枚举、不做 LLM 意图识别。
- 修复 3 生成措辞：generation 与 agent system prompt 同增一句「回答前先核对全部编号资料；名物、数字、结果等细节沿用资料原文；同一名物有多种称呼时并列写出」；结构不动；加一条两处同步断言。
- 契约：L1 单组实测门槛 + L2 富化目标注记 + 输入件/复评指针；写入 project-spec「语料（双轨口径）」子节；L2 仅数据层（实体卡/别名补强），不含定向修/章节元数据。
- 不做：时间排序代码（q09 靠别名部分缓解、q10 无回目号）；全组追加；西游专用别名/卡/逐题修补；换模型/重建索引/加 API 字段。

## 不变量
- 7 路由/schema、corpus 过滤、read_only、私轨零触碰不变；密钥不入仓。
- 不跳过测试/不放宽断言；sanguo 后置逐项不低于 RUN0 控制；xiyouji 已通过项不回退；阈值调整须用户再次拍板。
- 所有修复 corpus-agnostic；src 无 sanguo/xiyouji 分支；tests 可保留语料夹具但无 `if corpus ==` 分支。
- 不改评测集 JSON/锚/expected_facts；两条旧精确展开断言随新行为更新（本 plan 批准的规格变更），不是放宽。

## L1/L2 契约
| 层级 | 判据 |
|---|---|
| L1 基础（硬门） | http 10/10；R@10≥0.9；R@5≥0.7；context≥0.95；citation≥1.0；fact≥0.8；answer_ok≥0.6；MRR 记录且已有基线时不得低于基线（xiyouji 0.429）。answer_ok 0.6=目标 0.7 留一题噪声。 |
| L2 富化（可选，不作本次验收门） | L1 全过 + 实体卡/别名补强（数据层）；目标 MRR@10≥0.6、answer_ok≥0.7、R@5≥0.8；首次富化语料实测后校准，未校准前只作目标注记。 |
| Demo 就绪（独立） | smoke 14/14；环境性 502 如实记录，不阻塞 L1/L2。 |
- 输入件：txt+pdf、corpus 标签、alias 组（组名=corpus 标签；无别名建空组）、10q 集（5 类各 2；sha256 记入评测记录/gate）、required_docs；xiyouji 按 L1 判，sanguo 后置逐项不低于 RUN0，L2 未达不宣称。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 西游不精修：不改题、不补定向卡/别名 | #28 证明单语料修补不可复用 |
| D2 | 单组全展开（最长命中；同长取最大组；再最左）+ 次命中仅补 canonical | 全组追加 84 词/q09 46 词，sanguo 组 12/11；单组修复 q04/q07/q09 且控膨胀；次命中补 canonical 保 sanguo q04（2026-12-12 用户批准） |
| D3 | 时间排序本阶段不写代码 | 无章节元数据，另立阶段 |
| D4 | 复用 public_kb，不 re-seed | 只改查询展开与提示词；RUN0/RUN2 前置核对 points |
| D5 | L1 单组实测门槛；L2 仅目标注记 | 不放宽已通过项；L2 无富化实测 |
| D6 | 多查询只修边界 | 避免误判枚举 |
| D7 | prompt 最小一句 + 同步断言 | 控制回归面 |
| D8 | RUN0 同条件 sanguo 控制评测 | recheck2 跨索引/模型，不可直接比 |
| D9 | smoke 独立 demo 检查 | agent 502 环境项，不混入 L1/L2 |
| D10 | 契约写 project-spec 子节，sha256 记记录/gate | 不新建文档，避免 spec 过期 |

## 执行卡
| RUN | 档位 | 执行方式 | 写域 | 检查点 |
|---|---|---|---|---|
| RUN0 | low | 独立命令（起停 6335/8001、预热、preflight、sanguo 控制评测） | docs/context/eval-record-sanguo-10q-control.md；data/eval/sanguo-10q-control.json | 40%/6 |
| RUN1 | low | 工作流（check→repair→report；repair 非正文区，语义即停） | src/app/core/{query_expansion,generation,agent}.py；tests/{test_query_expansion,test_eval_set,test_eval_set_xiyouji,test_generation}.py；docs/context/core-modules.md | 40%/6 |
| RUN2 | max | 独立命令（重启 app、双集复评、smoke、verify）+ 工作流收口 | stages/corpus-onboarding/{gate.json,report.md}；docs/context/{project-spec,current-work}.md；两份复评记录 | 40%/6 |
- 单一门禁 owner：RUN2 产 gate.json；report 只消费 gate；编排侧不重复验证。RUN0 开工改「实施中」。
- 上下文 ≥50% 且剩余 ≥1 RUN/≥3 轮 → handoff.md（≤25 行）；≥70% 硬停。
- RUN 收尾在 report 记一行 session:<id>|total/请求|上下文峰值；workflow 子代理有则另列合计。
- RUN2 复评：xiyouji 对 RUN3；sanguo 对 RUN0；#29 recheck2 只历史参考；偏离停报拍板，不静默改数。
- report 把 q05/q09/q10 残余、章节元数据、alias 组名/缺组静默空表写回 current-work「待处理遗留」。

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 别名单组 | 「黄袍怪」→含「奎木狼」「黃袍怪」；「卷帘大将」→含「捲簾大將」；「沙悟淨」canonical 触发；多组取最长、同长取最大组；重叠丢弃不触发；已含子串不重复；未知词原样；多组时非最长命中组只补 canonical（sanguo q04 公瑾→周瑜仍成立） | tests/test_query_expansion.py |
| 旧断言同步 | q01 xiyouji / q02 sanguo 的精确展开断言更新为新单组展开（规格变更，非放宽） | tests/test_eval_set.py、tests/test_eval_set_xiyouji.py |
| 多查询边界 | 「。+空格」「。+右引号」「整体引号包裹」「段内引号」→正确枚举；项内逗号仍判废 | tests/test_query_expansion.py |
| 提示词同步 | 新规则同时出现在 ANSWER/AGENT prompt；既有断言仍过 | tests/test_generation.py |
| 双集回归 | xiyouji 按 L1；sanguo 逐项不低于 RUN0 | scripts/run_eval.py 记录 |

## 运行测试
- uv run pytest -m "not integration" -q；uv run ruff check . && uv run ruff format --check .。
- 公开实例起停/预热按 dev-environment §6.1⑤⑥、§6.2；预热 .env 的 GENERATION_MODEL（当前 qwen2.5-8k），不用示例 latest；server GENERATION_TIMEOUT_SECONDS=300。
- Preflight：git diff --stat src tests 为空（RUN0 前）；Qdrant public_kb points（带 RO key，记录实际，非 5147 停报）；/health；documents default 3/xiyouji 2；embedding/rerank/generation 预热。
- 公共参数：GENERATION_TIMEOUT_SECONDS=300 uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --top-k 10 --answer-top-k 5 --timeout 360；三条均带此前缀。
- RUN0：--eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-control.md --raw-out data/eval/sanguo-10q-control.json --corpus default --required-docs sanguo.txt,sanguo.pdf,sanguo-entity-cards.md。
- xiyouji：--eval-set corpus/eval/xiyouji-10q.json --out docs/context/eval-record-xiyouji-10q-recheck.md --raw-out data/eval/xiyouji-10q-recheck.json --corpus xiyouji --required-docs xiyouji.txt,xiyouji.pdf。
- sanguo 后置：--eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck3.md --raw-out data/eval/sanguo-10q-recheck3.json --corpus default --required-docs sanguo.txt,sanguo.pdf,sanguo-entity-cards.md。
- 三条评测各加 --verify 重跑；verify 只校验 hash/题数/指标键，不作 HTTP/隔离/回退证据；smoke：uv run python scripts/smoke_public_demo.py --base-url http://127.0.0.1:8001；退出码非 0：只报失败用例/断言差异/最后 20 行；smoke agent 502 如实记环境项，不阻塞 L1。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| L1 结论/残余确认 | 验收口径裁决 | gate.json/report.md | 审阅 L1 指标与 q05/q09/q10 残余 | 确认 L1 结论 | ≤5min |
