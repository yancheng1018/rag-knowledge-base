"""检索端点：POST /api/search。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.api.documents import get_embedding_client, get_store
from app.config import settings
from app.core.embedding import EmbeddingClient, EmbeddingError
from app.core.query_expansion import (
    build_subqueries,
    expand_query,
    get_alias_table,
)
from app.core.rerank import RerankClient, RerankError, build_rerank_client
from app.core.retrieval import retrieve
from app.core.storage import SearchHit, StorageError, VectorStore

router = APIRouter(prefix="/api", tags=["search"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=100)
    corpus: str | None = Field(default=None, max_length=64)

    @field_validator("corpus", mode="before")
    @classmethod
    def _strip_corpus(cls, value: object) -> object:
        """strip 后空串→None（不过滤）；长度约束在 strip 后由 max_length 检查。"""
        if isinstance(value, str):
            return value.strip() or None
        return value


class SearchResponse(BaseModel):
    query: str
    results: list[SearchHit]


def get_rerank_client() -> RerankClient | None:
    return build_rerank_client() if settings.rerank_enabled else None


@router.post("/search", response_model=SearchResponse)
def search(
    request: SearchRequest,
    embedding_client: Annotated[EmbeddingClient, Depends(get_embedding_client)],
    store: Annotated[VectorStore, Depends(get_store)],
    reranker: Annotated[RerankClient | None, Depends(get_rerank_client)],
) -> SearchResponse:
    top_k = request.top_k if request.top_k is not None else settings.retrieval_top_k
    # 别名展开：canonical 追加句尾，仅用于检索；响应 query 字段仍为原始问句
    alias_table = get_alias_table(request.corpus)
    expanded = expand_query(request.query, alias_table)
    # 枚举子查询：末冒号后的顿号项逐项展开；不合格返回 []（全有或全无）
    subqueries = build_subqueries(request.query, alias_table)
    try:
        hits = retrieve(
            expanded,
            embedder=embedding_client,
            store=store,
            reranker=reranker,
            top_k=top_k,
            candidates=settings.retrieval_candidates,
            corpus=request.corpus,
            subqueries=subqueries,
        )
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail="embedding 服务调用失败") from exc
    except RerankError as exc:
        raise HTTPException(status_code=502, detail="rerank 服务调用失败") from exc
    except StorageError as exc:
        raise HTTPException(status_code=503, detail="存储服务暂不可用") from exc
    return SearchResponse(query=request.query, results=hits)
