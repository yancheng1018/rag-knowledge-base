# core-modules · parsing / chunking / embedding 模块契约

> 来源：core-ingest 阶段规格（v2，2026-10-23）压缩定稿，含审查轮实现现实回写；
> 外部事实依据见 research.embedding-local-ollama.md / research.embedding-free-api.md /
> research.embedding-zero-cost-selection.md / research.qdrant-dimension-impact.md。

## parsing（src/app/core/parsing.py）

- parse_document(filename, content)：按扩展名（大小写不敏感）分发 .pdf/.md/.txt，
  不支持抛 UnsupportedFileTypeError(ValueError)。
- decode 失败与 pypdf 解析异常原样上抛，本层不包装——HTTP 错误映射归 #4 端点层。
- md 与 txt 共用同一 utf-8 decode、保留两个入口名（语义显式，#4 文档类型展示可引用）。

## chunking（src/app/core/chunking.py）

- chunk_text(text, chunk_size, chunk_overlap)：step=chunk_size-chunk_overlap 定长字符
  窗口；参数非法（size<1 或 overlap∉[0,size)）抛 ValueError；空/全空白文本 → []；
  空白块跳过后 index 连续重排不留洞；Chunk{index, text, char_start, char_end(不含端点)}。
- 默认 chunk_size=800 / chunk_overlap=120；800 字符对 Ollama 默认 ctx 4096 tokens
  余量充分（超限为服务端静默截断）。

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

## 配置（src/app/config.py，模板 .env.example）

- embedding_api_key（空占位，永不填真值）/ embedding_base_url / embedding_model /
  embedding_dimensions / embedding_batch_size / embedding_timeout_seconds /
  chunk_size / chunk_overlap。

## lint 口径（原 D17）

- pyproject `[tool.ruff] extend-exclude = ["docs"]`：ruff 0.17 默认格式化 .md 内
  Python 代码块会把文档标红，lint 口径=只管 src/tests；AGENTS.md Lint 命令原文不变。
