import io
import posixpath
import zipfile
from collections.abc import Iterator
from xml.sax.saxutils import escape

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.embedding import EmbeddingError
from app.core.generation import GenerationError, GenerationReply
from app.core.rerank import RerankError, RerankResult
from app.core.storage import SearchHit, StorageError
from app.core.tools import ToolError, ToolResult, ToolSpec
from app.main import app


@pytest.fixture
def application() -> FastAPI:
    return app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def build_epub():
    """内存合成最小 EPUB（BytesIO/zipfile，无磁盘文件）；返回 bytes 工厂。

    documents 为 (zip 条目路径, 字节内容) 列表，manifest id 依次为 doc1..docN；
    hrefs 可覆盖 manifest href（默认取相对 opf_path 目录的条目路径）。
    """

    def _build(
        documents: list[tuple[str, bytes]],
        *,
        opf_path: str = "OEBPS/content.opf",
        include_container: bool = True,
        include_opf: bool = True,
        spine: list[str] | None = None,
        hrefs: list[str] | None = None,
        encryption_uri: str | None = None,
    ) -> bytes:
        ids = [f"doc{index}" for index in range(1, len(documents) + 1)]
        spine_ids = spine if spine is not None else ids
        opf_dir = posixpath.dirname(opf_path)
        manifest_hrefs = (
            hrefs
            if hrefs is not None
            else [posixpath.relpath(path, opf_dir) for path, _ in documents]
        )
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
            if include_container:
                archive.writestr(
                    "META-INF/container.xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<container version="1.0" '
                    'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                    "<rootfiles>"
                    f'<rootfile full-path="{escape(opf_path)}" '
                    'media-type="application/oebps-package+xml"/>'
                    "</rootfiles></container>",
                )
            if include_opf:
                items = "".join(
                    f'<item id="{item_id}" href="{escape(href)}" '
                    'media-type="application/xhtml+xml"/>'
                    for item_id, href in zip(ids, manifest_hrefs)
                )
                itemrefs = "".join(
                    f'<itemref idref="{escape(item_id)}"/>' for item_id in spine_ids
                )
                archive.writestr(
                    opf_path,
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
                    "<manifest>" + items + "</manifest>"
                    "<spine>" + itemrefs + "</spine></package>",
                )
            if encryption_uri is not None:
                archive.writestr(
                    "META-INF/encryption.xml",
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<encryption xmlns="urn:oasis:names:tc:opendocument:'
                    'xmlns:container" xmlns:enc="http://www.w3.org/2001/04/xmlenc#">'
                    "<enc:EncryptedData><enc:CipherData>"
                    f'<enc:CipherReference URI="{escape(encryption_uri)}"/>'
                    "</enc:CipherData></enc:EncryptedData></encryption>",
                )
            for path, data in documents:
                archive.writestr(path, data)
        return buffer.getvalue()

    return _build


class FakeEmbedder:
    """记录调用；可注入失败。"""

    def __init__(self, *, error: EmbeddingError | None = None) -> None:
        self.calls: list[list[str]] = []
        self.error = error

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        if self.error is not None:
            raise self.error
        return [[0.1, 0.2] for _ in texts]


class FakeStore:
    """返回预设 hits；记录调用；可注入失败。"""

    def __init__(
        self,
        hits: list[SearchHit] | None = None,
        *,
        error: StorageError | None = None,
    ) -> None:
        self.calls: list[tuple[list[float], int]] = []
        self.hybrid_calls: list[tuple[list[float], str, int, str | None]] = []
        self.hits = hits if hits is not None else []
        self.error = error

    def search_documents(
        self, query_vector: list[float], limit: int
    ) -> list[SearchHit]:
        self.calls.append((query_vector, limit))
        if self.error is not None:
            raise self.error
        return list(self.hits)

    def search_documents_hybrid(
        self,
        query_vector: list[float],
        query_text: str,
        limit: int,
        corpus: str | None = None,
    ) -> list[SearchHit]:
        self.hybrid_calls.append((query_vector, query_text, limit, corpus))
        if self.error is not None:
            raise self.error
        return list(self.hits)


class FakeReranker:
    """返回预设结果；记录调用；可注入失败。"""

    def __init__(
        self,
        results: list[RerankResult] | None = None,
        *,
        error: RerankError | None = None,
    ) -> None:
        self.calls: list[dict] = []
        self.results = results if results is not None else []
        self.error = error

    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]:
        self.calls.append(
            {"query": query, "documents": list(documents), "top_n": top_n}
        )
        if self.error is not None:
            raise self.error
        return list(self.results)


class FakeGenerator:
    """返回预设答案；记录调用；可注入失败或按序返回 tool_calls。"""

    def __init__(
        self,
        answer: str = "基于资料的生成答案",
        *,
        error: GenerationError | None = None,
        tool_replies: list[GenerationReply] | None = None,
    ) -> None:
        self.calls: list[list[dict]] = []
        self.tool_calls: list[tuple[list[dict], list[dict]]] = []
        self.answer = answer
        self.error = error
        self.tool_replies = list(tool_replies or [])

    def generate(self, messages: list[dict]) -> str:
        self.calls.append([dict(m) for m in messages])
        if self.error is not None:
            raise self.error
        return self.answer

    def generate_with_tools(
        self, messages: list[dict], tools: list[dict]
    ) -> GenerationReply:
        self.tool_calls.append(([dict(m) for m in messages], list(tools)))
        if self.error is not None:
            raise self.error
        if self.tool_replies:
            return self.tool_replies.pop(0)
        return GenerationReply(content=self.answer, tool_calls=[])


class FakeToolClient:
    """返回预设工具/结果；记录调用；可分别注入发现/调用失败。"""

    def __init__(
        self,
        tools: list[ToolSpec] | None = None,
        *,
        list_error: ToolError | None = None,
        call_error: ToolError | None = None,
        results: list[ToolResult] | None = None,
    ) -> None:
        self.tools = list(tools or [])
        self.list_error = list_error
        self.call_error = call_error
        self.results = list(results or [])
        self.list_calls = 0
        self.calls: list[tuple[str, dict]] = []

    def list_tools(self) -> list[ToolSpec]:
        self.list_calls += 1
        if self.list_error is not None:
            raise self.list_error
        return list(self.tools)

    def call_tool(self, name: str, arguments: dict) -> ToolResult:
        self.calls.append((name, dict(arguments)))
        if self.call_error is not None:
            raise self.call_error
        if self.results:
            return self.results.pop(0)
        return ToolResult(text="外部结果", structured_content=None, is_error=False)


def search_spec() -> ToolSpec:
    return ToolSpec(
        name="search",
        description="搜索互联网",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "max_results": {"type": "integer"},
            },
            "required": ["query"],
        },
    )


def ddg_result() -> ToolResult:
    text = (
        "Found 2 search results:\n\n"
        "1. 三国演义 - 维基百科 (zh.wikipedia.org)\n"
        "   URL: https://zh.wikipedia.org/wiki/三国演义\n"
        "   Summary: 《三国演义》是元末明初的长篇小说。\n\n"
        "2. 三国演义_CCTV (cctv.com)\n"
        "   URL: https://tv.cctv.com/example.shtml\n"
        "   Summary: 电视剧简介。\n"
    )
    return ToolResult(text=text, structured_content={"result": text}, is_error=False)


def _hit(i: int) -> SearchHit:
    return SearchHit(
        doc_id=f"doc{i}",
        filename="a.txt",
        chunk_index=i,
        chunk_text=f"第 {i} 块文本",
        char_start=0,
        char_end=10,
        score=0.5,
    )
