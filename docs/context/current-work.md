# current-work · rag-knowledge-base 状态入口

## 阶段状态

> minimal-frontend：v0.5.0 最简前端三件——问答页 #15 + 文档管理页 #16 + 静态托管 #17（审查通过，待人工验收；实施=工作流 GLM-5.3-Flash 2026-11-08）

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md
- 已完成功能线归档：docs/context/archive.md（v0.4.0 语料层三阶段一行结论）

## 收尾待办

> 收尾清单已备：minimal-frontend.close.md（7 条），人工验收通过后运行 /finalize minimal-frontend

## 待处理遗留

- [corpus-dual-track] 非直白问题回答质量差（人工验收观察：除非常直白的问题外常答错）——
  供 #12 别名归一与 v0.5.0 后迭代作切入点；归因未做（检索命中 vs 生成幻觉未区分）。
- [core-ingest] 备选 embedding 供方启用前置未验证（SiliconFlow 实名/dimensions 行为、
  Cloudflare 兼容层维度）——触发时机=切换供方前，详见
  research.embedding-zero-cost-selection.md §6。
- [minimal-frontend] 前端 JS 行为无自动化用例（pytest 仅锚定静态服务与路由遮蔽）——触发
  时机=后续改前端时，先补浏览器回归走查或引入 E2E。
