"""真实 Qdrant + Ollama（+可选 TEI rerank）检索集成测试（integration 标记，CI 跳过）。"""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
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


def test_search_rerank_real_tei():
    if not settings.rerank_enabled:
        pytest.skip("rerank_enabled=false，仅 skip 本函数")
    try:
        httpx.get(settings.rerank_base_url, timeout=2)
    except (httpx.ConnectError, httpx.TimeoutException):
        pytest.skip("TEI 未运行，仅 skip 本函数")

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
