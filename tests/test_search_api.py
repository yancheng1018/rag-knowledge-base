"""search 端点单元测试（§6 用例表，fake 依赖注入）。"""

import pytest
from conftest import FakeEmbedder, FakeReranker, FakeStore, _hit
from fastapi.testclient import TestClient

from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client
from app.config import settings
from app.core.embedding import EmbeddingError
from app.core.rerank import RerankError, RerankResult
from app.core.storage import StorageError
from app.main import app

SEARCH_HIT_FIELDS = {
    "doc_id",
    "filename",
    "chunk_index",
    "chunk_text",
    "char_start",
    "char_end",
    "score",
}


@pytest.fixture
def api():
    embedder = FakeEmbedder()
    store = FakeStore([_hit(0), _hit(1)])
    reranker = FakeReranker(
        [RerankResult(index=1, score=0.9), RerankResult(index=0, score=0.5)]
    )
    app.dependency_overrides[get_embedding_client] = lambda: embedder
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_rerank_client] = lambda: reranker
    with TestClient(app) as client:
        yield client, embedder, store, reranker
    app.dependency_overrides.clear()


def test_search_ok_with_rerank(api):
    client, _, _, reranker = api
    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "你好"
    assert len(body["results"]) == 2
    for item in body["results"]:
        assert set(item) == SEARCH_HIT_FIELDS
    # 顺序按 rerank 结果，score 已替换
    assert body["results"][0]["chunk_index"] == 1
    assert body["results"][0]["score"] == 0.9
    assert body["results"][1]["chunk_index"] == 0
    assert body["results"][1]["score"] == 0.5
    assert len(reranker.calls) == 1


def test_search_ok_without_rerank(api):
    client, _, store, _ = api
    app.dependency_overrides[get_rerank_client] = lambda: None

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 200
    body = resp.json()
    # 结果 = store 向量序（无 rerank 重排）
    assert [r["chunk_index"] for r in body["results"]] == [
        h.chunk_index for h in store.hits
    ]
    assert [r["score"] for r in body["results"]] == [h.score for h in store.hits]


def test_search_empty_results(api):
    client, _, store, reranker = api
    store.hits = []

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 200
    assert resp.json() == {"query": "你好", "results": []}
    assert reranker.calls == []


def test_search_embedding_error_502(api):
    client, embedder, _, _ = api
    embedder.error = EmbeddingError("boom")

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "embedding 服务调用失败"


def test_search_rerank_error_502(api):
    client, _, _, reranker = api
    reranker.error = RerankError("tei down")

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "rerank 服务调用失败"


def test_search_storage_error_503(api):
    client, _, store, _ = api
    store.error = StorageError("qdrant down")

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 503
    assert resp.json()["detail"] == "存储服务暂不可用"


@pytest.mark.parametrize(
    "payload",
    [
        {"query": ""},
        {},
        {"query": "你好", "top_k": 0},
        {"query": "你好", "top_k": 101},
    ],
    ids=["empty-query", "missing-query", "top-k-zero", "top-k-over-100"],
)
def test_search_validation_422(api, payload):
    client, *_ = api

    resp = client.post("/api/search", json=payload)

    assert resp.status_code == 422


def test_search_top_k_request_override(api):
    client, _, store, reranker = api
    store.hits = [_hit(i) for i in range(5)]
    reranker.results = [RerankResult(index=i, score=0.9 - i * 0.1) for i in range(5)]

    resp = client.post("/api/search", json={"query": "你好", "top_k": 3})

    assert resp.status_code == 200
    # 开 dedup：rerank 全部候选（top_n=limit），top_k 在去重/配额后截断
    assert reranker.calls[0]["top_n"] == settings.retrieval_candidates
    assert len(resp.json()["results"]) == 3


def test_search_default_top_k_from_settings(api):
    client, _, store, reranker = api
    store.hits = [_hit(i) for i in range(10)]
    reranker.results = [RerankResult(index=i, score=0.9 - i * 0.05) for i in range(10)]

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 200
    # 缺省 top_k 取 settings.retrieval_top_k：最终 results 数即该值
    assert len(resp.json()["results"]) == settings.retrieval_top_k


def test_search_endpoint_expands_query(api, monkeypatch):
    client, embedder, _, _ = api
    monkeypatch.setattr(
        "app.api.search.get_alias_table", lambda corpus=None: {"卧龙": "诸葛亮"}
    )

    resp = client.post("/api/search", json={"query": "卧龙是谁"})

    assert resp.status_code == 200
    # fake embedder 捕获到展开后的检索串（canonical 追加句尾）
    assert embedder.calls[0] == ["卧龙是谁 诸葛亮"]


def test_search_passes_expanded_subqueries_to_retrieval(api, monkeypatch):
    client, *_ = api
    captured: dict = {}

    def fake_retrieve(query: str, **kwargs) -> list:
        captured["query"] = query
        captured.update(kwargs)
        return []

    monkeypatch.setattr("app.api.search.retrieve", fake_retrieve)
    monkeypatch.setattr(
        "app.api.search.get_alias_table", lambda corpus=None: {"卧龙": "诸葛亮"}
    )

    resp = client.post("/api/search", json={"query": "问：卧龙、凤雏"})

    assert resp.status_code == 200
    body = resp.json()
    # 响应 query 仍为原文；检索用展开后的主句；subqueries 为逐项展开结果
    assert body["query"] == "问：卧龙、凤雏"
    assert captured["query"] == "问：卧龙、凤雏 诸葛亮"
    assert captured["subqueries"] == ["卧龙 诸葛亮", "凤雏"]


def test_search_without_colon_sends_empty_subqueries(api, monkeypatch):
    client, *_ = api
    captured: dict = {}

    def fake_retrieve(query: str, **kwargs) -> list:
        captured["query"] = query
        captured.update(kwargs)
        return []

    monkeypatch.setattr("app.api.search.retrieve", fake_retrieve)

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 200
    assert captured["query"] == "你好"
    assert captured["subqueries"] == []


def test_search_passes_corpus_to_retrieval(api):
    client, _, store, _ = api

    resp = client.post("/api/search", json={"query": "你好", "corpus": "  alpha  "})

    assert resp.status_code == 200
    # strip 后透传 store（FakeStore 记录 (vector, query, limit, corpus)）
    assert store.hybrid_calls[-1][3] == "alpha"


def test_search_blank_corpus_becomes_none(api):
    client, _, store, _ = api
    for payload in ({"query": "你好"}, {"query": "你好", "corpus": "   "}):
        resp = client.post("/api/search", json=payload)
        assert resp.status_code == 200
        assert store.hybrid_calls[-1][3] is None


def test_search_corpus_stripped_over_64_422(api):
    client, _, store, _ = api

    resp = client.post("/api/search", json={"query": "你好", "corpus": " " + "x" * 65})

    assert resp.status_code == 422
    assert store.hybrid_calls == []


def test_get_rerank_client_is_process_singleton(monkeypatch):
    # settings 是 pydantic BaseSettings，不支持下标赋值，用 setattr 等价开启
    monkeypatch.setattr(settings, "rerank_enabled", True)

    assert get_rerank_client() is not None
    assert get_rerank_client() is get_rerank_client()
