# 项目级 Roadmap · rag-knowledge-base

> 单一事实源：方向、优先级、版本目标集。本文件定位=版本规划器·版本队列：多版本并存——
> 「施工中」唯一（当前版）+「已规划」按序排队（未来版），收口后下一版自动升为施工中；
> 已立项/预定必归某个版本集，不存在悬空态。条目状态：构想 / 已立项 / 进行中(关联
> stage) / 已完成(日期) / 已取消(原因)。
> 与 current-work「待处理遗留」单向通道：遗留正式立项后升格入册并从遗留移除（升格走
> /plan-roadmap）。终态版本/条目即时移入 roadmap-archive.md，本文件只留活跃内容。

## 版本目标集（版本队列）

版本号形态（2026-10-15 拍板）：语义化 0.x.y——新功能线=minor、修复/收敛类=patch；
规划时 AI 建议、用户裁决、收口时确认 bump；是否 tag 每次收口由用户定。
1.0.0 判据（同日拍板）：全链路（上传→检索→带引用问答）可用 + 真实 Qdrant/LLM
integration 冒烟通过 + 部署形态固定，三项齐备后收口 1.0.0。
版本收口判据：施工中版本目标集内条目全部终态 → 对应阶段 /review-spec 收尾时裁决
`uv version --bump`，队列下一版自动升为施工中。
push 授权形态（2026-10-15 拍板）：清单内授权·每阶段——/review-spec 把 commit+push
列入 {{stage}}.close.md，用户宣告验收通过并执行 /finalize 即视为该次确认；版本收口
阶段清单另加 bump+tag；清单外 push 一律须用户当时明确要求。

### v0.8.0 · 部署上线（W7）【施工中】

> 主题：无 Docker 原生启动 + 部署方案落地 + 真实环境冒烟。建立于 2026-11-07；2026-11-24
> 重排为 2 阶段（原 4 条：#7 并入 #22、#24 并入 #23；demo seed/只读防护折入 #23，不新立
> 条目）；版本号建议 minor。运行形态（用户裁决）：弃 compose——Qdrant 走官方原生二进制
> （Windows zip / Linux tarball）、rerank 走 fastembed 本地 ONNX（bge-reranker-base，与现
> TEI 同款模型）；两项均先探针（qdrant.exe + integration 全绿；fastembed CPU 延迟可接受），
> 通过才落地；qdrant 失败升级 research/Qdrant Cloud，rerank 失败退 SiliconFlow API/关闭。
> 部署路线倾向=Tunnel（零成本、保留本地模型；URL 临时/电脑需开机的取舍已确认）；research
> 实测 cloudflared 可达性后定案。project-spec 技术栈/部署节随 #22 规格同步（先改规格再动
> 代码）。动工前逐条确认升格。

| 顺序 | # | 条目 | 状态 | 方向结论要点 | 来源 |
|------|---|------|------|-------------|------|
| 1 | 22 | 无 Docker 原生启动 + 本地 rerank 供方（#7 并入；前置探针） | 已完成（2026-11-25） | Qdrant 官方原生二进制 + 一键启动脚本（Windows qdrant.exe / Linux tarball；弃 compose/Dockerfile）；rerank 改 fastembed 本地 ONNX（`BAAI/bge-reranker-base`，同款模型、无账号）；探针通过才落地（原生环境 `pytest -m integration` 全绿 + CPU 延迟可接受）；现有 Docker 卷数据不自动迁移，切换后重传/seed 重建；#7 冒烟在原生环境执行；.env 口径不破（密钥永不入库）；不动 API 契约；CI 保持跳过 integration；qdrant 失败升级 research/Qdrant Cloud，rerank 失败退 SiliconFlow/关闭 | 周表 W7 · 队列对账 2026-11-07 · #7 并入 2026-11-24 · 无 Docker/rerank 裁决 2026-11-24 |
| 2 | 23 | 部署方案落地（#24 语料复核 + demo seed + 只读防护 + 公开轨隔离） | 审查通过待验收（关联 deploy-rollout） | 前置=部署选型 research（Tunnel/VPS/免费托管，倾向 Tunnel）+ #22；无 Docker 部署（Windows 原生+Tunnel / VPS tarball+systemd）；公开实例独立 collection/data dir + 公开轨 seed，私轨零暴露（红线）；部署后冒烟（health/检索/问答/agent）；只读防护=upload/delete 403+前端隐藏（契约注记）；转公开前红线复核；兜底=完整录屏+快速开始（判据允许） | 周表 W7 · 队列对账 2026-11-07 · #24 并入/防护 2026-11-24 · 隔离 2026-11-24 |

### v0.9.0 · 评测与 MVP 收口（W8）【已规划】

> 主题：10 问评测集 + README 架构图/快速开始 + 演示录屏，MVP 验收件齐备。建立于 2026-11-07；
> 2026-11-24 #25/#26 合并为「MVP 验收件物料」阶段，共 2 条；版本号建议 minor；前置=#22
> 收口（运行形态/rerank 就绪）；收口时 1.0.0 判据（全链路可用 + integration 冒烟 + 部署
> 形态固定）齐备 → bump 1.0.0。动工前逐条确认升格。

| 顺序 | # | 条目 | 状态 | 方向结论要点 | 来源 |
|------|---|------|------|-------------|------|
| 1 | 13 | 10 问评测集（recall@k） | 预定·构想 | 按考察点出题：细节定位/别名问法/跨章事件/易混实体对（考 rerank）/时序，各标注考察点；素材自 W3 起私有轨真实使用+公开轨考据积累；产出评测记录（MVP 验收标准件）；评测「扩展」属加分项不入本版 | Backlog 升格 2026-11-07（原语料决策 2026-10-23） |
| 2 | 25+26 | README 架构图/快速开始 + 演示录屏 | 预定·构想 | MVP 验收标准件二合一：README 含架构图/快速开始/语料与部署说明（顺带修正过期状态表）；公网 demo 可访问则录 demo，否则完整本地录屏兜底（判据允许）；语料说明口径承 #11（「为什么放公版书」） | 周表 W8 · 队列对账 2026-11-07 · 合并 2026-11-24 |

### v1.1.0 · 多作品支持（1.0.0 后首个 minor）【已规划】

> 主题：epub + 多语料分组/筛选 + 第二部公版语料。建立于 2026-10-23；2026-11-24 扩为 3 条；
> 版本号建议 minor（1.0.0 收口后顺延）。前置=1.0.0 收口；#14/#27 均须先改 api-contract
> （格式契约 / upload-search-answer 字段），改表再动代码；#28 作品待定。

| 顺序 | # | 条目 | 状态 | 方向结论要点 | 来源 |
|------|---|------|------|-------------|------|
| 1 | 14 | epub 格式支持 | 预定·构想 | parsing 模块增量；动机=私有轨轻小说实际格式；档位=用户裁决 MVP 后正式排期（2026-10-23） | 语料决策 2026-10-23 |
| 2 | 27 | 多语料分组与检索筛选 | 预定·构想 | upload 可选 corpus 标签→payload/记录；search/answers 可选过滤；前端作品下拉+文档列表列；别名表按语料分组；旧数据缺标签按 default 兼容；不拆多 collection（单集合+payload 过滤），不做多租户/权限 | 2026-11-24 探讨 |
| 3 | 28 | 第二部公开轨语料接入（作品待定） | 预定·构想 | 选 1 部公版长篇，产出 txt/pdf/实体卡 md 三格式 + 别名表 + 评测题；用于验证 #27 多作品筛选与 demo 叙事；私有轨不入仓、不碰现代点校 | 2026-11-24 探讨 |

## Backlog（构想候选池，未分版本）

| # | 条目 | 状态 | 方向结论要点 | 来源 |
|---|------|------|-------------|------|
| 19 | 检索结果按 doc 去重 | 预定·构想 | 同文档多 chunk 占位优化；v0.6.0 收口裁决（2026-11-12）=真实查询数据不足延后（W4 前端上线仅 4 天、#18 落地次日）；触发时机=有真实查询数据佐证同 doc 占位问题时再立项（原 grill D15） | v0.6.0 移回 2026-11-12（原遗留升格 2026-11-07 / [search-retrieval] 2026-10-28） |
| 29 | 检索优化（改写/HyDE/RRF 调参/更强 embedding） | 构想 | 与 rerank 互补非替代；触发=#13 评测暴露召回/排序短板；先评测数据后选型 | 2026-11-24 探讨 |

> 登记为「构想」——升格（/plan-roadmap 逐条确认）即立项并归入版本队列：AI 按分版判据
> （依赖链/主题内聚/体量/风险隔离/发布价值/紧迫度）提议分版与插入位置，同时自
> current-work 待处理遗留移除；条目一旦终态即时移入 roadmap-archive.md。

## 调整记录

> 只留活跃版本相关记录；已终态版本相关的调整记录随版本收口移入
> roadmap-archive.md「已归档调整记录」节（2026-11-12 拍板，建册至当日记录已随
> v0.6.0 收口归档）。

- 2026-11-12 v0.6.0 收口（用户裁决=全按推荐）：#19 去重裁决延后移回 Backlog（真实查询
  数据不足）；v0.5.0（收口时漏移）与 v0.6.0 版块一并移入 archive；v0.6.0 bump+tag；
  v0.7.0 升施工中（动工前须 /plan-research MCP 前置研究）。
- 2026-11-20 #20 升格为已立项（前置研究完成；范围缩为最小接入+CLI，不动答案契约）；
  #21 保持预定·构想，待 #20 收尾后裁决；v0.7.0 仍施工中。
- 2026-11-20 #20 进入施工（mcp-tool-integration，规划完成待弱模型实施）；
  #21 仍待 #20 收尾后裁决。
- 2026-11-20 #21 升格为进行中（agent-qa-mode，规划完成待弱模型实施）；方案=
  /api/answers opt-in agent + 原生 tool_calls + external_sources；v0.7.0 仍施工中。
- 2026-11-20 v0.7.0 收口：#20/#21 终态（#21 用户宣告验收通过）；v0.7.0 bump+tag；
  v0.8.0 升施工中（动工前须 /plan-research 部署选型并逐条确认升格）。
- 2026-11-24 v0.8.0 重排（用户裁决=全按推荐）：#7 并入 #22（同一真实服务环境验收，省一
  阶段）；#24 并入 #23（checklist 非阶段）；demo seed/只读防护折入 #23（不新立条目）；#22
  升格已立项；阶段 4→2。
- 2026-11-24 部署路线倾向=Tunnel（零成本、保留本地 embedding、免供方切换；URL 临时/电脑需
  开机的取舍已确认）；最终选型由 research 实测 cloudflared 可达性后定案。
- 2026-11-24 v0.9.0 #25+#26 合并为「MVP 验收件物料」阶段（同属验收件，3 阶段→2）。
- 2026-11-24 运行形态改判（用户裁决）：#22 弃 compose，Qdrant 改官方原生二进制 + rerank 改
  fastembed 本地 ONNX（`BAAI/bge-reranker-base`，与现 TEI 同款模型）；两项先探针
  （qdrant.exe + integration 全绿；fastembed CPU 延迟可接受），通过才落地；qdrant 失败升级
  research/Qdrant Cloud，rerank 失败退 SiliconFlow/关闭；project-spec 技术栈/部署节随 #22
  规格同步。
- 2026-11-24 运行形态依据：Qdrant v1.20.2 release 有 `qdrant-x86_64-pc-windows-msvc.zip`
  资产（同端口/API，Qdrant 部分 app 零代码改动）；fastembed 0.9.1 支持
  `BAAI/bge-reranker-base` ONNX。备选排除：qdrant-client local mode 仅支持 WORD 分词
  （本项目 MULTILINGUAL 会 NotImplementedError）；TEI release 无二进制资产（实际 Docker-only）。
- 2026-11-24 #23 增公开轨隔离：部署实例独立 collection/data dir + 公开轨 seed，私轨零暴露
  （红线）；只读防护/语料复核保留。
- 2026-11-24 v1.1.0 扩为「多作品支持」：#27 多语料分组/筛选、#28 第二部公版语料（作品
  待定）与 #14 epub 同版；Backlog 增 #29 检索优化（触发=#13 评测暴露短板）。
- 2026-11-24 #22 进入施工（native-runtime，规划完成待弱模型实施）：先探针（原生
  qdrant/integration、fastembed CPU 延迟），通过才落地；project-spec 技术栈/部署节与
  README W7 行随本阶段规格同步（原遗留已吸收）。
- 2026-11-25 #22 审查发现并修复 rerank 工厂非进程单例（每请求重建→模型重复加载；改
  lru_cache + 2 回归），复审通过待验收；agent/MCP 外部搜索 DDG 202 待复验；v0.8.0 仍施工中（余 #23）。
- 2026-12-05 #23 进入施工（deploy-rollout，规划完成待弱模型实施）：MVP 部署形态=录屏
  兜底（录屏/README 归 W8）；公开只读实例曝光就绪（独立 Qdrant/storage/collection +
  三格式 seed + 应用 403 + Qdrant RO key + 公开静态页）；本阶段不启动 Tunnel。
