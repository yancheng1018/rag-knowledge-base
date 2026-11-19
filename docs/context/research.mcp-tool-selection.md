# 研究 · mcp-tool-selection（#20 前置，子题 2/3）

> 取证日期：2026-11-19。结论供 /plan-feature 规划，不改代码、不定 API 契约。
> 标记：【事实】= 已取证的来源内容；【建议】= 本研究判断；【疑点】= 未证实。

## 1. 问题定义

在「无既有搜索 key、尽量不注册、只用免费、无公网服务器」约束下，为 RAG 服务选定一个
真实 web search 类 MCP 工具（供 Agent 能力展示），并给出主选、备胎与排除理由。

## 2. 现状

- 项目技术栈与周表：`docs/context/project-spec.md:8`（另接 1 个 MCP 真实工具如 web search）、
  `:34`（W6 MCP 工具接入 + function calling Agent）；`:48` 起为「明确不做」，未见禁止外网检索。
- 配置纪律：仅 `.env`，模板项目根 `.env.example`；现有键均为本地 Ollama 的
  `*_API_KEY`（可空）、`*_BASE_URL`、Qdrant/rerank 地址，无任何搜索服务键。
- 运行环境：本地服务 + 本地 Ollama；无公网服务器；Python 由 uv 管理（项目约定 `uv run`）。
- 用户预筛（大纲 2026-11-19）：免注册免密钥优先；免费注册档仅备选；付费兜底；
  中文质量作排序依据而非硬门槛；不复用 ZCode 宿主 MCP。

## 3. 关键发现

1.【事实】`duckduckgo-mcp-server` 真实存在：PyPI 0.7.0（2026-09-04 发布），MIT，
   Python>=3.10，`uvx duckduckgo-mcp-server` 即可运行；工具为 `search`、`fetch_content`、
   `expand_link`，支持 `DDG_REGION`（示例 `cn-zh`）、`DDG_SAFE_SEARCH`、代理 CA。
   来源：https://pypi.org/project/duckduckgo-mcp-server/ （2026-11-19）
2.【事实】该 server 自带限流与反爬说明：搜索默认 30 RPM、抓取 20 RPM，429 遵守
   `Retry-After`（≤30s）重试一次；文档明确警告 DuckDuckGo 会按 TLS 指纹拦截 httpx，
   可能返回空的 HTTP 202 页面（表现为「无结果」），可切 curl 后端（Chrome 131 指纹模拟）。
   来源：https://pypi.org/pypi/duckduckgo-mcp-server/json （2026-11-19）
3.【事实】该仓库维护活跃：1,584★、195 fork、8 open issues、最后 push 2026-09-04、
   未归档、MIT。来源：https://api.github.com/repos/nickclyde/duckduckgo-mcp-server （2026-11-19）
4.【事实】`mcp-searxng`（npm 2.11.0，MIT，Node>=22）为 SearXNG 的 MCP 封装，
   需提供 `SEARXNG_URL`（由测试脚本推断），`npx mcp-searxng` 本地 stdio 运行。
   来源：https://registry.npmjs.org/mcp-searxng/latest （2026-11-19）
5.【事实】SearXNG JSON API 需实例在 settings.yml 显式启用 `format: json`；官方文档称
   「many public instances have these formats disabled」，禁用时返回 403。
   来源：https://docs.searxng.org/dev/search_api.html （2026-11-19）
6.【事实】官方 `mcp-server-fetch`（PyPI 2026.11.18，`uvx mcp-server-fetch`）只有 `fetch`
   一个工具，输入 URL 输出 markdown，具备内网地址拦截、robots.txt、5MiB 上限；无搜索能力。
   来源：https://pypi.org/pypi/mcp-server-fetch/json （2026-11-19）
7.【事实】Brave 官方 MCP 包 `@modelcontextprotocol/server-brave-search` 0.6.2 已在 npm
   标记「Package no longer supported」（弃用），工具 `brave_web_search`/`brave_local_search`，
   需 `BRAVE_API_KEY`；其 README 称免费档 2,000 queries/月。
   来源：https://registry.npmjs.org/@modelcontextprotocol/server-brave-search （2026-11-19）
8.【事实】Tavily 免费档 1,000 credits/月、明确「No credit card required」，Basic Search
   1 credit/次；`tavily-mcp` npm 0.2.22、MIT。
   来源：https://docs.tavily.com/documentation/api-credits ，
   https://registry.npmjs.org/tavily-mcp/latest （2026-11-19）
9.【事实】Exa 新用户 $10 credits（约 2,500 次 Lite 搜索）、每月 1 日重置、无需付款方式；
   提供远程 MCP `https://mcp.exa.ai/mcp`；Lite/Instant $4/1k 次。
   来源：https://exa.ai/pricing （2026-11-19）
10.【事实】博查（Bocha）Web Search API 为国内中文搜索，宣称「关键字+向量混合 + 语义
    reranker」，端点 `https://api.bochaai.com/v1/web-search`；落地页未披露免费额度、
    价格与注册门槛，也未提 MCP。
    来源：https://open.bochaai.com/ （2026-11-19）
11.【探测事实】本机沙箱内 `curl` 访问 `html.duckduckgo.com`、`lite.duckduckgo.com`、
    多个公共 SearXNG 实例与 Wikipedia 均为 timeout/reset；`WebFetch` 访问 `searx.be`
    JSON 端点亦超时。仅证明本沙箱出网受限，不能推断这些端点不可用。
12.【事实】npm 上另有 `open-websearch`（2.2.0，无 repository 字段）与
    `open-websearch-mcp`（0.2.1，Apache-2.0）；前者来源与维护度无法从元数据确认。
    来源：https://registry.npmjs.org/-/v1/search?text=open-websearch （2026-11-19）

## 4. 可选方案对比

### A. 免注册 / 免密钥（首选层）

| 候选 | 来源/包 | 鉴权 | 免费额度 | 中文 | 传输 | 维护度 | 主要风险 |
|---|---|---|---|---|---|---|---|
| A1 DDG search | `duckduckgo-mcp-server` PyPI 0.7.0 | 无 | 无官方配额（自带 30 RPM 限流） | 中：`cn-zh` 区域，未见实测 | stdio（uvx）；可选 SSE/HTTP | 高：1.6k★，2026-09 活跃 | 抓取非官方端点；TLS 指纹拦截、202 空结果；ToS 未证实 |
| A2 SearXNG | `mcp-searxng` 2.11.0 + 实例 | 无（自建）/实例策略 | 取决于实例/自建 | 可配百度等引擎，取决于实例 | stdio（npx，Node>=22）→ 实例 HTTP | 中：npm 2.11.0，MIT | 公共实例常禁 JSON→403；自建多一个服务且仍抓取上游 |
| A3 fetch | `mcp-server-fetch` 2026.11.18 | 无 | 不适用 | 不适用 | stdio/HTTP | 高：官方 | 只有 URL→正文，无 query→结果，**不算搜索** |
| A4 open-websearch | npm `open-websearch` 2.2.0 | 无 | 未知 | 未知 | 本地 | 低：无 repo 元数据 | 供应链/维护来源不明，排除 |

### B. 免费注册档（仅备选）

| 候选 | 来源/包 | 鉴权 | 免费额度 | 中文 | 传输 | 维护度 | 主要风险 |
|---|---|---|---|---|---|---|---|
| B1 Tavily | npm `tavily-mcp` 0.2.22 | API key | 1,000 credits/月，免信用卡 | 中/弱（英文向，未实测） | 本地 stdio（npx） | 高 | 需注册；1k 次/月对演示够、对长期偏紧 |
| B2 Brave | npm `server-brave-search` 0.6.2 | `BRAVE_API_KEY` | README 称 2,000 次/月 | 中 | 本地 stdio | 低：包已弃用 | 官方客户端停更；是否需信用卡未证实 |
| B3 Exa | 远程 `mcp.exa.ai/mcp` | API key | $10/月（≈2,500 Lite 次），免付款方式 | 弱（英文向） | 远程 HTTP（需出网） | 高 | 需注册；中文质量未证；远程依赖外网 |
| B4 博查 | REST，无官方 MCP | 注册（门槛未证实） | 未披露 | 强（宣称中文优化） | HTTP，需自建 MCP 适配 | 未知 | 价格/实名/额度均未证实；接入成本高 |

### C. 付费兜底（不展开）

Serper、SerpAPI、Google Programmable Search、Bing Web Search 等按千次计费（通常 $1–$15/1k），
均需注册与付费；仅在前两层都不可行时考虑。

## 5. 结论与建议

【建议】主选 **A1 `duckduckgo-mcp-server`**：
- 唯一同时满足「零注册、零密钥、Python/uvx（与项目 uv 工具链一致）、含 search+fetch、
  维护活跃」的候选；stdio 由应用拉起子进程，无需公网入站，仅需运行期出站 HTTPS。
- 风险可控方式：沿用其 `DDG_SEARCH_RPM`（降为 10–15）、开启缓存、失败降级为
  「检索不可用」而非报错；中文用 `DDG_REGION=cn-zh` 起步，质量由 W6 实测再定。
- 该 server 无需新增 `.env` 密钥；如需代理/区域仅加非敏感键（如 `DDG_REGION`），
  与「密钥永不入库」纪律完全契合。

【建议】备胎顺序：
1. **A2 自建 SearXNG + `mcp-searxng`**：仍零密钥，且可配中文引擎；代价是 W7 compose
   多一个容器、需自行承担实例运维与上游抓取风险。公共实例因 JSON 常禁用，不作依赖。
2. **B1 Tavily 免费档**：仅当用户接受一次注册时启用；1,000 credits/月够演示，
   key 放 `.env`（`TAVILY_API_KEY` 形态，最终键名由规划定）。
3. Brave 因官方 MCP 包已弃用，降为不推荐；Exa 远程 MCP 可作英文场景试验；
   博查在注册门槛与价格取证前不进入方案。

【建议】`mcp-server-fetch` 不能替代搜索（无 query 接口），但可作为「给定 URL 抓正文」
的补充工具；A1 已内置 `fetch_content`，故 #20 无需再加。

【建议】排除：open-websearch（来源不明）、Google/Bing 抓取型 server（ToS 与封禁风险更高）、
纯 Wikipedia/百科 API（非通用 web search）。

## 6. 疑点与人工协助

【疑点】
- DuckDuckGo 服务条款是否允许此类自动化抓取（本次 terms 页不可达）。
- DDG 的 202 空结果在实际网络下的触发频率、中文结果质量，需真机实测。
- Brave 免费档是否强制信用卡；博查的实名/免费额度/单价。
- 公共 SearXNG 实例 JSON 可用性未能在本沙箱探测（出网受限），需本机复测。

| 人工项 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| DDG 真机连通与中文质量 | 本沙箱出网超时，无法发真实查询 | 本机已装 uv 的终端 | `uvx duckduckgo-mcp-server` 后用 MCP inspector 调 `search`，查询 1 个中文问题 | 返回 ≥3 条相关结果且无 202 空页 | 10 分钟 |
| 公共 SearXNG 可用性 | 同上，curl/WebFetch 均超时 | 本机浏览器 | 打开 1 个公共实例，访问 `/search?q=test&format=json` | 返回 JSON 而非 403/验证码 | 3 分钟 |
| Brave/博查注册门槛 | 需账号与实名信息，AI 不应代注册 | 各自控制台 | 查看注册页是否要求信用卡/实名，记录免费额度 | 以页面明文为准 | 5 分钟 |
