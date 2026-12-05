"""文档解析：pdf/md/txt/epub → 纯文本。"""

import io
import posixpath
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

from pypdf import PdfReader


class UnsupportedFileTypeError(ValueError):
    """文件扩展名不在支持清单内。"""


class EpubParseError(ValueError):
    """EPUB 解析失败（zip/container/OPF/XHTML/解码/加密内容）。"""


SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".md", ".txt", ".epub"})

CONTAINER_PATH = "META-INF/container.xml"
ENCRYPTION_PATH = "META-INF/encryption.xml"


def parse_document(*, filename: str, content: bytes) -> str:
    """按扩展名分发（大小写不敏感）；不支持 → UnsupportedFileTypeError。"""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return parse_pdf(content)
    if ext == ".md":
        return parse_markdown(content)
    if ext == ".txt":
        return parse_plain_text(content)
    if ext == ".epub":
        return parse_epub(content)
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


def parse_epub(content: bytes) -> str:
    """EPUB → 纯文本（zip 内存读取，按 spine 顺序）。

    任何底层异常统一收口为 EpubParseError，端点层映射 400 而不静默输出乱文。
    """
    try:
        return _parse_epub(content)
    except EpubParseError:
        raise
    except Exception as exc:  # zip/XML/解压/读取异常的统一出口
        raise EpubParseError("EPUB 解析失败") from exc


def _parse_epub(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        opf_path, manifest, idrefs = _read_package(archive)
        encrypted = _encrypted_paths(archive)
        documents: list[str] = []
        for idref in idrefs:
            name = _resolve_href(opf_path, manifest[idref])
            if name in encrypted:
                raise EpubParseError(f"不支持加密的 EPUB 正文条目: {name}")
            data = archive.read(name)
            parser = _XhtmlTextExtractor()
            parser.feed(_decode_xhtml(data))
            parser.close()
            text = parser.text()
            if text:
                documents.append(text)
    return "\n\n".join(documents)


def _local_name(tag: str) -> str:
    """去掉 XML 命名空间，仅保留元素本地名。"""
    return tag.rsplit("}", 1)[-1]


def _read_package(
    archive: zipfile.ZipFile,
) -> tuple[str, dict[str, str], list[str]]:
    """读 container.xml + OPF，返回 (opf_path, manifest id→href, spine idref 列表)。"""
    container = ElementTree.fromstring(archive.read(CONTAINER_PATH))
    opf_path = next(
        (
            elem.get("full-path")
            for elem in container.iter()
            if _local_name(elem.tag) == "rootfile" and elem.get("full-path")
        ),
        None,
    )
    if not opf_path:
        raise EpubParseError("container.xml 缺少 rootfile")

    opf_path = posixpath.normpath(opf_path)
    package = ElementTree.fromstring(archive.read(opf_path))
    manifest: dict[str, str] = {}
    for elem in package.iter():
        if _local_name(elem.tag) == "item":
            item_id = elem.get("id")
            href = elem.get("href")
            if item_id and href:
                manifest[item_id] = href
    idrefs = [
        elem.get("idref")
        for elem in package.iter()
        if _local_name(elem.tag) == "itemref" and elem.get("idref")
    ]
    if not idrefs:
        raise EpubParseError("OPF 缺少 spine")
    for idref in idrefs:
        if idref not in manifest:
            raise EpubParseError(f"spine 引用了不存在的 manifest 项: {idref}")
    return opf_path, manifest, idrefs


def _encrypted_paths(archive: zipfile.ZipFile) -> set[str]:
    """encryption.xml 中 CipherReference 指向的条目（按 zip 路径归一）。"""
    names = archive.namelist()
    if ENCRYPTION_PATH not in names:
        return set()
    encryption = ElementTree.fromstring(archive.read(ENCRYPTION_PATH))
    paths: set[str] = set()
    for elem in encryption.iter():
        if _local_name(elem.tag) == "CipherReference" and elem.get("URI"):
            paths.add(posixpath.normpath(unquote(elem.get("URI"))))
    return paths


def _resolve_href(opf_path: str, href: str) -> str:
    """href 相对 OPF 目录解析：去 fragment、URL 解码、normpath。"""
    target = unquote(href.split("#", 1)[0])
    return posixpath.normpath(posixpath.join(posixpath.dirname(opf_path), target))


def _decode_xhtml(data: bytes) -> str:
    """XHTML 解码级联：UTF-8 严格优先，失败退 GBK；双败 → EpubParseError。"""
    for encoding in ("utf-8", "gbk"):
        try:
            return data.decode(encoding).removeprefix("\ufeff")
        except UnicodeDecodeError:
            continue
    raise EpubParseError("XHTML 解码失败")


_HEADING_LEVELS = {f"h{level}": level for level in range(1, 7)}
_SKIP_TAGS = frozenset({"head", "style", "script"})
_BLOCK_TAGS = frozenset(
    {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "dd",
        "div",
        "dl",
        "dt",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "li",
        "main",
        "nav",
        "ol",
        "p",
        "pre",
        "section",
        "table",
        "tbody",
        "td",
        "tfoot",
        "th",
        "thead",
        "tr",
        "ul",
    }
)


class _XhtmlTextExtractor(HTMLParser):
    """XHTML → 纯文本：跳过 head/style/script，块级换行，h1–h6 加 # 前缀。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._lines: list[str] = []
        self._buffer: list[str] = []
        self._skip_tag: str | None = None
        self._heading_level: int | None = None

    def _flush(self, prefix: str = "") -> None:
        text = " ".join("".join(self._buffer).split())
        self._buffer = []
        if text:
            self._lines.append(prefix + text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skip_tag is not None:
            return
        if tag in _SKIP_TAGS:
            self._skip_tag = tag
            return
        if tag in _HEADING_LEVELS:
            self._flush()
            self._heading_level = _HEADING_LEVELS[tag]
        elif tag in _BLOCK_TAGS:
            self._flush()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skip_tag is not None:
            return
        if tag in _BLOCK_TAGS:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if self._skip_tag is not None:
            if tag == self._skip_tag:
                self._skip_tag = None
            return
        if tag in _HEADING_LEVELS:
            level = min(self._heading_level or 3, 3)
            self._flush("#" * level + " ")
            self._heading_level = None
        elif tag in _BLOCK_TAGS:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._skip_tag is None:
            self._buffer.append(data)

    def text(self) -> str:
        self._flush()
        return "\n".join(self._lines)
