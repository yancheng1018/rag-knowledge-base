# second-corpus · plan

plan_session:sess_1cf3e521-4cc0-4a57-9536-8afce27d3eed

## 目标
#28 第二部公开轨《西游记》接入：txt/pdf 入库 + 手维护别名 + 10 问评测 + 公开 demo，验证 #27 多作品筛选；不跑实体卡 LLM 富化。

## 前提
- `corpus/xiyouji.{txt,pdf}` 已生成并核验（100 回、PDF 回环、指纹见 corpus/README.md）。
- 公开实例 6335/8001 独立 storage；seed 用 RW、只读用 RO；私轨零触碰。
- 旧 pass1 产物 `data/xiyouji-pass1/` 仅作草稿，不进本阶段。

## 范围
- 语料：现有 txt/pdf 直接入库，不重做解析/分块/embedding。
- 别名：手写 `corpus/xiyouji-aliases.json`（40–60 条：主人物、通称、繁简变体，传统字 canonical）；`corpus/aliases.json` 分组（default=sanguo、xiyouji）；app 默认 `ALIAS_TABLE_PATH` 切分组文件；`.env.example` 同步。
- 评测：`corpus/eval/xiyouji-10q.json`（5 类×2）；`run_eval.py` 已有多语料参数，直接用。
- demo：公开 seed 5 文件（sanguo 3 + xiyouji txt/pdf）+ 标签断言；公开页三国/西游下拉；smoke 双作品隔离。
- 不做：实体卡 md、LLM pass1/pass2、全量别名抽取/audit、validator 西游卡；不改 API 契约、不换模型、不动私轨、不扩题。

## 不变量
- 7 路由/schema、corpus 过滤语义、read_only 403/静态页边界不变。
- 三国三格式指纹、评测集与既有记录不改；私轨零触碰；密钥不入仓。
- 不跳过测试/不放宽断言/不改题；评测门槛沿用 #29，不达停报。

## 验收
- pytest/ruff 双绿；新增 xiyouji 别名/评测/demo 用例全绿。
- txt 100 回、首末行/字数核验；PDF 回环；指纹已在 corpus/README.md。
- xiyouji 10q 10/10 HTTP 200；recall@5≥0.8、recall@10≥0.9、MRR@10≥0.6、上下文覆盖≥0.85；answer_ok≥0.7、事实≥0.8、引用≥0.9；不达停报。
- 公开 seed 5 文档且标签正确；smoke 双作品隔离；docs 同步 + gate/report。
- 别名表被 alias 类评测实际使用；分组与平表无漂移。

## 默认决策表
| ID | 决策 | 来源/理由 |
|---|---|---|
| D1 | 作品《西游记》，底本=维基文库 ws-export epub（用户代下），繁体原样、100 回 | 用户拍板；底本异常即停 |
| D2 | 只入 txt/pdf；实体卡 md 延后到独立“语料富化”任务 | 入库不依赖卡片；避免长时 LLM 批处理阻塞 |
| D3 | 手写平表为源；`corpus/aliases.json` 分组一次性生成入库；不跑 LLM 抽取 | 40–60 条足够覆盖主人物/评测；单源可核对 |
| D4 | xiyouji 10q（5 类×2）；run_eval 用 `--corpus`/`--required-docs`，命中文件名越界即失败 | 不改 schema；隔离可自动验证 |
| D5 | 公开 seed 5 文件；sanguo=default、xiyouji=xiyouji | 不重标旧文档；双作品可筛 |
| D6 | 执行=新 workflow（不 amend 旧 run）；语义项强模型、机械项弱模型；seed/eval 独立命令跑 | 长任务不进 workflow；失败可停可续 |

## 执行卡
| RUN | 档位 | 执行方式 | 写域 | 检查点 |
|---|---|---|---|---|
| RUN1 | max | 工作流 | `corpus/xiyouji-aliases.json`、`corpus/aliases.json`、`corpus/eval/xiyouji-10q.json`、`tests/{test_eval_set_xiyouji,test_query_expansion}.py`；`src/app/config.py`；`.env.example` | 40%/6 |
| RUN2 | low | 工作流 | `scripts/{seed_public_demo,smoke_public_demo}.py` 6→5、`tests/{test_public_demo_scripts,test_static_frontend}.py`；`corpus/README.md`、docs 同步 | 40%/6 |
| RUN3 | max | 独立命令 + 工作流收口 | `docs/context/eval-record-xiyouji-10q.md`；`data/eval/**`；`docs/context/stages/second-corpus/{gate.json,report.md}`；公开实例数据（不入仓） | 40%/6 |

- repair 仅机械；涉语义停报；RUN 收尾 report 记 `session:<id>｜total/请求｜上下文峰值`。
- seed/eval 在终端后台跑并留日志；workflow 只读结果，不把长任务放进 `world.run`。

## 测试用例
| 用例 | 输入 → 预期（断言点） | 文件 |
|---|---|---|
| 分组别名 | `aliases.json` 的 default 等于 sanguo 平表、xiyouji 等于 xiyouji 平表；无过滤并集确定 | `tests/test_query_expansion.py` |
| xiyouji 评测集 | 10 题/5 类×2；主锚 1–3 chunk；支撑锚/章节存在；别名展开 canonical | `tests/test_eval_set_xiyouji.py` |
| seed 5 文件 | 最终 count/filename/corpus 校验；reset 确认 | `tests/test_public_demo_scripts.py` |
| smoke 隔离 | 5 文件白名单；sanguo/xiyouji 查询文件名前缀；私轨关键词不出现 | `tests/test_public_demo_scripts.py` |
| 公开页 | corpus select 三国/西游；payload.corpus；无 documents 入口 | `tests/test_static_frontend.py` |

## 运行测试
- `uv run pytest -m "not integration" -q`
- `uv run ruff check . && uv run ruff format --check .`
- `GENERATION_TIMEOUT_SECONDS=300 uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001 --eval-set corpus/eval/xiyouji-10q.json --out docs/context/eval-record-xiyouji-10q.md --raw-out data/eval/xiyouji-10q.json --corpus xiyouji --required-docs xiyouji.txt,xiyouji.pdf --top-k 10 --answer-top-k 5 --timeout 360`
- 同参数加 `--verify`；公开实例：`seed_public_demo.py --reset --confirm-reset --timeout 1800` → `smoke_public_demo.py`
- 退出码非 0：只报失败用例/断言差异/最后 20 行；不静默跳过

## 人工验收
| 项目 | AI 为何做不了 | 现场 | 步骤 | 判定 | 耗时 |
|---|---|---|---|---|---|
| 双作品 demo | 可读性/叙事主观 | http://127.0.0.1:8001 | 选三国/西游各问 1–2 题 | 有引用、不串作品、可读；你宣告 | ≤10min |
