"""parsing 单元测试（§6 用例表）。"""

import io

import pytest
from reportlab.pdfgen import canvas

from app.core.chunking import chunk_text_structure_aware
from app.core.parsing import (
    SUPPORTED_EXTENSIONS,
    EpubParseError,
    UnsupportedFileTypeError,
    parse_document,
    parse_epub,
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


def _xhtml(body: str, *, encoding: str = "utf-8") -> bytes:
    """合成最小 XHTML（head 含 title/style/script，用于验证跳过语义）。"""
    text = (
        f'<?xml version="1.0" encoding="{encoding}"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Book Title</title>'
        "<style>p{color:#fff}</style><script>var leaked=1;</script></head>"
        f"<body>{body}</body></html>"
    )
    return text.encode(encoding)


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


def test_parse_epub_extracts_spine_documents(build_epub):
    epub = build_epub(
        [
            (
                "OEBPS/text/one.xhtml",
                _xhtml("<h1>Alpha Heading</h1><p>First &amp; only</p>"),
            ),
            (
                "OEBPS/text/two.xhtml",
                _xhtml("<h2>Beta Heading</h2><p>Second body</p>"),
            ),
        ]
    )
    text = parse_document(filename="book.epub", content=epub)
    assert "# Alpha Heading" in text
    assert "First & only" in text
    assert "## Beta Heading" in text
    assert "Second body" in text
    assert "p{color:#fff}" not in text
    assert "var leaked=1" not in text
    assert "Book Title" not in text  # 不抽取/不合成 <title>
    assert text.index("Alpha") < text.index("Beta")


def test_parse_epub_extension_case_insensitive(build_epub):
    epub = build_epub([("OEBPS/text/one.xhtml", _xhtml("<p>Case Body</p>"))])
    assert "Case Body" in parse_document(filename="A.EPUB", content=epub)
    assert ".epub" in SUPPORTED_EXTENSIONS


def test_parse_epub_follows_spine_order(build_epub):
    epub = build_epub(
        [
            ("OEBPS/text/a.xhtml", _xhtml("<p>AAA body</p>")),
            ("OEBPS/text/b.xhtml", _xhtml("<p>BBB body</p>")),
        ],
        spine=["doc2", "doc1"],
    )
    text = parse_document(filename="book.epub", content=epub)
    assert text.index("BBB") < text.index("AAA")


def test_parse_epub_headings_feed_structure_aware_chunks(build_epub):
    body = (
        "<h1>第一回 Neutral Alpha</h1><p>甲段占位正文。</p>"
        "<h3>Section Beta</h3><p>乙段占位正文。</p>"
        "<p>第二章 Gamma 占位正文。</p>"
    )
    epub = build_epub([("OEBPS/text/one.xhtml", _xhtml(body))])
    text = parse_document(filename="book.epub", content=epub)
    assert "# 第一回 Neutral Alpha" in text
    assert "### Section Beta" in text
    assert "第二章 Gamma 占位正文。" in text
    assert "<title>" not in text

    chunks = chunk_text_structure_aware(text, chunk_size=1000, chunk_overlap=0)
    assert len(chunks) == 3
    assert chunks[0].text.startswith("# 第一回 Neutral Alpha")
    assert chunks[1].text.startswith("### Section Beta")
    assert chunks[2].text.startswith("第二章 Gamma 占位正文。")


def test_parse_epub_resolves_relative_and_escaped_hrefs(build_epub):
    epub = build_epub(
        [
            ("OEBPS/text/ch 1.xhtml", _xhtml("<p>Space Name Body</p>")),
            ("OEBPS/text/ch2.xhtml", _xhtml("<p>Parent Traversal Body</p>")),
        ],
        hrefs=["text/ch%201.xhtml", "../OEBPS/text/ch2.xhtml"],
    )
    text = parse_document(filename="book.epub", content=epub)
    assert "Space Name Body" in text
    assert "Parent Traversal Body" in text


def test_parse_epub_decodes_gbk_xhtml(build_epub):
    epub = build_epub(
        [
            (
                "OEBPS/text/gbk.xhtml",
                _xhtml("<p>中文占位正文</p>", encoding="gbk"),
            )
        ]
    )
    assert "中文占位正文" in parse_document(filename="book.epub", content=epub)


def test_parse_epub_empty_body_returns_empty(build_epub):
    epub = build_epub([("OEBPS/text/empty.xhtml", _xhtml(""))])
    assert parse_epub(epub) == ""


def test_parse_epub_non_zip_raises():
    with pytest.raises(EpubParseError):
        parse_epub(b"not a zip archive")


def test_parse_epub_missing_container_raises(build_epub):
    epub = build_epub(
        [("OEBPS/text/one.xhtml", _xhtml("<p>Body</p>"))],
        include_container=False,
    )
    with pytest.raises(EpubParseError):
        parse_epub(epub)


def test_parse_epub_missing_opf_raises(build_epub):
    epub = build_epub(
        [("OEBPS/text/one.xhtml", _xhtml("<p>Body</p>"))],
        include_opf=False,
    )
    with pytest.raises(EpubParseError):
        parse_epub(epub)


def test_parse_epub_spine_idref_missing_raises(build_epub):
    epub = build_epub(
        [("OEBPS/text/one.xhtml", _xhtml("<p>Body</p>"))],
        spine=["missing"],
    )
    with pytest.raises(EpubParseError):
        parse_epub(epub)


def test_parse_epub_undecodable_xhtml_raises(build_epub):
    epub = build_epub([("OEBPS/text/bad.xhtml", b"\xff\xff\xff")])
    with pytest.raises(EpubParseError):
        parse_epub(epub)


def test_parse_epub_encrypted_content_raises(build_epub):
    epub = build_epub(
        [("OEBPS/text/one.xhtml", _xhtml("<p>Encrypted Body</p>"))],
        encryption_uri="OEBPS/text/one.xhtml",
    )
    with pytest.raises(EpubParseError):
        parse_epub(epub)
