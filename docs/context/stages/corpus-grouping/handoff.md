# corpus-grouping · handoff（RUN1 → RUN2）

## 状态
RUN1 后端已完成并经编排侧门禁（tests/ruff/format exit 0）；RUN2 未开始。D1–D12 已定稿，勿再问。

## 已裁决
- D1：corpus 自由标签（trim、区分大小写、≤64）；上传空/缺省→default，查询空/缺省→None。
- D2：旧点缺 corpus→default；default 过滤=should[match,is_empty]（should-only，无 must）。
- D3：过滤下沉 Qdrant，两 prefetch 与顶层同 filter；暂不建 corpus 索引（触发=Cloud 严格模式/大库实测）。
- D4：无 corpus=全库；别名同规则。D5：别名 schema 严格二选一，缺组空表不回退，并集排序后覆盖。
- D6：SearchHit/Citation 不增 corpus，DocumentRecord 增。D7：上传超长在 403 之后 422；请求用 strip 后 max_length。
- D8/D9：前端控件从 GET /api/documents 推导；public seed 与 static_public 不动。D10：不做批量回填。D11：术语区分已入 project-spec。
- 空 JSON `{}` 标记为扁平 → `{"default": {}}`（检索等价，若 RUN2 需统一口径再裁）。

## 下一步（RUN2）
1. 改 `src/app/static/{documents,index}.html`：上传 corpus input+datalist（maxlength=64）、列表语料列、详情语料；index 语料 select（空=不传字段，fetch 失败静默回退全部），标签走 escapeHtml。
2. 写 `tests/test_static_frontend.py`、`tests/test_search_integration.py`（真 Qdrant，`-k corpus`；缺服务先 `uv run python scripts/start_qdrant.py`）。
3. 跑全量 `uv run pytest -m "not integration"` + `ruff check`/`format --check`，产 `gate.json`（唯一门禁 owner）。
4. 回填 report 成本行与 RUN2 结果。

## 产物清单
- docs/context/stages/corpus-grouping/{plan.v2.md, report.md, handoff.md}
- 后端：src/app/core/{storage,retrieval,query_expansion}.py；src/app/api/{documents,search,answers}.py
- 契约：docs/context/{api-contract,core-modules,project-spec}.md、.env.example
- 测试：tests/{conftest,test_storage,test_retrieval,test_documents_api,test_search_api,test_answers_api,test_query_expansion}.py
