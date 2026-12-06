"""检索编排单元测试（§6 用例表，Fake embedder/store/reranker 手写 stub）。"""

import pytest
from conftest import FakeEmbedder, FakeReranker, FakeStore, _hit

from app.core.embedding import EmbeddingError
from app.core.rerank import RerankError, RerankResult
from app.core.retrieval import retrieve
from app.core.storage import StorageError


def test_retrieve_uses_hybrid_search():
    hits = [_hit(0)]
    store = FakeStore(hits=hits)

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=2,
    )

    # 走混合检索：hybrid_calls 记录 (vector, query, limit, corpus)，limit=max(candidates, top_k)
    assert store.hybrid_calls == [([0.1, 0.2], "查询", 5, None)]
    assert store.calls == []  # 旧纯向量检索未被调
    assert result == hits  # 原样原序返回（reranker=None）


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
    assert [limit for _, _, limit, _ in store.hybrid_calls] == [3]
    assert result == hits  # 原样原序返回


def test_retrieve_passes_corpus_to_store():
    store = FakeStore(hits=[_hit(0)])

    retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        corpus="alpha",
    )

    assert store.hybrid_calls == [([0.1, 0.2], "查询", 5, "alpha")]


def test_retrieve_corpus_none_by_default():
    store = FakeStore(hits=[_hit(0)])

    retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
    )

    assert store.hybrid_calls[0][3] is None


def test_retrieve_rerank_overrides_score():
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

    assert [limit for _, _, limit, _ in store.hybrid_calls] == [20]
    call = reranker.calls[0]
    assert call["documents"] == [h.chunk_text for h in hits]
    assert call["top_n"] == 2
    # 返回 rerank 序对应 hit，score 已替换，其余字段不变
    assert result == [hits[1].model_copy(update={"score": 0.99})]


def test_retrieve_empty_short_circuit():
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
    assert [limit for _, _, limit, _ in store.hybrid_calls] == [5]
