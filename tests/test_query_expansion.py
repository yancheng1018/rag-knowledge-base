"""query_expansion 单元测试（§4 用例表 + corpus-grouping 分组别名）。"""

import json
import logging

import pytest

import app.core.query_expansion as qe
from app.core.query_expansion import (
    build_subqueries,
    expand_query,
    get_alias_table,
    load_alias_groups,
)


def test_expand_query_appends_canonical():
    expanded = expand_query("卧龙是谁", {"卧龙": "诸葛亮"})

    assert expanded == "卧龙是谁 诸葛亮"


def test_expand_query_no_hit_returns_original():
    query = "刘备字什么"

    expanded = expand_query(query, {"卧龙": "诸葛亮"})

    assert expanded is query


def test_expand_query_longest_alias_wins():
    # 「玄德公」与「玄德」同时命中，只计长别名
    expanded = expand_query("玄德公", {"玄德": "刘备", "玄德公": "刘玄德"})

    assert expanded == "玄德公 刘玄德"


def test_expand_query_dedup_canonical():
    expanded = expand_query("卧龙还是孔明", {"卧龙": "诸葛亮", "孔明": "诸葛亮"})

    assert expanded == "卧龙还是孔明 诸葛亮"


def test_expand_query_empty_map():
    query = "卧龙是谁"

    expanded = expand_query(query, {})

    assert expanded is query


def test_build_subqueries_two_items_expanded_with_alias():
    assert build_subqueries("谁：卧龙、凤雏", {"卧龙": "诸葛亮"}) == [
        "卧龙 诸葛亮",
        "凤雏",
    ]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("问：曹操、刘备、孙权", ["曹操", "刘备", "孙权"]),
        ("问：曹操、刘备、孙权、周瑜", ["曹操", "刘备", "孙权", "周瑜"]),
        ("问：曹操、" + "字" * 20, ["曹操", "字" * 20]),  # 20 字边界合法
    ],
    ids=["three-items", "four-items", "twenty-char-item"],
)
def test_build_subqueries_item_counts_and_lengths(query, expected):
    assert build_subqueries(query, {}) == expected


def test_build_subqueries_uses_last_colon():
    # 首个冒号后含「：」的项不合格；末冒号后两项合法 → 证明取最后一个冒号
    assert build_subqueries("谁：曹操、刘备：孙权、周瑜", {}) == ["孙权", "周瑜"]


def test_build_subqueries_halfwidth_colon():
    # 半角冒号与全角等价：分隔符可混用，均取最后一个冒号
    assert build_subqueries("谁:曹操、刘备", {}) == ["曹操", "刘备"]
    assert build_subqueries("谁：曹操、刘备:孙权、周瑜", {}) == ["孙权", "周瑜"]


def test_build_subqueries_trims_items_including_fullwidth_space():
    assert build_subqueries("谁：\u3000曹操\u3000、 刘备 ", {}) == ["曹操", "刘备"]


def test_build_subqueries_exact_dedup_keeps_first_order():
    assert build_subqueries("谁：卧龙、凤雏、卧龙", {"卧龙": "诸葛亮"}) == [
        "卧龙 诸葛亮",
        "凤雏",
    ]


def test_build_subqueries_strips_trailing_period():
    # 整段末尾的句号是句末标点，不是项内标点，先剥再切分
    assert build_subqueries(
        "请按时间先后顺序排列以下三场战役：猇亭、官渡、赤壁。", {}
    ) == ["猇亭", "官渡", "赤壁"]


def test_build_subqueries_strips_trailing_period_before_expand():
    assert build_subqueries(
        "请按时间先后顺序排列：刘备称帝、曹丕篡汉。", {"刘备": "劉備"}
    ) == ["刘备称帝 劉備", "曹丕篡汉"]


def test_build_subqueries_strips_trailing_question_mark():
    assert build_subqueries("谁：曹操、刘备？", {}) == ["曹操", "刘备"]


def test_build_subqueries_strips_trailing_period_and_space():
    # 「。+空格」：句末标点后还有空白，两端一起剥
    assert build_subqueries("谁：曹操、刘备。 ", {}) == ["曹操", "刘备"]


def test_build_subqueries_strips_trailing_period_and_right_quote():
    # 「。+右引号」：句末标点与引号都在右端，一起剥
    assert build_subqueries("谁：曹操、刘备。」", {}) == ["曹操", "刘备"]


def test_build_subqueries_strips_wrapping_quotes():
    # 整体引号包裹：左右引号剥掉后正常枚举
    assert build_subqueries("谁：「曹操、刘备」", {}) == ["曹操", "刘备"]


def test_build_subqueries_inner_quotes_still_split_on_delimiter():
    # 段内引号不在段两端：按「、」正常切分，中间项引号随项保留
    assert build_subqueries("谁：曹操、「刘备」、孙权", {}) == [
        "曹操",
        "「刘备」",
        "孙权",
    ]


def test_build_subqueries_inner_comma_invalid_even_with_wrapping_quotes():
    # 整体引号剥掉后项内逗号仍判废
    assert build_subqueries("谁：“曹操，刘备、孙权”", {}) == []


@pytest.mark.parametrize(
    "query",
    [
        "谁：曹操、刘备、孙权、周瑜、诸葛亮。",  # 5 项 + 句末句号
        "谁：曹操。",  # 1 项 + 句末句号
        "谁：曹操，刘备、孙权。",  # 项内逗号 + 句末句号（项内标点仍判废）
    ],
    ids=["five-items-trailing-period", "one-item-trailing-period", "inner-comma"],
)
def test_build_subqueries_trailing_period_still_invalid(query):
    assert build_subqueries(query, {}) == []


@pytest.mark.parametrize(
    "query",
    [
        "曹操、刘备",  # 无冒号
        "谁：曹操",  # 1 项
        "谁：曹操、刘备、孙权、周瑜、诸葛亮",  # 5 项
        "谁：曹操、、刘备",  # 空项
        "谁：曹操、",  # 尾空项
        "谁：曹、刘备",  # 1 字项
        "谁：曹操、" + "字" * 21,  # 21 字项
    ],
    ids=[
        "no-colon",
        "one-item",
        "five-items",
        "empty-item",
        "trailing-empty-item",
        "one-char-item",
        "twenty-one-char-item",
    ],
)
def test_build_subqueries_invalid_returns_empty(query):
    assert build_subqueries(query, {}) == []


@pytest.mark.parametrize(
    "mark",
    list("，。；？！,.;?!"),
    ids=[
        "comma",
        "period",
        "semicolon",
        "question",
        "exclamation",
        "comma-half",
        "period-half",
        "semicolon-half",
        "question-half",
        "exclamation-half",
    ],
)
def test_build_subqueries_sentence_punctuation_returns_empty(mark):
    # 「：」/「:」是分隔符（末冒号截断），不可能出现在项内，故只测其余句子标点
    assert build_subqueries(f"谁：曹操{mark}刘备、孙权", {}) == []


def test_load_alias_groups_missing_file(tmp_path, caplog):
    missing = tmp_path / "no-such-aliases.json"

    with caplog.at_level(logging.WARNING, logger="app.core.query_expansion"):
        groups = load_alias_groups(str(missing))

    assert groups == {}
    assert len(caplog.records) == 1
    assert str(missing) in caplog.records[0].getMessage()


def test_load_alias_groups_invalid_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")

    assert load_alias_groups(str(bad)) == {}


def test_load_alias_groups_non_dict_top(tmp_path):
    bad = tmp_path / "list.json"
    bad.write_text('["卧龙", "诸葛亮"]', encoding="utf-8")

    assert load_alias_groups(str(bad)) == {}


def test_load_alias_groups_flat_wraps_default(tmp_path):
    table = {"卧龙": "诸葛亮", "玄德公": "刘备"}
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")

    assert load_alias_groups(str(path)) == {"default": table}


def test_load_alias_groups_empty_dict_is_default_group(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("{}", encoding="utf-8")

    assert load_alias_groups(str(path)) == {"default": {}}


def test_load_alias_groups_grouped_roundtrip(tmp_path):
    groups = {
        "default": {"卧龙": "诸葛亮"},
        "alpha": {"仲达": "司马懿"},
    }
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps(groups, ensure_ascii=False), encoding="utf-8")

    assert load_alias_groups(str(path)) == groups


def test_load_alias_groups_keeps_grouped_without_default(tmp_path, caplog):
    groups = {"alpha": {"仲达": "司马懿"}}
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps(groups, ensure_ascii=False), encoding="utf-8")

    with caplog.at_level(logging.WARNING, logger="app.core.query_expansion"):
        loaded = load_alias_groups(str(path))

    assert loaded == groups
    # 缺 default 组 warning 不含组名（私轨组名不入日志）
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "alpha" not in warnings[0]


def test_load_alias_groups_mixed_top_level_is_bad(tmp_path, caplog):
    path = tmp_path / "mixed.json"
    path.write_text(
        json.dumps({"default": {"a": "b"}, "alpha": "str"}, ensure_ascii=False),
        encoding="utf-8",
    )

    with caplog.at_level(logging.WARNING, logger="app.core.query_expansion"):
        loaded = load_alias_groups(str(path))

    assert loaded == {}
    assert len(caplog.records) == 1


def test_load_alias_groups_non_str_inner_value_is_bad(tmp_path, caplog):
    path = tmp_path / "bad-inner.json"
    path.write_text(
        json.dumps({"default": {"a": 1}}, ensure_ascii=False), encoding="utf-8"
    )

    with caplog.at_level(logging.WARNING, logger="app.core.query_expansion"):
        loaded = load_alias_groups(str(path))

    assert loaded == {}
    assert len(caplog.records) == 1


def test_load_alias_groups_non_dict_group_is_bad(tmp_path, caplog):
    path = tmp_path / "bad-group.json"
    path.write_text(
        json.dumps({"default": {"a": "b"}, "alpha": 1}, ensure_ascii=False),
        encoding="utf-8",
    )

    with caplog.at_level(logging.WARNING, logger="app.core.query_expansion"):
        loaded = load_alias_groups(str(path))

    assert loaded == {}
    assert len(caplog.records) == 1


def test_load_alias_groups_log_reports_counts_only(tmp_path, caplog):
    groups = {"default": {"卧龙": "诸葛亮"}, "alpha": {"仲达": "司马懿"}}
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps(groups, ensure_ascii=False), encoding="utf-8")

    with caplog.at_level(logging.INFO, logger="app.core.query_expansion"):
        load_alias_groups(str(path))

    messages = [r.getMessage() for r in caplog.records]
    assert any("2 组" in m and "2 条" in m for m in messages)
    # 日志只报组数/条数，不打印组名
    for message in messages:
        assert "alpha" not in message
        assert "default" not in message


@pytest.fixture
def groups(monkeypatch):
    data = {
        "b": {"x": "B", "y": "B2"},
        "a": {"x": "A"},
    }
    monkeypatch.setattr(qe, "ALIAS_GROUPS", data)
    return data


def test_alias_table_none_returns_union_sorted_override(groups):
    # 按语料键排序（a 后 b），后者覆盖前者的同别名
    assert get_alias_table() == {"x": "B", "y": "B2"}


def test_alias_table_explicit_group(groups):
    assert get_alias_table("a") == {"x": "A"}


def test_alias_table_missing_group_is_empty_no_fallback(groups):
    assert get_alias_table("missing") == {}


def test_get_alias_groups_cached_once(monkeypatch):
    calls: list[str] = []

    def fake_load(path: str) -> dict[str, dict[str, str]]:
        calls.append(path)
        return {"default": {"a": "b"}}

    monkeypatch.setattr(qe, "ALIAS_GROUPS", None)
    monkeypatch.setattr(qe, "load_alias_groups", fake_load)

    assert qe.get_alias_groups() == {"default": {"a": "b"}}
    assert qe.get_alias_groups() == {"default": {"a": "b"}}
    assert len(calls) == 1


def _load_flat_aliases(name: str) -> dict[str, str]:
    with open(f"corpus/{name}", encoding="utf-8") as f:
        return json.load(f)


def test_repo_grouped_file_matches_flat_sources():
    groups = load_alias_groups("corpus/aliases.json")

    assert list(groups) == ["default", "xiyouji"]
    assert groups["default"] == _load_flat_aliases("sanguo-aliases.json")
    assert groups["xiyouji"] == _load_flat_aliases("xiyouji-aliases.json")


def test_repo_unfiltered_alias_union_is_sorted_group_merge(monkeypatch):
    groups = load_alias_groups("corpus/aliases.json")
    monkeypatch.setattr(qe, "ALIAS_GROUPS", groups)

    expected: dict[str, str] = {}
    for name in sorted(groups):
        expected.update(groups[name])

    assert get_alias_table() == expected


def test_repo_explicit_group_selection():
    assert get_alias_table("xiyouji") == _load_flat_aliases("xiyouji-aliases.json")
    assert get_alias_table("default") == _load_flat_aliases("sanguo-aliases.json")
    assert get_alias_table("missing") == {}
