# corpus-hygiene · handoff（RUN1 → RUN2）
session:sess_b17577f9-4497-414a-a295-de61ac27cfbf（RUN1）

## 状态
- RUN1 完成 [1/2]：实施、门禁、裁决回写均完成；RUN2 未启动（待用户确认/服务就绪）。
- 门禁：412 passed, 12 deselected；ruff check/format 双绿（裁决后复跑）。

## 已裁决（勿再问）
- alias 唯一源 corpus/sanguo-aliases.json（183 条；review 补 鳳雛 后 184；canonical 繁体）；target 9 人；高覽/張郃仅表修正。
- 按 plan.v2 简化：无 merge-groups、无全量重抽审核、不改 API/评测题/基线、不做多标签。
- 39/49 超长节跳过、未识别错别名保留、旧索引不可用记 blocked（D11）。
- 写域已补 scripts/eval_metrics.py、tests/{test_answers_api,test_search_api}.py；report/handoff 已补出。
- 非 target 卡按表归一/并卡（mentions 原样）；「關、張」前缀兜底 + validator 旧卡残留检查；failure_layer 三层（引用看证据率/理由）。
- run_eval 先跑再 --verify；A/B 项目外一次性探针；单开关不预加 isolation。

## 下一步（RUN2，low workflow）
- 启动前：确认 Ollama/Qdrant/app 可用并预热（dev-environment §4/§6.2）；用户确认后方可跑。
- 测试：uv run pytest -m "not integration" -q && uv run ruff check . && uv run ruff format --check .。
- 实抽（需 Ollama）：plan.v2:70；validator：plan.v2:69（目标 0 issue）。
- D7：旧索引 candidate A/B（top5/top10）→ seed reset → 复评（先跑再 --verify，plan.v2:72）。
- 门槛 plan.v2:29，不达停报；gate.json 唯一 owner=RUN2；不 git add/commit。

## 产物
- 冻结未 commit：corpus/sanguo-aliases.json、corpus/sanguo-alias-dropped.json。
- 代码/测试/文档：见 report §3；本目录 plan.md、plan.v2.md、stage.json、report.md、handoff.md。
