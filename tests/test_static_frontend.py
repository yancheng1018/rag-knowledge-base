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


def test_health_not_shadowed_by_static_mount(client) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_static_missing_file_returns_404(client) -> None:
    resp = client.get("/no-such-file.html")
    assert resp.status_code == 404
