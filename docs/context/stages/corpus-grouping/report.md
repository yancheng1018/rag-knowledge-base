# corpus-grouping · report

session:sess_0cfb02e8-fe0e-4c46-a602-a498f79979c1 ｜ 依据 plan.v2.md、gate.json、handoff.md

## 1. 结论
- RUN1/RUN2 均完成；门禁 pass（gate.json `status=pass`，6 条门禁全部 exit 0）。
- 无语义阻塞；3 处语义疑点待用户裁决（§4），不阻塞本轮。
- 未覆盖：私轨真实分组人工验收、端点级 embedding+LLM 端到端（§7）。

## 2. gate 摘要（引用 gate.json）
| name | exit_code | result |
|---|---|---|
| unit | 0 | 299 passed, 12 deselected |
| ruff_check | 0 | All checks passed! |
| ruff_format | 0 | 58 files already formatted |
| qdrant_probe | 0 | 200 |
| real_qdrant_filter | 0 | 1 passed, 3 deselected |
| privacy_diff | 0 | changed=24; all within write domain |
备注（gate.notes）：真 Qdrant 用例用 uuid 临时 collection 并 finally 删除；未跑项见 §7。

## 3. 改动清单（git status/diff --stat，文件级）
- 契约/文档：.env.example(+6)；docs/context/{api-contract(+32),core-modules(+43),current-work(+2),project-spec(+2),roadmap(+5)}；未跟踪 stages/corpus-grouping/。
- 后端：src/app/core/{query_expansion(+72),storage(+45),retrieval(+8)}；src/app/api/{answers(+14),documents(+8),search(+14)}。
- 前端：src/app/static/{documents.html(+35),index.html(+55)}。
- 测试：tests/{conftest(+10),test_answers_api(+30),test_documents_api(+55),test_query_expansion(+157),test_retrieval(+41),test_search_api(+31),test_search_integration(+130),test_static_frontend(+36),test_storage(+98)}。
- 合计 23 files changed, +854/−75（另有 1 个未跟踪阶段目录）。
## 4. RUN1/RUN2 实施摘要与疑点
- RUN1（后端）：storage 增 corpus 字段/payload 写入/旧点 .get 兼容/hybrid 双 prefetch+顶层同 filter；retrieval 透传；documents（403→strip→default→422）、search/answers（before-validator strip→None, max_length=64）；query_expansion 双 schema+分组选择/并集、删 load_alias_table。
  疑点：空 JSON `{}` 在 load_alias_groups 中按「顶层全 str=扁平」规约映射为 `{"default": {}}`（不触发缺 default warning）；若期望返回空组 `{}` 需裁决，两方案检索结果等价。
- RUN2（前端+集成）：documents 上传 corpus input+datalist(maxlength=64)/列表语料列/详情语料；index 语料 select（空=不传字段、fetch 失败静默回退全部）；test_static_frontend 与 test_search_integration（真 Qdrant 过滤矩阵）落地。
  疑点①：test_corpus_filter_real_qdrant 为拿到 unknown→200 [] 走 API 层，并 override get_embedding_client（定值向量）与 get_rerank_client（None），仅驱动 Qdrant 过滤链路，不覆盖 rerank 分支；未改断言强度，rerank 顺序由既有 test_search_rerank_real_fastembed 覆盖。
  疑点②：documents.html 的语料 datalist 始终含 default 并合并去重；index select 仅列列表中出现过的语料（旧点经后端 _record_from_payload 已回 default，故以 default 出现）。若期望 select 恒显 default 即使库空，可再裁。
## 5. 模型绑定记录
- 项目无 models.json；按用户级 model-tiers：implement/RUN1/RUN2 低档=opencode-go-messages/deepseek-v4.1-flash$low；第 3 轮 repair 升档=opencode-go-messages/deepseek-v4.1-flash$high；review 走后续 /review-spec（max）。
## 6. 成本（review 按会话 DB 修正）
- 成本：session:sess_0cfb02e8-fe0e-4c46-a602-a498f79979c1｜total=6.16M/请求=47｜上下文峰值≈229.3K；workflow:dwfrun-9db9c019-2727-402e-a1f6-7e1127841f43 子代理合计 6,262,073（后端实施员 4,154,282、前端与集成实施员 1,936,897、门禁记录员 26,560、报告撰写员 144,334；4 个修复员未实际运行未计）。RUN1/RUN2 不按 RUN 拆分（workflow DB 不提供，未核）。
- 口径说明：session total/请求取自 token usage DB（6 轮/47 请求，上下文容量≈229.3K；另列规划期取证子代理 3 个/40req/1,286,612）；workflow total 为节点合计，与 session 请求合计口径不同，不做预算对比。
## 7. 未覆盖
- 私轨真实分组人工验收（需用户自备私轨文件/标签，AI 不读私轨内容）；端点级 embedding+LLM 端到端未跑，真 Qdrant 集成仅覆盖 store 层过滤矩阵。
