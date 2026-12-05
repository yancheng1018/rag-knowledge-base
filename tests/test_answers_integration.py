"""真实 Qdrant + Ollama 问答 roundtrip 集成测试（integration 标记，CI 跳过）。"""

from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.config import settings
from app.main import create_app

pytestmark = pytest.mark.integration


def test_answer_roundtrip_real_services(monkeypatch):
    try:
        httpx.get(settings.qdrant_url.rstrip("/") + "/collections", timeout=2)
        httpx.get(settings.embedding_base_url.rstrip("/") + "/models", timeout=2)
        httpx.get(settings.generation_base_url.rstrip("/") + "/models", timeout=2)
    except (httpx.ConnectError, httpx.TimeoutException):
        # 本机服务未监听时 Windows 表现为挂起超时（ReadTimeout）而非 ConnectError
        pytest.skip("Qdrant 或 Ollama（embedding/generation）未运行")

    # 临时 collection 隔离：不碰私有 knowledge_base，all-citations 断言才有确定含义
    collection = f"answers-it-{uuid4().hex[:8]}"
    monkeypatch.setattr(settings, "qdrant_collection", collection)
    temp_app = create_app()
    qdrant = QdrantClient(
        url=settings.qdrant_url, api_key=settings.qdrant_api_key or None
    )

    keyword = "萤火虫量子跃迁问答验证句"
    try:
        with TestClient(temp_app) as client:
            doc_id = ""
            try:
                resp = client.post(
                    "/api/documents",
                    files={
                        "file": (
                            "answers-it.txt",
                            f"集成问答测试文档。唯一事实句：本仓库专属验证关键词是 {keyword}，此外没有其他要点。",
                            "text/plain",
                        )
                    },
                )
                assert resp.status_code == 201
                doc_id = resp.json()["doc_id"]

                resp = client.post(
                    "/api/answers", json={"query": f"{keyword} 是什么？"}
                )
                assert resp.status_code == 200
                body = resp.json()
                assert isinstance(body["answer"], str) and body["answer"]
                assert body["citations"], "命中问题的 citations 不应为空"
                assert all(c["doc_id"] == doc_id for c in body["citations"])
            finally:
                if doc_id:
                    client.delete(f"/api/documents/{doc_id}")
    finally:
        try:
            if qdrant.collection_exists(collection):
                qdrant.delete_collection(collection)
        finally:
            qdrant.close()
