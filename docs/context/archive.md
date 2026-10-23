# archive · rag-knowledge-base 归档

> 只追加。条目格式：`- ## 日期 + 标题`，写「做了什么 / 留下的契约与文件 / 验收情况」，
> 不复述过程——事实以代码与 git log 为准。条目由 /finalize 收尾执行时写入。

## 2026-10-23 · core-ingest 收尾

- 做了什么：parsing / chunking / embedding 三领域模块 + 配置/依赖/测试按 spec.v2 实施并审查通过（用户追认 2 项规格内偏差：空 key 裸 Bearer、顶层非 dict 兜底），人工验收通过后收尾。
- 留下的契约与文件：模块契约 docs/context/core-modules.md（AGENTS.md 已登记索引）；commit 检索键 `feat(core)` = f60e1e5（含建册产物入库，已推送 origin/main）；roadmap #3 移入 roadmap-archive.md。
- 验收情况：用户宣告验收通过（2026-10-23）；自动化证据 = 25 单元 + 1 集成（真实 Ollama）全绿、ruff 双检绿、工作流脚本独立复跑四项退出码 0。
