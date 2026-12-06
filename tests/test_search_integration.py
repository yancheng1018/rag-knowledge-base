"""真实服务检索集成测试（integration 标记，CI 跳过）：
应用链路冒烟（Qdrant+Ollama，+进程内 fastembed rerank）与混合检索冒烟（仅 Qdrant，T9）。"""

from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct

from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client
from app.config import settings
from app.core.chunking import Chunk
from app.core.storage import DocumentRecord, QdrantStore, chunk_point_id
from app.main import app

pytestmark = pytest.mark.integration

SEARCH_HIT_FIELDS = {
    "doc_id",
    "filename",
    "chunk_index",
    "chunk_text",
    "char_start",
    "char_end",
    "score",
}


def test_search_roundtrip_real_qdrant_ollama():
    try:
        httpx.get(settings.qdrant_url.rstrip("/") + "/collections", timeout=2)
        httpx.get(settings.embedding_base_url.rstrip("/") + "/models", timeout=2)
    except (httpx.ConnectError, httpx.TimeoutException):
        # 本机服务未监听时 Windows 表现为挂起超时（ReadTimeout）而非 ConnectError
        pytest.skip("Qdrant 或 Ollama 未运行")

    keyword = "萤火虫量子跃迁检索标记词"
    with TestClient(app) as client:
        doc_id = ""
        try:
            resp = client.post(
                "/api/documents",
                files={
                    "file": (
                        "search-it.txt",
                        f"集成检索测试文本，包含独特关键词 {keyword}，用于向量检索命中验证。",
                        "text/plain",
                    )
                },
            )
            assert resp.status_code == 201
            doc_id = resp.json()["doc_id"]

            resp = client.post("/api/search", json={"query": keyword})
            assert resp.status_code == 200
            body = resp.json()
            assert body["query"] == keyword
            assert body["results"], "检索结果不应为空"
            first = body["results"][0]
            assert keyword in first["chunk_text"]
            assert set(first) == SEARCH_HIT_FIELDS
        finally:
            if doc_id:
                client.delete(f"/api/documents/{doc_id}")


def test_hybrid_search_real_qdrant():
    """T9：BM25+RRF 混合检索冒烟；临时 collection 自建自清（研究 F5 样例 payload）。"""
    try:
        httpx.get(settings.qdrant_url.rstrip("/") + "/collections", timeout=2)
    except (httpx.ConnectError, httpx.TimeoutException):
        pytest.skip("Qdrant 未运行（本用例仅需 Qdrant，不需 Ollama）")

    tmp_collection = "hybrid-retrieval-it-tmp"
    cleanup = QdrantClient(url=settings.qdrant_url)
    store = QdrantStore(
        url=settings.qdrant_url,
        collection=tmp_collection,
        dimensions=settings.embedding_dimensions,
    )
    target_text = "臥龍先生諸葛亮，字孔明，人稱臥龍。"
    other_text = "曹操字孟德，沛國譙人，漢相，魏武帝。"
    total = len(target_text) + len(other_text)
    record = DocumentRecord(
        doc_id=uuid4().hex,
        filename="hybrid-it.txt",
        size_bytes=total,
        chunk_count=2,
        total_chars=total,
        uploaded_at="2026-11-12T00:00:00+00:00",
    )
    chunks = [
        Chunk(index=0, text=target_text, char_start=0, char_end=len(target_text)),
        Chunk(
            index=1,
            text=other_text,
            char_start=len(target_text),
            char_end=total,
        ),
    ]
    dims = settings.embedding_dimensions
    try:
        store.upsert_document(record, chunks, [[0.1] * dims, [0.2] * dims])
        hits = store.search_documents_hybrid([0.1] * dims, "諸葛亮", limit=5)
        assert hits, "混合检索结果不应为空"
        assert any(h.chunk_text == target_text for h in hits), "諸葛亮应命中目标文档"
        scores = [h.score for h in hits]
        assert scores == sorted(scores, reverse=True)  # 融合分降序
    finally:
        cleanup.delete_collection(tmp_collection)


def test_search_rerank_real_fastembed():
    """真实 fastembed rerank：上传后检索结果按 rerank 分降序（进程内，无外部探活）。"""
    if not settings.rerank_enabled:
        pytest.skip("rerank_enabled=false，仅 skip 本函数")

    keyword = "萤火虫量子跃迁检索标记词"
    with TestClient(app) as client:
        doc_id = ""
        try:
            resp = client.post(
                "/api/documents",
                files={
                    "file": (
                        "search-rerank-it.txt",
                        f"集成 rerank 测试文本，包含独特关键词 {keyword}，用于重排命中验证。",
                        "text/plain",
                    )
                },
            )
            assert resp.status_code == 201
            doc_id = resp.json()["doc_id"]

            resp = client.post("/api/search", json={"query": keyword})
            assert resp.status_code == 200
            reranked = resp.json()["results"]
            assert reranked, "rerank 开启下检索结果不应为空"
            scores = [r["score"] for r in reranked]
            assert scores == sorted(scores, reverse=True)
        finally:
            if doc_id:
                client.delete(f"/api/documents/{doc_id}")


def test_corpus_filter_real_qdrant():
    """真 Qdrant：alpha/default 两语料 + 无 corpus 旧点的过滤矩阵（uuid 临时库，finally 删）。

    旧点必须直接 QdrantClient.upsert 原始 payload（不含 corpus 键），
    以验证 default 过滤的 should[match, is_empty] 对历史数据的兼容。
    """
    try:
        httpx.get(settings.qdrant_url.rstrip("/") + "/collections", timeout=2)
    except (httpx.ConnectError, httpx.TimeoutException):
        pytest.skip("Qdrant 未运行（本用例仅需 Qdrant）")

    collection = f"corpus-filter-it-{uuid4().hex}"
    dims = settings.embedding_dimensions
    admin = QdrantClient(url=settings.qdrant_url)
    store = QdrantStore(
        url=settings.qdrant_url,
        collection=collection,
        dimensions=dims,
    )
    alpha_doc = uuid4().hex
    default_doc = uuid4().hex
    old_doc = uuid4().hex
    alpha_text = "阿尔法语料标记文本"
    default_text = "德尔塔语料标记文本"
    old_text = "欧米伽旧点标记文本"

    class _StaticEmbedder:
        """避免依赖 Ollama：任意 query 都返回与写入点同维度的定值向量。"""

        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            return [[0.1] * dims for _ in texts]

    def record(doc_id: str, filename: str, corpus: str, text: str) -> DocumentRecord:
        return DocumentRecord(
            doc_id=doc_id,
            filename=filename,
            size_bytes=len(text.encode("utf-8")),
            chunk_count=1,
            total_chars=len(text),
            uploaded_at="2026-01-01T00:00:00+00:00",
            corpus=corpus,
        )

    try:
        store.upsert_document(
            record(alpha_doc, "alpha-it.txt", "alpha", alpha_text),
            [Chunk(index=0, text=alpha_text, char_start=0, char_end=len(alpha_text))],
            [[0.1] * dims],
        )
        store.upsert_document(
            record(default_doc, "default-it.txt", "default", default_text),
            [
                Chunk(
                    index=0, text=default_text, char_start=0, char_end=len(default_text)
                )
            ],
            [[0.2] * dims],
        )
        # 旧点：绕过 upsert_document，直接写不含 corpus 键的原始 payload
        admin.upsert(
            collection_name=collection,
            wait=True,
            points=[
                PointStruct(
                    id=chunk_point_id(old_doc, 0),
                    vector={"text": [0.3] * dims},
                    payload={
                        "doc_id": old_doc,
                        "filename": "old-it.txt",
                        "size_bytes": len(old_text.encode("utf-8")),
                        "chunk_count": 1,
                        "total_chars": len(old_text),
                        "uploaded_at": "2025-12-01T00:00:00+00:00",
                        "chunk_index": 0,
                        "chunk_text": old_text,
                        "char_start": 0,
                        "char_end": len(old_text),
                    },
                )
            ],
        )

        app.dependency_overrides[get_store] = lambda: store
        app.dependency_overrides[get_embedding_client] = lambda: _StaticEmbedder()
        app.dependency_overrides[get_rerank_client] = lambda: None
        try:
            with TestClient(app) as client:
                query = "语料过滤集成测试"

                resp = client.post(
                    "/api/search", json={"query": query, "corpus": "alpha"}
                )
                assert resp.status_code == 200
                assert {r["doc_id"] for r in resp.json()["results"]} == {alpha_doc}

                resp = client.post(
                    "/api/search", json={"query": query, "corpus": "default"}
                )
                assert resp.status_code == 200
                assert {r["doc_id"] for r in resp.json()["results"]} == {
                    default_doc,
                    old_doc,
                }

                resp = client.post("/api/search", json={"query": query})
                assert resp.status_code == 200
                assert {r["doc_id"] for r in resp.json()["results"]} == {
                    alpha_doc,
                    default_doc,
                    old_doc,
                }

                resp = client.post(
                    "/api/search", json={"query": query, "corpus": "no-such-corpus"}
                )
                assert resp.status_code == 200
                assert resp.json()["results"] == []
        finally:
            app.dependency_overrides.pop(get_store, None)
            app.dependency_overrides.pop(get_embedding_client, None)
            app.dependency_overrides.pop(get_rerank_client, None)
    finally:
        admin.delete_collection(collection)
