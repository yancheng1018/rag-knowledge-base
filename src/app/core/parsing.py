"""文档解析：pdf/md/txt → 纯文本。"""

import io
from pathlib import Path

from pypdf import PdfReader


class UnsupportedFileTypeError(ValueError):
    """文件扩展名不在支持清单内。"""


SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".md", ".txt"})


def parse_document(*, filename: str, content: bytes) -> str:
    """按扩展名分发（大小写不敏感）；不支持 → UnsupportedFileTypeError。"""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return parse_pdf(content)
    if ext == ".md":
        return parse_markdown(content)
    if ext == ".txt":
        return parse_plain_text(content)
    raise UnsupportedFileTypeError(filename)


def parse_pdf(content: bytes) -> str:
    """PdfReader(BytesIO(content))；各页 extract_text() or ""，用 "\\n" 连接。"""
    reader = PdfReader(io.BytesIO(content))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def parse_markdown(content: bytes) -> str:
    """content.decode("utf-8")——markdown 语法原样保留，不做剥离转换。"""
    return content.decode("utf-8")


def decode_txt_bytes(content: bytes) -> str:
    """txt 级联解码：UTF-8 严格优先，失败退 GBK；双败抛 UnicodeDecodeError，由端点层映射 400。"""
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        pass
    return content.decode("gbk")


def parse_plain_text(content: bytes) -> str:
    """txt 入口：经 decode_txt_bytes 级联解码（UTF-8 → GBK）。"""
    return decode_txt_bytes(content)
