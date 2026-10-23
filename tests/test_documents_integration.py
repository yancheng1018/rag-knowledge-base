"""真实 Qdrant + Ollama 集成测试（integration 标记，CI 跳过）。"""

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

pytestmark = pytest.mark.integration


def test_documents_roundtrip_real_qdrant_ollama():
    try:
        httpx.get(settings.qdrant_url.rstrip("/") + "/collections", timeout=2)
        httpx.get(settings.embedding_base_url.rstrip("/") + "/models", timeout=2)
    except (httpx.ConnectError, httpx.TimeoutException):
        # 本机 Qdrant 未监听时 Windows 表现为挂起超时（ReadTimeout）而非 ConnectError
        pytest.skip("Qdrant 或 Ollama 未运行")

    with TestClient(app) as client:
        doc_id = ""
        try:
            resp = client.post(
                "/api/documents",
                files={
                    "file": (
                        "it.txt",
                        "集成测试文本，第一段内容。\n第二行内容，确保分块非空。",
                        "text/plain",
                    )
                },
            )
            assert resp.status_code == 201
            record = resp.json()
            doc_id = record["doc_id"]
            assert record["filename"] == "it.txt"
            assert record["chunk_count"] >= 1

            resp = client.get("/api/documents")
            assert resp.status_code == 200
            items = resp.json()["items"]
            assert any(item["doc_id"] == doc_id for item in items)

            resp = client.get(f"/api/documents/{doc_id}")
            assert resp.status_code == 200
            assert resp.json()["filename"] == "it.txt"

            resp = client.delete(f"/api/documents/{doc_id}")
            assert resp.status_code == 204
            doc_id = ""

            resp = client.get(f"/api/documents/{record['doc_id']}")
            assert resp.status_code == 404
        finally:
            if doc_id:
                client.delete(f"/api/documents/{doc_id}")
