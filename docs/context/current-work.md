# current-work · rag-knowledge-base 状态入口

## 阶段状态

> search-retrieval 及所属功能线全部完成并验收通过（2026-10-30）。当前无既定下一阶段，等待新需求

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md

## 收尾待办

> 无

## 待处理遗留

- [core-ingest] 备选 embedding 供方启用前置未验证（SiliconFlow 实名/dimensions 行为、
  Cloudflare 兼容层维度）——触发时机=切换供方前，详见
  research.embedding-zero-cost-selection.md §6。
- [会话 2026-10-25] StarletteDeprecationWarning（fastapi.testclient 走 httpx 触发，
  上游 fastapi 0.162.0 / starlette 1.10.0 均未修，系 starlette 既定弃用策略）是否修复
  待裁决——消除路径=dev 依赖加 httpx2（已实测 40 passed 0 warning）；暂缓原因=引入
  httpx2 属规格外变更待拍板，且 uv.lock 已升 fastapi 0.162.0 未提交，随裁决一并处理。
- [search-retrieval] 检索结果按 doc 去重（同文档多 chunk 占位优化）——暂缓原因=属检索
  质量优化，待有真实查询数据后再议（grill 拍板 D15，2026-10-28）。
- [search-retrieval] test_search_integration.py rerank 段用 pytest.skip，rerank_enabled=false
  时整测试终态=SKIP、已通过的主链断言结果被丢弃——暂缓原因=改测试须随下次测试相关规格
  变更一并处理（/review-spec 2026-10-30）。
- [search-retrieval] Fake embedder/store/reranker 三件套在 test_retrieval.py 与
  test_search_api.py 重复约 70 行（重复代码异味）——触发时机=下次新测试文件需要同形
  stub 时抽 conftest 共享（/review-spec 2026-10-30）。
