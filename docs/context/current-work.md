# current-work · rag-knowledge-base 状态入口

## 阶段状态

> second-corpus：第二部公开轨《西游记》接入（RUN3 未达门槛：recall@5=0.6、MRR@10=0.429、answer_ok=0.3、fact=0.783、smoke 13/14；gate/report 已生成，待裁决修复）[4/4]

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md
- v0.10.0 第二部语料：#28 选型 2026-12-11 拍板《西游记》；同日重审缩减为 txt/pdf +
  手维护别名 + 10q，实体卡/LLM 富化拆出 roadmap Backlog（corpus-enrichment）；
  规划见 plan.md，handoff 见 docs/context/stages/second-corpus/handoff.md
- v0.9.1 修复线：#30（corpus-hygiene，已验收 2026-12-10；部分达成）→ #29 检索与生成优化
  （retrieval-generation，RUN2 完成、门槛通过；q10 已知上限，已完成并验收通过 2026-12-11）；修复全部在 #28 前。
- 已完成功能线归档：docs/context/archive.md（v0.4.0 语料层三阶段一行结论）

## 收尾待办

> 无

## 待处理遗留

- [corpus-enrichment] 西游实体卡/全量别名富化延后：独立离线批处理（per-section
  checkpoint/resume、max_tokens、长节分块/更大 context）；触发=#28 收口后评估。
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
- [deploy-rollout] api-contract.md:54 只读守卫「解析请求体之前」表述强于实际时序
  （handler 内守卫，UploadFile 由框架预处理）；低危，改文档或提前 dependency。
- [deploy-rollout] 默认路径测试隐式依赖进程级 read_only=false（tests/test_documents_api.py:315、
  tests/test_static_frontend.py:85）；READ_ONLY=true 环境下会失败。低危，测试显式 monkeypatch。
- [deploy-rollout] 私有 Qdrant 6333 仍按默认 bind 0.0.0.0（既有行为，未加固）；本阶段只
  要求公开实例仅 127.0.0.1。
- [epub-ingest] h1–h6 内出现 `<br/>` 时，br 先触发换行，`#` 前缀只作用于后半行（合成
  探针复现：`<h1>A<br/>B</h1>` → `A` + `# B`；真实公版样本未见）；低危，触发时机=下次
  改 parsing 或遇到真实标题换行样本时处理。
- [documents-ui] 上传无进度条：大文件只显示「上传中…」，无法判断进度；体验项，触发
  时机=下次改 documents.html。
- [documents-ui] 上传仅支持单文件（file input 无 multiple，后端也只收单个 file 字段）；
  体验项，触发时机=下次改上传页/端点。
- [retrieval-generation] q10 同回目内排序仍错（qwen2.5 上限；不宣称通过）——暂缓：换模型/
  做确定性同回目排序时处理。
- [retrieval-generation] held-out h1 多查询覆盖缺口（三顾茅庐未进 top5）、h3 有未支撑推断——
  暂缓：下次改检索覆盖/生成忠实度时处理。
- [retrieval-generation] 复评 300s/360s 与生产默认 60s 不一致；Ollama 显存饱和时需
  keep_alive=0s/max_loaded_models=1——暂缓：部署/性能收口时定策略。
- [retrieval-generation] 多查询仅识别「末冒号+顿号枚举」，句末标点后带空格/引号不触发；10 题
  公开集+卡片定向修复不足以证明泛化——暂缓：建 held-out 集/改 query_expansion 意图门槛时处理。
- [retrieval-generation] temperature=0 硬编码于 generation 客户端，未配置化——暂缓：需要
  非确定性/创作型生成或供方不接受 temperature 时处理。
- [retrieval-generation] B′ 追加的劉備/曹丕/諸葛亮/赤壁卡修正无单测回归（仅 validator/复评
  覆盖）——暂缓：下次重抽卡片或改实体卡校验时补。
