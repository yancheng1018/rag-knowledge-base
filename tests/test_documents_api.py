"""documents 端点单元测试（§6 用例表，fake 依赖注入）。"""

import io
import re

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.api.documents import get_embedding_client, get_store
from app.config import settings
from app.core.chunking import Chunk
from app.core.embedding import EmbeddingError
from app.core.storage import DocumentRecord, StorageError
from app.main import app


class FakeEmbeddingClient:
    """记录调用；可注入失败或错误维度。"""

    def __init__(
        self,
        *,
        error: EmbeddingError | None = None,
        dimensions: int | None = None,
    ) -> None:
        self.calls: list[list[str]] = []
        self._error = error
        self._dimensions = (
            dimensions if dimensions is not None else settings.embedding_dimensions
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        if self._error is not None:
            raise self._error
        return [[float(len(t))] * self._dimensions for t in texts]


class FakeStore:
    """内存 dict 存 record+points；实现 VectorStore 四方法与同一排序语义。"""

    def __init__(self) -> None:
        self.docs: dict[str, DocumentRecord] = {}
        self.points: dict[str, list[tuple[Chunk, list[float]]]] = {}
        self.upsert_calls = 0
        self.upsert_error: StorageError | None = None

    def upsert_document(
        self, record: DocumentRecord, chunks: list[Chunk], vectors: list[list[float]]
    ) -> None:
        self.upsert_calls += 1
        if self.upsert_error is not None:
            raise self.upsert_error
        self.docs[record.doc_id] = record
        self.points[record.doc_id] = list(zip(chunks, vectors))

    def list_documents(self) -> list[DocumentRecord]:
        records = sorted(self.docs.values(), key=lambda r: r.doc_id)
        records.sort(key=lambda r: r.uploaded_at, reverse=True)
        return records

    def get_document(self, doc_id: str) -> DocumentRecord | None:
        return self.docs.get(doc_id)

    def delete_document(self, doc_id: str) -> bool:
        return self.docs.pop(doc_id, None) is not None


@pytest.fixture
def api():
    embedding = FakeEmbeddingClient()
    store = FakeStore()
    app.dependency_overrides[get_embedding_client] = lambda: embedding
    app.dependency_overrides[get_store] = lambda: store
    with TestClient(app) as client:
        yield client, embedding, store
    app.dependency_overrides.clear()


@pytest.fixture
def read_only_api(api, monkeypatch):
    """read_only=true 的请求语境；handler 运行时读 settings，故无需重建 app。"""
    client, embedding, store = api
    monkeypatch.setattr(settings, "read_only", True)
    yield client, embedding, store


def _make_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf)
    pdf.drawString(72, 720, text)
    pdf.showPage()
    pdf.save()
    return buf.getvalue()


def _epub_xhtml(body: str) -> bytes:
    return (
        '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>T</title></head>'
        f"<body>{body}</body></html>"
    ).encode()


def test_upload_txt_returns_201_and_record(api):
    client, embedding, store = api
    content = "字" * 200
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", content.encode(), "text/plain")}
    )
    assert resp.status_code == 201
    record = resp.json()
    assert re.fullmatch(r"[0-9a-f]{32}", record["doc_id"])
    assert record["filename"] == "a.txt"
    assert record["size_bytes"] == len(content.encode())
    assert record["chunk_count"] >= 1
    assert record["total_chars"] == 200
    doc_id = record["doc_id"]
    chunks, vectors = zip(*store.points[doc_id])
    assert len(vectors) == record["chunk_count"]
    assert all(len(v) == settings.embedding_dimensions for v in vectors)
    assert list(embedding.calls[0]) == [c.text for c in chunks]


def test_upload_with_corpus_returns_trimmed_label(api):
    client, _, store = api
    resp = client.post(
        "/api/documents",
        files={"file": ("a.txt", "正文".encode(), "text/plain")},
        data={"corpus": "  alpha  "},
    )
    assert resp.status_code == 201
    record = resp.json()
    # strip 后写入；区分大小写
    assert record["corpus"] == "alpha"
    assert store.docs[record["doc_id"]].corpus == "alpha"


def test_upload_corpus_missing_or_blank_defaults(api):
    client, _, store = api
    for data in (None, {"corpus": "   "}):
        kwargs = {"data": data} if data is not None else {}
        resp = client.post(
            "/api/documents",
            files={"file": ("a.txt", "正文".encode(), "text/plain")},
            **kwargs,
        )
        assert resp.status_code == 201
        record = resp.json()
        assert record["corpus"] == "default"
        assert store.docs[record["doc_id"]].corpus == "default"


def test_upload_corpus_over_64_returns_422(api):
    client, embedding, store = api
    resp = client.post(
        "/api/documents",
        files={"file": ("a.txt", "正文".encode(), "text/plain")},
        data={"corpus": "x" * 65},
    )
    assert resp.status_code == 422
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_read_only_403_takes_priority_over_corpus_too_long(read_only_api):
    client, embedding, store = read_only_api
    resp = client.post(
        "/api/documents",
        files={"file": ("a.txt", "正文".encode(), "text/plain")},
        data={"corpus": "x" * 65},
    )
    assert resp.status_code == 403
    assert resp.json()["detail"] == "只读实例不允许上传文档"
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_upload_md_and_pdf_dispatch(api):
    client, _, store = api
    resp = client.post(
        "/api/documents",
        files={"file": ("n.md", "# 标题\n正文".encode(), "text/markdown")},
    )
    assert resp.status_code == 201
    md_doc = resp.json()
    stored_chunks = [c for c, _ in store.points[md_doc["doc_id"]]]
    assert "".join(c.text for c in stored_chunks) == "# 标题\n正文"
    assert md_doc["doc_id"] in store.docs

    pdf_content = _make_pdf("Hello PDF World")
    resp = client.post(
        "/api/documents", files={"file": ("n.pdf", pdf_content, "application/pdf")}
    )
    assert resp.status_code == 201
    pdf_doc = resp.json()
    pdf_chunks = [c for c, _ in store.points[pdf_doc["doc_id"]]]
    assert "".join(c.text for c in pdf_chunks).strip() != ""
    assert pdf_doc["doc_id"] in store.docs


def test_upload_unsupported_extension_returns_415(api):
    client, _, store = api
    resp = client.post(
        "/api/documents", files={"file": ("f.docx", b"whatever", "application/msword")}
    )
    assert resp.status_code == 415
    assert "f.docx" in resp.json()["detail"]
    assert "pdf/md/txt" in resp.json()["detail"]
    assert "epub" in resp.json()["detail"]
    assert store.upsert_calls == 0


def test_upload_non_utf8_txt_returns_400(api):
    # 契约变更（corpus-foundation D14）：双败才 400，detail 语义更新
    client, embedding, store = api
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", b"\xff\xff", "text/plain")}
    )
    assert resp.status_code == 400
    assert (
        resp.json()["detail"]
        == "md/txt 内容编码不受支持（md 仅 UTF-8，txt 亦接受 GBK）"
    )
    assert resp.status_code not in (415, 422)
    assert store.upsert_calls == 0
    assert embedding.calls == []


def test_upload_gbk_txt_returns_201_and_record(api):
    client, _, store = api
    text = (
        "第一回 宴桃园豪杰三结义\n"
        + "甲" * 100
        + "\n第二回 张翼德怒鞭督邮\n"
        + "乙" * 100
    )
    resp = client.post(
        "/api/documents",
        files={"file": ("a.txt", text.encode("gbk"), "text/plain")},
    )
    assert resp.status_code == 201
    record = resp.json()
    assert record["chunk_count"] == 2
    assert store.upsert_calls == 1
    chunks = [c for c, _ in store.points[record["doc_id"]]]
    assert chunks[0].text.startswith("第一回")


def test_upload_broken_pdf_returns_400(api):
    client, _, store = api
    resp = client.post(
        "/api/documents", files={"file": ("a.pdf", b"not a pdf", "application/pdf")}
    )
    assert resp.status_code == 400
    assert store.upsert_calls == 0


def test_upload_epub_returns_201_and_record(api, build_epub):
    client, embedding, store = api
    epub = build_epub(
        [
            (
                "OEBPS/text/one.xhtml",
                _epub_xhtml("<h1>第一回 占位标题</h1><p>甲段占位正文。</p>"),
            ),
            (
                "OEBPS/text/two.xhtml",
                _epub_xhtml("<h1>第二回 占位标题</h1><p>乙段占位正文。</p>"),
            ),
        ]
    )
    resp = client.post(
        "/api/documents",
        files={"file": ("book.epub", epub, "application/epub+zip")},
    )
    assert resp.status_code == 201
    record = resp.json()
    assert record["filename"] == "book.epub"
    assert record["chunk_count"] > 0
    assert len(embedding.calls) == 1
    assert store.upsert_calls == 1
    chunks = [c for c, _ in store.points[record["doc_id"]]]
    assert any(c.text.startswith("# 第一回") for c in chunks)
    assert any(c.text.startswith("# 第二回") for c in chunks)


def test_upload_broken_epub_returns_400(api):
    client, embedding, store = api
    resp = client.post(
        "/api/documents",
        files={"file": ("broken.epub", b"not a zip", "application/epub+zip")},
    )
    assert resp.status_code == 400
    assert "EPUB" in resp.json()["detail"]
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_upload_encrypted_epub_returns_400(api, build_epub):
    client, embedding, store = api
    epub = build_epub(
        [("OEBPS/text/one.xhtml", _epub_xhtml("<p>占位正文</p>"))],
        encryption_uri="OEBPS/text/one.xhtml",
    )
    resp = client.post(
        "/api/documents",
        files={"file": ("secret.epub", epub, "application/epub+zip")},
    )
    assert resp.status_code == 400
    assert "EPUB" in resp.json()["detail"]
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_upload_empty_epub_returns_422(api, build_epub):
    client, embedding, store = api
    epub = build_epub([("OEBPS/text/empty.xhtml", _epub_xhtml(""))])
    resp = client.post(
        "/api/documents",
        files={"file": ("empty.epub", epub, "application/epub+zip")},
    )
    assert resp.status_code == 422
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_upload_empty_document_returns_422(api):
    client, embedding, store = api
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", b"   \n  ", "text/plain")}
    )
    assert resp.status_code == 422
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_upload_oversize_returns_413(api, monkeypatch):
    client, _, store = api
    monkeypatch.setattr(settings, "max_upload_bytes", 8)
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", b"0123456789", "text/plain")}
    )
    assert resp.status_code == 413
    assert store.upsert_calls == 0


def test_upload_embedding_error_returns_502(api):
    client, embedding, store = api
    embedding._error = EmbeddingError("boom")
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", "正文".encode(), "text/plain")}
    )
    assert resp.status_code == 502
    assert store.upsert_calls == 0


def test_upload_embedding_dim_mismatch_returns_502(api):
    client, embedding, store = api
    embedding._dimensions = 8
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", "正文".encode(), "text/plain")}
    )
    assert resp.status_code == 502
    assert store.upsert_calls == 0


def test_upload_storage_error_returns_503(api):
    client, _, store = api
    store.upsert_error = StorageError("qdrant down")
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", "正文".encode(), "text/plain")}
    )
    assert resp.status_code == 503


def test_list_documents_returns_items_desc(api):
    client, _, store = api
    early = DocumentRecord(
        doc_id="a" * 32,
        filename="old.txt",
        size_bytes=1,
        chunk_count=1,
        total_chars=1,
        uploaded_at="2026-01-01T00:00:00+00:00",
    )
    late = DocumentRecord(
        doc_id="b" * 32,
        filename="new.txt",
        size_bytes=2,
        chunk_count=1,
        total_chars=2,
        uploaded_at="2026-10-23T00:00:00+00:00",
    )
    store.docs = {early.doc_id: early, late.doc_id: late}
    resp = client.get("/api/documents")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert [i["doc_id"] for i in items] == [late.doc_id, early.doc_id]
    for item in items:
        assert set(item) == {
            "doc_id",
            "filename",
            "size_bytes",
            "chunk_count",
            "total_chars",
            "uploaded_at",
            "corpus",
        }


def test_get_document_found_and_not_found(api):
    client, _, store = api
    record = DocumentRecord(
        doc_id="c" * 32,
        filename="g.txt",
        size_bytes=3,
        chunk_count=2,
        total_chars=3,
        uploaded_at="2026-10-23T01:00:00+00:00",
    )
    store.docs = {record.doc_id: record}
    resp = client.get(f"/api/documents/{record.doc_id}")
    assert resp.status_code == 200
    assert resp.json() == record.model_dump()
    resp = client.get("/api/documents/nonexistent")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "文档不存在"


def test_delete_document_204_then_404(api):
    client, _, store = api
    record = DocumentRecord(
        doc_id="e" * 32,
        filename="d.txt",
        size_bytes=4,
        chunk_count=1,
        total_chars=4,
        uploaded_at="2026-10-23T02:00:00+00:00",
    )
    store.docs = {record.doc_id: record}
    resp = client.delete(f"/api/documents/{record.doc_id}")
    assert resp.status_code == 204
    assert record.doc_id not in store.docs
    resp = client.delete(f"/api/documents/{record.doc_id}")
    assert resp.status_code == 404


def test_writable_default_regression(api):
    """read_only 默认 false：上传/删除仍走原路径（契约不变）。"""
    client, _, store = api
    assert settings.read_only is False
    resp = client.post(
        "/api/documents", files={"file": ("a.txt", "正文".encode(), "text/plain")}
    )
    assert resp.status_code == 201
    doc_id = resp.json()["doc_id"]
    assert doc_id in store.docs
    resp = client.delete(f"/api/documents/{doc_id}")
    assert resp.status_code == 204
    assert doc_id not in store.docs


def test_read_only_upload_403_before_parsing(read_only_api):
    """守卫先于扩展名/内容解析：.docx 也是 403 而非 415，且不触发 embedding/入库。"""
    client, embedding, store = read_only_api
    resp = client.post(
        "/api/documents", files={"file": ("f.docx", b"whatever", "application/msword")}
    )
    assert resp.status_code == 403
    assert resp.json()["detail"] == "只读实例不允许上传文档"
    assert embedding.calls == []
    assert store.upsert_calls == 0


def test_read_only_delete_403(read_only_api):
    client, _, store = read_only_api
    record = DocumentRecord(
        doc_id="f" * 32,
        filename="ro.txt",
        size_bytes=2,
        chunk_count=1,
        total_chars=2,
        uploaded_at="2026-10-23T03:00:00+00:00",
    )
    store.docs = {record.doc_id: record}
    resp = client.delete(f"/api/documents/{record.doc_id}")
    assert resp.status_code == 403
    assert resp.json()["detail"] == "只读实例不允许删除文档"
    assert record.doc_id in store.docs  # 未删除


def test_read_only_get_endpoints_still_200(read_only_api):
    client, _, store = read_only_api
    record = DocumentRecord(
        doc_id="g" * 32,
        filename="ro.txt",
        size_bytes=2,
        chunk_count=1,
        total_chars=2,
        uploaded_at="2026-10-23T04:00:00+00:00",
    )
    store.docs = {record.doc_id: record}
    resp = client.get("/api/documents")
    assert resp.status_code == 200
    assert [i["doc_id"] for i in resp.json()["items"]] == [record.doc_id]
    resp = client.get(f"/api/documents/{record.doc_id}")
    assert resp.status_code == 200
    assert resp.json()["doc_id"] == record.doc_id
