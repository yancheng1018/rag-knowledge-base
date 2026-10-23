"""chunking 单元测试（§6 用例表）。"""

import itertools

import pytest

from app.core.chunking import chunk_text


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
