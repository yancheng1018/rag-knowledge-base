# minimal-frontend.report.md · 实施交接报告

> 规格：docs/context/minimal-frontend.spec.md；实施=工作流子代理（第 1 轮，首轮无门禁反馈）。

## 1. 状态

完成（S1-S7 全部执行；全量回归与全量 lint 由编排脚本统一跑，本报告不含其结果）。

## 2. 实际改动文件清单

| 文件 | 变化 |
|------|------|
| src/app/static/index.html | 新建，190 行（问答页，内联 CSS+JS） |
| src/app/static/documents.html | 新建，313 行（文档管理页，内联 CSS+JS） |
| src/app/main.py | +7 行（`Path`/`StaticFiles` 两 import、`STATIC_DIR` 常量、/health 后 `app.mount("/")`） |
| tests/test_static_frontend.py | 新建，29 行 |
| AGENTS.md | +1 行（仅模块索引表，core/ 行之后加 `src/app/static/`，D4 已拍板） |

docs/context/current-work.md、roadmap.md 的工作区改动为施工前已有（见会话初 git status），非本次所改。

## 3. 测试资产变化

- 新增 tests/test_static_frontend.py：规格 §6 的 4 条长期回归用例，用例名与断言点逐条照抄。
- 无调试期临时测试；JS 语法探针脚本放在系统临时目录（mktemp -d），用完已删，未进项目树。

## 4. 与规格一致性

- 照做：§3.1/§3.2 全部 id 锚点、函数签名、fetch 形态、`file` 字段名、事件委托、/documents.html 命名；§4 挂载放在 /health 之后；配置零新增。
- 小幅补充（规格没写到，未改设计）：① 文档页 showDetail/deleteDocument 遇 404 时额外隐藏 detail-panel，提示文案写进 message-box；② deleteDocument 遇非 204/404 走 renderError；③ 网络异常统一 renderError(0,"无法连接服务")（规格只对问答页写了这一条）。
- 补充：④ 规格 §3.2 的 `<thead>` 是简写，按 HTML 语义展开成 `<tr><th>`×6；⑤ index.html 定义了 escapeHtml 但没有调用点——问答页所有服务端字段一律走 textContent（规格允许二选一）。
- 门禁分工偏离：规格 S5/S6 要求原样跑 §7 全量命令；按本轮 ask「编排脚本统一跑全量，你只自检新增测试」，S5 只跑了新增测试文件，S6 只对改动的 2 个 py 文件跑了 ruff。

## 5. 遇到的问题

无失败尝试；一次通过。

## 6. 改进建议

- §3.2 `<thead>` 用了「|」分隔的伪代码，建议直接写 `<tr><th>…` 免歧义。
- 规格没写文档页的网络异常和删除非 204/404 分支，建议补一句「统一 renderError」。
- §8 的「功能链路」部分可自动化（浏览器点击：提问→展开引用；上传→列表→详情→删除），规格已标注在审查阶段做，口径正确，无需改写。

## 7. 待确认疑点

- 第 4 节 ①②③ 三处补充行为是否认可（属规格语义内的机械补全，不影响 API 与测试）。

## 8. 契约候选

- 候选：「`app.mount("/", StaticFiles…)` 必须保持在所有 include_router 与 /health 之后」。依据：F2 + test_health_not_shadowed_by_static_mount 已作回归锚定；是否入档 docs/context/api-contract.md 由用户裁决。

## 9. 自动化验证证据

- `uv run pytest tests/test_static_frontend.py` → `collected 4 items … 4 passed in 0.15s`。
- `uv run pytest tests/test_api_contract.py`（F1 前提自检，单文件）→ `2 passed in 0.03s`，挂载未破契约断言。
- `uv run ruff check src/app/main.py tests/test_static_frontend.py && uv run ruff format --check src/app/main.py tests/test_static_frontend.py` → `All checks passed!` / `2 files already formatted`。
- 内联 JS 语法：两页 `<script>` 抽取后跑 `node --check` → `index.js SYNTAX_OK`、`documents.js SYNTAX_OK`。
- 未运行：全量 `uv run pytest -m "not integration"` 与全量 ruff（按 ask 归编排脚本门禁）；浏览器全链路走查（按 ask 与规格 §8 留待审查阶段）。
