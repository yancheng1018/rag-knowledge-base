# current-work · rag-knowledge-base 状态入口

## 阶段状态

> native-runtime：无 Docker 原生启动 + fastembed 本地 rerank（已完成并验收通过，2026-11-25）

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md
- 已完成功能线归档：docs/context/archive.md（v0.4.0 语料层三阶段一行结论）

## 收尾待办

> 见 docs/context/stages/native-runtime/close.md（审查通过，待人工验收；/finalize 执行）

## 待处理遗留

- [native-runtime] Agent/MCP 真实外部搜索冒烟未复验：DuckDuckGo 经代理返回 HTTP 202 空页
  （agent integration 1 failed / MCP smoke 无结果；非本阶段回归）——待 DDG 恢复后复跑
  tests/test_agent_integration.py 与 scripts/mcp_tool_smoke.py。
- [core-ingest] 备选 embedding 供方启用前置未验证（SiliconFlow 实名/dimensions 行为、
  Cloudflare 兼容层维度）——触发时机=切换供方前，详见
  research.embedding-zero-cost-selection.md §6。
- [agent-qa-mode] 意图纠正正则对「无需/无法调用工具」等否定句可能误触发（有 KB 命中时
  多一轮生成；不突破工具执行上限）——非阻塞；触发时机=下次改 agent 循环/提示词时收紧匹配。
- [agent-qa-mode] 单响应多 tool_calls 的批量分支仅有 review 探针验证（执行/去重/上限
  符合），未入单测回归——触发时机=下次改 generation tool_calls 解析时补。
