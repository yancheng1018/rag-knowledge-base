"""answers 端点单元测试（§7 用例 9-17，fake 依赖注入）。"""

import pytest
from conftest import FakeEmbedder, FakeGenerator, FakeReranker, FakeStore, _hit
from fastapi.testclient import TestClient

from app.api.answers import NO_CONTEXT_ANSWER, get_generation_client
from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client
from app.config import settings
from app.core.embedding import EmbeddingError
from app.core.generation import GenerationError
from app.core.rerank import RerankError, RerankResult
from app.core.storage import StorageError
from app.main import app

CITATION_FIELDS = {
    "doc_id",
    "filename",
    "chunk_index",
    "chunk_text",
    "char_start",
    "char_end",
}


@pytest.fixture
def api():
    embedder = FakeEmbedder()
    store = FakeStore([_hit(0), _hit(1)])
    reranker = FakeReranker(
        [RerankResult(index=1, score=0.9), RerankResult(index=0, score=0.5)]
    )
    generator = FakeGenerator()
    app.dependency_overrides[get_embedding_client] = lambda: embedder
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_rerank_client] = lambda: reranker
    app.dependency_overrides[get_generation_client] = lambda: generator
    with TestClient(app) as client:
        yield client, embedder, store, reranker, generator
    app.dependency_overrides.clear()


def test_answer_ok_with_citations(api):
    client, _, _, _, generator = api

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "你好"
    assert body["answer"] == generator.answer
    assert len(body["citations"]) == 2
    for item in body["citations"]:
        # Citation 字段集恰为 6，无 score（D5）
        assert set(item) == CITATION_FIELDS
    # citations 顺序 = 检索序（fixture rerank 序：hit1 → hit0）
    assert body["citations"][0]["doc_id"] == "doc1"
    assert body["citations"][1]["doc_id"] == "doc0"


def test_answer_empty_hits_short_circuits(api):
    client, _, store, _, generator = api
    store.hits = []

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == NO_CONTEXT_ANSWER
    assert body["citations"] == []
    # 0 命中短路：LLM 未被调（D3）
    assert generator.calls == []


def test_answer_embedding_error_502(api):
    client, embedder, _, _, _ = api
    embedder.error = EmbeddingError("boom")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "embedding 服务调用失败"


def test_answer_rerank_error_502(api):
    client, _, _, reranker, _ = api
    reranker.error = RerankError("tei down")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "rerank 服务调用失败"


def test_answer_storage_error_503(api):
    client, _, store, _, _ = api
    store.error = StorageError("qdrant down")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 503
    assert resp.json()["detail"] == "存储服务暂不可用"


def test_answer_generation_error_502(api):
    client, _, _, _, generator = api
    generator.error = GenerationError("llm down")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "生成服务调用失败"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"query": ""},
        {"query": "你好", "top_k": 0},
        {"query": "你好", "top_k": 101},
    ],
    ids=["missing-query", "empty-query", "top-k-zero", "top-k-over-100"],
)
def test_answer_validation_422(api, payload):
    client, *_ = api

    resp = client.post("/api/answers", json=payload)

    assert resp.status_code == 422


def test_answer_top_k_override_passes_context(api):
    client, _, store, reranker, generator = api
    store.hits = [_hit(i) for i in range(5)]
    reranker.results = [RerankResult(index=i, score=0.9 - i * 0.1) for i in range(3)]

    resp = client.post("/api/answers", json={"query": "你好", "top_k": 3})

    assert resp.status_code == 200
    assert reranker.calls[0]["top_n"] == 3
    user_content = generator.calls[0][1]["content"]
    assert "你好" in user_content
    # 送入生成的恰为 top_k=3 块资料
    for i in range(3):
        assert f"第 {i} 块文本" in user_content
    assert "第 3 块文本" not in user_content
    assert "第 4 块文本" not in user_content


def test_answer_default_top_k_from_settings(api):
    client, _, _, reranker, _ = api

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    assert reranker.calls[0]["top_n"] == settings.retrieval_top_k


def test_answers_endpoint_expands_query(api, monkeypatch):
    client, embedder, _, _, _ = api
    monkeypatch.setattr("app.api.answers.get_alias_table", lambda: {"卧龙": "诸葛亮"})

    resp = client.post("/api/answers", json={"query": "卧龙是谁"})

    assert resp.status_code == 200
    # fake embedder 捕获到展开后的检索串（canonical 追加句尾）
    assert embedder.calls[0] == ["卧龙是谁 诸葛亮"]
    # 响应 query 字段仍为原始问句
    assert resp.json()["query"] == "卧龙是谁"
