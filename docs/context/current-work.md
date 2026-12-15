# current-work · rag-knowledge-base 状态入口

## 阶段状态

> readme-demo：#25+26 README 架构图/快速开始 + 本地演示录屏（审查通过，待人工验收）[2/2]

### 相关背景

- 建册前历史：W1 骨架已提交（bc71d08、755ae99，2026-10-15）——FastAPI 骨架、6 个 API
  stub（501）、契约测试、CI 就位；系工作流模板落地前完成，未走 /plan-feature →
  /review-spec 门禁，验收情况见 roadmap-archive.md v0.1.0 注记。
- 方向与版本队列：docs/context/roadmap.md；API 契约机制：docs/context/api-contract.md
- v0.10.0 第二部语料：#28 选型 2026-12-11 拍板《西游记》；同日重审缩减为 txt/pdf +
  手维护别名 + 10q，实体卡/LLM 富化拆出 roadmap Backlog（corpus-enrichment）；
  RUN3 基线未达门槛（commit 0173439），证据见 stages/second-corpus/{gate-run3-fail.json,report-run3-fail.md}，
  handoff 见 docs/context/stages/second-corpus/handoff.md。
- v0.10.0 插入修复 #31 corpus-onboarding：诊断失败归因 → L1 基础/L2 富化分级验收候选 →
  通用修复（别名单组反向展开/多查询边界；时间排序判无确定性后处理）→ sanguo+xiyouji 回归；
  西游只作回归样本；审计见 docs/context/eval-record-xiyouji-10q-audit.md，规划见
  docs/context/stages/corpus-onboarding/plan.v2.md（v1 保留）。
- RUN2 复评 fail（2026-12-12）：xiyouji R@10 0.9→0.5、context 0.95→0.8 等 6 项未达旧 L1，
  sanguo MRR 0.667<0.7、answer_ok 0.7<0.8；归因=修复 1 组展开拼主句净负（q01/q04/q05 无子查询
  仍回退），提示词未提升 answer_ok。用户裁决：止损回退修复 1、保留 2/3；L1 改基线 floor、
  质量目标移 L2/Backlog；规划见 stages/corpus-onboarding/plan.v3.md，实施换新对话。
- RUN4/RUN5 复评收口（2026-12-14）：RUN4 回退修复 1（query_expansion 恢复
  canonical-only）、保留修复 2；RUN5 首轮 xiyouji fact 0.758<0.783 触发回退修复 3，
  复评一次后 L1 floor 全部达成、sanguo 逐项同 RUN0、smoke 14/14；最终 gate 见
  docs/context/stages/corpus-onboarding/gate.json（report.md 同目录）。
- v0.9.1 修复线：#30（corpus-hygiene，已验收 2026-12-10；部分达成）→ #29 检索与生成优化
  （retrieval-generation，RUN2 完成、门槛通过；q10 已知上限，已完成并验收通过 2026-12-11）；修复全部在 #28 前。
- 已完成功能线归档：docs/context/archive.md（v0.4.0 语料层三阶段一行结论）
- v0.11.0 质量根因治理（#32，2026-12-13 立项；2026-12-14 自审收敛）：真值表+归因修正+
  answer_top_k A/B+一次性外部模型 A/B；不做 held-out/单格式/默认 query 改动；前置=
  1.0.0 收口；1.0.0 收口后再 /plan-feature，#31 收口前不预规划（基线会变）；详见
  roadmap.md 与 eval-record-truth-table-2026-12-14.md。
- 交接（2026-12-16）：readme-demo RUN1 README + RUN2 #26 本地演示录屏已完成并自检（成片 data/demo/rag-knowledge-base-demo.mp4 64.44s、sha256=7e9ced2e…f15484f；证据见 stage gate/report，未 commit）；待 /review-spec 与用户审片验收；下一步 /review-spec → 1.0.0 → #32。
- 2026-12-14 #28 收口（RUN4）：验收判据改按 #31 v3 L1 floor（RUN3 旧门槛作废）；xiyouji RUN5 最终代码复评=基线（fact 0.792≥0.783）、sanguo 逐项=RUN0、smoke 14/14；零代码、不重跑评测；证据=stages/second-corpus/{gate.json,report.md}（RUN3 fail 另存 *-run3-fail.*）；L2 未达仅目标注记，q05/q09/q10、sanguo q06/q10 等保持遗留。
- v0.10.0 #25+26（readme-demo）：RUN1 README（现状/架构图/实测快速开始/部署/双书/评测口径）完成、gate pass、隔离快速开始实测通过；RUN2 #26 本地演示录屏完成（6 take/5 内容段，剪辑去等待，成片 64.44s，抽帧/ffprobe 自检通过，本地高亮 GIF 可选未入仓）；均未 commit，待 review/用户审片验收；不做代码/评测/公网/Tunnel/补 L2，详见 docs/context/stages/readme-demo/{plan.md,gate.json,report.md}。

## 收尾待办

> 见 docs/context/stages/readme-demo/close.md（人工验收后 /finalize）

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
- [retrieval-generation] held-out h1 多查询覆盖缺口（三顾茅庐未进 top5）、h3 有未支撑推断——
  暂缓：下次改检索覆盖/生成忠实度时处理。
- [retrieval-generation] 复评 300s/360s 与生产默认 60s 不一致；Ollama 显存饱和时需
  keep_alive=0s/max_loaded_models=1——暂缓：部署/性能收口时定策略。
- [retrieval-generation] temperature=0 硬编码于 generation 客户端，未配置化——暂缓：需要
  非确定性/创作型生成或供方不接受 temperature 时处理。
- [retrieval-generation] B′ 追加的劉備/曹丕/諸葛亮/赤壁卡修正无单测回归（仅 validator/复评
  覆盖）——暂缓：下次重抽卡片或改实体卡校验时补。
- [retrieval-generation] sanguo q10 同回目内排序仍错（qwen2.5 上限；RUN5=RUN0 复现，ordered=false，
  不宣称通过）——暂缓：换模型/做确定性同回目排序时处理。
- [corpus-onboarding] xiyouji q05/q09/q10 实测残余（RUN5）：q05 主锚 rank5、事实 1/4、context 0.75；
  q09 主锚未命中且 ordered=false；q10 主锚 rank8、ordered=false——暂缓：需章节元数据或
  检索上限另评，不在 #31 逐题修补。
- [corpus-onboarding] sanguo q06 实测残余（RUN5=RUN0）：事实 0/2、context 0.5（失败层 context）——
  暂缓：卡片/上下文补齐或 L2 富化时处理。
- [corpus-onboarding] 章节元数据（时间排序）另立阶段：无回目号/章节序时无法确定性后处理——
  暂缓：触发=corpus-enrichment 或独立时序阶段。
- [corpus-onboarding] alias 缺组静默空表：显式 corpus 缺组返回 {} 不告警（query_expansion.py:158-166），
  新语料漏建组时检索静默失去展开——暂缓：下次改别名加载/onboarding 校验时加告警或校验。
- [corpus-onboarding] tests q02 精确断言未覆盖生产分组文件键序（low）——已随修复 1 回退作废（2026-12-12）；若日后重启组展开需重新评估。
- [corpus-onboarding] 次命中首现序无独立回归用例（low）——已随修复 1 回退作废（2026-12-12）。
- [corpus-onboarding] 组展开证伪：拼主句致 q01/q04/q05 context 1.0→0.33/0.67/0.25（RUN2）——已回退；
  后续若要组内称呼召回，先 search-only A/B（subquery/RRF/cap）再入规格。
- [corpus-onboarding] answer_ok/fact 生成细节未解：RUN5 fact 0.792（floor 达标）、answer_ok 0.3；
  修复 3 prompt 未提升 answer_ok 且首轮压低 fact，已回退——暂缓：列入 L2/新阶段（生成侧改进或更强模型）。
