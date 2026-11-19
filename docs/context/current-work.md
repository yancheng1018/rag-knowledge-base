# current-work · rag-knowledge-base 状态入口

## 阶段状态

> mcp-tool-integration：#20 MCP 真实工具接入（ToolClient+工具发现/单次调用/错误超时+CLI smoke，不改答案契约）（审查通过，待人工验收）

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md
- 已完成功能线归档：docs/context/archive.md（v0.4.0 语料层三阶段一行结论）

## 收尾待办

> 见 docs/context/stages/mcp-tool-integration/close.md（审查通过，待人工验收；/finalize 执行）

## 待处理遗留

- [alias-query-expansion] Ollama qwen2.5 冷启动首问 502（人工验收实测，>60s 超
  generation_timeout_seconds 默认值）——对策可选：服务启动预热一次生成模型，或调大
  generation_timeout_seconds；触发时机=下次人工验收备环境前定夺（详见 dev-environment.md §5）。
- [core-ingest] 备选 embedding 供方启用前置未验证（SiliconFlow 实名/dimensions 行为、
  Cloudflare 兼容层维度）——触发时机=切换供方前，详见
  research.embedding-zero-cost-selection.md §6。
- [minimal-frontend] 前端 JS 行为无自动化用例（pytest 仅锚定静态服务与路由遮蔽）——触发
  时机=后续改前端时，先补浏览器回归走查或引入 E2E。
- [mcp-tool-integration] core-modules.md:147「事件循环内调用会 RuntimeError」与适配器实际
  ToolError(cause RuntimeError) 包装不一致——2026-11-20 用户裁决延后到 #21 顺手改（plan D10）。
- [mcp-tool-integration] D3 每请求建连握手成本仅 integration 5.8s 上限（含 uvx 启动/网络
  搜索，未拆分）——2026-11-20 用户裁决 #21 规划前补 2–3 次调用分段计时，再决定是否常驻（plan D11）。
