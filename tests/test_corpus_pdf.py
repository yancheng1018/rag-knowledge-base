"""corpus_pdf 单元测试（§7 用例表）：宽度换行 + PDF 构建/回环（本地纯计算，无外部服务）。"""

import io

import pytest
from pypdf import PdfReader

from app.core.corpus_pdf import build_pdf_bytes, wrap_line


def _extract_normalized(pdf_bytes: bytes) -> str:
    """跨页拼接提取文本并去全部空白（镜像探针回环口径）。"""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    extracted = "".join(page.extract_text() or "" for page in reader.pages)
    return "".join(extracted.split())


def test_wrap_line_cjk_exact_budget():
    # 用例 1：80 个全角字、预算 39.0 → 3 段（39/39/2）；段长不超预算且不丢字符
    line = "國" * 80
    segments = wrap_line(line, 39.0)
    assert [len(seg) for seg in segments] == [39, 39, 2]
    assert all(len(seg) <= 39 for seg in segments)
    assert "".join(segments) == line


def test_wrap_line_ascii_half_width():
    # 用例 2：半角计 0.5——10 字符=5.0 单位恰不断，20 个 'a' → 2 段（10/10）
    segments = wrap_line("a" * 20, 5.0)
    assert [len(seg) for seg in segments] == [10, 10]
    assert "".join(segments) == "a" * 20


def test_wrap_line_empty_line():
    # 用例 3：空行保形不丢
    assert wrap_line("", 10.0) == [""]


def test_build_pdf_roundtrip_cjk():
    # 用例 4：3 行小语料 → PDF 回环提取（镜像探针：STSong-Light 非嵌入 CID 逐字保真）
    text = (
        "第一回 宴桃园豪杰三结义\n"
        "话说天下大势，分久必合，合久必分。\n"
        "桃园三结义誓同生死"
    )
    normalized = _extract_normalized(build_pdf_bytes(text))
    assert "第一回" in normalized
    assert "宴桃园豪杰三结义" in normalized
    assert "分久必合，合久必分" in normalized


def test_build_pdf_multipage_no_loss():
    # 用例 5：3000+ 字长文 → 多页 PDF；跨页拼接提取同时含首、末标志串
    middle = (
        "話說天下大勢分久必合合久必分週末七國分爭併入於秦及秦滅之後楚漢分爭併入於漢"
        * 90
    )
    text = "开篇标志甲乙丙丁\n" + middle + "\n收束标志戊己庚辛"
    assert len(text) >= 3000
    pdf_bytes = build_pdf_bytes(text)
    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 2
    normalized = _extract_normalized(pdf_bytes)
    assert "开篇标志甲乙丙丁" in normalized
    assert "收束标志戊己庚辛" in normalized


def test_build_pdf_empty_raises():
    # 用例 6：空/全空白输入抛 ValueError（参数非法先例：chunking 口径）
    with pytest.raises(ValueError):
        build_pdf_bytes("")
    with pytest.raises(ValueError):
        build_pdf_bytes(" \n  ")


def test_build_pdf_idempotent_font_register():
    # 用例 7：连续调用 ×2，字体注册幂等不炸（第二次调用正常返回）
    first = build_pdf_bytes("测试文本一")
    second = build_pdf_bytes("测试文本二")
    assert first.startswith(b"%PDF")
    assert second.startswith(b"%PDF")
