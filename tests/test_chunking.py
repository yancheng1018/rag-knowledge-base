"""chunking 单元测试（§6 用例表）。"""

import itertools

import pytest

from app.core.chunking import chunk_text, chunk_text_structure_aware


def test_chunk_empty_text_returns_empty():
    assert chunk_text("", chunk_size=800, chunk_overlap=120) == []


def test_chunk_whitespace_only_returns_empty():
    assert chunk_text("  \n\t ", chunk_size=800, chunk_overlap=120) == []


def test_chunk_short_text_single_chunk():
    chunks = chunk_text("abcdef", chunk_size=10, chunk_overlap=2)
    assert len(chunks) == 1
    assert chunks[0].text == "abcdef"
    assert chunks[0].char_start == 0
    assert chunks[0].char_end == 6
    assert chunks[0].index == 0


def test_chunk_sizes_and_count():
    chunks = chunk_text("x" * 100, chunk_size=30, chunk_overlap=10)
    assert len(chunks) == 5
    assert [len(c.text) for c in chunks] == [30, 30, 30, 30, 20]
    assert chunks[-1].char_end == 100


def test_chunk_overlap_and_coverage():
    text = "0123456789"
    chunks = chunk_text(text, chunk_size=4, chunk_overlap=2)
    assert [c.text for c in chunks] == ["0123", "2345", "4567", "6789"]
    for c in chunks:
        assert c.text == text[c.char_start : c.char_end]
    for prev, nxt in itertools.pairwise(chunks):
        assert prev.text[2:] == nxt.text[:2]


def test_chunk_invalid_params_raise():
    for size, overlap in [(0, 0), (10, 10), (-1, 0), (10, -1)]:
        with pytest.raises(ValueError):
            chunk_text("abc", chunk_size=size, chunk_overlap=overlap)


def test_chunk_indices_sequential():
    chunks = chunk_text("x" * 100, chunk_size=30, chunk_overlap=10)
    assert [c.index for c in chunks] == list(range(len(chunks)))


def _three_section_text(n: int) -> str:
    return (
        "第一回 宴桃园豪杰三结义\n"
        + "甲" * n
        + "\n第二回 张翼德怒鞭督邮\n"
        + "乙" * n
        + "\n第三回 议温明董卓叱丁原\n"
        + "丙" * n
    )


def test_chunk_structure_sections_never_cross_boundary():
    text = _three_section_text(100)
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) == 3
    section_starts = [text.index(h) for h in ("第一回", "第二回", "第三回")]
    section_ends = section_starts[1:] + [len(text)]
    for chunk, sec_start, sec_end in zip(chunks, section_starts, section_ends):
        assert chunk.char_start >= sec_start
        assert chunk.char_end <= sec_end
    for chunk, heading in zip(chunks, ("第一回", "第二回", "第三回")):
        assert chunk.text.startswith(heading)


def test_chunk_structure_oversize_section_windows_inside():
    text = "第一回 宴桃园豪杰三结义\n" + "甲" * 2000
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.char_start >= 0
        assert chunk.char_end <= len(text)
        assert chunk.text == text[chunk.char_start : chunk.char_end]
    assert chunks[0].char_start == 0
    assert chunks[0].text.startswith("第一回")


def test_chunk_structure_no_headings_equals_chunk_text():
    text = "甲" * 2500
    mine = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    base = chunk_text(text, chunk_size=800, chunk_overlap=120)
    assert [(c.index, c.text, c.char_start, c.char_end) for c in mine] == [
        (c.index, c.text, c.char_start, c.char_end) for c in base
    ]


def test_chunk_structure_preamble_chunked_separately():
    text = "甲" * 900 + "\n第一回 宴桃园豪杰三结义\n" + "乙" * 100
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) >= 2
    assert chunks[0].char_start == 0
    for chunk in chunks[:-1]:
        assert "第一回" not in chunk.text
    assert chunks[-1].text.startswith("第一回")
    assert "甲" not in chunks[-1].text


def test_chunk_structure_indices_sequential():
    text = _three_section_text(900)
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_chunk_structure_invariant_text_equals_slice():
    text = _three_section_text(900)
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) > 3
    for chunk in chunks:
        assert chunk.text == text[chunk.char_start : chunk.char_end]


def test_chunk_structure_heading_numeral_forms():
    text = "第1回 桃园结义\n" + "甲" * 10 + "\n第102章 北伐中原\n" + "乙" * 10
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) == 2
    assert chunks[0].text.startswith("第1回")
    assert chunks[1].text.startswith("第102章")


def test_chunk_structure_ignores_false_heading():
    text = "甲" * 300 + "\n第二次回忆录热潮兴起\n" + "乙" * 300
    mine = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    base = chunk_text(text, chunk_size=800, chunk_overlap=120)
    assert [(c.index, c.text, c.char_start, c.char_end) for c in mine] == [
        (c.index, c.text, c.char_start, c.char_end) for c in base
    ]


def test_chunk_structure_aware_md_headings():
    text = "# 总\nA\n## 卡1\nB\n## 卡2\nC"
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) == 3  # md 标题切节
    assert chunks[0].text.startswith("# 总")
    assert chunks[1].text.startswith("## 卡1")  # 标题随其节首块
    assert chunks[2].text.startswith("## 卡2")
    for chunk in chunks:
        assert chunk.text == text[chunk.char_start : chunk.char_end]


def test_chunk_structure_aware_dedup_shared_start():
    text = "## 第一回 x\nA\n第二回 y\nB"
    chunks = chunk_text_structure_aware(text, chunk_size=800, chunk_overlap=120)
    assert len(chunks) == 2  # 两正则同 start 只切一次
    assert chunks[0].text.startswith("## 第一回 x")
    assert chunks[1].text.startswith("第二回 y")
    starts = [c.char_start for c in chunks]
    assert len(starts) == len(set(starts))  # bounds 无重复起点
    for chunk in chunks:
        assert chunk.text == text[chunk.char_start : chunk.char_end]
