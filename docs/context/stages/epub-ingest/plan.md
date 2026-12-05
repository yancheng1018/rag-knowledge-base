# epub-ingest · plan

plan_session:sess_f730143a-f6de-4a8b-8181-453807be1cea

## 目标
#14 epub 格式支持：上传 .epub 时按 zip→META-INF/container.xml→OPF manifest/spine 顺序抽取 XHTML 正文，保留章节标题供结构感知分块；415/400 错误契约同步；依赖=标准库（本地公版样本已取证，不引入新依赖）。

## 范围
- parsing：`parse_epub`（zip 内存读取、不解压落盘）+ `EpubParseError` + `SUPPORTED_EXTENSIONS` 增 `.epub`
- 端点：`documents.py` 415 文案含 epub；`EpubParseError`→400「EPUB 解析失败」；空文本仍走既有 422
- 前端：`static/documents.html` 上传 `accept` 增 `.epub`
- 文档：api-contract（400 行 + 415 文案）、core-modules（parsing 节）、project-spec（定位格式清单）
- 测试：conftest 合成 epub fixture（内存 BytesIO，无磁盘文件）；test_parsing 解析族；test_documents_api 上传成功/400/415；test_static_frontend accept
- 仓库护栏：`.gitignore` 增 `*.epub`（本地样本永不入库；`data/` 已忽略）
- 不做：#27 多语料分组、#13 评测、mobi/azw3、DRM、封面/元数据/目录入记录、OCR、公开页/部署/README/录屏、新配置键、旧文档重灌、解压大小/zip bomb 防护

## 不变量
- pdf/md/txt 解析与错误映射不变；`DocumentRecord` 字段与 7 路由严格不变
- 仅 `.epub` 新增分支；其他扩展名仍 415；不删路由、不放宽断言、不跳过测试
- 测试离线可复现（仅内存合成 epub），不依赖真实文件/外部服务
- 本地 epub 样本只读探针（路径运行时传入，不入档/不入仓），不复制、不改写；不读取私轨原文
- 合成 fixture 用中性占位文本，不含真实书稿/私轨片段；测试/日志/gate/report 只记计数，不记样本文件名/路径
- 契约 docs 先改后码；zip 仅内存读取；20MB 上传上限与 413 行为不变；不引入新依赖
- 取证失败或语义外问题停下上报，不静默降级、不自降断言

## 验收
- `uv run pytest -m "not integration" -q` 全绿；`uv run ruff check . && uv run ruff format --check .` 全绿
- 新用例全绿：基本解析/大小写/spine 顺序/标题切节/相对路径/GBK/损坏包/空正文/API 上传与 400/415 文案
- 本地真实 epub 取证（样本路径运行时传入、不入档）：≥120 spine 文档、≥550,000 字符、无 `mw-parser-output` CSS 文本、章节标题（h 标签/第X回行）可被结构分块切出（gate 只记计数）
- 加密/异常结构 → 400「EPUB 解析失败」，不静默输出乱文；三份 docs 同步；契约 7 路由严格等于；accept 含 `.epub`

## 默认决策表
| ID | 决策 | 理由 |
|---|---|---|
| D1 | 依赖=标准库 `zipfile`+`ElementTree`+`html.parser`；规划期已用本地公版样本取证（126 spine/约 62 万字符/无 CSS 泄漏；路径不入档），不做 ebooklib 对比；实施后 gate 复验，失败停报（引入新依赖须另行裁决） | 零新依赖；真实样本已证明可行；避免为备选做无效对比 |
| D2 | 文本语义：按 spine 顺序取 XHTML；跳过 head/style/script；块级标签换行；h1–h6→`#`~`###`；正文既有「第X回/章/卷」行原样保留；不合成/不补 `<title>`；文档间空行 | 复用 `MD_HEADING_RE`/`SECTION_HEADING_RE` 切节；「保留」而非「合成」标题，少一层启发式；规避 CSS 误计教训 |
| D3 | 新增 `EpubParseError(ValueError)` 收口 zip/container/OPF/XHTML/解码异常（含加密内容解码失败）；端点映射 400「EPUB 解析失败」；空文本仍 422 | 底层异常异构需单出口、好测试；加密/DRM 明确 400、不尝试解密、不静默乱文 |
| D4 | `.epub` 大小写不敏感；415 detail=「仅支持 pdf/md/txt/epub」；前端 `accept` 同步 | 契约与 UI 一致 |
| D5 | OPF href 相对 OPF 目录解析（`posixpath.normpath`+`unquote`）；XHTML 解码 UTF-8→GBK 级联，双败入 `EpubParseError` | 真实 epub href 相对 `OPS/`；中文 epub 可能 GBK |
| D6 | 不解析 nav/NCX、封面、元数据；不新增记录字段/配置键 | 最小增量；#27/#13 另阶段 |
| D7 | 真实文件只作探针/gate 证据；单测只用内存合成 epub | 测试离线可复现、不依赖本地样本 |
| D8 | 存量 `corpus/README.md` 的公版 epub 文件名/路径保持现状（用户 2026-12-06 裁决）；本阶段只保证新增/改动文件不新增引用 | 该文件为公开轨溯源记录、公版非私轨；避免扩范围改历史文档 |
| D9 | 2026-12-06 人工验收发现大文档上传 503：`QdrantStore.upsert_document` 单次 upsert 超过 Qdrant 请求体上限（实测 1024 维 ~2500 chunks 成功、~3500 失败，WinError 10053；解析/embedding 已通过）。用户批准热修：分批 upsert（500 点/批，`wait=True`）+ 中途失败按 `doc_id` 删除已写点后重抛；写域新增 `src/app/core/storage.py`、`tests/test_storage.py`；不改 API 契约/DocumentRecord/配置键/解析语义；修复后全量门禁 + 5000 chunks 合成 upsert 验证 | 用户 2026-12-06 批准；根因已实测复现，非 epub 解析问题 |

## 执行卡
RUN1=实施工作流（implement→check→repair→report）；真实 epub 取证作为 check 项（实现后原样运行、样本路径由编排会话传入、输出在项目外临时目录），失败停报。repair 仅机械修复，涉语义停报。启动前按 stage.json.models 绑定；项目未声明档位表则显式记录。每个 RUN 收尾在 report 记一行 `session:<id>｜total/请求｜上下文峰值`（workflow 子代理另列合计）。
| RUN | 档位 | 执行方式 | 写域 | 检查点(上下文%/轮) |
|---|---|---|---|---|
| RUN1 | low | 工作流子代理 | 项目外临时目录（取证输出）；`docs/context/{api-contract,core-modules,project-spec}.md`；`src/app/{core/parsing,api/documents}.py`；`src/app/static/documents.html`；`tests/{conftest,test_parsing,test_documents_api,test_static_frontend}.py`；`.gitignore`；`docs/context/stages/epub-ingest/{gate.json,report.md}` | 45%/10 |
| RUN2（人工验收热修，D9） | low | 工作流子代理 | 项目外临时目录（合成 upsert 探针）；`src/app/core/storage.py`；`tests/test_storage.py`；`docs/context/stages/epub-ingest/{hotfix-gate.json,hotfix.md}` | 45%/10 |

## 测试用例
| 用例 | 输入 | 预期/断言 | 文件 |
|---|---|---|---|
| 基本解析/大小写 | 合成 2 章 epub（mimetype/container/OPF/2 XHTML，含 p/style/script/实体）；另例 `A.EPUB` | 两章正文按序；标签去除；实体反转义；CSS/script 文本不出现；大写扩展名正常 | tests/test_parsing.py |
| spine 顺序 | 文件名 a/b 与 spine 顺序相反 | 输出顺序=spine 顺序 | 同上 |
| 标题切节 | body 含 h1/h3，另有一段正文行首「第二章 …」 | h1→`# `、h3→`### `；结构分块在两者处切节；不合成 title | 同上 |
| 相对路径 | OPF 在 `OEBPS/`，href=`text/ch%201.xhtml`、含 `../` | 正确读取目标条目 | 同上 |
| GBK 解码 | XHTML 为 GBK 字节 | 还原中文原文 | 同上 |
| 损坏/边界 | 合法 epub body 无文本；非 zip/缺 container/缺 OPF/spine idref 缺失 | 前者返回 `""`；后者 `EpubParseError` | 同上 |
| API 上传 | `.epub` + fake embedding/store | 201；`chunk_count>0`；embedding 调用 1 次 | tests/test_documents_api.py |
| API 400 | 非 zip `.epub` | 400 detail 含 EPUB；不调 embedding、不入库 | 同上 |
| 415/accept | `.docx`；`documents.html` | detail 含 epub；accept 含 `.epub` | tests/test_documents_api.py、tests/test_static_frontend.py |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run pytest tests/test_parsing.py tests/test_documents_api.py tests/test_static_frontend.py tests/test_chunking.py tests/test_api_contract.py -q`
- 取证（实现后原样运行、项目外输出、路径运行时传入）：只读解析本地 epub 样本，记录 spine 文档数/字符数/是否含 CSS 文本/章回切节数（不记文件名/路径）

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 本地真实 epub 解析 | 真实样本在用户本机、不得入仓/读取，AI 无法取得 | 仓库根目录 Git Bash；AI 备好单行命令（只打印计数，不打印正文/路径） | 1 运行命令并传入本地 `.epub` 路径 2 看输出计数 3 异常则贴回错误类型/信息 | 无异常、chars 量级与文件相符、css_leak=False；heading_lines≥1 为辅助（标题格式特殊时不作硬判） | ≤2min |
- 命令：`uv run python -X utf8 -c "import sys; from app.core.parsing import parse_document as p; t=p(filename=sys.argv[1], content=open(sys.argv[1],'rb').read()); print('chars',len(t),'lines',t.count(chr(10))+1); print('css_leak',any(s in t for s in ('mw-parser-output','<style','<script'))); print('heading_lines',sum(1 for l in t.splitlines() if l.lstrip().startswith('#') or (l.lstrip('# ').startswith('第') and any(c in l.lstrip('# ')[:12] for c in '回章卷'))))" "<本地样本路径>"`
