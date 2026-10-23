# current-work · rag-knowledge-base 状态入口

## 阶段状态

> core-ingest：parsing/chunking/embedding 领域模块已完成并验收通过（2026-10-23）。下一阶段：v0.2.0 #4 文档管理端点落地（POST/GET/GET id/DELETE /api/documents，替换 501 stub 不删路由）

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md

## 收尾待办

> 无

## 待处理遗留

- [api-contract 盘点] 契约原始规格 project-b-spec.md 尚在仓库外（tests/test_api_contract.py
  docstring 引用）——触发时机=首次契约变更前迁入本仓库并在 AGENTS.md 登记路径。
- [core-ingest] 备选 embedding 供方启用前置未验证（SiliconFlow 实名/dimensions 行为、
  Cloudflare 兼容层维度）——触发时机=切换供方前，详见
  research.embedding-zero-cost-selection.md §6。
