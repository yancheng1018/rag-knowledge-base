"""extraction 单元测试（§6 用例表 1-25）。"""

import json

import pytest

from app.core.extraction import (
    EXTRACTION_SYSTEM_PROMPT,
    MAX_SECTION_CHARS,
    EntityCard,
    EntityMention,
    ExtractionParseError,
    build_alias_table,
    build_extraction_messages,
    extract_entity_cards,
    merge_cards_by_alias,
    merge_entity_mentions,
    parse_entity_cards_md,
    parse_section_output,
    render_entity_cards_md,
    splice_entity_cards,
    split_sections,
)
from app.core.generation import GenerationError


class SequencedGenerator:
    """按调用序弹出 outputs（M2）：元素为 GenerationError 实例 → raise 该实例，
    否则作为该次返回值；记录 calls/response_formats 供断言。"""

    def __init__(self, outputs: list[str | GenerationError]) -> None:
        self.outputs = list(outputs)
        self.calls: list[list[dict]] = []
        self.response_formats: list[dict | None] = []

    def generate(
        self, messages: list[dict], response_format: dict | None = None
    ) -> str:
        self.calls.append([dict(m) for m in messages])
        self.response_formats.append(response_format)
        item = self.outputs.pop(0)
        if isinstance(item, GenerationError):
            raise item
        return item


def _mention(
    etype: str, name: str, *, aliases: list[str], section_title: str, note: str
) -> EntityMention:
    return EntityMention(
        type=etype,  # type: ignore[arg-type]
        name=name,
        aliases=aliases,
        section_title=section_title,
        note=note,
    )


def _payload(name: str, alias: str) -> str:
    return json.dumps(
        {
            "persons": [{"name": name, "aliases": [alias], "note": "一句话事实"}],
            "places": [],
            "events": [],
        },
        ensure_ascii=False,
    )


def _chapter_text(titles: list[str]) -> str:
    """各节短章回文本（每节 = 标题行 + 一行正文）。"""
    return "\n".join(f"{title}\n第{i + 1}节正文" for i, title in enumerate(titles))


# ---- 用例 1-3：split_sections ----


def test_split_sections_by_chapter_heading():
    text = "第一回 宴桃园豪杰三结义\n正文A\n第二回 义释严颜\n正文B"
    sections = split_sections(text)
    assert len(sections) == 2
    assert [t for t, _ in sections] == ["第一回 宴桃园豪杰三结义", "第二回 义释严颜"]
    assert "".join(sec for _, sec in sections) == text  # 切分无损


def test_split_sections_no_heading_single_section():
    text = "无标题纯正文内容若干"
    assert split_sections(text) == [("(无标题段)", text)]


def test_split_sections_leading_text_before_first_heading():
    text = "文首杂文若干字\n第一回 开篇\n正文"
    sections = split_sections(text)
    assert len(sections) == 2
    assert sections[0][0] == "(无标题段)"
    assert sections[1][0] == "第一回 开篇"


# ---- 用例 4：build_extraction_messages ----


def test_build_extraction_messages_shape():
    messages = build_extraction_messages("第一回 开篇", "刘备与张飞相遇")
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == EXTRACTION_SYSTEM_PROMPT
    assert messages[1]["role"] == "user"
    user = messages[1]["content"]
    assert "【章节】第一回 开篇" in user
    assert "【正文】" in user
    assert "刘备与张飞相遇" in user
    assert "JSON" in user


# ---- 用例 5-10：parse_section_output ----


def test_parse_section_output_plain_json():
    raw = json.dumps(
        {
            "persons": [{"name": "刘备", "aliases": ["玄德"], "note": "与张飞结义"}],
            "places": [{"name": "涿郡", "aliases": [], "note": "刘备故乡"}],
            "events": [{"name": "桃园结义", "aliases": [], "note": "三人结拜"}],
        },
        ensure_ascii=False,
    )
    mentions = parse_section_output(raw, "第一回")
    assert len(mentions) == 3
    by_type = {m.type: m for m in mentions}
    assert by_type["person"].name == "刘备"  # persons→person 映射
    assert by_type["person"].aliases == ["玄德"]
    assert by_type["person"].note == "与张飞结义"
    assert by_type["person"].section_title == "第一回"
    assert by_type["place"].name == "涿郡"
    assert by_type["event"].name == "桃园结义"


def test_parse_section_output_fenced_json():
    payload = json.dumps(
        {"persons": [{"name": "刘备", "aliases": [], "note": "仁德之君"}]},
        ensure_ascii=False,
    )
    raw = f"```json\n{payload}\n```"
    mentions = parse_section_output(raw, "第一回")
    assert [(m.type, m.name) for m in mentions] == [("person", "刘备")]


def test_parse_section_output_extracts_braced_json():
    payload = '{"persons": [{"name": "张飞", "aliases": [], "note": "喝断当阳桥"}]}'
    raw = f"模型输出如下：{payload} 以上供参考"
    mentions = parse_section_output(raw, "第一回")
    assert [(m.type, m.name) for m in mentions] == [("person", "张飞")]


def test_parse_section_output_invalid_raises():
    with pytest.raises(ExtractionParseError):
        parse_section_output("这不是JSON", "第一回")


def test_parse_section_output_top_level_not_dict_raises():
    with pytest.raises(ExtractionParseError):
        parse_section_output("[]", "第一回")


def test_parse_section_output_drops_malformed_items():
    raw = json.dumps(
        {
            "persons": [
                {"aliases": ["无名"], "note": "缺 name"},
                {"name": "   ", "aliases": [], "note": "空白 name"},
                {"name": 123, "aliases": [], "note": "name 非串"},
                {
                    "name": "关羽\n云长",
                    "aliases": ["美髯公", 42, "  ", "汉寿亭侯"],
                    "note": 7,
                },
                {
                    "name": "张飞",
                    "aliases": ["翼德"],
                    "note": "据水断桥\n吼退曹兵",
                },
            ],
            "places": "not-a-list",
            "events": [{"name": "官渡之战", "aliases": [], "note": "以少胜多"}],
        },
        ensure_ascii=False,
    )
    mentions = parse_section_output(raw, "第一回")
    names = [m.name for m in mentions]
    assert names == ["关羽 云长", "张飞", "官渡之战"]  # 坏条目丢弃，好条目留
    guan, zhang, _event = mentions
    assert guan.aliases == ["美髯公", "汉寿亭侯"]  # 非 str/空白元素被过滤，无空串
    assert guan.note == ""  # note 非 str → ""
    assert zhang.note == "据水断桥 吼退曹兵"  # M3：内部 \n 归一为空格


# ---- 用例 11-13：merge_entity_mentions ----


def test_merge_same_name_across_sections():
    mentions = [
        _mention(
            "person", "刘备", aliases=["玄德"], section_title="第一回", note="结义"
        ),
        _mention(
            "person", "刘备", aliases=["使君"], section_title="第二回", note="借荆州"
        ),
    ]
    cards = merge_entity_mentions(mentions)
    assert len(cards) == 1
    card = cards[0]
    assert card.aliases == ["玄德", "使君"]  # 并集去重保持出现序
    assert [m.section_title for m in card.mentions] == ["第一回", "第二回"]  # 节序
    assert len(card.mentions) == 2


def test_merge_same_name_different_type_isolated():
    mentions = [
        _mention("person", "荆州", aliases=[], section_title="第一回", note="人名"),
        _mention("place", "荆州", aliases=[], section_title="第一回", note="地名"),
    ]
    cards = merge_entity_mentions(mentions)
    assert len(cards) == 2
    assert {c.type for c in cards} == {"person", "place"}


def test_merge_type_group_order():
    mentions = [
        _mention("event", "赤壁之战", aliases=[], section_title="第一回", note="火攻"),
        _mention("person", "周瑜", aliases=[], section_title="第一回", note="都督"),
        _mention("place", "赤壁", aliases=[], section_title="第一回", note="战场"),
        _mention("person", "黄盖", aliases=[], section_title="第一回", note="诈降"),
    ]
    cards = merge_entity_mentions(mentions)
    assert [c.type for c in cards] == ["person", "person", "place", "event"]
    assert [c.name for c in cards] == ["周瑜", "黄盖", "赤壁", "赤壁之战"]  # 组内首现序


# ---- 用例 14：render_entity_cards_md ----


def test_render_md_card_format():
    cards = [
        EntityCard(
            type="person",
            name="刘备",
            aliases=["玄德", "使君"],
            mentions=[
                _mention(
                    "person",
                    "刘备",
                    aliases=["玄德"],
                    section_title="第一回",
                    note="桃园结义",
                ),
                _mention(
                    "person", "刘备", aliases=["使君"], section_title="第二回", note=""
                ),
            ],
        ),
        EntityCard(
            type="place",
            name="涿郡",
            aliases=[],
            mentions=[
                _mention(
                    "place", "涿郡", aliases=[], section_title="第一回", note="刘备故乡"
                ),
            ],
        ),
    ]
    md = render_entity_cards_md(cards, source_name="三国")
    lines = md.split("\n")
    assert lines[0] == "# 三国 实体卡"  # 首行文件标题
    assert "## 人物 · 刘备" in lines
    assert "- **别名**：玄德、使君" in lines
    assert "- **出场**（共 2 节）：" in lines
    assert "  - 第一回：桃园结义" in lines
    assert [ln for ln in lines if ln.startswith("  - 第二回")] == [
        "  - 第二回"
    ]  # note 空行无「：」
    assert "  - 第一回：刘备故乡" in lines
    assert [ln for ln in lines if "**别名**" in ln] == [
        "- **别名**：玄德、使君"
    ]  # 无别名卡无别名行
    assert md.endswith("\n") and not md.endswith("\n\n")  # 单尾换行


# ---- 用例 15-16：build_alias_table ----


def test_build_alias_table_maps_and_skips_self():
    card = EntityCard(
        type="person",
        name="刘备",
        aliases=["玄德", "刘备"],
        mentions=[],
    )
    table, conflicts = build_alias_table([card])
    assert table == {"玄德": "刘备"}  # 表不含自身
    assert conflicts == []


def test_build_alias_table_conflict_last_wins():
    card_a = EntityCard(type="person", name="刘备", aliases=["玄德"], mentions=[])
    card_b = EntityCard(type="person", name="刘玄德", aliases=["玄德"], mentions=[])
    table, conflicts = build_alias_table([card_a, card_b])
    assert table["玄德"] == "刘玄德"  # 后写覆盖
    assert conflicts == [("玄德", "刘备", "刘玄德")]


# ---- 用例 17-18：merge_cards_by_alias ----


def test_merge_cards_by_alias_membership_and_chain():
    cards = [
        EntityCard(
            type="person",
            name="刘备",
            aliases=["玄德"],
            mentions=[
                _mention(
                    "person", "刘备", aliases=["玄德"], section_title="第一回", note="a"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="玄德",
            aliases=[],
            mentions=[
                _mention("person", "玄德", aliases=[], section_title="第二回", note="b")
            ],
        ),
        EntityCard(
            type="person",
            name="关羽",
            aliases=["云长"],
            mentions=[
                _mention(
                    "person", "关羽", aliases=["云长"], section_title="第三回", note="c"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="云长",
            aliases=["美髯公"],
            mentions=[
                _mention(
                    "person",
                    "云长",
                    aliases=["美髯公"],
                    section_title="第四回",
                    note="d",
                )
            ],
        ),
    ]
    merged = merge_cards_by_alias(cards)
    persons = [c for c in merged if c.type == "person"]
    assert len(persons) == 2  # 并卡收敛
    by_name = {c.name: c for c in persons}
    liu = by_name["刘备"]
    assert "玄德" in liu.aliases  # 被并卡 name 留痕进宿主 aliases
    assert [m.section_title for m in liu.mentions] == ["第一回", "第二回"]
    guan = by_name["关羽"]
    assert "云长" in guan.aliases and "美髯公" in guan.aliases  # 两跳链式收敛
    assert [m.section_title for m in guan.mentions] == ["第三回", "第四回"]


def test_merge_cards_alias_no_cross_type_merge():
    cards = [
        EntityCard(type="person", name="刘备", aliases=["玄德"], mentions=[]),
        EntityCard(type="place", name="玄德", aliases=[], mentions=[]),
    ]
    merged = merge_cards_by_alias(cards)
    assert len(merged) == 2  # 不跨 type 并（D9 判定限同 type）
    assert {(c.type, c.name) for c in merged} == {("person", "刘备"), ("place", "玄德")}


# ---- 用例 19-25：extract_entity_cards 编排 ----


def test_extract_orchestrates_per_section():
    text = _chapter_text(["第一回 甲节", "第二回 乙节", "第三回 丙节"])
    gen = SequencedGenerator(
        [_payload("刘备", "玄德"), _payload("张飞", "翼德"), _payload("关羽", "云长")]
    )
    result = extract_entity_cards(text, gen)
    assert len(gen.calls) == 3  # 逐节一调
    assert result.sections_total == 3
    assert result.sections_failed == 0
    assert {c.name for c in result.cards} == {"刘备", "张飞", "关羽"}


def test_extract_passes_json_object_response_format():
    text = _chapter_text(["第一回 甲节", "第二回 乙节"])
    gen = SequencedGenerator(
        ["垃圾", _payload("刘备", "玄德"), _payload("张飞", "翼德")]
    )
    result = extract_entity_cards(text, gen)
    assert result.sections_failed == 0
    assert len(gen.response_formats) == 3  # 含重试调用
    # 每次 generate（含重试）都显式要求 JSON 对象输出
    assert gen.response_formats == [{"type": "json_object"}] * 3


def test_extract_skips_unparseable_section():
    text = _chapter_text(["第一回 甲节", "第二回 乙节"])
    gen = SequencedGenerator([_payload("刘备", "玄德")] + ["垃圾输出"] * 4)
    result = extract_entity_cards(text, gen)
    assert result.sections_failed == 1
    assert result.failed_sections == ["第二回 乙节"]
    assert any(c.name == "刘备" for c in result.cards)
    assert len(gen.calls) == 5  # 单节最多 4 次尝试


def test_extract_retries_transient_failures():
    text = _chapter_text(["第一回 甲节", "第二回 乙节"])
    gen = SequencedGenerator(
        [
            "垃圾",
            _payload("刘备", "玄德"),
            GenerationError("e1"),
            _payload("张飞", "翼德"),
        ]
    )
    result = extract_entity_cards(text, gen)
    assert result.sections_failed == 0
    assert len(gen.calls) == 4  # 每节第二次尝试成功
    assert {c.name for c in result.cards} == {"刘备", "张飞"}


def test_extract_aborts_after_consecutive_call_failures():
    text = _chapter_text(["第一回 甲节", "第二回 乙节", "第三回 丙节"])
    gen = SequencedGenerator(
        [GenerationError("e1") for _ in range(4)]
        + [GenerationError("e2") for _ in range(4)]
        + [GenerationError("e3") for _ in range(4)]
        + [_payload("unused", "x")]
    )
    with pytest.raises(GenerationError):
        extract_entity_cards(text, gen)
    assert len(gen.calls) == 12  # 3 节 × 4 次尝试后中止


def test_extract_aborts_after_consecutive_parse_failures():
    text = _chapter_text(["第一回 甲节", "第二回 乙节", "第三回 丙节"])
    gen = SequencedGenerator(["垃圾一", "垃圾二"] * 6)
    with pytest.raises(ExtractionParseError):
        extract_entity_cards(text, gen)
    assert len(gen.calls) == 12  # D10 解析连坐


def test_extract_failure_counter_resets_on_success():
    text = _chapter_text(["第一回 甲节", "第二回 乙节", "第三回 丙节", "第四回 丁节"])
    gen = SequencedGenerator(
        ["垃圾"] * 4 + ["垃圾"] * 4 + [_payload("关羽", "云长")] + ["垃圾"] * 4
    )
    result = extract_entity_cards(text, gen)  # 不中止
    assert result.sections_failed == 3  # 累计 3 但无 3 连
    assert len(gen.calls) == 13
    assert any(c.name == "关羽" for c in result.cards)


def test_extract_mixed_failure_streak_aborts():
    text = _chapter_text(["第一回 甲节", "第二回 乙节", "第三回 丙节"])
    gen = SequencedGenerator(
        [GenerationError("e1") for _ in range(4)]
        + ["垃圾"] * 4
        + [GenerationError("e3") for _ in range(4)]
    )
    with pytest.raises(GenerationError):
        extract_entity_cards(text, gen)
    assert len(gen.calls) == 12  # D10 统一计数


def test_extract_skips_oversized_section():
    text = f"第一回 超长节\n{'甲' * (MAX_SECTION_CHARS + 1)}\n第二回 正常节\n正文乙"
    gen = SequencedGenerator([_payload("张飞", "翼德")])
    result = extract_entity_cards(text, gen)
    assert result.sections_total == 2
    assert result.sections_failed == 1
    assert result.failed_sections == ["第一回 超长节"]
    assert len(gen.calls) == 1  # 超长不调 LLM
    assert any(c.name == "张飞" for c in result.cards)


# ---- corpus-hygiene：parse / splice / 按表归一 ----


def test_parse_entity_cards_md_roundtrip():
    cards = [
        EntityCard(
            type="person",
            name="關羽",
            aliases=["雲長", "關公"],
            mentions=[
                _mention(
                    "person", "關羽", aliases=[], section_title="第一回 甲", note=""
                ),
                _mention(
                    "person",
                    "關羽",
                    aliases=[],
                    section_title="第二回 乙",
                    note="過五關斬六將",
                ),
            ],
        ),
        EntityCard(
            type="place",
            name="許都",
            aliases=[],
            mentions=[
                _mention(
                    "place", "許都", aliases=[], section_title="第三回 丙", note=""
                )
            ],
        ),
    ]
    md = render_entity_cards_md(cards, source_name="sanguo")
    parsed = parse_entity_cards_md(md)
    assert [(c.type, c.name, c.aliases) for c in parsed] == [
        ("person", "關羽", ["雲長", "關公"]),
        ("place", "許都", []),
    ]
    assert [(m.section_title, m.note) for m in parsed[0].mentions] == [
        ("第一回 甲", ""),
        ("第二回 乙", "過五關斬六將"),
    ]
    assert render_entity_cards_md(parsed, source_name="sanguo") == md  # 渲染互逆


def test_splice_replaces_targets_and_rerenders_aliases():
    base_cards = [
        EntityCard(
            type="person",
            name="關羽",
            aliases=["舊別名"],
            mentions=[
                _mention(
                    "person", "關羽", aliases=[], section_title="第一回 甲", note="舊"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="關、張",
            aliases=[],
            mentions=[
                _mention(
                    "person", "關、張", aliases=[], section_title="第二回 乙", note="合"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="曹操",
            aliases=["孟德"],
            mentions=[
                _mention(
                    "person", "曹操", aliases=[], section_title="第三回 丙", note="不變"
                )
            ],
        ),
        EntityCard(
            type="place",
            name="許都",
            aliases=["许都"],
            mentions=[
                _mention(
                    "place", "許都", aliases=[], section_title="第四回 丁", note="地"
                )
            ],
        ),
    ]
    alias_table = {
        "关羽": "關羽",
        "关公": "關羽",
        "张飞": "張飛",
        "翼德": "張飛",
        "孟德": "曹操",
    }
    new_cards = [
        EntityCard(
            type="person",
            name="關羽",
            aliases=[],
            mentions=[
                _mention(
                    "person", "關羽", aliases=[], section_title="第五回 戊", note="新"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="張飛",
            aliases=[],
            mentions=[
                _mention(
                    "person", "張飛", aliases=[], section_title="第六回 己", note="新"
                )
            ],
        ),
    ]
    merged = splice_entity_cards(base_cards, new_cards, ["關羽", "張飛"], alias_table)
    assert [c.name for c in merged] == ["關羽", "張飛", "曹操", "許都"]
    assert "關、張" not in [c.name for c in merged]  # 旧合併卡移除
    assert [m.section_title for m in merged[0].mentions] == ["第五回 戊"]
    assert merged[0].aliases == ["关羽", "关公"]  # 按表重渲染
    assert merged[1].aliases == ["张飞", "翼德"]
    # 非 target 卡 mentions 原样保留，别名行按表重渲染
    assert [m.note for m in merged[2].mentions] == ["不變"]
    assert merged[2].aliases == ["孟德"]
    assert [m.note for m in merged[3].mentions] == ["地"]
    assert merged[3].aliases == []  # 不在表中 → 无别名行


def test_splice_missing_new_target_raises():
    base_cards = [EntityCard(type="person", name="關羽", aliases=[], mentions=[])]
    new_cards = [EntityCard(type="person", name="關羽", aliases=[], mentions=[])]
    with pytest.raises(ValueError, match="劉備"):
        splice_entity_cards(base_cards, new_cards, ["關羽", "劉備"], {"关羽": "關羽"})


def test_extract_with_alias_table_normalizes_and_merges():
    text = _chapter_text(["第一回 甲", "第二回 乙"])
    gen = SequencedGenerator([_payload("玄德", "刘备"), _payload("劉備", "玄德")])
    alias_table = {"刘备": "劉備", "玄德": "劉備", "皇叔": "劉備"}
    result = extract_entity_cards(text, gen, alias_table=alias_table)
    assert [c.name for c in result.cards] == ["劉備"]
    assert len(result.cards[0].mentions) == 2  # 逐 mention 归一后并卡
    assert result.cards[0].aliases == ["刘备", "玄德", "皇叔"]  # 表内出现序
    assert result.alias_table == alias_table  # 唯一源，不由 LLM 别名覆盖
    assert result.alias_conflicts == []


def test_splice_normalizes_and_merges_non_target_cards():
    base_cards = [
        EntityCard(
            type="person",
            name="袁绍",
            aliases=["本初"],
            mentions=[
                _mention(
                    "person", "袁绍", aliases=[], section_title="第一回 甲", note="a"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="袁紹",
            aliases=[],
            mentions=[
                _mention(
                    "person", "袁紹", aliases=[], section_title="第二回 乙", note="b"
                )
            ],
        ),
        EntityCard(
            type="person",
            name="曹操",
            aliases=[],
            mentions=[
                _mention(
                    "person", "曹操", aliases=[], section_title="第三回 丙", note="c"
                )
            ],
        ),
    ]
    new_cards = [
        EntityCard(
            type="person",
            name="關羽",
            aliases=[],
            mentions=[
                _mention(
                    "person", "關羽", aliases=[], section_title="第四回 丁", note="d"
                )
            ],
        )
    ]
    alias_table = {"袁绍": "袁紹", "本初": "袁紹", "关羽": "關羽"}
    merged = splice_entity_cards(base_cards, new_cards, ["關羽"], alias_table)
    assert [c.name for c in merged] == ["袁紹", "曹操", "關羽"]  # 归一合卡 + 末尾插入
    assert [m.note for m in merged[0].mentions] == ["a", "b"]  # mentions 原样保序
    assert merged[0].aliases == ["袁绍", "本初"]
    assert merged[1].mentions[0].note == "c"
