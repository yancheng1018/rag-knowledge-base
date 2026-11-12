# 收尾执行清单 · hybrid-retrieval
## 前提（执行前逐条校验，任一不符即停）
- HEAD = 7e9efbb92a3d1eb2c10a4b565beccb73d88bbf3b
- git status 文件集 = M: docs/context/api-contract.md, docs/context/current-work.md, docs/context/roadmap.md, src/app/core/retrieval.py, src/app/core/storage.py, tests/conftest.py, tests/test_retrieval.py, tests/test_search_integration.py, tests/test_storage.py; ??: docs/context/hybrid-retrieval.report.md, docs/context/hybrid-retrieval.spec.md, docs/context/hybrid-retrieval.workflow.md, docs/context/research.hybrid-retrieval.md
- 阶段状态行 = `> hybrid-retrieval：#18 关键词+向量混合检索（Qdrant full-text BM25 + prefetch/RRF，路线 A）（审查通过待人工验收）（实施=工作流 GLM-5.3-Flash 2026-11-12）`

## 条目
| # | 动作 | 具体指令（命令原文 / 文件改前→改后） | 前置事实 |
|---|---|---|---|
| 1 | 契约文档口径统一 | docs/context/api-contract.md 两处流程描述行（search 端点流程「query embedding → Qdrant 向量检索」、answers 端点同款流程行）中「向量检索」改「混合检索」 | 用户 2026-11-12 裁决「改」；报告 §7 疑点1 |
| 2 | 契约候选降级落档 | docs/context/core-modules.md 增两条约定：① VectorStore Protocol 第六方法 search_documents_hybrid 为硬性契约（新存储实现须与 search_documents 同步实现）；② qdrant-client query_points 返回 QueryResponse（.points 属性），测试桩须模仿该形状（裸 list 会 AttributeError→StorageError，2026-11-12 实测踩坑） | 用户点头降级 core-modules.md |
| 3 | 活引用清理 | `rg -n "research.hybrid-retrieval" --glob '!docs/context/research.hybrid-retrieval.md'`：roadmap.md #18 活跃行「（依据 research.hybrid-retrieval.md）」改「（依据研究已删，结论落 core-modules.md）」；2026-11-12 立项日志行为历史记录不算活引用，不动 | 删 research 前置；其余命中如指向已删文件一并改写 |
| 4 | 删除阶段产物 | `rm docs/context/hybrid-retrieval.spec.md docs/context/research.hybrid-retrieval.md docs/context/hybrid-retrieval.workflow.md`；hybrid-retrieval.report.md 一并删除 | 用户裁决 spec 删/research 删；workflow 存档已核验（review 2026-11-12）；条目 2 已承接结论 |
| 5 | roadmap 回写 | docs/context/roadmap.md v0.6.0 表 #18 行状态：进行中(hybrid-retrieval) → 已完成（<执行日>）；方向结论要点追加「实施+审查 2026-11-12，T1-T9 全绿」 | v0.6.0 仍有 #19 未终态 → 不 bump、不收口 |
| 6 | 状态入口终态 | docs/context/current-work.md 阶段状态行 → `> hybrid-retrieval 已完成并验收通过（<执行日>）。下一阶段：#19 检索结果按 doc 去重裁决（v0.6.0 剩余条目，动工时凭真实查询数据定去留）`；「收尾待办」→ `> 无` | 单阶段任务；#19 为 v0.6.0 队列下一条（预定·构想未立项） |
| 7 | commit | `git add -A` 后核对 staged 集与前提文件集一致（少 spec/research/workflow/report 四个已删文件），`git commit -m "feat(hybrid-retrieval): #18 关键词+向量混合检索——Qdrant full-text BM25 + prefetch/RRF 融合" -m "- storage: ensure_collection 幂等建 chunk_text 全文索引（MULTILINGUAL/BM25）；新增 search_documents_hybrid（双 prefetch+RRF）\n- retrieval: retrieve() 切换混合检索，签名/空候选短路/rerank 编排不动\n- tests: T1-T9（桩注入 5 条 + retrieve 4 条适配/新增 + 真实 Qdrant 冒烟）\n- docs: api-contract score 口径注记+流程行混合检索；core-modules 两条模块约定"` | 清单内授权（2026-10-15 拍板） |
| 8 | push | `git push` | 同上，验收通过即视为确认 |
| 9 | 归档自删 | 将本清单压缩为摘要行（hybrid-retrieval / 9 条执行结果 / commit sha / #18 完成、v0.6.0 未收口）追加至 docs/context/archive.md 对应日期节，然后删除本文件 | 固定尾条目 |

## 尾注
- <执行日> 由执行者填当天日期
- 部分执行停止时不适用尾条目 9：保留本文件与现场，如实报告
- 人工验收失败回退：局部实现 → /implement-spec；规格/设计 → /replan-from-impl；需求理解 → /plan-feature；认知/依据缺失 → /plan-research
