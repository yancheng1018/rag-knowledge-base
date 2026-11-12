"""问答端点：POST /api/answers。"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client  # 复用现有 provider（同款依赖注入）
from app.config import settings
from app.core.embedding import EmbeddingClient, EmbeddingError
from app.core.generation import (
    GenerationClient,
    GenerationError,
    build_answer_messages,
    build_generation_client,
)
from app.core.query_expansion import expand_query, get_alias_table
from app.core.rerank import RerankClient, RerankError
from app.core.retrieval import retrieve
from app.core.storage import StorageError, VectorStore

router = APIRouter(prefix="/api", tags=["answers"])

NO_CONTEXT_ANSWER = "知识库中没有找到与问题相关的资料。"


class AnswerRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=100)


class Citation(BaseModel):
    doc_id: str
    filename: str
    chunk_index: int
    chunk_text: str
    char_start: int
    char_end: int


class AnswerResponse(BaseModel):
    query: str
    answer: str
    citations: list[Citation]


def get_generation_client() -> GenerationClient:
    return build_generation_client()


@router.post("/answers", response_model=AnswerResponse)
def create_answer(
    request: AnswerRequest,
    embedding_client: Annotated[EmbeddingClient, Depends(get_embedding_client)],
    store: Annotated[VectorStore, Depends(get_store)],
    reranker: Annotated[RerankClient | None, Depends(get_rerank_client)],
    generator: Annotated[GenerationClient, Depends(get_generation_client)],
) -> AnswerResponse:
    # 1. top_k 缺省取 settings.retrieval_top_k（同 search）
    top_k = request.top_k if request.top_k is not None else settings.retrieval_top_k
    # 别名展开：canonical 追加句尾，仅用于检索；响应 query 字段与提示词仍用原始问句
    expanded = expand_query(request.query, get_alias_table())
    # 2. 检索编排（同 search，错误映射 detail 文案完全一致）
    try:
        hits = retrieve(
            expanded,
            embedder=embedding_client,
            store=store,
            reranker=reranker,
            top_k=top_k,
            candidates=settings.retrieval_candidates,
        )
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail="embedding 服务调用失败") from exc
    except RerankError as exc:
        raise HTTPException(status_code=502, detail="rerank 服务调用失败") from exc
    except StorageError as exc:
        raise HTTPException(status_code=503, detail="存储服务暂不可用") from exc
    # 3. 0 命中短路：不调 LLM（D3）
    if not hits:
        return AnswerResponse(
            query=request.query, answer=NO_CONTEXT_ANSWER, citations=[]
        )
    # 4. 提示词构建 + LLM 生成
    messages = build_answer_messages(request.query, hits)
    try:
        answer = generator.generate(messages)
    except GenerationError as exc:
        raise HTTPException(status_code=502, detail="生成服务调用失败") from exc
    # 5. citations = 送入生成的全部检索命中，顺序 = 检索序（与 prompt [n] 对应）
    citations = [
        Citation(
            doc_id=h.doc_id,
            filename=h.filename,
            chunk_index=h.chunk_index,
            chunk_text=h.chunk_text,
            char_start=h.char_start,
            char_end=h.char_end,
        )
        for h in hits
    ]
    # 6. 组装返回
    return AnswerResponse(query=request.query, answer=answer, citations=citations)
