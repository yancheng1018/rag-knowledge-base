"""search 端点单元测试（§6 用例表，fake 依赖注入）。"""

import pytest
from fastapi.testclient import TestClient

from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client
from app.config import settings
from app.core.embedding import EmbeddingError
from app.core.rerank import RerankError, RerankResult
from app.core.storage import SearchHit, StorageError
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


class FakeEmbedder:
    """记录调用；可注入失败。"""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.error: EmbeddingError | None = None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        if self.error is not None:
            raise self.error
        return [[0.1, 0.2] for _ in texts]


class FakeStore:
    """返回预设 hits；记录调用；可注入失败。"""

    def __init__(self, hits: list[SearchHit]) -> None:
        self.hits = hits
        self.calls: list[tuple[list[float], int]] = []
        self.error: StorageError | None = None

    def search_documents(
        self, query_vector: list[float], limit: int
    ) -> list[SearchHit]:
        self.calls.append((query_vector, limit))
        if self.error is not None:
            raise self.error
        return list(self.hits)


class FakeReranker:
    """返回预设结果；记录调用；可注入失败。"""

    def __init__(self, results: list[RerankResult]) -> None:
        self.results = results
        self.calls: list[dict] = []
        self.error: RerankError | None = None

    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]:
        self.calls.append(
            {"query": query, "documents": list(documents), "top_n": top_n}
        )
        if self.error is not None:
            raise self.error
        return list(self.results)


def _hit(i: int) -> SearchHit:
    return SearchHit(
        doc_id=f"doc{i}",
        filename="a.txt",
        chunk_index=i,
        chunk_text=f"第 {i} 块文本",
        char_start=0,
        char_end=10,
        score=0.5,
    )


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
    client, _, _, reranker = api

    resp = client.post("/api/search", json={"query": "你好", "top_k": 3})

    assert resp.status_code == 200
    assert reranker.calls[0]["top_n"] == 3


def test_search_default_top_k_from_settings(api):
    client, _, _, reranker = api

    resp = client.post("/api/search", json={"query": "你好"})

    assert resp.status_code == 200
    assert reranker.calls[0]["top_n"] == settings.retrieval_top_k
