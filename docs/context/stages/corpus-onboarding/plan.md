# corpus-onboarding · plan

plan_session:sess_207899a7-e490-4481-8fe6-8f792a1a6aee

## 目标
#31 多语料 onboarding 契约 + 通用缺陷修复：把「每进一部新语料就手工精修」收敛为「L1 基础入库可用 / L2 富化可选」；西游只作回归样本，不逐题修补。

## 前提
- 归因已落档：docs/context/eval-record-xiyouji-10q-audit.md（#28 RUN3 原始结果逐题对照，未改题/未起服务）。
- 基线：#28 xiyouji RUN3（0173439）与 #29 sanguo recheck2；public_kb 5147 points 可直接复用。
- 不改评测集/锚/expected_facts；不换 embedding/generation 模型；不加章节元数据/API 字段。

## 范围
- 修复 1 别名组反向展开：expand_query 按 canonical 分组，命中组内任一称呼时追加组内其余称呼（跳过 query 已含项、精确去重）；动机 q04 `捲簾大將`、q07 `奎木狼`。
- 修复 2 多查询边界：build_subqueries 先剥首尾空白/句末标点/引号括号，再按现有「末冒号+顿号枚举」规则解析；不扩到无冒号枚举、不做 LLM 意图识别。
- 修复 3 生成措辞：generation 与 agent system prompt 同增一句「回答前先浏览全部编号资料；名物/数字/结果等细节沿用资料原文，同一名物多称呼时并列写出」；结构不动。
- 契约：L1/L2 候选见下；正文含输入件（txt/pdf、corpus 标签、alias 组、10q 集（5 类各 2，冻结 sha256）与 required_docs）+ 复评命令（dev-environment §7）+ L2 可选富化（实体卡/别名补强，不阻塞 L1）；用户拍板后写入 project-spec 语料口径节。
- 不做：时间排序代码（q09 主锚是回目、q10 上下文缺回目号，无确定性后处理；记 L2 待办/后续另立章节元数据）；不改题、不补西游专用别名/卡、不换模型、不重建索引。

## 不变量
- 7 路由/schema、corpus 过滤、read_only、私轨零触碰不变；密钥不入仓。
- 不跳过测试/不放宽断言；sanguo 逐项不低于 #29 recheck2；阈值调整须用户再次拍板。
- 所有修复 corpus-agnostic；src/tests 不出现 sanguo/xiyouji 分支。

## 验收（L1/L2 候选，待拍板）
| 层级 | 判据 |
|---|---|
| L1 基础（raw txt/pdf+别名+通用管道） | http 10/10；recall@10≥0.9；recall@5≥0.7；context≥0.85；citation≥0.9；fact≥0.8；answer_ok≥0.6 |
| L2 富化（+实体卡/定向修） | L1 全过 + MRR@10≥0.6；answer_ok≥0.7；recall@5≥0.8；smoke 14/14 |
- xiyouji 按 L1 判，L2 未达不宣称；sanguo 评测指标维持 #29 recheck2（recall@5 1.0/MRR 0.7/answer_ok 0.8/fact 0.9/context 0.95/citation 1.0）。smoke 为两作品公共 demo 项，RUN2 跑一次如实记录；未过则 L2 demo 项不宣称，不阻塞 L1/评测结论。
- 阈值=既有门槛 + 实测基线校准；答案类指标预留一题噪声余量；RUN2 实测偏离须停报拍板，不静默改数。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 西游不精修：不改题、不补定向卡/别名 | #28 已证明单语料修补不可复用；审计无逐题分支 |
| D2 | 别名组全组追加，不区分称呼类型 | 简单通用；q04/q07 需要跨称呼召回；回归守门 |
| D3 | 时间排序本阶段不写代码 | 无章节元数据时只能猜 char 序/叙事序，属长期隐患 |
| D4 | 复用 public_kb，不 re-seed | 本轮只改查询展开与提示词，索引/分块不变 |
| D5 | L1/L2 阈值按实测基线定 | 裸语料与富化语料起跑线不同；用户拍板后入规格 |
| D6 | 多查询只修边界，不扩意图 | 避免把普通问句误判为枚举；现有 10 题已触发 |
| D7 | prompt 最小改一句，generation/agent 同步 | 控制回归面；不改回答结构 |

## 执行卡
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流（check→repair→report；repair 只做机械修复，涉语义即停） | src/app/core/{query_expansion,generation,agent}.py；tests/test_query_expansion.py；docs/context/core-modules.md | 40%/6 |
| RUN2 | max | 独立命令（起停 6335/8001、双集复评、smoke）+ 工作流收口 | stages/corpus-onboarding/{gate.json,report.md}；docs/context/{project-spec,current-work}.md；两份复评记录 | 40%/6 |
- 单一门禁 owner：RUN2 产 gate.json；report 只消费 gate；编排侧不重复验证。
- RUN 收尾在 report 记一行 `session:<id>｜total/请求｜上下文峰值`；workflow 子代理有则另列合计。
- 状态行：RUN1 开工改「实施中」；RUN2 收口保持「实施中」并交 /review-spec；gate 未过则停报（不进入审查）。
- report 把 q05/q09/q10 未解残余写回 current-work「待处理遗留」（L2/章节元数据），不留悬空。

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 别名组反向 | 「黄袍怪」→含「奎木狼」「黃袍怪」；「卷帘大将」→含「捲簾大將」；已含项不重复；未知词原样 | tests/test_query_expansion.py |
| 多查询边界 | 末尾「。+空格」「。+右引号」或整体引号包裹仍解析出枚举；项内逗号仍判废 | tests/test_query_expansion.py |
| 提示词同步 | 既有「沿用资料原文/回目」断言仍过；两处文本同步由 RUN1 自查，不新增断言 | tests/test_generation.py、tests/test_agent.py |
| 双集回归 | xiyouji 按 L1；sanguo 逐项不低于 #29 recheck2 | scripts/run_eval.py 记录 |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- 公开实例起停/预热按 docs/context/dev-environment.md §6.1⑤⑥、§6.2；server 端 `GENERATION_TIMEOUT_SECONDS=300`（同 #28），不 re-seed。
- `uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/xiyouji-10q.json --out docs/context/eval-record-xiyouji-10q-recheck.md --raw-out data/eval/xiyouji-10q-recheck.json --top-k 10 --answer-top-k 5 --timeout 360 --corpus xiyouji --required-docs xiyouji.txt,xiyouji.pdf`
- `uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/sanguo-10q.json --out docs/context/eval-record-sanguo-10q-recheck3.md --raw-out data/eval/sanguo-10q-recheck3.json --top-k 10 --answer-top-k 5 --timeout 360`
- `uv run python scripts/smoke_public_demo.py --base-url http://127.0.0.1:8001`
- 记录校验：对上两条评测命令各加 `--verify` 重跑（只读，不发评测请求）。
- 退出码非 0：只报失败用例/断言差异/最后 20 行；smoke 的 answers-agent 502 如复现，如实记环境项，不阻塞 L1 判定。

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| L1/L2 阈值拍板 | 验收口径裁决 | 本 plan §验收 + audit | 审阅候选阈值 | 用户确认；实测需调整再拍板 | ≤10min |
