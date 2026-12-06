"""检索编排：query 向量化 → 混合检索（dense+BM25 RRF 融合）→ rerank 重排 → top_k。"""

from app.core.embedding import EmbeddingClient
from app.core.rerank import RerankClient
from app.core.storage import SearchHit, VectorStore


def retrieve(
    query: str,
    *,
    embedder: EmbeddingClient,
    store: VectorStore,
    reranker: RerankClient | None,
    top_k: int,
    candidates: int,
    corpus: str | None = None,
) -> list[SearchHit]:
    """编排检索链路；EmbeddingError / StorageError / RerankError 原样上抛不包装。

    corpus 原样透传给 store：None=全库，显式=仅该语料；过滤在 rerank 前生效。
    """
    vector = embedder.embed_texts([query])[0]
    # max 防御 candidates < top_k 的配置错误；reranker 为 None 时候选池即 top_k
    limit = max(candidates if reranker is not None else top_k, top_k)
    hits = store.search_documents_hybrid(vector, query, limit=limit, corpus=corpus)
    if not hits:
        # 空候选必须短路：空 texts 对 TEI 是 400 Batch is empty
        return []
    if reranker is None:
        return hits
    ranked = reranker.rerank(query, [h.chunk_text for h in hits], top_n=top_k)
    # 顺序 = rerank 返回序；model_copy 只替换 score，命中原文/定位字段不变
    return [hits[r.index].model_copy(update={"score": r.score}) for r in ranked]
