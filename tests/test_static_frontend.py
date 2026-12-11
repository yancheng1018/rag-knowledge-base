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


def test_documents_page_has_corpus_controls(client) -> None:
    body = client.get("/documents.html").text
    # 上传语料 input + datalist（maxlength=64）
    assert 'id="corpus-input"' in body
    assert 'list="corpus-options"' in body
    assert 'maxlength="64"' in body
    assert 'id="corpus-options"' in body
    # FormData 仅在非空时带 corpus（空=default 由后端兜底）
    assert 'form.append("corpus"' in body
    # 列表语料列 + 详情语料字段，均经 escapeHtml 输出
    assert "<th>语料</th>" in body
    assert "escapeHtml(d.corpus" in body
    assert '["语料", data.corpus' in body


def test_qa_page_has_corpus_select(client) -> None:
    body = client.get("/").text
    assert 'id="corpus-select"' in body
    assert "全部语料" in body
    # 语料候选从 GET /api/documents 去重推导，选项输出走 escapeHtml
    assert 'fetch("/api/documents")' in body
    assert "escapeHtml(corpus)" in body
    # 空选择不传 corpus 字段；fetch 失败静默回退全部
    assert "if (corpus) payload.corpus = corpus" in body
    assert "静默回退" in body


def test_read_only_root_public_page_has_static_corpus_select(read_only_client) -> None:
    body = read_only_client.get("/").text
    # 公开页静态下拉：全部/三国/西游，值分别为空/default/xiyouji
    assert 'id="corpus-select"' in body
    assert '<option value="">全部</option>' in body
    assert '<option value="default">三国</option>' in body
    assert '<option value="xiyouji">西游</option>' in body
    assert body.count("<option") == 3
    # answers 请求体仅在 corpus 非空时携带
    assert "if (corpus) payload.corpus = corpus" in body
    assert "body: JSON.stringify(payload)" in body
    # 静态选项，不暴露文档管理入口，也不动态拉取文档列表
    assert "documents.html" not in body
    assert "/api/documents" not in body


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
