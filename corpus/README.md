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

### 知识卡定向修正（retrieval-generation）

只改现有 bullet、不重抽、不改卡名/别名/卡数，逐条附原文；修改后 `validate_entity_cards.py` 0 issue。六处：

1. 事件卡「刘备两次访卧龙未遇」（第三十七回）：note 补途中三人——博陵崔州平（「吾非孔明，乃孔明之友，博陵崔州平也」）、諸葛均（「某乃臥龍之弟諸葛均也」）、黃承彥（「此非臥龍家兄，乃家兄岳父黃承彥也」）。
2. 人物卡「諸葛瑾」：补「長兄諸葛瑾」「幕宾」，引第三十七回諸葛均语「愚兄弟三人，長兄諸葛瑾，現在江東孫仲謀處為幕賓」。
3. 人物卡「孔融」：原条目误挂第八十回，改为第四十回「蔡夫人議獻荊州 諸葛亮火燒新野」——谏阻曹操兴兵伐刘备、被郗慮构陷、曹操捕杀孔融父子（「覆巢之下，安有完卵乎」）。
4. 人物卡「诸葛均」：第三十六回关系由「徐庶的弟弟」改为「诸葛亮之弟」，与诸葛亮躬耕于南阳；第三十七回补「某乃臥龍之弟諸葛均也」。
5. 人物卡「孫權」：删除第八十回下与人物无关的同一条目（现计 26 节）。
6. 人物卡「周瑜」：删除第八十回下与人物无关的同一条目（现计 12 节）。

回归断言见 `tests/test_entity_cards.py`（含全卡文件不得再出现该假事实条目）。

### B′ 数据修复补充（2026-12-10，经用户裁决）

上一篇「六处」记录不改；本节为按用户批准的 B′ 路径追加的数据修复，只改现有 bullet + 新增 1 张地点卡，不重抽、不改卡名/别名表：

1. 人物卡「劉備」：删 2 条完全重复的「第八十回　曹丕廢帝篡炎劉　漢王正位續大統：被封為漢中王」+ 1 条不可能的「第一百二十回 薦杜預老將獻新謀 降孫皓三分歸一統：三分天下之一，受封汉中王」（第85回已去世）；补第73回「進位漢中王」与第80回「即皇帝位」。卡头 42→41 节。原文：第73回标题「玄德進位漢中王 雲長攻拔襄陽郡」（corpus/sanguo.txt:5179）、第80回「請漢中王即皇帝位」（corpus/sanguo.txt:5587）。
2. 人物卡「曹丕」：第80回「自立為魏王」→「自立為大魏皇帝」。原文：「曹丕自立為大魏皇帝」（corpus/sanguo.txt:5585）。
3. 人物卡「諸葛亮」：第80回「輔佐劉備建立漢中王」→「輔佐劉備即皇帝位」。原文：「孔明與許靖，引大小官僚上表，請漢中王即皇帝位」（corpus/sanguo.txt:5587）。
4. 新增「地点 · 赤壁」卡（第49/50回，紧跟「地点 · 华容道」卡，只列回目/出场）。原文：第49回「望赤壁進發」（corpus/sanguo.txt:3593）、「三江水戰，赤壁鏖兵」（corpus/sanguo.txt:3611）。
5. 卡数 1023→1024（新增赤壁卡），别名表 `corpus/sanguo-aliases.json` 未改。
6. 人物卡「曹丕」：删第119回「承繼漢統，與司馬炎相較」条目（7→6）；该回为司马炎受禅/魏亡，曹丕已去世，不属其出场。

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
