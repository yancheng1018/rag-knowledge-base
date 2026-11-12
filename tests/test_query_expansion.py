"""query_expansion 单元测试（§4 用例表）。"""

import json
import logging

from app.core.query_expansion import expand_query, load_alias_table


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


def test_load_alias_table_missing_file(tmp_path, caplog):
    missing = tmp_path / "no-such-aliases.json"

    with caplog.at_level(logging.WARNING, logger="app.core.query_expansion"):
        table = load_alias_table(str(missing))

    assert table == {}
    assert len(caplog.records) == 1
    assert str(missing) in caplog.records[0].getMessage()


def test_load_alias_table_invalid_json(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")

    assert load_alias_table(str(bad)) == {}


def test_load_alias_table_non_dict_top(tmp_path):
    bad = tmp_path / "list.json"
    bad.write_text('["卧龙", "诸葛亮"]', encoding="utf-8")

    assert load_alias_table(str(bad)) == {}


def test_load_alias_table_roundtrip(tmp_path):
    table = {"卧龙": "诸葛亮", "玄德公": "刘备"}
    path = tmp_path / "aliases.json"
    path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")

    assert load_alias_table(str(path)) == table
