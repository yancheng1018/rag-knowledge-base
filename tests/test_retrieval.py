"""检索编排单元测试（§6 用例表，Fake embedder/store/reranker 手写 stub）。"""

import pytest

from app.core.embedding import EmbeddingError
from app.core.rerank import RerankError, RerankResult
from app.core.retrieval import retrieve
from app.core.storage import SearchHit, StorageError


class FakeEmbedder:
    """记录调用；可注入失败。"""

    def __init__(self, *, error: EmbeddingError | None = None) -> None:
        self.calls: list[list[str]] = []
        self._error = error

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        if self._error is not None:
            raise self._error
        return [[0.1, 0.2] for _ in texts]


class FakeStore:
    """返回预设 hits；记录调用；可注入失败。"""

    def __init__(
        self,
        hits: list[SearchHit] | None = None,
        *,
        error: StorageError | None = None,
    ) -> None:
        self.calls: list[tuple[list[float], int]] = []
        self._hits = hits if hits is not None else []
        self._error = error

    def search_documents(
        self, query_vector: list[float], limit: int
    ) -> list[SearchHit]:
        self.calls.append((query_vector, limit))
        if self._error is not None:
            raise self._error
        return list(self._hits)


class FakeReranker:
    """返回预设结果；记录调用；可注入失败。"""

    def __init__(
        self,
        results: list[RerankResult] | None = None,
        *,
        error: RerankError | None = None,
    ) -> None:
        self.calls: list[dict] = []
        self._results = results if results is not None else []
        self._error = error

    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]:
        self.calls.append(
            {"query": query, "documents": list(documents), "top_n": top_n}
        )
        if self._error is not None:
            raise self._error
        return list(self._results)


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


def test_retrieve_without_reranker():
    hits = [_hit(0), _hit(1)]
    store = FakeStore(hits=hits)

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=3,
        candidates=20,
    )

    # reranker 为 None 时候选池即 top_k
    assert [limit for _, limit in store.calls] == [3]
    assert result == hits  # 原样原序返回


def test_retrieve_with_reranker():
    hits = [_hit(0), _hit(1)]
    store = FakeStore(hits=hits)
    reranker = FakeReranker(results=[RerankResult(index=1, score=0.99)])

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=reranker,
        top_k=2,
        candidates=20,
    )

    assert [limit for _, limit in store.calls] == [20]
    call = reranker.calls[0]
    assert call["documents"] == [h.chunk_text for h in hits]
    assert call["top_n"] == 2
    # 返回 rerank 序对应 hit，score 已替换，其余字段不变
    assert result == [hits[1].model_copy(update={"score": 0.99})]


def test_retrieve_empty_hits_skips_rerank():
    store = FakeStore(hits=[])
    reranker = FakeReranker()

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=reranker,
        top_k=3,
        candidates=20,
    )

    assert result == []
    assert reranker.calls == []


@pytest.mark.parametrize("which", ["embedder", "store", "reranker"])
def test_retrieve_error_propagation(which: str):
    if which == "embedder":
        err = EmbeddingError("embedding down")
        kwargs = {
            "embedder": FakeEmbedder(error=err),
            "store": FakeStore(hits=[_hit(0)]),
            "reranker": FakeReranker(),
        }
    elif which == "store":
        err = StorageError("qdrant down")
        kwargs = {
            "embedder": FakeEmbedder(),
            "store": FakeStore(error=err),
            "reranker": FakeReranker(),
        }
    else:
        err = RerankError("tei down")
        kwargs = {
            "embedder": FakeEmbedder(),
            "store": FakeStore(hits=[_hit(0)]),
            "reranker": FakeReranker(error=err),
        }

    with pytest.raises(type(err)) as exc_info:
        retrieve("查询", top_k=3, candidates=20, **kwargs)

    assert exc_info.value is err  # 原样上抛不包装


def test_retrieve_candidates_below_top_k():
    store = FakeStore(hits=[_hit(0)])

    retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=2,
    )

    # max 防御生效：candidates=2 < top_k=5 时实际 limit=5
    assert [limit for _, limit in store.calls] == [5]
