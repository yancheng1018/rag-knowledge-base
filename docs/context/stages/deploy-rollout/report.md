# deploy-rollout · RUN2 实跑报告

## 结论
公开实例 + 私有 integration 全绿：三格式 seed（3 文档、chunk_count>0）、无 reset 重跑被拒、
`--reset --confirm-reset` 后仍 3 文档、只读冒烟 11/11、RO key 直写三项均 403、
6335/8001 仅 bind 127.0.0.1、无 cloudflared。离线单测 248 passed、ruff 全绿；
私有 integration（非 agent/MCP）8 passed（此前失败的 `test_answer_roundtrip_real_services`
已改为临时 collection 隔离并通过）。

## gate 摘要（详见 gate.json）
- offline: `uv run pytest -m "not integration" -q` → 248 passed, 11 deselected（3.46s，exit 0）
- ruff: `ruff check .` All checks passed；`ruff format --check .` 58 files already formatted
- seed: sanguo.txt 76.62s/929 chunks/30 batches；sanguo.pdf 58.86s/952/30；
  sanguo-entity-cards.md 18.04s/1053/33（batch size 32）；reset 重跑 54.75/60.25/20.72s
- seed 幂等: 无 reset → 拒绝（exit 1）；`--reset --confirm-reset` → 3 文档（exit 0）
- read_only: /health、/api/documents 200；/docs、/openapi.json、/documents.html 404；写/删 403
- smoke: `scripts/smoke_public_demo.py` → pass (11/11)
- ro_key: PUT collection / PUT points / POST delete → 403 / 403 / 403
- exposure: 6335、8001 均 `127.0.0.1` 监听；`tasklist` 无 cloudflared
- private integration: 8 passed, 248 deselected（46.82s，exit 0）；临时 collection 已删

## 已知低危
1. docs/context/api-contract.md:54：只读守卫「解析请求体/查库之前」表述强于实际时序
   （UploadFile 由框架预处理）。
2. tests/test_documents_api.py:315、tests/test_static_frontend.py:85：默认路径测试隐式依赖
   进程级 `read_only=false`；若环境注入 READ_ONLY=true 会失败而非跳过。

## 修复记录
- tests/test_answers_integration.py：monkeypatch `settings.qdrant_collection` 为唯一临时名，
  用 `create_app()` 建临时 app，保留 all-citations 断言，finally 删除临时 collection；
  private integration 实跑 8 passed（非 agent/MCP）。
- 验证后私有 Qdrant 剩余 collections 仅 `knowledge_base`，无临时残留。

## 遗留
- 关键词红线未核：冒烟未提供 `--private-keywords`（原值不入仓）。
- 公开实例未做公网/Tunnel 验证（本阶段明确不启动 cloudflared）。
- seed 时 `RERANK_ENABLED=false`（省时）；只读冒烟阶段按 .env=true 已加载 rerank。
- 私有 Qdrant 6333、公开 Qdrant 6335 / 只读 app 8001 保持运行。

成本（review 按会话 DB 修正）：session:sess_275bdcee-4cb6-4b62-83a1-1ba90e36549d/total=9.33M/请求=54/上下文峰值≈292.1K；workflow 子代理合计 8.69M（RUN1 1697cc14=3.75M + RUN2 20ef3dd6=1.92M + 修订 ae27463e=3.02M）
