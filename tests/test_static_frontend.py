from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import create_app


@pytest.fixture
def read_only_client(monkeypatch) -> Iterator[TestClient]:
    """read_only=true 的新 app（静态目录/docs 开关在 create_app 时决定）。"""
    monkeypatch.setattr(settings, "read_only", True)
    read_only_app = create_app()
    with TestClient(read_only_app) as c:
        yield c


def test_root_serves_qa_page(client) -> None:
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")
    body = resp.text
    assert 'id="qa-form"' in body
    assert 'id="agent-mode"' in body
    assert 'id="external-list"' in body
    assert "external_sources" in body
    assert '"agent"' in body
    assert "/api/answers" in body
    assert "documents.html" in body


def test_documents_page_served(client) -> None:
    resp = client.get("/documents.html")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")
    body = resp.text
    assert 'id="upload-form"' in body
    assert 'id="doc-table-body"' in body
    assert "/api/documents" in body
    assert 'accept=".pdf,.md,.txt,.epub"' in body


def test_health_not_shadowed_by_static_mount(client) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_static_missing_file_returns_404(client) -> None:
    resp = client.get("/no-such-file.html")
    assert resp.status_code == 404


def test_read_only_root_serves_qa_without_documents_entry(read_only_client) -> None:
    resp = read_only_client.get("/")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")
    body = resp.text
    assert 'id="qa-form"' in body
    assert 'id="agent-mode"' in body
    assert 'id="external-list"' in body
    assert "/api/answers" in body
    # 公开单页不暴露文档管理入口
    assert "documents.html" not in body
    assert "/api/documents" not in body


def test_read_only_documents_page_404(read_only_client) -> None:
    resp = read_only_client.get("/documents.html")
    assert resp.status_code == 404


def test_read_only_docs_and_openapi_disabled(read_only_client) -> None:
    assert read_only_client.get("/docs").status_code == 404
    assert read_only_client.get("/redoc").status_code == 404
    assert read_only_client.get("/openapi.json").status_code == 404


def test_read_only_health_still_served(read_only_client) -> None:
    resp = read_only_client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_private_docs_and_openapi_still_enabled(client) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
