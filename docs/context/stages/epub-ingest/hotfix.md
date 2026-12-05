# epub-ingest · 热修报告（D9）

session:sess_a1118688-db93-4106-81cc-b3ed62c702a9

## 1. 根因
- `QdrantStore.upsert_document` 原实现把整篇文档的全部 points 放进**单次** `upsert` 请求；大文档点数超 Qdrant 请求体上限（plan.md:43 实测 1024 维约 2500 chunks 成功、约 3500 失败，表现为 WinError 10053）。
- 失败发生在入库阶段：解析与 embedding 均已通过，**不是 epub 解析问题**（plan.md:43，用户 2026-12-06 批准热修）。

## 2. 修复
- `upsert_document` 在 `ensure_collection` 后按 `_UPSERT_BATCH_SIZE = 500`（src/app/core/storage.py:95）切分 points，逐批 `upsert(wait=True)`（storage.py:171-176）；切片无重叠无遗漏。
- 新增 `_delete_doc_points`：任一批失败时按 `doc_id` 过滤删除**已写入** points 后重抛 `StorageError(from 原始异常)`；清理本身失败只把信息拼入消息，`__cause__` 仍是原始 upsert 异常（storage.py:177-186、191-195）。
- `PointStruct` 构造、payload、`chunk_point_id`、`DocumentRecord`、路由与配置键均未改。
- 改动文件（仅两处）：
  - `src/app/core/storage.py`（+31/-3：分批 + 补偿删除 helper）
  - `tests/test_storage.py`（+98/-1：FakeQdrantClient 增调用记录与按批注入异常，新增 3 个用例）
- 与 plan.md:43（D9）一致；写域符合 RUN2 授权。

## 3. 门禁（hotfix-gate.json，由脚本/gate owner 产出）
| name | exit_code | result |
|---|---|---|
| unit | 0 | 268 passed, 11 deselected in 1.84s |
| ruff_check | 0 | All checks passed! |
| ruff_format | 0 | 58 files already formatted |
| upsert_5000_probe | 0 | `{"ok": true, "count": 5000, "n": 5000}` |

- `status=pass`。**本报告未执行上述任何命令**（任务要求不跑测试），表中数值仅引用 hotfix-gate.json:9-30。

## 4. 实况验证
- 5000 chunks 合成 upsert 探针：写入后 count=5000（hotfix-gate.json:29），证明分批路径可完整落库。
- 探针使用**临时 collection**，运行后已清理（hotfix-gate.json:35）；未污染业务 collection。
- 探针数据为合成值；本报告不含样本文件名/路径/正文。
- 端到端复验（编排会话）：合成文本 2,800,000 字符/4,118 chunks 经 `POST /api/documents` → 201（chunk_count=4,118）；随后 `DELETE` → 204，`knowledge_base` points 169→4287→169（合成文档已删除，不涉及私轨）。

## 5. 独立复核结论
`{"ok": true, "issues": []}`，复核范围=`git diff -- src/app/core/storage.py tests/test_storage.py` 及两文件全文（storage.py 354 行、test_storage.py 373 行）；parsing/documents/static/docs 等并行改动不在审查 diff 内，未复核。清单 1–5 均通过：
- 分批：500/500/201 固定断言，id 集合等于全量 uuid5 集合（恰好覆盖一次），成功路径不触发 delete；既有断言未被放宽。
- 补偿删除：复用 `_doc_id_filter`（与 delete/get 同一 helper），清理失败不吞原始异常；`__cause__` 与原错误文本均有断言。
- 接口稳定：`DocumentRecord`、`VectorStore`、`build_qdrant_store`/settings、API 路由未变。
- 非阻断备注：
  1. 清理为 best-effort；若失败根因是 Qdrant 不可达，delete 通常同样失败，已写批次会残留，`list_documents` 可能显示 chunk_count 完整但实际缺块的文档（D9 设计内残余风险，无重试/标记）。
  2. 补偿按 doc_id 删除**全部** points；当前唯一调用方每次上传用新 uuid4 故安全，若未来出现同 id 覆盖重传，中途失败会删掉既有完整文档——建议在 id 假设处加注释或收窄范围。
  3. 行为差异：空 chunks 不再发空 upsert（端点对空文本已先 422，无实际影响）。
  4. 分批使写入过程对并发检索可见中间态（分批固有，量级小）。
  5. 覆盖缺口：未测「首批失败且清理成功」；分批路径未直接断言 payload/向量与输入对应（仅断言 id）；空 chunks 无测试；Fake 不模拟持久化，清理用例只验证调用形状。
- 复核者另执行：`ruff check` 与 `ruff format --check`（两文件）均通过；按任务要求未跑 pytest。

## 6. 实施摘要
- `storage.py`：分批 upsert + `_delete_doc_points` 补偿，异常链保持原始 cause；结构体/payload/id 未改。
- `test_storage.py`：1201 点三批（500/500/201）、`wait=True`、id 唯一全覆盖；第 2 批失败仅删一次且无第 3 批；delete 失败仍抛 `StorageError` 且 cause 为 upsert 异常。
- 自检：`pytest tests/test_storage.py -q` 14 passed；两文件 ruff check/format 通过；全量门禁与 5000 探针由 gate 独立执行（见 §3）。
- 实施员疑点：空 chunks 行为差异（同上备注 3）；按 doc_id 清理的语义假设（同上备注 2）。

## 7. 未覆盖
- integration 测试：本热修不涉及。
- 私轨真实上传：由用户重启应用后重试；AI 不读取正文、不入档样本信息。
- 应用进程重启：已由编排会话重启 8000（加载 D9 新代码）。

## 8. 成本
- 成本（按会话 DB，03:39 快照）：session:sess_a1118688-db93-4106-81cc-b3ed62c702a9/total=8.11M/请求=68/上下文峰值≈241.4K；workflow 子代理合计 1.03M（实施员 621.4K + 独立复核员 223.9K + 门禁记录员 26.2K + 热修报告员 163.0K；修复员未启用）。
- workflow_run:dwfrun-76f28dbd-d1ab-4f63-9ac3-5abe5e572ad9。
