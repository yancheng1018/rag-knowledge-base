# core-modules · parsing / chunking / embedding 模块契约

> 来源：core-ingest 阶段规格（v2，2026-10-23）压缩定稿，含审查轮实现现实回写；
> answer-generation 阶段规格（v1，2026-10-30）增量定稿：generation 节与配置四键；
> corpus-hygiene 阶段规格（v2，2026-12-09）增量：extraction 定向替换/parse-splice、
> retrieval 近重去重+配额、alias 单源与 `retrieval_dedup_enabled`。
> retrieval-generation 阶段规格（v2，2026-12-10）增量：枚举子查询多查询+扁平 2N RRF、
> 提示词去块号+列举/排序规则。
> 外部事实依据见 research.embedding-local-ollama.md / research.embedding-free-api.md /
> research.embedding-zero-cost-selection.md / research.qdrant-dimension-impact.md。

## parsing（src/app/core/parsing.py）

- parse_document(filename, content)：按扩展名（大小写不敏感）分发 .pdf/.md/.txt/.epub，
  不支持抛 UnsupportedFileTypeError(ValueError)。
- decode 失败与 pypdf 解析异常原样上抛，本层不包装——HTTP 错误映射归 #4 端点层；
  例外是 EPUB：parse_epub 以 EpubParseError(ValueError) 单出口收口 zip/container/OPF/
  XHTML/解码/加密内容异常，端点映射 400「EPUB 解析失败」。
- md 与 txt 保留两个入口名（语义显式，#4 文档类型展示可引用）；txt 经 decode_txt_bytes 级联解码：UTF-8 严格失败 → GBK 严格，双败抛 UnicodeDecodeError（corpus-foundation）；md 仍仅 UTF-8。
- parse_epub（epub-ingest）：标准库 zipfile 内存读取（不解压落盘）→ META-INF/container.xml
  定位 rootfile → OPF manifest/spine 按 spine 顺序逐文档抽取；href 相对 OPF 目录解析
  （posixpath.normpath + unquote，支持 %20/../），XHTML 解码 UTF-8→GBK 级联，双败或
  encryption.xml 指向正文条目 → EpubParseError（不解密）。
- EPUB 文本语义：跳过 head/style/script；块级标签换行；h1–h6 → `#`～`###`（h4–h6 封顶
  `###`）；正文既有「第X回/章/卷」行原样保留，复用 MD_HEADING_RE/SECTION_HEADING_RE 切节；
  不合成/不补 `<title>`，文档间空行；无正文的合法包返回 `""`（端点仍走 422）。

## chunking（src/app/core/chunking.py）

- chunk_text(text, chunk_size, chunk_overlap)：step=chunk_size-chunk_overlap 定长字符
  窗口；参数非法（size<1 或 overlap∉[0,size)）抛 ValueError；空/全空白文本 → []；
  空白块跳过后 index 连续重排不留洞；Chunk{index, text, char_start, char_end(不含端点)}。
- 默认 chunk_size=800 / chunk_overlap=120；800 字符对 Ollama 默认 ctx 4096 tokens
  余量充分（超限为服务端静默截断）。
- chunk_text_structure_aware(text, chunk_size, chunk_overlap)（corpus-foundation）：按章节
  标题行（SECTION_HEADING_RE，行首「第X回/章/卷」）切节，节边界不被窗口跨过；节内复用
  chunk_text 滑窗（节长 ≤ chunk_size 时整节一块，标题随节首块）；文首无标题段独立滑窗；
  无任何标题时完全退化为 chunk_text。不变式不变：text == 原文[char_start:char_end]；
  上传链路默认走本入口。
- md 标题切节（entity-card-extraction D3）：MD_HEADING_RE（GFM 行首 #{1,3}，# 后须有空格）
  与 SECTION_HEADING_RE 匹配起点取并集切节（_section_bounds，同 start 去重）；有 # 标题
  而无章回标题的 md 文档从滑窗变为按标题切节——实体卡 md 整卡随节入块依赖此行为
  （实施时现库 md 文档=0，无迁移成本）。

## embedding（src/app/core/embedding.py）

- OpenAICompatibleEmbeddingClient：同步 httpx.Client，POST {base_url}/embeddings，
  按 batch_size 切批；build_embedding_client() 读 app.config.settings 装配（模块内
  唯一触碰全局配置处）；EmbeddingClient Protocol 供 #4 端点依赖注入。
- 错误契约（原 D16）：EmbeddingError 是模块唯一失败出口——HTTP 非 200 / 传输错误 /
  响应非 JSON / 顶层非 dict / data 缺失·非 list·条数不符 / 元素结构不符 / index 集合
  非 0..n-1 置换，全部包装承接；任何裸异常逸出算实现缺陷。#4 端点只捕获它做 HTTP 映射。
- 鉴权（2026-10-23 审查追认）：恒发标准 Bearer 头；空 key 发裸 "Bearer"——
  f"Bearer {''}" 的尾随空格被 h11 在客户端发送侧拒绝（LocalProtocolError），
  MockTransport 不经 h11 故仅集成测试可见；非空 key 发 "Bearer {key}"。
- 供方：默认本地 Ollama（http://localhost:11434/v1，qwen3-embedding:0.6b 原生
  1024 维，空 key 开箱可用）；换供方只改 .env 的 base_url / model / api_key，
  客户端零改动。备选启用前置见 research.embedding-zero-cost-selection.md §6。
- Qdrant 建库预定案（供 #4）：vector size=1024 / Cosine / named vectors。

## rerank（src/app/core/rerank.py）

- FastEmbedRerankClient（2026-11-24 native-runtime 起）：进程内 fastembed
  `TextCrossEncoder`（本地 ONNX，CPU），**RerankError 是模块唯一失败出口**
  （模型加载/推理异常、分数条数不符、分数非数值，镜像 EmbeddingError 契约）；
  build_rerank_client() 读 app.config.settings 装配（模块内唯一触碰全局配置处）；
  工厂以 `lru_cache(maxsize=1)` 返回进程内单例，每请求依赖（`get_rerank_client`）
  复用同一客户端，`settings.rerank_model` 只在首次构造时读取。
  TEIRerankClient 与 httpx 实现已删除（无 provider 开关，git 可回溯）。
- 懒加载 + 单例：构造只存 model_name 与 `threading.Lock`，首次非空调用才 import
  fastembed 并构造 encoder（双检锁，并发首调用只加载一次）；`encoder` 可选注入供单测。
- 分数与排序（D7）：encoder 按输入序返分 → 客户端按 score 降序**稳定**排序
  （并列保输入序）→ 截断 top_n；`RerankResult.index` 仍指输入 documents 下标，
  协议语义不变（retrieval 不改）。documents 为空直接返回 []，不加载模型。
- 模型缓存：fastembed 默认缓存目录（huggingface-hub），镜像/下载慢时设
  `HF_ENDPOINT=https://hf-mirror.com`；无新增缓存配置键。模型名走
  `rerank_model`（默认 `BAAI/bge-reranker-base`，与旧 TEI 同款，质量零跳变）。
- 冷启动：首次调用下载（约 1GB，另计）+ 加载约 8s（2026-11-24 探针实测加载 9.4s），
  之后进程内 warm 调用；预热见 dev-environment §4。
- Ollama 无 rerank 端点（F1-F3 双证）——代码与注释不得引用「Ollama rerank」。
- 已知风险：进程内模型常驻内存，加载失败（网络/缓存损坏）时 rerank 不可用（502
  暴露）；替换模型仅限 fastembed 支持清单内的 cross-encoder。
- 旧部署（已停用）：TEI 容器方案随 Docker 去化退役；旧容器 `tei-rerank` 仅停止、
  不删除，详见 dev-environment §5。

## generation（src/app/core/generation.py，answer-generation 增量）

- OpenAICompatibleGenerationClient：同步 httpx.Client，POST {base_url}/chat/completions，
  payload 恒 3 字段 {model, messages, temperature:0}（不带 max_tokens，留给供方），
  事实型问答可复现；
  build_generation_client() 读 app.config.settings 装配（模块内唯一触碰全局配置处）；
  GenerationClient Protocol 供端点依赖注入。
- 错误契约：GenerationError 是模块唯一失败出口——HTTP 非 200 / 传输错误 / 响应非 JSON /
  顶层非 dict / choices 缺失·非 list·为空 / choices[0] 非对象 / message 非对象 /
  content 非 str / content 空串，全部包装承接；任何裸异常逸出算实现缺陷（镜像
  embedding/rerank 契约）。端点只捕获它做 HTTP 映射（502 生成服务调用失败）。
- generate_with_tools(messages, tools)（agent-qa-mode 增量）：payload 追加 tools +
  temperature:0；
  返回 GenerationReply{content, tool_calls:[ToolCall{id,name,arguments,raw_arguments}]}；
  有 tool_calls 时 content 可为空；arguments JSON 不可解析时 arguments=None（raw 保留，
  由 agent 层降级）；无 tool_calls 且 content 空 → GenerationError。generate() payload
  仍恒 3 字段（含 temperature:0），rag/extraction 路径同口径。
- 鉴权同 embedding 口径：空 key 发裸 "Bearer"（无尾随空格，h11 拒收尾随空格版），
  非空发 "Bearer {key}"。
- build_answer_messages(query, hits) 纯函数（retrieval-generation 改）：system=
  ANSWER_SYSTEM_PROMPT（仅依据编号资料回答、句末标 [n]、资料不足坦承不编造；新增一句
  「列举/排序题：逐项回答，人名地名沿用资料原文；排序按回目或同一回内叙事先后，不得依据
  资料编号、块号或提问中的列举顺序」；排序前先列每项回目号再按回目号排序（同一回内按叙事
  先后））；user=【问题】+【编号资料】逐行
  `[i] {filename}：{chunk_text}`（i 从 1 起，序=hits 序，与响应 citations 一一对应；不再带
  「第N块」标签）+ 收束行；契约=hits 由端点保证非空（0 命中短路在前），本函数不对空 hits 设防。
- answer 的 top_k=5 由评测命令（`--answer-top-k`）控制，端点代码默认不变（缺省取
  `settings.retrieval_top_k`，默认 5）。
- 供方：默认本地 Ollama（http://localhost:11434/v1，qwen2.5:latest）；换供方只改 .env 四键，
  客户端零改动。模型档位修正（2026-10-30 用户拍板）：原定 qwen3.5:9b 实测推理超 60s
  客户端超时且 3070 Ti 8G 过重，降档 qwen2.5:latest。
- extraction 复用（entity-card-extraction）：实体卡提炼 pass 复用 GenerationClient
  Protocol 与 build_generation_client() 四键装配，不另建生成客户端（零新增配置键）。

## extraction（src/app/core/extraction.py，entity-card-extraction 增量）

- 离线实体卡提炼 pass（CLI scripts/extract_entity_cards.py，不在请求链路）：txt 语料
  decode_txt_bytes 解码 → split_sections 按 SECTION_HEADING_RE 逐「回」切节（文首无标题段
  独立成节 "(无标题段)"，空/全白节跳过）→ 逐节一次 LLM 调用（build_extraction_messages
  纯函数）抽人物/地点/事件 → parse 容错解析 → merge_entity_mentions 按 (type,name) 合并
  →（仅旧路径：merge_cards_by_alias 并卡）→ 渲染 md；产物落 outdir（默认 data/，.gitignore，
  红线不进仓；公开轨入仓留 #11）：{stem}-entity-cards.md /
  {stem}-extraction-report.json。corpus-hygiene 起**不再输出** {stem}-aliases.json：
  别名表只读自 `--alias-table`（唯一源），脚本不回写。
- alias 单源（corpus-hygiene）：传 `--alias-table` 时 extract_entity_cards 逐 mention 经
  resolve_canonical（链式、防环）归一 → merge_entity_mentions → 卡 aliases 按表重渲染
  （aliases_for_canonical，表内出现序、排除 canonical 自身），result.alias_table 即传入表、
  alias_conflicts=[]；不传表 = 旧行为（LLM 别名聚合并 build_alias_table 自建表）。
  卡别名/并卡/query expansion/validator 共用同一张 `corpus/sanguo-aliases.json`，不再由
  LLM 别名自动生成，无 merge-groups 文件。
- 定向替换（corpus-hygiene）：`--base-cards` 与 `--targets` 必须成对（缺一报参数错）；
  parse_entity_cards_md 反解析既有 md（标题 `## 人物 · 名`、别名行 `- **别名**：A、B`、
  出场行 `  - 标题：注`；与 render 互逆，mention 的 name/aliases 不从 md 承载），
  splice_entity_cards(base, new, targets, table) 结果覆盖写卡 md。
- parse/splice 纯函数同放 extraction.py（不新建模块）：normalize_cards_by_alias 按
  (type, canonical) 合卡；match_target_card 识别旧 target 卡 = 卡名归一后在 targets，
  否则卡名按「、」分段，每段经表归一命中 target、或作为**唯一** target 的前缀命中
  （覆盖旧合并卡「關、張」；真实表已剔除单字 關/張），任一段无法归属 → 该卡不算 target；
  splice 移除旧 target 卡、在首个被移除位置插入新卡（base 无旧卡则插人物区末尾），
  targets 内按新卡出现序；非 target 卡 mentions 原样保留、别名行按表重渲染；任一 target
  缺新卡 → ValueError（CLI exit 1，不静默跳过）。
- 卡校验（corpus-hygiene）：scripts/validate_entity_cards.py 六类 issue——章节引用
  （mention.section_title 须是语料切节标题；不要求 120 回全覆盖，39/49 超长跳过节不误报）/
  跨卡冲突（同 type 同 canonical、同一别名挂多卡）/ 占位别名 / 主人物分卡（典韋/許褚、
  曹叡/曹丕、姜維/諸葛亮、高覽/張郃、張飛/關羽）/ 表-卡一致（卡别名指向本卡 canonical、
  表中 canonical 均出现在最终卡）/ audit 完整（dropped/uncertain 每条 alias+reason，
  target 含 9 个主人物键）；纯函数 validate_cards，退出码 0=无 issue / 1=有 issue /
  2=读文件或参数错误。
- 抽取报告字段：sections_total / sections_failed / failed_sections / cards_by_type /
  cards_total / alias_count / alias_conflicts / targets / replaced_cards（旧 target 卡名）/
  retained_cards / elapsed_seconds。
- 并卡（D9）：同 type 内 B.name∈A.aliases 或 A.name∈B.aliases（对称判定）→ B 并入首现
  更早的 A（被并卡 name 留入宿主 aliases 可追溯，mentions 按节序拼接），迭代至不动点；
  跨 type 不并。
- 容错（D10/D11）：parse 候选串依序 json.loads（裸串 → 代码围栏内文 → 首"{"至尾"}"
  子串），全败抛 ExtractionParseError（ValueError 子类）；调用错误与解析错误共用连续
  失败计数，连续 3 节中止透传最后一个错误，任一节完整成功即清零；节长
  >MAX_SECTION_CHARS(15000) 跳过计 failed（不调 LLM、不进连续计数）。
- 清洗（M3）与旧路径别名表：name/aliases/note 字符串值内部 \r\n 归一空格再 strip；
  坏条目丢弃不整节判败；仅不传 --alias-table 时仍走 build_alias_table（alias→canonical
  单值后写覆盖，冲突记 (alias,旧,新) 留痕），该表只进报告，不回写文件。
- CLI 退出码（M5/M6）：解码失败 / 中止错误 / splice 失败 → 打印一句 sys.exit(1)；
  alias 表或 base 卡读取/解析失败、targets 为空 → exit(2)；全败
  （sections_failed==sections_total>0）打印 RESULT 行后 exit(1)。

## corpus_pdf（src/app/core/corpus_pdf.py，corpus-dual-track 新建）

- 纯文本 → A4 逐行排版 PDF（公开轨语料自制排版用，不在请求链路）；STSong-Light 非嵌入
  CID 字体（零字体文件、零许可负担），pypdf extract_text 回环逐字保真（探针+测试实证）。
- `char_width_units`：ord<0x80=0.5，其余=1.0。
- `wrap_line(line, max_units)`：累计宽度超预算即断；空行返回 [""]；不丢字符
  （"".join(结果)==line，无空白归一）。
- `build_pdf_bytes(text, *, font_size=12.0, margin=60.0, line_gap=8.0)`：行预算=
  (A4宽-2*margin)/font_size（默认 ≈39.6 全角）；行距=font_size+line_gap；y<margin 即
  showPage 换页并重设 setFont；text 空/全空白抛 ValueError（先例=chunking 口径）；
  字体注册幂等（not in getRegisteredFontNames() 才 register）。
- CLI `scripts/build_corpus_pdf.py`：decode_txt_bytes 级联解码，失败打印一句 exit(1)，
  成功打印 `RESULT: pages={N} chars={len(text)}`；回归 tests/test_corpus_pdf.py 7 用例；
  语料指纹与再生 recipe 见 corpus/README.md（唯一权威源）。

## retrieval（src/app/core/retrieval.py）

- retrieve() 编排：query(+枚举子查询) 向量化 → 混合检索（dense+BM25 RRF；多 variant 走存储层
  扁平 2N prefetch）→ rerank 重排 → 近重去重 → 每 doc 配额 → top_k；空候选短路跳过 rerank
  （客户端直接返回 []、不加载模型）。
- 去重开关（corpus-hygiene）：retrieve(..., dedup=None)；None 取
  `settings.retrieval_dedup_enabled`（默认 true）。开：limit=max(candidates, top_k)，
  reranker 存在时 top_n=limit（重排全部候选，供回填）；关：旧行为 limit =
  max(candidates if reranker else top_k, top_k)、rerank top_n=top_k，不做去重/配额。
  reranker 为 None 且开关开时仍对混合检索结果去重+配额。
- 近重判定 `_drop_near_duplicates`：按现有排名从高到低，chunk_text 去全部空白后取字符
  4-gram 集合，与已留项 Jaccard ≥0.8 即丢弃（留排名高者）；短于 4 字符整串作唯一
  gram；两空串视为同一文本（J=1.0）。相邻/异章文本不同则全留。
- 配额 `_apply_quota`：每 doc_id 上限 ceil(top_k/2)；第一遍按排名取各 doc 前 N，不足
  top_k 时用剩余去重候选按排名回填，结果保持原排名序并截断 top_k。
- corpus-grouping：retrieve(..., corpus=None) 原样透传给 store（hybrid 与 hybrid_multi 同）；
  过滤在检索（rerank 前）生效；None=全库、显式=仅该语料。
- 枚举子查询（retrieval-generation，D1/D2）：retrieve(..., subqueries=None) 接收已展开子查询；
  主句与子查询精确去重（保首现序）后一次批量 embed。仅 1 个 variant（缺省/空/全与主句重复）
  → 旧 `search_documents_hybrid`；≥2 variant → `search_documents_hybrid_multi`（存储层扁平
  2N prefetch、等权 RRF k=2）。rerank 始终只用主句；candidates 仍取
  `settings.retrieval_candidates`（默认 20）不变；近重去重/配额/0 命中短路/三类错误原样上抛
  契约不变。
- EmbeddingError / StorageError / RerankError 三类错误原样上抛不包装，HTTP 映射归
  端点层。响应 query 仍为原文，citations=最终命中、序不变。

## query_expansion（src/app/core/query_expansion.py，alias-query-expansion 新建）

- expand_query(query, alias_map) 纯函数：子串包含找别名，长别名优先去重叠（区间重叠的
  短别名不计），canonical 去重按命中首现序追加句尾 `"{query} {canonical…}"`；无命中/
  空表原样返回（同一 str 对象）。
- build_subqueries(query, alias_map) 纯函数（retrieval-generation；corpus-onboarding 补边界）：取
  query 最后一个「：」或「:」之后的段，先剥整段两端空白（含全角空格）、句末标点
  （`。！？.!?`）与引号括号（`「」『』“”‘’"'（）()《》〈〉【】[]`），再按「、」切分并 strip（含
  全角空格），项内标点仍判废（项内引号不在段两端时不剥）；项数须 2–4，每项 trim 后长度须
  2–20 且不含句子标点（`，。；：？！,.;:?!`）；无冒号、任一项不合格或项数越界 → `[]`（全有或
  全无）；逐项 expand_query 后按首现序精确去重返回。search/answers 在 expand_query 旁调用，
  结果经 `retrieve(subqueries=...)` 进入多查询；响应 query 仍为原始问句；rerank 主句为
  expand_query 后的主句（expanded）。
- 别名表 schema（corpus-grouping 起，严格二选一）：
  - 扁平：顶层值全 str → 视为 `{"default": {alias: canonical, ...}}`；
  - 分组：顶层值全 dict 且组内值全 str → `{corpus: {alias: canonical}}`；
  - `{}` 合法（按扁平处理为 `{"default": {}}`）；顶层混型 / 组值非 dict / 组内非 str
    → 整文件坏：一次 warning + 空表（不部分加载）。
- load_alias_groups(path) 纯函数容错：文件不存在/解析失败/顶层非 dict/坏 schema → 一句
  warning + `{}`（检索不 500）；成功加载只记 info「组数/条数」，不打印组名。缺
  `default` 组记 warning（只报路径，不打印组名）——分组文件替换单一路径，须自带
  default 副本（私轨别名仅通过 .env 未入仓路径，不继承公版）。
- get_alias_groups() 惰性缓存一次（进程内，含失败空表结果）；get_alias_table(corpus=None)
  选择：None=全组并集（按语料键排序后组覆盖前组），显式=仅该组，缺组返回 `{}` 不回退
  default。endpoint 传请求 corpus；search/answers 紧邻 retrieve 前展开，响应 query 字段
  仍为原始问句。旧 load_alias_table() 已删除。
- 单源（corpus-hygiene）：query expansion 的 alias_table_path、抽取 CLI 的 --alias-table、
  校验器的 --aliases 指向同一张 `corpus/sanguo-aliases.json`；卡片别名行、并卡、
  expansion、validator 都以它为准，不再由 LLM 别名自动生成别名表。
- 第二部公开轨（second-corpus）：应用默认读分组文件 `corpus/aliases.json`
  （`default`=三国平表 `corpus/sanguo-aliases.json`、`xiyouji`=手维护平表
  `corpus/xiyouji-aliases.json`）；三国的抽取/校验 CLI 仍指向各自平表，分组文件与平表
  无漂移（回归见 `tests/test_query_expansion.py`）。

## agent（src/app/core/agent.py，agent-qa-mode 新建）

- run_agent_answer(query, hits, *, generator, tool_client, allowlist, ...) 同步编排：
  list_tools（ToolError→无工具）→ build_agent_messages（KB 编号资料可为空）→
  generate_with_tools 循环（≤2 次工具调用）→ 末轮无 tools 收尾 generate()；
  无 KB 命中且无外部来源返回 None（端点映射 NO_CONTEXT_ANSWER）。
- build_agent_messages（retrieval-generation 改）：用户行 `[i] {filename}：{chunk_text}`（去掉
  「第N块」）；AGENT_SYSTEM_PROMPT 与 ANSWER_SYSTEM_PROMPT 同步加同一句列举/排序规则（逐项
  回答、人名地名沿用原文、排序按回目/同回叙事先后，不依据编号/块号/提问顺序），并同步加
  排序前先列每项回目号再按回目号排序（同一回内按叙事先后）。
- 工具调用纪律：白名单过滤；参数按 input_schema 清洗（未知键丢弃、字符串 300 字、
  max_results 1–5、max_length 1–8000、必填缺失/坏 JSON → 工具错误消息不抛）；
  未知工具/超轮同样以工具消息降级；ToolError/is_error 不 502。
- 外部内容：parse_sources 解析 DDG「N. Title (domain) / URL: / Summary:」文本
  （无 domain 后缀也支持），兜底整段 generic source；按 URL（空则标题）去重、≤5 条；
  format_tool_message 用 <external_data> 分隔并声明不可信；回答编号 [W1]… 与
  external_sources 序一致。
- 配置 `agent_tool_allowlist`（逗号分隔，默认 search）；端点 mode=agent 才进入本模块，
  rag 路径零变化。

## tools（src/app/core/tools.py，mcp-tool-integration 新建）

- 同步 `ToolClient` Protocol：`list_tools() -> list[ToolSpec]`、`call_tool(name, arguments)
  -> ToolResult`；`MCPToolClient` 适配 `mcp>=2.3,<3`，每次调用 `asyncio.run` 建连
  （stdio），退出即关闭；`build_tool_client()` 读 `app.config.settings` 装配（模块内唯一
  触碰全局配置处）。仅可从同步上下文调用（端点线程池/CLI）；事件循环内调用会被适配器
  包装为 `ToolError`（cause=RuntimeError）。
- `ToolSpec{name, description, input_schema}`；`ToolResult{text, structured_content,
  is_error}`：TextContent 拼接、非文本块 `[type 内容已省略]` 占位；`is_error=true` 原样
  返回不抛；`is_error=false` 且无文本/结构化内容 → `ToolError`。
- 错误契约：`ToolError` 是模块唯一失败出口（MCPError/传输/超时/空结果/配置解析），裸
  异常逸出算实现缺陷；工具执行失败（isError）不抛，由调用方降级。
- 配置四键：`mcp_server_command`（默认 uvx）/ `mcp_server_args`（空格分隔，shlex）/
  `mcp_server_env`（逗号分隔 KEY=VALUE，默认 DDG_REGION=cn-zh）/
  `mcp_tool_timeout_seconds`（默认 60s，覆盖 uvx 首次下载）。stdio 子进程仅继承 SDK
  白名单 env，代理等须显式列入 `mcp_server_env`。
- 主选 `duckduckgo-mcp-server`（stdio，零密钥）；每请求独立子进程，服务端限流/缓存状态
  不跨调用；2026-11-20 分段实测 list_tools 1.6–4.0s / call_tool 2.9–3.2s（含进程启动与
  网络），≤2 次调用的 agent 请求新增约 3–6s，暂保持每请求建连（常驻收益不抵生命周期
  复杂度）。CLI `scripts/mcp_tool_smoke.py` 打印工具清单+一次 search 结果，失败非零退出；
  真实 stdio 测试标 `integration`，`MCP_INTEGRATION=1` 才运行。

## storage（src/app/core/storage.py）

- VectorStore Protocol 七方法：upsert_document(record, chunks, vectors) / list_documents()
  / get_document(doc_id) / delete_document(doc_id) / search_documents(query_vector, limit)
  / search_documents_hybrid(query_vector, query_text, limit, corpus=None)
  / search_documents_hybrid_multi(query_vectors, query_texts, limit, corpus=None) ->
  list[SearchHit]；后三检索方法同为硬性契约（无默认实现，新存储实现须同步实现；corpus 为
  corpus-grouping 增的可选过滤参数，缺省=None 全库）；DocumentRecord{doc_id, filename,
  size_bytes, chunk_count, total_chars, uploaded_at, corpus}（corpus 默认 "default"，
  corpus-grouping 增）；
  build_qdrant_store() 读
  app.config.settings（qdrant_url / qdrant_collection / embedding_dimensions /
  qdrant_api_key）装配，模块内唯一触碰全局配置处；qdrant_api_key 非空时以 api_key
  建连（空=不带 api-key，私有实例默认零变化）。
- 错误契约：StorageError 是 QdrantStore 唯一失败出口——qdrant-client 抛出的任何异常
  一律 `raise StorageError(...) from exc`，裸异常逸出算实现缺陷；#4 端点只捕获它做 HTTP
  映射（503）。
- 建库定案（research.qdrant-dimension-impact.md §5，Qdrant ≥1.18 前提）：named vector
  名 `"text"`、size=embedding_dimensions（默认 1024）、Cosine、float32；量化/datatype
  不前置开启。
- payload 冗余存储：doc 级元数据（doc_id/filename/size_bytes/chunk_count/total_chars/
  uploaded_at/corpus）+ chunk 原文（chunk_index/chunk_text/char_start/char_end）存每个 point，
  payload 恰 11 键（corpus-grouping 增 corpus）；`_record_from_payload` 用
  `payload.get("corpus", "default")` 兼容旧点（旧 payload 无 corpus 键→default）；
  point id = uuid5(NAMESPACE_URL, "rag-knowledge-base:{doc_id}:{chunk_index}")，确定性
  id，同 doc 重传即覆盖。文档元数据唯一存储 = Qdrant payload，无本地注册表。
- corpus 过滤（corpus-grouping，仅 search_documents_hybrid）：`corpus=None` 不传 filter
  （全库，行为同现状）；显式值 → 顶层 `query_filter` 与 dense/BM25 两个 `Prefetch.filter`
  同一 Filter（防 prefetch 绕过过滤）。过滤形态：显式=仅 `must=[match(corpus)]`；
  `default`=`should=[match(corpus=default), is_empty(corpus)]` 且不写 must（should-only，
  覆盖旧点缺键/null/[]；空字符串不算 default）。过滤在 Qdrant 侧完成，rerank 只处理
  过滤后候选。**corpus 暂不建 payload 索引**：未索引过滤结果正确但会扫描；触发补索引 =
  Qdrant Cloud 严格模式报错或大库实测性能不达标（后补无数据迁移）。非 hybrid 的
  search_documents 保持原状（无 corpus 参数）。
- ensure_collection 惰性：构造不发网络请求，首次 upsert 前进程内一次（实例内 _ensured
  标记）；list/get 前只探 collection 存在性，不存在返回空/None。
- search_documents（search-retrieval 增量）：query_points 检索（named vector "text"）；
  collection 不存在返回 []（与 list/get 惰性探查口径一致）；`_hit_from_payload(payload,
  score)` 纯函数组装（先例 `_record_from_payload`）；返回按 score 降序；
  StorageError 唯一失败出口契约同上。
- SearchHit{doc_id, filename, chunk_index, chunk_text, char_start, char_end, score}
  七字段（search-retrieval 增量），score 双语义（hybrid-retrieval 2026-11-12 改）：
  rerank 开=rerank 分（fastembed cross-encoder）、关=混合检索 RRF 融合分，越大越相关。
- hybrid 检索（hybrid-retrieval 增量，2026-11-12）：ensure_collection 幂等建 chunk_text
  全文索引（TextIndexParams TEXT / TokenizerType.MULTILINGUAL / scoring=True bool 形态，
  服务端落地 bm25；已存在类异常静默）；search_documents_hybrid = 双 prefetch（dense
  using="text" + TextQuery using="chunk_text"，limit 同值）→ 服务端 RrfQuery 默认 k=2
  （不配 rrf_k，评测后议）；missing collection 返回 []、显式降序、StorageError 唯一
  出口口径同 search_documents；stopwords 不配（疑点 6 评测后议）；关键词检索常开
  （D1，无开关键）。
- multi hybrid（retrieval-generation，D2）：search_documents_hybrid_multi(query_vectors,
  query_texts, limit, corpus=None) = 每 variant 一对 dense+BM25 Prefetch（limit 同值、各
  Prefetch 与顶层共用同一 corpus Filter）共 2N 条 → 服务端 RrfQuery 默认 k=2（不调参）；
  空入参照返回 [] 且不发查询；两列表长度不等抛 ValueError（调用方编程错误，不包成
  StorageError）；missing collection 返回 []、显式降序、StorageError 唯一出口口径同
  search_documents_hybrid；旧 search_documents_hybrid 保留不动。
- qdrant-client 踩坑（T3 实测）：query_points 返回 QueryResponse（.points 属性）而非
  裸 list——测试桩必须模仿该形状，裸 list 会让 AttributeError 被包装成 StorageError。
- 公开只读实例（deploy-rollout）：collection=`public_kb`、storage=
  `data/public-qdrant-storage`、端口 6335/6336 均由进程 env 注入，代码默认不变；
  seed 阶段应用用 RW key，seed 后 Qdrant 以仅 RO key 重启（写通道物理关闭），应用侧
  `read_only=true` 另做 POST/DELETE 403。RO key 行为不符预期时停下上报，不绕过。

## 配置（src/app/config.py，模板 .env.example）

- 全量键：embedding_api_key（空占位，永不填真值）/ embedding_base_url / embedding_model /
  embedding_dimensions / embedding_batch_size / embedding_timeout_seconds /
  chunk_size / chunk_overlap / qdrant_url / qdrant_collection / max_upload_bytes
  （此三键为 doc-management 补遗）/ retrieval_top_k / retrieval_candidates
  （Field(ge=1)，配置层首个 Field 用法）/ retrieval_dedup_enabled（默认 true；
  true=近重去重+每 doc 配额，false=旧行为，.env.example 已注释示例）/
  rerank_enabled（默认 true）/
  rerank_model（默认 BAAI/bge-reranker-base）/ alias_table_path（默认
  corpus/aliases.json 分组文件，default=sanguo、xiyouji=xiyouji；加载失败
  空表检索不 500；corpus-grouping 起文件 schema 改为扁平或分组二选一，路径键不变、
  无新配置键、config.py 不改；分组文件须自带 default 组副本）/ generation_api_key（空占位）/ generation_base_url /
  generation_model / generation_timeout_seconds（默认 60.0）/ agent_tool_allowlist
  （默认 search，逗号分隔；agent 模式仅暴露白名单工具）。
- deploy-rollout 增量键：`qdrant_api_key`（默认空；非空时 QdrantStore 带 api-key 建连，
  公开实例填 RO key，seed 阶段填 RW key；只走进程 env/.env，永不入仓）与
  `read_only`（默认 false；true 时 POST/DELETE 返回 403、静态改用 `static_public/`、
  关闭 `/docs` `/redoc` `/openapi.json`）。`static_public/` 只放问答单页，无 documents
  页/上传/删除入口；私有实例 read_only=false 零变化。

## lint 口径（原 D17）

- pyproject `[tool.ruff] extend-exclude = ["docs"]`：ruff 0.17 默认格式化 .md 内
  Python 代码块会把文档标红，lint 口径=只管 src/tests；AGENTS.md Lint 命令原文不变。
