"""query_expansion 单元测试（§4 用例表 + corpus-grouping 分组别名）。"""

import json
import logging

import pytest

import app.core.query_expansion as qe
from app.core.query_expansion import (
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
