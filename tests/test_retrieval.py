"""检索编排单元测试（§6 用例表，Fake embedder/store/reranker 手写 stub）。"""

import pytest
from conftest import FakeEmbedder, FakeReranker, FakeStore, _hit

from app.config import Settings
from app.core.embedding import EmbeddingError
from app.core.rerank import RerankError, RerankResult
from app.core.retrieval import retrieve
from app.core.storage import SearchHit, StorageError


def _make_hit(doc_id: str, text: str, rank: int) -> SearchHit:
    return SearchHit(
        doc_id=doc_id,
        filename=f"{doc_id}.txt",
        chunk_index=rank,
        chunk_text=text,
        char_start=0,
        char_end=len(text),
        score=0.5,
    )


class MultiStore(FakeStore):
    """FakeStore 子类：额外记录 multi 调用；不改 conftest 的共享 fake。"""

    def __init__(
        self,
        hits: list[SearchHit] | None = None,
        *,
        error: StorageError | None = None,
    ) -> None:
        super().__init__(hits, error=error)
        self.multi_calls: list[
            tuple[list[list[float]], list[str], int, str | None]
        ] = []

    def search_documents_hybrid_multi(
        self,
        query_vectors: list[list[float]],
        query_texts: list[str],
        limit: int,
        corpus: str | None = None,
    ) -> list[SearchHit]:
        self.multi_calls.append((query_vectors, query_texts, limit, corpus))
        if self.error is not None:
            raise self.error
        return list(self.hits)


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
        dedup=False,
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
        dedup=False,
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
        dedup=False,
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
        dedup=False,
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
        dedup=False,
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
        dedup=False,
    )

    # max 防御生效：candidates=2 < top_k=5 时实际 limit=5
    assert [limit for _, _, limit, _ in store.hybrid_calls] == [5]


def test_settings_retrieval_dedup_default_true():
    # 字段默认值（不读取本机 .env/env，避免环境干扰）
    assert Settings.model_fields["retrieval_dedup_enabled"].default is True


def test_retrieve_dedup_removes_whitespace_near_duplicates():
    # pdf/txt 同段仅空白差异：空白归一后 4-gram 完全相同（J=1）→ 只留排名高者
    hits = [
        _make_hit("pdf-doc", "曹操进攻徐州牧陶谦", 0),
        _make_hit("txt-doc", "曹操 进攻 徐州牧 陶谦", 1),
    ]
    store = FakeStore(hits=hits)

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        dedup=True,
    )

    assert result == [hits[0]]


def test_retrieve_dedup_keeps_distinct_adjacent_chunks():
    # 相邻/异章块文本不同 → 不判近重，全部保留
    hits = [
        _make_hit("doc", "第一回 宴桃园豪杰三结义", 0),
        _make_hit("doc", "第二回 张翼德怒鞭督邮", 1),
    ]
    store = FakeStore(hits=hits)

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        dedup=True,
    )

    assert result == hits


def test_retrieve_dedup_quota_and_backfill():
    # 单 doc 10 + 他 doc 10，top_k=5 → 每 doc ≤ceil(5/2)=3，结果 5 条
    hits = [_make_hit("A", f"A{i}", i) for i in range(10)] + [
        _make_hit("B", f"B{i}", i) for i in range(10)
    ]
    store = FakeStore(hits=hits)

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        dedup=True,
    )

    assert len(result) == 5
    counts = {doc: sum(1 for h in result if h.doc_id == doc) for doc in ("A", "B")}
    assert max(counts.values()) <= 3
    assert counts["A"] == 3 and counts["B"] == 2  # 排名序：A 前 3、B 前 2
    assert result == [hits[0], hits[1], hits[2], hits[10], hits[11]]


def test_retrieve_dedup_backfills_when_quota_short():
    # 首轮配额不足 top_k 时，用剩余去重候选按排名回填
    hits = [_make_hit("A", f"A{i}", i) for i in range(10)] + [_make_hit("B", "B0", 10)]
    store = FakeStore(hits=hits)

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        dedup=True,
    )

    assert len(result) == 5
    # 首轮 A0,A1,A2,B0，回填 A3；最终保持排名序
    assert result == [hits[0], hits[1], hits[2], hits[3], hits[10]]


def test_retrieve_dedup_rerank_top_n_is_limit():
    hits = [_make_hit("doc", "唯一文本", 0)]
    store = FakeStore(hits=hits)
    reranker = FakeReranker(results=[RerankResult(index=0, score=0.9)])

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=reranker,
        top_k=2,
        candidates=20,
        dedup=True,
    )

    # 开 dedup：候选 limit=max(candidates, top_k)，rerank top_n=limit（全部候选）
    assert [limit for _, _, limit, _ in store.hybrid_calls] == [20]
    assert reranker.calls[0]["top_n"] == 20
    assert result == [hits[0].model_copy(update={"score": 0.9})]


def test_retrieve_dedup_default_enabled():
    # 不传 dedup → 取 settings.retrieval_dedup_enabled（默认 true）→ top_n=limit
    hits = [_make_hit("doc", "唯一文本", 0)]
    store = FakeStore(hits=hits)
    reranker = FakeReranker(results=[RerankResult(index=0, score=0.9)])

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=reranker,
        top_k=2,
        candidates=20,
    )

    assert [limit for _, _, limit, _ in store.hybrid_calls] == [20]
    assert reranker.calls[0]["top_n"] == 20
    assert result == [hits[0].model_copy(update={"score": 0.9})]


def test_retrieve_dedup_disabled_keeps_legacy_behavior():
    # dedup=False：top_n=top_k、limit=candidates，且不做近重去重
    hits = [
        _make_hit("pdf-doc", "曹操进攻徐州牧陶谦", 0),
        _make_hit("txt-doc", "曹操 进攻 徐州牧 陶谦", 1),
    ]
    store = FakeStore(hits=hits)
    reranker = FakeReranker(
        results=[RerankResult(index=0, score=0.9), RerankResult(index=1, score=0.8)]
    )

    result = retrieve(
        "查询",
        embedder=FakeEmbedder(),
        store=store,
        reranker=reranker,
        top_k=2,
        candidates=20,
        dedup=False,
    )

    assert [limit for _, _, limit, _ in store.hybrid_calls] == [20]
    assert reranker.calls[0]["top_n"] == 2
    assert result == [
        hits[0].model_copy(update={"score": 0.9}),
        hits[1].model_copy(update={"score": 0.8}),
    ]


def test_retrieve_multi_variants_use_multi_store_and_main_rerank():
    hits = [
        _make_hit("A", "第一回宴桃园豪杰三结义", 0),
        _make_hit("B", "第二回张翼德怒鞭督邮", 1),
        _make_hit("C", "第三回议温明董卓叱丁原", 2),
    ]
    store = MultiStore(hits=hits)
    embedder = FakeEmbedder()
    reranker = FakeReranker(
        results=[RerankResult(index=i, score=0.9 - i * 0.1) for i in range(3)]
    )

    result = retrieve(
        "主句",
        embedder=embedder,
        store=store,
        reranker=reranker,
        top_k=5,
        candidates=20,
        subqueries=["子一", "子二"],
    )

    # 三 variants 一次批量 embed，一次 multi（扁平 2N prefetch 由存储层实现）
    assert embedder.calls == [["主句", "子一", "子二"]]
    assert store.multi_calls == [
        ([[0.1, 0.2], [0.1, 0.2], [0.1, 0.2]], ["主句", "子一", "子二"], 20, None)
    ]
    assert store.hybrid_calls == []
    # rerank 只用主句；开 dedup 时 top_n=limit
    assert reranker.calls[0]["query"] == "主句"
    assert reranker.calls[0]["top_n"] == 20
    assert result == [
        hits[0].model_copy(update={"score": 0.9}),
        hits[1].model_copy(update={"score": 0.8}),
        hits[2].model_copy(update={"score": 0.7}),
    ]


def test_retrieve_main_plus_one_subquery_two_variants():
    # plan.v2:50：主句+1 子查询 = 2 variants → 一次 multi 调用（2N prefetch 细节由
    # test_storage 覆盖），rerank 只用主句、top_n=limit=20，结果按 rerank 序。
    hits = [
        _make_hit("A", "第一回宴桃园豪杰三结义", 0),
        _make_hit("B", "第二回张翼德怒鞭督邮", 1),
    ]
    store = MultiStore(hits=hits)
    embedder = FakeEmbedder()
    reranker = FakeReranker(
        results=[RerankResult(index=1, score=0.9), RerankResult(index=0, score=0.8)]
    )

    result = retrieve(
        "主句",
        embedder=embedder,
        store=store,
        reranker=reranker,
        top_k=5,
        candidates=20,
        subqueries=["子一"],
    )

    assert embedder.calls == [["主句", "子一"]]
    assert store.multi_calls == [([[0.1, 0.2], [0.1, 0.2]], ["主句", "子一"], 20, None)]
    assert reranker.calls[0]["query"] == "主句"
    assert reranker.calls[0]["top_n"] == 20
    assert result == [
        hits[1].model_copy(update={"score": 0.9}),
        hits[0].model_copy(update={"score": 0.8}),
    ]


@pytest.mark.parametrize(
    "subqueries", [None, [], ["查询"]], ids=["none", "empty", "dup"]
)
def test_retrieve_single_variant_uses_old_hybrid(subqueries):
    store = MultiStore(hits=[_hit(0)])
    embedder = FakeEmbedder()

    result = retrieve(
        "查询",
        embedder=embedder,
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        dedup=False,
        subqueries=subqueries,
    )

    # 子查询缺省/空/与主句重复 → 精确去重后仅 1 variant → 旧 hybrid 路径
    assert embedder.calls == [["查询"]]
    assert store.hybrid_calls == [([0.1, 0.2], "查询", 5, None)]
    assert store.multi_calls == []
    assert result == [_hit(0)]


def test_retrieve_multi_empty_short_circuits_before_rerank():
    store = MultiStore(hits=[])
    reranker = FakeReranker()

    result = retrieve(
        "主句",
        embedder=FakeEmbedder(),
        store=store,
        reranker=reranker,
        top_k=5,
        candidates=20,
        subqueries=["子一"],
        dedup=True,
    )

    assert result == []
    assert len(store.multi_calls) == 1
    assert reranker.calls == []


def test_retrieve_multi_results_still_deduped():
    hits = [
        _make_hit("pdf-doc", "曹操进攻徐州牧陶谦", 0),
        _make_hit("txt-doc", "曹操 进攻 徐州牧 陶谦", 1),
    ]
    store = MultiStore(hits=hits)

    result = retrieve(
        "主句",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=5,
        candidates=20,
        subqueries=["子一"],
        dedup=True,
    )

    assert store.multi_calls != []
    assert result == [hits[0]]


def test_retrieve_multi_results_still_quotaed():
    hits = [_make_hit("A", f"甲文档第{i}段", i) for i in range(4)] + [
        _make_hit("B", f"乙文档第{i}段", i + 4) for i in range(4)
    ]
    store = MultiStore(hits=hits)

    result = retrieve(
        "主句",
        embedder=FakeEmbedder(),
        store=store,
        reranker=None,
        top_k=3,
        candidates=20,
        subqueries=["子一"],
        dedup=True,
    )

    # 每 doc 配额 ceil(3/2)=2：排名序取 A0,A1,B0
    assert store.multi_calls != []
    assert result == [hits[0], hits[1], hits[4]]


def test_retrieve_multi_store_error_propagates():
    err = StorageError("qdrant down")
    store = MultiStore(error=err)

    with pytest.raises(StorageError) as exc_info:
        retrieve(
            "主句",
            embedder=FakeEmbedder(),
            store=store,
            reranker=None,
            top_k=5,
            candidates=20,
            subqueries=["子一"],
        )

    assert exc_info.value is err


def test_retrieve_multi_rerank_error_propagates():
    err = RerankError("tei down")
    store = MultiStore(hits=[_hit(0)])
    reranker = FakeReranker(error=err)

    with pytest.raises(RerankError) as exc_info:
        retrieve(
            "主句",
            embedder=FakeEmbedder(),
            store=store,
            reranker=reranker,
            top_k=5,
            candidates=20,
            subqueries=["子一"],
        )

    assert exc_info.value is err
