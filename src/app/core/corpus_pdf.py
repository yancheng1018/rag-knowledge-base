"""语料 PDF 构建：纯文本 → A4 逐行排版 PDF（STSong-Light 非嵌入 CID 字体）。

零字体文件、零许可负担：reportlab 内置 CID 字体按引用嵌入，
pypdf extract_text 回环逐字保真（corpus-dual-track 规划期探针已证）。
"""

import io

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas

CJK_FONT_NAME = (
    "STSong-Light"  # reportlab 内置 CID 字体：非嵌入、零字体文件、零许可负担
)

A4_WIDTH, A4_HEIGHT = A4


def char_width_units(ch: str) -> float:
    """全角（含 CJK、全角空格与标点）=1.0，其余（ASCII/半角）=0.5。"""
    return 0.5 if ord(ch) < 0x80 else 1.0


def wrap_line(line: str, max_units: float) -> list[str]:
    """按宽度预算断行：累计 units 超 max_units 即断；空行返回 [""]。

    不丢字符——"".join(结果) == line（无空白归一，原样保留）。
    """
    if line == "":
        return [""]
    segments: list[str] = []
    current: list[str] = []
    current_units = 0.0
    for ch in line:
        width = char_width_units(ch)
        if current and current_units + width > max_units:
            segments.append("".join(current))
            current = [ch]
            current_units = width
        else:
            current.append(ch)
            current_units += width
    segments.append("".join(current))
    return segments


def build_pdf_bytes(
    text: str,
    *,
    font_size: float = 12.0,
    margin: float = 60.0,
    line_gap: float = 8.0,
) -> bytes:
    """A4 竖排逐行 drawString。

    - 行预算 = (A4 宽 - 2*margin) / font_size（全角单位，默认 ≈39.6）。
    - 行距 = font_size + line_gap（默认 20pt，A4 正文区默认 ≈36 行/页）。
    - y < margin 即 showPage 换页、y 重置（换页后须重设 setFont）。
    - text 为空/全空白 → ValueError。
    - 字体注册幂等：CJK_FONT_NAME not in pdfmetrics.getRegisteredFontNames()
      才 register（多次调用安全）。
    """
    if not text.strip():
        raise ValueError("text is empty or whitespace-only")
    budget = (A4_WIDTH - 2 * margin) / font_size
    lines = [seg for line in text.split("\n") for seg in wrap_line(line, budget)] or [
        ""
    ]
    if CJK_FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(UnicodeCIDFont(CJK_FONT_NAME))
    buf = io.BytesIO()
    pdf = Canvas(buf, pagesize=A4)
    pdf.setFont(CJK_FONT_NAME, font_size)
    y = A4_HEIGHT - margin
    for line in lines:
        if y < margin:
            pdf.showPage()
            pdf.setFont(CJK_FONT_NAME, font_size)
            y = A4_HEIGHT - margin
        if line:
            pdf.drawString(margin, y, line)
        y -= font_size + line_gap
    pdf.save()
    return buf.getvalue()
