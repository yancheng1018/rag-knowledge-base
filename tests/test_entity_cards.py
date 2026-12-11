"""实体卡校验器（corpus-hygiene）：章节/冲突/占位/分卡/表卡一致/audit。"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_entity_cards as vec

from app.core.extraction import (
    EntityCard,
    EntityMention,
    parse_entity_cards_md,
    render_entity_cards_md,
    split_sections,
)

REQUIRED = list(vec.REQUIRED_SEPARATE_CARDS)


def _mention(section_title: str, note: str = "") -> EntityMention:
    return EntityMention(
        type="person",
        name="x",
        aliases=[],
        section_title=section_title,
        note=note,
    )


def _card(name: str, aliases: list[str] | None = None) -> EntityCard:
    return EntityCard(
        type="person",
        name=name,
        aliases=list(aliases or []),
        mentions=[_mention("第一回 甲", "事实")],
    )


def _fixture() -> tuple[list[EntityCard], dict[str, str], dict, set[str]]:
    alias_table = {
        "关羽": "關羽",
        "关公": "關羽",
        "张飞": "張飛",
        "翼德": "張飛",
        "典韦": "典韋",
        "许褚": "許褚",
    }
    aliases_by_name = {
        "關羽": ["关羽", "关公"],
        "張飛": ["张飞", "翼德"],
        "典韋": ["典韦"],
        "許褚": ["许褚"],
    }
    cards = [_card(name, aliases_by_name.get(name)) for name in REQUIRED]
    audit = {
        "target": {name: [] for name in vec.REQUIRED_TARGETS},
        "dropped": [{"alias": "操", "reason": "单字"}],
        "uncertain": [{"alias": "世子", "reason": "泛称"}],
    }
    titles = {"第一回 甲", "第二回 乙"}
    return cards, alias_table, audit, titles


def _validate(cards, alias_table, audit, titles) -> list[str]:
    return vec.validate_cards(cards, alias_table, audit, titles)


def test_clean_fixture_has_no_issue():
    cards, table, audit, titles = _fixture()
    assert _validate(cards, table, audit, titles) == []


def test_missing_chapter_reference_reported():
    cards, table, audit, titles = _fixture()
    cards[0].mentions.append(_mention("第九十九回 不存在", "x"))
    issues = _validate(cards, table, audit, titles)
    assert any(vec.SECTION_PREFIX in issue for issue in issues)


def test_duplicate_same_type_name_reported():
    cards, table, audit, titles = _fixture()
    cards.append(_card("關羽"))
    issues = _validate(cards, table, audit, titles)
    assert any(vec.CONFLICT_PREFIX in issue and "同名卡" in issue for issue in issues)


def test_alias_on_multiple_cards_reported():
    cards, table, audit, titles = _fixture()
    cards[0].aliases.append("共用别名")
    cards[1].aliases.append("共用别名")
    issues = _validate(cards, table, audit, titles)
    assert any("别名「共用别名」挂在多张卡" in issue for issue in issues)


def test_placeholder_alias_reported():
    cards, table, audit, titles = _fixture()
    cards[0].aliases.append("字/称号/绰号")
    issues = _validate(cards, table, audit, titles)
    assert any(vec.PLACEHOLDER_PREFIX in issue for issue in issues)


def test_missing_separate_main_person_reported():
    cards, table, audit, titles = _fixture()
    cards = [card for card in cards if card.name != "曹叡"]
    issues = _validate(cards, table, audit, titles)
    assert any("缺少独立卡：曹叡" in issue for issue in issues)


def test_table_card_mismatch_reported():
    cards, table, audit, titles = _fixture()
    for card in cards:
        if card.name == "張飛":
            card.aliases.append("关羽")  # 表中指向關羽
    issues = _validate(cards, table, audit, titles)
    assert any(
        vec.TABLE_PREFIX in issue and "指向「關羽」" in issue for issue in issues
    )


def test_table_canonical_missing_reported():
    cards, table, audit, titles = _fixture()
    table["黄巾賊首"] = "張角"
    issues = _validate(cards, table, audit, titles)
    assert any("表中 canonical「張角」未出现在最终卡" in issue for issue in issues)


def test_audit_incomplete_reported():
    cards, table, audit, titles = _fixture()
    audit = copy.deepcopy(audit)
    audit["dropped"].append({"alias": "某", "reason": "  "})
    del audit["target"]["劉備"]
    issues = _validate(cards, table, audit, titles)
    assert any("dropped 第 2 条缺 reason" in issue for issue in issues)
    assert any("target 缺键：劉備" in issue for issue in issues)


def test_target_old_card_still_present_reported():
    cards, table, audit, titles = _fixture()
    audit = copy.deepcopy(audit)
    audit["target"]["關羽"] = ["關羽", "关公", "關、張"]
    cards.append(_card("關、張"))
    issues = _validate(cards, table, audit, titles)
    assert any(vec.TARGET_PREFIX in issue and "關、張" in issue for issue in issues)
    # 与 target 同名的正式卡不算残留
    assert not any("「關羽」仍在最终卡" in issue for issue in issues)


def test_chapters_39_49_not_false_positive():
    corpus_text = (ROOT / "corpus" / "sanguo.txt").read_text(encoding="utf-8")
    titles = {title for title, _ in split_sections(corpus_text)}
    chapter_39 = next(t for t in titles if t.startswith("第三十九回"))
    chapter_49 = next(t for t in titles if t.startswith("第四十九回"))
    cards, table, audit, _ = _fixture()
    for card in cards:
        card.mentions = [_mention(chapter_39), _mention(chapter_49)]
    assert _validate(cards, table, audit, titles) == []


def test_cli_exit_codes(tmp_path: Path):
    cards, table, audit, titles = _fixture()
    cards_path = tmp_path / "cards.md"
    cards_path.write_text(
        render_entity_cards_md(cards, source_name="corpus"), encoding="utf-8"
    )
    aliases_path = tmp_path / "aliases.json"
    aliases_path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    audit_path = tmp_path / "audit.json"
    audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
    corpus_path = tmp_path / "corpus.txt"
    corpus_path.write_text(
        "\n".join(f"{title}\n正文" for title in sorted(titles)), encoding="utf-8"
    )
    argv = [
        "--cards",
        str(cards_path),
        "--aliases",
        str(aliases_path),
        "--audit",
        str(audit_path),
        "--corpus",
        str(corpus_path),
    ]
    assert vec.main(argv) == 0

    bad_aliases = tmp_path / "bad.json"
    bad_aliases.write_text("{not json", encoding="utf-8")
    bad_argv = list(argv)
    bad_argv[bad_argv.index("--aliases") + 1] = str(bad_aliases)
    assert vec.main(bad_argv) == 2

    # 有 issue → 1
    cards_path.write_text(
        render_entity_cards_md(cards + [_card("關羽")], source_name="corpus"),
        encoding="utf-8",
    )
    assert vec.main(argv) == 1


def test_parse_required_names():
    assert vec.parse_required_names("孫悟空, 唐三藏 ,,豬八戒") == (
        "孫悟空",
        "唐三藏",
        "豬八戒",
    )


def test_custom_required_separate_missing_card_reported():
    cards, table, audit, titles = _fixture()
    cards = [card for card in cards if card.name != "曹叡"]
    issues = vec.validate_cards(
        cards, table, audit, titles, required_separate=("孫悟空",)
    )
    assert any("缺少独立卡：孫悟空" in issue for issue in issues)
    # 自定义清单完全替换默认三国清单
    assert not any("缺少独立卡：曹叡" in issue for issue in issues)


def test_custom_required_targets_missing_key_reported():
    cards, table, audit, titles = _fixture()
    audit = copy.deepcopy(audit)
    audit["target"].pop("關羽")
    audit["target"]["孫悟空"] = []
    issues = vec.validate_cards(
        cards, table, audit, titles, required_targets=("孫悟空", "關羽")
    )
    assert any("target 缺键：關羽" in issue for issue in issues)
    assert not any("target 缺键：孫悟空" in issue for issue in issues)


def test_default_required_lists_unchanged():
    cards, table, audit, titles = _fixture()
    cards = [card for card in cards if card.name != "曹叡"]
    audit = copy.deepcopy(audit)
    audit["target"].pop("劉備")
    default_issues = vec.validate_cards(cards, table, audit, titles)
    explicit_issues = vec.validate_cards(
        cards,
        table,
        audit,
        titles,
        required_targets=vec.REQUIRED_TARGETS,
        required_separate=vec.REQUIRED_SEPARATE_CARDS,
    )
    assert default_issues == explicit_issues
    assert any("缺少独立卡：曹叡" in issue for issue in default_issues)
    assert any("target 缺键：劉備" in issue for issue in default_issues)


def test_cli_required_overrides(tmp_path: Path, capsys):
    cards, table, audit, titles = _fixture()
    cards = [card for card in cards if card.name != "曹叡"]
    cards_path = tmp_path / "cards.md"
    cards_path.write_text(
        render_entity_cards_md(cards, source_name="corpus"), encoding="utf-8"
    )
    aliases_path = tmp_path / "aliases.json"
    aliases_path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    audit_path = tmp_path / "audit.json"
    audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
    corpus_path = tmp_path / "corpus.txt"
    corpus_path.write_text(
        "\n".join(f"{title}\n正文" for title in sorted(titles)), encoding="utf-8"
    )
    base_argv = [
        "--cards",
        str(cards_path),
        "--aliases",
        str(aliases_path),
        "--audit",
        str(audit_path),
        "--corpus",
        str(corpus_path),
    ]
    # 缺省仍用三国清单：曹叡缺卡 → 1
    assert vec.main(base_argv) == 1
    default_lines = capsys.readouterr().out.splitlines()
    assert f"[{vec.SEPARATE_PREFIX}] 缺少独立卡：曹叡" in default_lines

    # 自定义清单：缺卡与 audit 缺键按自定义名单报 issue
    argv = [
        *base_argv,
        "--required-targets",
        "孫悟空,唐三藏",
        "--required-separate",
        "孫悟空,豬八戒",
    ]
    assert vec.main(argv) == 1
    lines = capsys.readouterr().out.splitlines()
    assert f"[{vec.AUDIT_PREFIX}] target 缺键：孫悟空" in lines
    assert f"[{vec.AUDIT_PREFIX}] target 缺键：唐三藏" in lines
    assert f"[{vec.SEPARATE_PREFIX}] 缺少独立卡：孫悟空" in lines
    assert f"[{vec.SEPARATE_PREFIX}] 缺少独立卡：豬八戒" in lines
    assert not any("缺少独立卡：曹叡" in line for line in lines)


def test_real_alias_table_required_coverage():
    """真实 curated 表：必保/双写/地名/已知错/单字/表-卡一致回归。"""
    table = json.loads(
        (ROOT / "corpus" / "sanguo-aliases.json").read_text(encoding="utf-8")
    )
    assert table["卧龙"] == "諸葛亮"
    assert table["臥龍"] == "諸葛亮"
    assert table["公瑾"] == "周瑜"
    assert table["凤雏"] == "龐統"
    assert table["鳳雛"] == "龐統"
    assert table["许昌"] == "許昌"
    assert table["定军山"] == "漢中"
    for alias, wrong in {
        "曹叡": "曹丕",
        "典韋": "許褚",
        "姜维": "諸葛亮",
        "高览": "張郃",
    }.items():
        assert table.get(alias) != wrong
    assert all(len(alias) > 1 for alias in table)  # 无单字别名
    cards = parse_entity_cards_md(
        (ROOT / "corpus" / "sanguo-entity-cards.md").read_text(encoding="utf-8")
    )
    assert set(table.values()) <= {card.name for card in cards}


def _real_cards() -> list[EntityCard]:
    return parse_entity_cards_md(
        (ROOT / "corpus" / "sanguo-entity-cards.md").read_text(encoding="utf-8")
    )


def _card_by_name(cards: list[EntityCard], name: str) -> EntityCard:
    matches = [card for card in cards if card.name == name]
    assert len(matches) == 1, f"卡「{name}」应恰好 1 张，实际 {len(matches)} 张"
    return matches[0]


def _card_text(card: EntityCard) -> str:
    return "\n".join(f"{m.section_title}{m.note}" for m in card.mentions)


def test_real_cards_targeted_fixes():
    """retrieval-generation 六处定向修正回归（真实卡文件）。"""
    cards_md = (ROOT / "corpus" / "sanguo-entity-cards.md").read_text(encoding="utf-8")
    cards = parse_entity_cards_md(cards_md)

    # 1) 三顾事件卡：途中三人
    event_text = _card_text(_card_by_name(cards, "刘备两次访卧龙未遇"))
    assert "博陵崔州平" in event_text, "三顾卡缺「博陵崔州平」"
    assert ("诸葛均" in event_text) or ("諸葛均" in event_text), "三顾卡缺诸葛均"
    assert ("黄承彦" in event_text) or ("黃承彥" in event_text), "三顾卡缺黄承彦"

    # 2) 諸葛瑾卡：长兄 + 幕宾
    jin_text = _card_text(_card_by_name(cards, "諸葛瑾"))
    assert "長兄諸葛瑾" in jin_text, "諸葛瑾卡缺「長兄諸葛瑾」"
    assert "幕宾" in jin_text, "諸葛瑾卡缺「幕宾」"

    # 3) 孔融卡：第四十回，且无第八十回
    kong_text = _card_text(_card_by_name(cards, "孔融"))
    assert "第四十回" in kong_text, "孔融卡缺「第四十回」"
    assert "第八十回" not in kong_text, "孔融卡仍含「第八十回」"

    # 4) 诸葛均卡：诸葛亮之弟，且无徐庶的弟弟
    jun_text = _card_text(_card_by_name(cards, "诸葛均"))
    assert "诸葛亮之弟" in jun_text, "诸葛均卡缺「诸葛亮之弟」"
    assert "徐庶的弟弟" not in jun_text, "诸葛均卡仍含「徐庶的弟弟」"

    # 5) 全局：假事实条目已清除
    assert "孔融献歌" not in cards_md, "卡文件仍含「孔融献歌」假事实"

    # 6) 孫權/周瑜卡：删假条目后节数正确（卡块计数与 mentions 一致）
    for name, expected in (("孫權", 26), ("周瑜", 12)):
        card = _card_by_name(cards, name)
        assert len(card.mentions) == expected, f"{name}卡节数应为 {expected}"
        block = cards_md.split(f"## 人物 · {name}", 1)[1].split("## ", 1)[0]
        assert f"共 {expected} 节" in block, f"{name}卡块缺「共 {expected} 节」"
