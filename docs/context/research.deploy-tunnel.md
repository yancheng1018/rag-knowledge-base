# research.deploy-tunnel

> 子题：deploy-tunnel（组级大纲 research.deploy-rollout §3）
> 研究问题：cloudflared Tunnel 在本机（Windows 10，无公网 IP/域名/服务器）的落地形态、Windows 常驻方式、公网暴露面与认证可行性。
> 取证日期：2026-11-25（本机时间；日志内 UTC 时间 2026-11-24T18:3xZ 为同一时段）。外部文档抓取日期同。
> 边界：未注册 Cloudflare 账号、未购买域名、未安装系统服务；cloudflared 仅落项目外临时目录（`%TEMP%\cf-probe-*`，已销毁）；Quick Tunnel 前台运行；仓库/代码/配置未改（研究结束 `git status` 仅多出研究文档）。

## 1. 问题定义

在「无公网 IP / 无域名 / 无服务器、零成本优先、电脑需开机」约束下，判断 cloudflared Tunnel 能否作为本机服务（uvicorn:8000 + Qdrant:6333 + 本地 LLM/embedding）的公网入口，明确其落地形态（Quick/Named）、Windows 常驻方式、可暴露面与可用的认证/防护，以及「可用/不可用」的可复现判定。

## 2. 本机现状

| 项 | 探测命令 | 结果（2026-11-25） |
|---|---|---|
| cloudflared 在 PATH | `where cloudflared` | 未找到（exit 1，中文提示「用提供的模式无法找到文件」） |
| 常见安装位置 | `ls` 于 `C:\Program Files\cloudflared`、`Program Files (x86)\cloudflared`、`%LOCALAPPDATA%\Programs\cloudflared`、`~/.cloudflared`、`%LOCALAPPDATA%\Microsoft\WinGet\Packages` | 均不存在 |
| winget | `winget list --name cloudflared`（Git Bash）；`cmd /c winget ...` | 两处均「不是内部或外部命令」 |
| Windows 服务 | `sc query cloudflared` | `EnumQueryServicesStatus:OpenService 失败 1060: 指定的服务未安装` |
| 计划任务 | `schtasks /query /fo csv /nh` + grep `cloud|tunnel|uvicorn|qdrant` | 无匹配任务（仅系统自带 CloudExperienceHost/CloudRestore） |
| 代理 | `env | grep -i proxy`；`netstat` | shell 无 `HTTP(S)_PROXY` 变量；`127.0.0.1:7890` LISTENING（PID 26252） |
| 外网可达性 | `curl`（直连 / `-x http://127.0.0.1:7890`） | github.com 直连 `000 / 10.0s`（超时）；经代理 `200 / 0.84s`；www.cloudflare.com `200 / 2.29s` |
| 端口（探测前） | `netstat`、`curl` | 8000/6333/6334 无监听；Ollama `127.0.0.1:11434` 返回 `000`（未运行） |
| 提权状态 | `cmd /c "net session"` | 「发生系统错误 5。拒绝访问。」→ 当前会话非管理员；Quick Tunnel 前台运行成功 |
| 原生依赖 | `ls tools/qdrant`、`.venv/Scripts/python.exe -V` | `qdrant.exe` 92,358,656 B 在位；Python 3.12.14 |
| 启动形态 | `scripts/start_qdrant.py:38-54`（DETACHED_PROCESS 分离启动，日志丢弃 DEVNULL）、`:66`（`--url http://localhost:6333` 默认）；`src/app/main.py:24`（`/` 挂载 StaticFiles html=True）；契约 7 路由见 `docs/context/api-contract.md:6-21` | 说明：起点是「单机进程 + 本地端口」，Tunnel 只需把 8000 映射出去 |

> 能力断言口径：以上为「PATH 与常见位置未找到 cloudflared」的探测事实，未做全盘搜索（`docs/context/dev-environment.md:101-104` 记录过 `where /R` 卡死 120s+ 的坑）。

## 3. 关键发现

### F1. 下载源、版本与校验：GitHub 直连不通，经本机代理可取；SHA256 与 Authenticode 均可核验（T1）

- 官方下载页只给 GitHub 链接：`https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe`（Cloudflare docs「Downloads」，抓取 2026-11-25；页内不含校验说明）。
- `GET https://api.github.com/repos/cloudflare/cloudflared/releases/latest`（经 7890 代理，200/0.96s）：`tag_name=2026.11.2`，`published_at=2026-11-23T13:10:20Z`；资产 `cloudflared-windows-amd64.exe` size 55,470,800B，`digest=sha256:555b46c85582461d189cac30d14ad05480d612613801be9f110b8ce08c5b2113`（GitHub 自带 digest 字段）。
- 实下载（经代理）`200，55,470,800B，6.85s，约 8.1MB/s`；`sha256sum cloudflared.exe` 与 digest 完全一致。
- `Get-AuthenticodeSignature`：`Status=Valid`，签名者 `CN="Cloudflare, Inc."`，签发 `DigiCert Trusted G4 Code Signing RSA4096 SHA384 2021 CA1`，有效期至 2027-06-26。
- `cloudflared --version` → `cloudflared version 2026.11.2 (built 2026-11-23T03:41 UTC)`。
- 直连 GitHub 在本机 10s 超时（F 见 §2），因此「下载」这一步需代理；「运行 Tunnel」不需要（见 F10）。

### F2. Quick Tunnel 可零账号建立，URL 为随机 `*.trycloudflare.com`，进程停即失效（T2）

- 命令：`cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate`；5 秒内日志出现 `https://resource-but-zoning-shipment.trycloudflare.com`；第二次启动得到不同域名 `https://essay-helping-underwear-things.trycloudflare.com`（实测 2026-11-25）。
- 启动自检全 PASS：UDP/TCP 到 `region1/2.v2.argotunnel.com:7844`、`api.cloudflare.com:443` 可达，`Initial protocol quic`，metrics 默认监听 `127.0.0.1:20241`。
- 官方文档（TryCloudflare 页，抓取 2026-11-25）：「You do not need a Cloudflare account or domain」「The hostname changes each time you create a Quick Tunnel」「The URL stops working when you stop the cloudflared process」「Quick Tunnels have no uptime guarantee」「Quick Tunnels are for testing and development」。
- 实测停进程后：同一 URL 先 `502`，随后稳定 `530`，页面正文 `Error 1033 … The host … is configured as a Cloudflare Tunnel, and Cloudflare is currently unable to resolve it.` → 与 F10 判定一致。

### F3. 端到端可用：GET 类请求全部打通，5 并发时延稳定（T2/T4 基线）

通过公网 URL 实测（2026-11-25，应用连临时 Qdrant、Ollama 未启动）：

| 请求 | 结果 |
|---|---|
| `GET /health` | `200`，`{"status":"ok"}`，1.47s |
| `GET /`（静态页） | `200`，text/html 8709B，1.83s |
| `GET /api/documents` | `200`，`{"items":[]}`，1.08s |
| `POST /api/search`（`{"query":"test"}`） | origin 返回 `502`；经 CF 显示 `502 Bad Gateway` 页（`Retry-After: 60`） |
| `GET /nonexistent-xyz` | origin `404`（22B），透传 |
| 5 个并发 `GET /api/documents` | 全部 `200`，0.91–0.95s |

- 响应头（经 Tunnel）：`server: cloudflare`、`cf-ray: …-LAX`、`cf-cache-status: DYNAMIC`、`transfer-encoding: chunked`；另见 `x-robots-tag: none`（本地直连无此头，来源未查明）。
- `POST /api/search` 的 502 是应用语义（本地直连 body：`{"detail":"embedding 服务调用失败"}`，Ollama 未启动所致），不是 Tunnel 故障；但 **Cloudflare 会把 origin 的 5xx 替换成自家错误页**，公网侧看不到应用 JSON 错误体。

### F4. 公网暴露面：`/docs`、`/openapi.json` 与全部静态页无鉴权直出；upload/delete 同域可达（T4）

- 经 Tunnel 实测：`GET /docs` → `200`（Swagger UI）；`GET /openapi.json` → `200`、7091B。二者由 FastAPI 默认开启，且 `src/app/main.py:24` 把 `/` 整体挂为静态目录，`documents.html`/`index.html` 同域可达。
- 契约面 7 条路由（`docs/context/api-contract.md:6-21`）含 `POST /api/documents`、`DELETE /api/documents/{doc_id}`：任何人拿到 URL 即可在 Swagger UI 里直接调用（未实测写操作，仅据 `/docs` 可达推定；研究阶段不做破坏性请求）。
- origin 侧看到的客户端 IP 是真实公网 IP（uvicorn access log 记录 `120.231.113.193`，而非 127.0.0.1），说明 cloudflared 转发真实来源 IP（经 `X-Forwarded-For`，uvicorn 默认信任 127.0.0.1 的转发头）。Cloudflare 文档：`CF-Connecting-IP` 携带客户端 IP；若请求已带 `X-Forwarded-For`，Cloudflare 是 **追加** 而非替换（http-headers 页，抓取 2026-11-25）→ 应用层不应把 `X-Forwarded-For` 首段当作可信来源。
- 无认证时风险：URL 可被爬虫/扫描到即等于公开一个能消耗本地 CPU/LLM 的写接口；`/api/answers` 单次调用会跑 embedding+rerank+LLM。

### F5. Quick Tunnel 不支持 SSE 流式（文档 + 实测一致）（T2）

- 官方文档（TryCloudflare 页，抓取 2026-11-25）：「Quick Tunnels do not support Server-Sent Events (SSE)」。
- 实测对照（自建 `text/event-stream` 服务，每秒 1 条共 6 条）：直连 `127.0.0.1:8001` 逐秒到达（0.00/1.01/2.01/3.01/4.01/5.01s）；经 Quick Tunnel 头部 0.85s 返回，但 **6 条事件全部在 6.85s 一次性到达**（缓冲到响应结束）。
- 现状影响：当前 `/api/answers` 非流式，今天不受影响；若 #23 之后引入流式输出，Quick Tunnel 下会退化为「一次性返回」。Named Tunnel 未在无账号条件下实测。

### F6. 公网侧硬超时约 125s：140s origin 响应在 126.03s 收到 524（T2/T5）

- 实测（自建 `/slow?secs=140`，经 Quick Tunnel）：`http=524 t=126.03s size=7927`（Cloudflare 错误页）。
- 文档（Error 524 页，抓取 2026-11-25）：默认 125 秒 Proxy Read Timeout；另有 30s Proxy Write Timeout 且「cannot be adjusted」；仅 Enterprise 可调大。
- 对本项目的含义：`GENERATION_TIMEOUT_SECONDS=60` 的普通 RAG 在限内；但 agent 模式（多轮 LLM + 工具调用，单步 60s 上限）叠加起来可能越过 125s → 公网侧 524，且 CF 错误页会掩盖应用错误。

### F7. 单 Quick Tunnel 200 并发请求上限，超出返回 429（文档，未压测）

- 官方文档（TryCloudflare 页，抓取 2026-11-25）：「Each Quick Tunnel supports up to 200 in-flight requests. Additional requests return a 429 response.」；带宽未给数值。
- 实测仅 5 并发（0.91–0.95s），未逼近上限。

### F8. Windows 常驻：原生服务只适用于 Named Tunnel；Quick Tunnel 只能前台/计划任务（T3）

- CLI 帮助（本机 `cloudflared service install --help`）：`USAGE: cloudflared service install [command options] [TOKEN]`；「A token may optionally be provided…configured to use it via the --token-file argument. If no token is provided, cloudflared will run without the --token-file argument, causing it to look for credentials in a configuration file upon startup.」→ **服务形态无 `--url` 入口，装不了 Quick Tunnel**（据帮助文本推断）。
- 官方 Windows service 文档（抓取 2026-11-25）：「Open CMD as an administrator」；`cloudflared.exe service install`；二进制置于 `C:\Cloudflared\bin`；服务名 `cloudflared`，注册表 `HKLM\SYSTEM\CurrentControlSet\Services\Cloudflared`；`sc start cloudflared` 启停；配置文件 `C:\Windows\System32\config\systemprofile\.cloudflared\config.yml`（最小键 `tunnel` + `credentials-file`）；日志示例 `C:\Cloudflared\cloudflared.log`；要求先 `cloudflared login` + `tunnel create`（账号/域名路径）。
- 计划任务（Microsoft schtasks 文档，抓取 2026-11-25）：`/sc onlogon`（任一用户登录时，任意用户均可被触发）、`/sc onstart`（开机）、`/rl HIGHEST`、`/ru SYSTEM`；文档明确「Only Administrators can schedule tasks」。→ 研究阶段未创建，仅取证。
- 前台：本机非管理员会话直接运行成功，无需 UAC。
- NSSM/WinSW：**不需要**用于 Named Tunnel（有原生服务）；Quick Tunnel 若要「崩溃自动拉起/开机自启」，只能靠计划任务（含 `/ri` 重复）或外部包装器，属实施阶段取舍。
- 启动编排建议（依据 `scripts/start_qdrant.py:38-54` 的分离进程模型）：Qdrant 已在后台常驻且不依赖 Tunnel；uvicorn 与 cloudflared 可并列为同一计划任务里的两条命令；Tunnel URL 只能从 cloudflared 的 stderr 抓取（正则 `https://[a-z0-9-]+\.trycloudflare\.com`），服务日志需显式重定向；重启即换 URL。

### F9. 无账号下的认证能力：只有 Quick Tunnel 的 `--allowed-mail`（浏览器 OTP）；Access/WAF/限速需要「域名入区 + 账号」

- `--allowed-mail`（TryCloudflare 文档，抓取 2026-11-25）：`cloudflared tunnel --url http://localhost:8080 --allowed-mail alice@example.com`，可重复或用逗号/`*@example.com`；访客输邮箱收一次性 PIN，「不需要 Cloudflare 账号」；但「requires an interactive browser session. It does not support non-interactive clients.」；改名单必须重启（换新 URL）。
- 因此：开 `--allowed-mail` 时浏览器可访问，API/脚本客户端不可用（对「只读可查询 demo」意味着只能人肉浏览，不能给评审脚本调用）。
- Named Tunnel 的前置（官方 create-remote-tunnel 文档，抓取 2026-11-25）：「Before you publish an application through your tunnel, you must add a website to Cloudflare」→ 需要自有域名并入区（即注册账号 + 拥有域名）；且公网应用默认全网可达，「restricting users requires an Access application」。
- Zero Trust 免费额度：官方 SASE/Zero Trust 定价页（抓取 2026-11-25）Free `50 users`、`$0`；付费 `$7/user/month`。Access 可用于 Named Tunnel 的应用鉴权（文档未在同一页给全 IdP 清单）。
- 限速：Cloudflare Rate Limiting 文档（抓取 2026-11-25）Free 计划 `1` 条规则、表达式仅 Path/Verified Bot、计数周期与缓解时长 `10 s` → 仅对入区域名生效，**Quick Tunnel 下不可用**。
- 结论：Quick Tunnel + 无账号 ⇒ 可用的防护只有「应用自身只读/认证」+ 可选 `--allowed-mail`；WAF/限速/Access 全部不可得。

### F10. 失败模式与判定：tunnel 断=530/1033，origin 断=502，代理环境变量不影响 Tunnel 传输（T5）

- tunnel 进程被杀：URL 先 `502`（过渡），随后 `530`，正文 `Error 1033`（实测 2026-11-25；Error 1033 文档：Cloudflare 找不到健康的 cloudflared 实例；Error 530 文档：无法解析 origin 主机名，正文带 1XXX 码）。
- origin 停：`502`，CF 错误页；同时 cloudflared 日志 `ERR error="Unable to reach the origin service…dial tcp 127.0.0.1:8000: connectex: … actively refused it."` → 日志可区分「tunnel 断」与「后端断」。
- 代理冲突：`HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9`（死端口）下仍 `created@4s`、`Initial protocol quic` → **cloudflared 的 tunnel 传输不走 HTTP(S)_PROXY**，代理变量不会掐断隧道；反过来，下载阶段需要代理（F1）。
- 传输协议：默认 QUIC（UDP 7844）；启动 precheck 同时显示 TCP 7844 HTTP/2 PASS，UDP 被封时可用 `--protocol http2`（CLI 支持；本机未构造封锁场景验证回退）。
- 替代下载源：官方 Downloads 页仅指向 GitHub releases，未找到官方非 GitHub 镜像；本机可行路径就是「经 127.0.0.1:7890 代理从 GitHub 取」（实测 8.1MB/s）。Cloudflare 不可达场景未出现（cloudflare.com 直连 200）。
- 「Tunnel 可用」可复现判定（研究实测序列，可直接复用）：
  1. `where cloudflared` 与 `cloudflared --version`（确认 2026.11.2）；
  2. `cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate > cf.log 2>&1 &`；
  3. 轮询 `cf.log` 取 `https://[a-z0-9-]+\.trycloudflare\.com`，并确认出现 `Initial protocol` 与 `Registered tunnel connection`（或 precheck SUMMARY healthy）；
  4. `curl -sS -m 15 <URL>/health` 必须得到 `{"status":"ok"}`（HTTP 200）；
  5. 失败分流：`530+1033` → tunnel/进程问题；`502` → origin 未起或 5xx；`524` → origin 超过 125s。

### F11. URL 的时效性与「电脑开机」取舍可复核，但 URL 无法固定（T2）

- 两次启动域名不同（F2）；进程停止即失效（F2/F10）；文档明确无 uptime 保证、面向测试。→ 与 `docs/context/roadmap.md:94-95`「URL 临时/电脑需开机」的已确认取舍一致；若要在公网侧提供固定入口，必须走 Named Tunnel（需域名）。
- 无账号时没有「保留 URL」手段（文档未提供任何 quick tunnel 固定域名选项）。

### F12. Quick Tunnel 响应经 Cloudflare 改写/包装，应用错误契约公网侧不可见（T4/T5，横切）

- 5xx 被替换为 CF 错误页（F3 的 502、F6 的 524、F10 的 1033），`Retry-After` 等头也由 CF 添加；2xx/4xx 正常透传（`/nonexistent-xyz` 404 原样 22B）。
- 对本项目：契约测试与本地冒烟仍以直连为准；公网冒烟要按「状态码 + 关键 2xx body」判定，不能断言 5xx body 的 detail 字段。

## 4. 方案对比

### 4.1 Quick Tunnel vs Named Tunnel（无账号/无域名约束下）

| 维度 | Quick Tunnel | Named Tunnel |
|---|---|---|
| 账号/域名 | 不需要 | 需要 Cloudflare 账号 + 域名入区（官方前置原文） |
| URL | 随机 `*.trycloudflare.com`，每次变 | 固定子域（自定义域名） |
| 存活 | 进程停即失效，无 uptime 保证 | 可常驻（服务/计划任务） |
| 并发 | 200 in-flight，超出 429 | 文档未给同款上限（未测） |
| SSE | 不支持（文档+实测缓冲） | 未测（无账号无法验） |
| 超时 | 125s Proxy Read Timeout（实测 524@126s） | 同属 CF 代理，推测同限（未测） |
| 认证 | 仅 `--allowed-mail`（浏览器 OTP；非交互客户端不可用） | Access（免费 50 用户）、WAF、限速（Free 1 条/10s） |
| 常驻 | 前台 / 计划任务（服务装不了） | `cloudflared service install [TOKEN]`（管理员） |
| 成本 | 0 | 0（服务）+ 域名年费（未采购，价格未取证） |
| 本机结论 | **可行且已实测** | 受「不注册/不买域名」硬约束阻塞 |

### 4.2 前台 vs Windows 服务 vs 计划任务（Quick Tunnel 语境）

| 方式 | 可行性 | 管理员 | 自启/恢复 | 日志与 URL 捕获 |
|---|---|---|---|---|
| 前台 | 实测可行 | 否 | 无（窗口关即断） | stderr 实时可见；重定向到文件后正则抓 URL |
| 计划任务 `/sc onlogon` | 文档可行（未创建） | 创建需管理员 | 登录即起；崩溃后需 `/ri` 重复或人工 | 需在 `/tr` 里重定向 `> log 2>&1` 后解析 |
| 计划任务 `/sc onstart` | 文档可行（未创建） | 需管理员/系统权限 | 开机即起，不依赖登录 | 同上；需 `/ru SYSTEM` 时注意路径与权限 |
| `cloudflared service install` | **不适用**（仅 token/config → Named） | 需管理员 | 服务自恢复 | 服务日志走 config `logfile` |

## 5. 结论与建议

**结论：cloudflared Quick Tunnel 在本机可行**（2026-11-25 实测全链路：下载→校验→建隧道→公网 200→停进程 1033），满足「零成本、免账号、免域名、免管理员」；但它带来四个必须接受的硬限制：

1. **URL 每次变、进程停即失效、无 uptime 保证**（与 roadmap 已确认的取舍一致，需复核）；
2. **125s 公网硬超时**：普通 RAG（60s）OK，agent 模式有 524 风险；
3. **SSE 不可用**：当前非流式答案不受影响，引入流式即退化；
4. **Quick Tunnel 下无 Access/WAF/限速**：防护只能落在应用层（只读端点 + 可选 `--allowed-mail` 浏览器 OTP）；`/docs`、`/openapi.json`、静态页默认全网可达。

**建议（供 #23 裁决，不代替选型）**：
- 主路线按 Quick Tunnel 评估：前台/计划任务启动 `cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate`，cloudflared 与 uvicorn 并列编排；Qdrant 继续由 `scripts/start_qdrant.py` 后台常驻（`scripts/start_qdrant.py:38-54`）。
- 公网暴露面收口：公开实例仅暴露只读面（子题 2 的 403 + 前端隐藏），并考虑在应用层关闭 `/docs`/`/openapi.json`（属代码/契约变更，须先改规格，不在本研究范围）；若启用 `--allowed-mail`，需接受「非交互客户端不可用」。
- 演示前置：上传/删除/答案生成在本机预热（Ollama 冷加载 >60s，`docs/context/dev-environment.md:106-108`），避免公网首请求即 524。
- 引入流式输出前，先确认 Tunnel 形态（Quick 不支持；Named 未验证）；agent 模式冒烟要预留 125s 上限。
- 判定脚本见 F10 五步，可直接进 #23 冒烟清单。

**风险**：
- 公开只读实例仍可被滥用「检索 + LLM 生成」（CPU/GPU 消耗），Quick 下无 CF 侧限速 → 需应用层限速或认证（超本研究范围，交 #23）。
- 5xx 被 CF 错误页替换，公网侧看不到应用错误契约；排障必须同时看 cloudflared 日志与 uvicorn 日志。
- 官网文档称 Quick Tunnel 不支持 SSE，与实测「缓冲到结束」一致，但官方未解释缓冲粒度；同样未压测 429/带宽。
- Named Tunnel 路线完全不可在本研究约束下验证（需账号/域名）。

## 6. 疑点与人工协助

> 用户级 #11/#12：仅列 AI 无法自动完成、需用户决定或授权的项；五要素（AI 为何做不了 / 现场 / 步骤 / 判定 / 耗时）。

| # | 事项 | AI 为何做不了 | 现场（入口） | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|---|
| H1 | 是否已有 Cloudflare 账号/域名；无则是否购买 | 需登录/注册/支付/实名 | Cloudflare 控制台 / 域名注册商 | 登录后看 Zones 是否有可用域名 | 「有」→ Named Tunnel 可行，可另开验证；「无」→ 仅 Quick Tunnel，接受 F2/F11 限制 | ≤5 分钟 |
| H2 | 管理员权限（服务安装/开机任务） | 研究阶段不执行系统变更 | 本机管理员终端 | 决定是否授权服务安装或 `/sc onstart` 任务 | 授权 → 实施阶段执行；拒绝 → 固定用登录触发任务或前台 | ≤5 分钟 |
| H3 | Quick Tunnel「URL 变化 + 电脑开机」接受度复核 | 属取舍拍板 | — | 确认 roadmap:94-95 的倾向仍成立 | 接受 → Quick 路线可定；不接受 → 转 Named/VPS（子题 3） | ≤2 分钟 |
| H4 | 公开实例认证是否启用、采用哪层（`--allowed-mail` / 应用层 token / 仅只读） | 属 #23 规格裁决 | 子题 2 §I3 可行性 | 看过 I3 与本文件 F9 后拍板 | 拍板结果写入 #23 规格 | ≤5 分钟 |

> 其余 T1–T5 均已实测/文档取证完成，无需人工。

## 7. 附录：实测命令与原始输出摘要

**A. 下载与校验**（临时目录，已删除）

```text
curl -sL -m 300 -x http://127.0.0.1:7890 -o cloudflared.exe \
  https://github.com/cloudflare/cloudflared/releases/download/2026.11.2/cloudflared-windows-amd64.exe
download:200 size=55470800 speed=8100979B/s time=6.847s
555b46c85582461d189cac30d14ad05480d612613801be9f110b8ce08c5b2113 *cloudflared.exe   # == digest
Status : Valid ; CN="Cloudflare, Inc." ; DigiCert Trusted G4 ... ; Not After 2027/6/26
cloudflared version 2026.11.2 (built 2026-11-23T03:41 UTC)
```

**B. Quick Tunnel 启动（节选）**

```text
cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate
INF Requesting new quick Tunnel on trycloudflare.com...
INF | https://resource-but-zoning-shipment.trycloudflare.com |
INF Initial protocol quic
INF Starting metrics server on 127.0.0.1:20241/metrics
precheck: UDP Connectivity PASS / TCP Connectivity PASS / Cloudflare API PASS
```

**C. 公网请求摘要**

```text
GET  /health          200  1.47s  {"status":"ok"}
GET  /                200  1.83s  text/html 8709B
GET  /api/documents   200  1.08s  {"items":[]}
GET  /docs            200  (Swagger UI)
GET  /openapi.json    200  7091B
POST /api/search      502  (origin 本地: {"detail":"embedding 服务调用失败"}; CF 错误页 Retry-After: 60)
GET  /nonexistent-xyz 404  22B
5x GET /api/documents 200  0.91–0.95s（并发）
响应头示例: server: cloudflare / cf-ray: …-LAX / cf-cache-status: DYNAMIC / x-robots-tag: none
uvicorn access log 客户端 IP: 120.231.113.193（真实公网 IP）
```

**D. SSE 对照**

```text
直连 127.0.0.1:8001 : 0.00 / 1.01 / 2.01 / 3.01 / 4.01 / 5.01s（逐秒）
经 Quick Tunnel     : headers 0.85s，6 条事件全部在 6.85s 到达
```

**E. 超时与故障**

```text
/slow?secs=140 经 Tunnel: http=524 t=126.03s size=7927
kill cloudflared → 502（过渡）→ 530，正文 Error 1033
kill uvicorn     → 502；cloudflared: ERR Unable to reach the origin service ... actively refused it
HTTPS_PROXY=127.0.0.1:9 HTTP_PROXY=127.0.0.1:9 → 仍 created@4s, Initial protocol quic
```

**F. 引用来源（抓取 2026-11-25）**

- Cloudflare TryCloudflare（Quick Tunnels）：https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/
- cloudflared Downloads：https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/
- Windows service：https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/configure-tunnels/local-management/as-a-service/windows/
- Create remote tunnel（Named 前置）：https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/get-started/create-remote-tunnel/
- Error 1033：https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-1xxx-errors/error-1033/
- Error 524：https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-524/
- Error 530：https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-5xx-errors/error-530/
- HTTP headers（CF-Connecting-IP / X-Forwarded-For）：https://developers.cloudflare.com/fundamentals/reference/http-headers/
- Rate limiting rules（计划可用性）：https://developers.cloudflare.com/waf/rate-limiting-rules/
- Zero Trust/SASE 定价（Free 50 users）：https://www.cloudflare.com/plans/sase-zero-trust/
- GitHub release API：https://api.github.com/repos/cloudflare/cloudflared/releases/latest
- schtasks create（Microsoft Learn，2023-10-10，updated 2025-10-22）：https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/schtasks-create
