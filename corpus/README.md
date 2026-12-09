# corpus · 公开轨语料

## 来源

- 维基文库《三國演義》（https://zh.wikisource.org/wiki/三國演義），ws-export epub 导出于 2026-11-08（用户代下；维基文库在本仓工作环境不可达）。
- 版本口径：通行本·毛宗岗本 120 回，繁体原样未转换（2026-11-08 拍板：古本保真，不做繁→简）。

## 公版依据

罗贯中（约 1330-1400）作品早已进入公有领域；维基文库文本为公有领域录入，无现代点校版权负担。可公开、可复现、可入仓。

## 指纹（sha256）

```
0ce289769aadaac6a206b79aba4e188542d72b1698358074cb5135dccb7d9a97  corpus/sanguo.txt
7007b9518250599b17408ed2e35cf59261c56b9af617e631fefd69cd48ff365a  corpus/sanguo.pdf
38ec6816c241dc13f0a0543f8034e40480e15f535c1cd5d9fab9e367cd6aad80  data/三國演義.epub（源，不入仓仅记指纹）
```

## 再生

### txt（epub→txt 一次性转换）

转换源：`data/三國演義.epub`（维基 ws-export）。规则（一次性脚本，不提交；python 标准库 zipfile/re/html）：

1. 章节文件 = zip namelist 中匹配 `di(\d{3})hui\.xhtml$` 的 120 个；按提取的三位数字序排序（文件名前缀 cNN 与回号不对应，禁按文件名字符串序）。
2. 逐章：`<head>` 整体移除（含 `<title>` 残留文本，属元数据）；`script/style` 块移除；块级标签（p/div/h*/br/table/dl/dd 等）替换为换行，行内标签（span/a/b 等）不切行；剥其余标签；`html.unescape` 反转义实体。
3. 行级剥离：整行 strip 后仅由「目錄」「三國演義」「◀上一回」「下一回▶」及其拼接组成的行删除（ws-export 每回页首导航表）；整行 strip 后仅由 ws-export 页脚许可模板 token（`Public domain`/`false`/公有领域声明句）及其拼接组成的行删除。其余行仅 strip 行尾空白（段首全角空格原样）。
4. 章内连续空行坍缩为一个；章间以一个空行连接；全文 UTF-8、无 BOM、LF、结尾单个换行；不新增任何文本。

实测：120 章；「第X回」标题行 120；首章首行「第一回　宴桃園豪傑三結義　斬黃巾英雄首立功」；末章收束诗尾「鼎足三分已成夢，後人憑弔空牢騷。」；全文 60.7 万字（总字符 606,953）。原文 ch113-120 有 6 处 `|` 占位符系维基源数据生僻字缺字（如「太子孫|」），原样保留。

### pdf

```bash
uv run python scripts/build_corpus_pdf.py --input corpus/sanguo.txt --output corpus/sanguo.pdf
```

A4 / STSong-Light 非嵌入 CID 字体 / 12pt / 60pt 边距 / 行距 20pt；576 页 ≈1.8 MiB。

### 实体卡（alias 单源 + 定向替换）

```bash
uv run python scripts/extract_entity_cards.py --input corpus/sanguo.txt --outdir corpus \
  --alias-table corpus/sanguo-aliases.json \
  --base-cards corpus/sanguo-entity-cards.md \
  --targets 關羽,張飛,許褚,典韋,曹丕,曹叡,諸葛亮,姜維,劉備
```

产物：`sanguo-entity-cards.md` + `sanguo-extraction-report.json`（报告含 sections_total/failed、replaced_cards、retained_cards、alias_count、elapsed_seconds）。
alias 唯一源 `corpus/sanguo-aliases.json`（脚本不再产出 alias JSON）；audit 文件 `corpus/sanguo-alias-dropped.json`（dropped/uncertain/target）。
本阶段 txt/pdf 指纹未变（见上）；target 卡已按 alias 表重建，其余卡仅按表归一/重渲染别名行。

## 评测集（eval-10q）

公开轨《三国演义》10 问评测集，用于 W8 / #13 的 recall@k 与答案质量记录。

- 路径：`corpus/eval/sanguo-10q.json`（入仓；运行后冻结，改动须换版本重跑）。
- 规模：恰好 10 题；`detail` / `alias` / `cross_chapter` / `confusable` / `temporal` 各 2 题；id 唯一。
- 字段：`id, category, query, source_chapters, evidence_anchor, supporting_anchors, expected_facts, ordered_facts, reference_answer, notes`。
  - `query` 用简体中文；`evidence_anchor` / `supporting_anchors` 为 `corpus/sanguo.txt` 内原样繁体精确串。
  - `source_chapters` 为文中原样回目标题（含繁体与全角空格）。
  - `expected_facts` 每项是一组可接受变体（繁/简），全部组命中才判 ok；`ordered_facts` 按首现顺序检查，无则 `[]`。
- 标注口径：主锚 `evidence_anchor` 须落入 structure-aware 分块（`settings.chunk_size=800` / `chunk_overlap=120`）≥1 且 ≤3 个 chunk；支撑锚只报覆盖；alias 题的别名须在 `corpus/sanguo-aliases.json` 中映射正确（卧龙→诸葛亮、公瑾→周瑜）。
- 校验命令（测试随本阶段 RUN1 落地）：`uv run pytest tests/test_eval_set.py -q`。
- 评测记录：`docs/context/eval-record-sanguo-10q.md`（检索命中/答案质量/引用/环境/hash/复现命令）；原始 JSON 落 `data/eval/`（gitignore）。

## 红线

私有轨语料与全部 RAG 提炼产物只存在本地 `data/`（.gitignore 忽略），永不进仓；提炼能力演示一律跑公开轨（本目录）。
