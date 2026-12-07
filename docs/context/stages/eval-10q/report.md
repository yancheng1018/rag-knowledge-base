# eval-10q · report

## 结论
10 问评测集与只读评测脚本已落地，公轨实跑 10/10 HTTP 200，记录与原始 JSON 生成且 hash 校验通过。检索中等偏弱、答案质量不足半：recall@5=0.600、MRR@10=0.475、answer_ok=0.400。按 plan D7/D9 只记录不修复，改进定位归 #29。

## 门禁（gate.json status=pass）
- unit exit 0：366 passed, 12 deselected
- ruff_check exit 0：All checks passed；ruff_format exit 0：62 files already formatted
- record_verify exit 0：hash 一致、10 题、指标齐全
- eval_run exit 0：完成 10 题，--verify 退出 0
以上均取 gate.json 给定结果；主会话收尾复跑：366 passed、ruff 双绿、--verify exit 0、记录 CR=0。

## 指标（data/eval/sanguo-10q.json metrics）
- overall：recall@1/3/5/10=0.300/0.600/0.600/0.800；MRR@10=0.475；answer_ok_rate=0.400；citation_evidence_rate=0.900；avg_fact_coverage=0.683
- 分类 recall@5/answer_ok：detail 1.0/1.0；alias 1.0/0.5；confusable 0.5/0.5；cross_chapter 0.0/0.0（recall@10=0.5）；temporal 0.5/0.0

## 失败与低分（如实）
- 答案未通过 6/10：sanguo-03（管仲/乐毅均未覆盖）、05、06、07、09、10；09/10 事实全覆盖但 ordered_ok=false，09 把官渡资料误称赤壁。
- recall@5 未命中 4 题：05（主锚 rank=8）、06（未进 top10）、07（未进 top10）、10（rank=8）。
- 均为评测结果事实而非执行失败；未改题、未重试至通过，失败题原样保留。

## RUN 摘要与疑点
- RUN1（实施）：评测集 10 题（5 类各 2）、eval_metrics/run_eval、两个测试文件及文档落地；新增用例 66 passed。
- RUN2（实跑）：公轨 Qdrant 6335 + app 8001，预热 embedding/chat/rerank 并试跑 /api/search；10 search + 10 answers 全 200；收尾关闭 8001/6335，6333 私轨全程未触碰。
- 疑点（已闭合）：①复核发现 `_cell` 未处理 `\r`，机械修复员已改为经 `_inline_text` 处理 `\r\n`/`\r`（scripts/eval_metrics.py:470），记录复渲染后 CR=0（272 行），内容/指标未变；②current-work 状态行已更新为「实施中」。无遗留 mechanical。

## 模型绑定
- stage.json：plan=max、implement=low、review=max；本阶段 workflow 子代理全 low。
- 项目无档位表，按用户级 model-tiers 解析并记明；正式 review=max 待 /review-spec。

## 未覆盖
- 人工答案质量复核（plan 人工验收表：主观流畅/忠实判断，AI 不能替代）
- 私轨评测（D1 明确不在本阶段范围）
- rerank 关对照（out_of_scope）
- integration pytest 未跑（本阶段门禁为非 integration；公轨 search/answers 由 RUN2 实跑覆盖）

## 成本（review 按会话 DB 修正）
session:sess_29922fba-ff93-4e90-9b25-93cdad232cc3｜total=11.89M/请求=86｜上下文峰值≈266.4K；workflow:dwfrun-e65e5735-4af9-4797-a067-f168d7434b96 子代理合计 5,393,051（7 agents/27 steps）
