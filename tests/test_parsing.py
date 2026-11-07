"""parsing 单元测试（§6 用例表）。"""

import io

import pytest
from reportlab.pdfgen import canvas

from app.core.parsing import (
    UnsupportedFileTypeError,
    parse_document,
    parse_markdown,
    parse_pdf,
    parse_plain_text,
)


def _make_pdf(text: str | None) -> bytes:
    """reportlab 生成单页 PDF；text 非 None 时 drawString，空白页只 showPage+save。"""
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf)
    if text is not None:
        pdf.drawString(72, 720, text)
    pdf.showPage()
    pdf.save()
    return buf.getvalue()


def test_parse_plain_text_utf8():
    assert (
        parse_document(filename="a.txt", content="hello 世界\n".encode())
        == "hello 世界\n"
    )


def test_parse_markdown_keeps_raw_syntax():
    raw = "# 标题\n\n正文 **粗体**"
    assert parse_document(filename="notes.md", content=raw.encode()) == raw


def test_parse_pdf_extracts_text():
    content = _make_pdf("Hello PDF World")
    assert "Hello PDF World" in parse_pdf(content)


def test_parse_pdf_blank_page_returns_empty():
    assert parse_pdf(_make_pdf(None)) == ""


def test_parse_unsupported_extension_raises():
    with pytest.raises(UnsupportedFileTypeError):
        parse_document(filename="a.docx", content=b"x")


def test_parse_extension_case_insensitive():
    assert parse_document(filename="A.TXT", content=b"abc") == "abc"


def test_parse_plain_text_gbk_decodes():
    text = "话说天下大势，分久必合。"
    assert parse_plain_text(text.encode("gbk")) == text


def test_parse_txt_utf8_preferred():
    # 「你好世界」的 UTF-8 字节串按 GBK 亦可解出乱码，级联须按 UTF-8 优先解出原文
    assert parse_plain_text("你好世界".encode()) == "你好世界"


def test_parse_txt_both_fail_raises():
    with pytest.raises(UnicodeDecodeError):
        parse_plain_text(b"\xff\xff")


def test_parse_markdown_gbk_still_raises():
    with pytest.raises(UnicodeDecodeError):
        parse_markdown("标题".encode("gbk"))
