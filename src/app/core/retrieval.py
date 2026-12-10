"""检索编排：query 向量化 → 混合检索（dense+BM25 RRF 融合）→ rerank 重排 → 去重/配额 → top_k。"""

from math import ceil

from app.config import settings
from app.core.embedding import EmbeddingClient
from app.core.rerank import RerankClient
from app.core.storage import SearchHit, VectorStore

# 近重复判定：空白归一后字符 4-gram 集合的 Jaccard 阈值
_NEAR_DUP_JACCARD = 0.8
_GRAM_SIZE = 4


def _gram_set(text: str) -> set[str]:
    """空白归一后的字符 4-gram 集合；短于 4 字符时整串作唯一 gram。"""
    normalized = "".join(text.split())
    if len(normalized) < _GRAM_SIZE:
        return {normalized}
    return {normalized[i : i + _GRAM_SIZE] for i in range(len(normalized) - 3)}


def _jaccard(left: set[str], right: set[str]) -> float:
    union = left | right
    if not union:
        return 1.0  # 两者都是空串 → 视为同一文本
    return len(left & right) / len(union)


def _drop_near_duplicates(hits: list[SearchHit]) -> list[SearchHit]:
    """按现有排名从高到低，保留排名高者、丢弃与其近重的后续项。"""
    kept: list[SearchHit] = []
    kept_grams: list[set[str]] = []
    for hit in hits:
        grams = _gram_set(hit.chunk_text)
        if any(_jaccard(grams, other) >= _NEAR_DUP_JACCARD for other in kept_grams):
            continue
        kept.append(hit)
        kept_grams.append(grams)
    return kept


def _apply_quota(hits: list[SearchHit], top_k: int) -> list[SearchHit]:
    """每 doc_id 配额 ceil(top_k/2)：第一遍取每 doc 前 N，第二遍按排名回填，结果保持排名序。"""
    quota = ceil(top_k / 2)
    indexed = list(enumerate(hits))
    selected: list[tuple[int, SearchHit]] = []
    overflow: list[tuple[int, SearchHit]] = []
    counts: dict[str, int] = {}
    for position, hit in indexed:
        if counts.get(hit.doc_id, 0) < quota:
            counts[hit.doc_id] = counts.get(hit.doc_id, 0) + 1
            selected.append((position, hit))
        else:
            overflow.append((position, hit))
    if len(selected) < top_k:
        selected.extend(overflow[: top_k - len(selected)])
    selected.sort(key=lambda item: item[0])
    return [hit for _, hit in selected[:top_k]]


def retrieve(
    query: str,
    *,
    embedder: EmbeddingClient,
    store: VectorStore,
    reranker: RerankClient | None,
    top_k: int,
    candidates: int,
    corpus: str | None = None,
    dedup: bool | None = None,
    subqueries: list[str] | None = None,
) -> list[SearchHit]:
    """编排检索链路；EmbeddingError / StorageError / RerankError 原样上抛不包装。

    corpus 原样透传给 store：None=全库，显式=仅该语料；过滤在 rerank 前生效。
    dedup 为 None 时取 settings.retrieval_dedup_enabled；开=近重去重+每 doc 配额，
    关=旧行为（reranker 时 top_n=top_k）。
    subqueries 为枚举子查询（已展开）：与主句精确去重后一起批量 embed；仅主句
    走旧 hybrid，多 variants 走扁平 2N prefetch multi；rerank 始终只用主句。
    """
    dedup_enabled = settings.retrieval_dedup_enabled if dedup is None else dedup
    variants = [query]
    for subquery in subqueries or []:
        if subquery not in variants:
            variants.append(subquery)
    vectors = embedder.embed_texts(variants)
    # 开 dedup 时候选池必须覆盖回填量；关时 max 防御 candidates < top_k 的配置错误
    if dedup_enabled:
        limit = max(candidates, top_k)
    else:
        limit = max(candidates if reranker is not None else top_k, top_k)
    if len(variants) == 1:
        hits = store.search_documents_hybrid(
            vectors[0], variants[0], limit=limit, corpus=corpus
        )
    else:
        hits = store.search_documents_hybrid_multi(
            vectors, variants, limit=limit, corpus=corpus
        )
    if not hits:
        # 空候选必须短路：空 texts 对 TEI 是 400 Batch is empty
        return []
    if reranker is None:
        ordered = hits
    else:
        # 开 dedup 时 rerank 全部候选（top_n=limit），供后续去重/配额回填
        top_n = limit if dedup_enabled else top_k
        ranked = reranker.rerank(query, [h.chunk_text for h in hits], top_n=top_n)
        # 顺序 = rerank 返回序；model_copy 只替换 score，命中原文/定位字段不变
        ordered = [hits[r.index].model_copy(update={"score": r.score}) for r in ranked]
    if dedup_enabled:
        return _apply_quota(_drop_near_duplicates(ordered), top_k)
    return ordered
