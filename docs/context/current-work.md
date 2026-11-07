# current-work · rag-knowledge-base 状态入口

## 阶段状态

> entity-card-extraction 已完成并验收通过（2026-11-08）。下一阶段：corpus-dual-track（#11 语料双轨落地）[3/3]

### 阶段路线图 · v0.4.0 语料层

> 小说语料驱动的语料层与 demo 叙事层；共 3 阶段；建立于 2026-11-07

| # | 阶段 | 目标一句话 | 状态 | 备注（依赖/前置） |
|---|------|-----------|------|------------------|
| 1 | corpus-foundation | #8 语料策略落档 + #9 结构感知分块/编码检测 | 已验收 2026-11-08 | #8+#9 拍板合并（2026-11-07）；docs + parsing/chunking 增量；实施=工作流 GLM-5.3-Flash 2026-11-07 |
| 2 | entity-card-extraction | #10 实体卡提炼 + 别名抽取 | 已验收 2026-11-08 | 依赖 generation 模块（已就位）；实施=工作流 GLM-5.3-Flash 2026-11-08（spec v2 定稿：/grill-spec 全按推荐 + M1~M6） |
| 3 | corpus-dual-track | #11 语料双轨落地 | 未开始 | 依赖阶段 1、2 |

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
