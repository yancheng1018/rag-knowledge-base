"""问答端点：POST /api/answers（RAG 默认 / opt-in Agent 模式）。"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client  # 复用现有 provider（同款依赖注入）
from app.config import settings
from app.core.agent import AgentSource, parse_allowlist, run_agent_answer
from app.core.embedding import EmbeddingClient, EmbeddingError
from app.core.generation import (
    GenerationClient,
    GenerationError,
    build_answer_messages,
    build_generation_client,
)
from app.core.query_expansion import build_subqueries, expand_query, get_alias_table
from app.core.rerank import RerankClient, RerankError
from app.core.retrieval import retrieve
from app.core.storage import StorageError, VectorStore
from app.core.tools import ToolClient, ToolError, build_tool_client

router = APIRouter(prefix="/api", tags=["answers"])

NO_CONTEXT_ANSWER = "知识库中没有找到与问题相关的资料。"


class AnswerRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=100)
    mode: Literal["rag", "agent"] = "rag"
    corpus: str | None = Field(default=None, max_length=64)

    @field_validator("corpus", mode="before")
    @classmethod
    def _strip_corpus(cls, value: object) -> object:
        """strip 后空串→None（不过滤）；长度约束在 strip 后由 max_length 检查。"""
        if isinstance(value, str):
            return value.strip() or None
        return value


class Citation(BaseModel):
    doc_id: str
    filename: str
    chunk_index: int
    chunk_text: str
    char_start: int
    char_end: int


class ExternalSource(BaseModel):
    tool: str
    title: str
    url: str
    snippet: str


class AnswerResponse(BaseModel):
    query: str
    answer: str
    citations: list[Citation]
    external_sources: list[ExternalSource] = Field(default_factory=list)


def get_generation_client() -> GenerationClient:
    return build_generation_client()


def get_tool_client() -> ToolClient | None:
    """装配失败（配置语法错等）降级为 None，agent 模式回退纯 RAG。"""
    try:
        return build_tool_client()
    except ToolError:
        return None


def _external_sources(sources: list[AgentSource]) -> list[ExternalSource]:
    return [
        ExternalSource(
            tool=source.tool,
            title=source.title,
            url=source.url,
            snippet=source.snippet,
        )
        for source in sources
    ]


@router.post("/answers", response_model=AnswerResponse)
def create_answer(
    request: AnswerRequest,
    embedding_client: Annotated[EmbeddingClient, Depends(get_embedding_client)],
    store: Annotated[VectorStore, Depends(get_store)],
    reranker: Annotated[RerankClient | None, Depends(get_rerank_client)],
    generator: Annotated[GenerationClient, Depends(get_generation_client)],
    tool_client: Annotated[ToolClient | None, Depends(get_tool_client)],
) -> AnswerResponse:
    # 1. top_k 缺省取 settings.retrieval_top_k（同 search）
    top_k = request.top_k if request.top_k is not None else settings.retrieval_top_k
    # 别名展开：canonical 追加句尾，仅用于检索；响应 query 字段与提示词仍用原始问句
    alias_table = get_alias_table(request.corpus)
    expanded = expand_query(request.query, alias_table)
    # 枚举子查询：末冒号后的顿号项各自展开，用于多查询检索（不合格时为 []）
    subqueries = build_subqueries(request.query, alias_table)
    # 2. 检索编排（同 search，错误映射 detail 文案完全一致）
    try:
        hits = retrieve(
            expanded,
            subqueries=subqueries,
            embedder=embedding_client,
            store=store,
            reranker=reranker,
            top_k=top_k,
            candidates=settings.retrieval_candidates,
            corpus=request.corpus,
        )
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail="embedding 服务调用失败") from exc
    except RerankError as exc:
        raise HTTPException(status_code=502, detail="rerank 服务调用失败") from exc
    except StorageError as exc:
        raise HTTPException(status_code=503, detail="存储服务暂不可用") from exc
    # 3. citations = 送入生成的全部检索命中，顺序 = 检索序（与 prompt [n] 对应）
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

    if request.mode == "rag":
        # 4. 0 命中短路：不调 LLM（D3）
        if not hits:
            return AnswerResponse(
                query=request.query, answer=NO_CONTEXT_ANSWER, citations=[]
            )
        # 5. 提示词构建 + LLM 生成
        messages = build_answer_messages(request.query, hits)
        try:
            answer = generator.generate(messages)
        except GenerationError as exc:
            raise HTTPException(status_code=502, detail="生成服务调用失败") from exc
        return AnswerResponse(query=request.query, answer=answer, citations=citations)

    # 6. Agent 模式：0 命中不短路，交给模型决定是否调用白名单工具
    try:
        outcome = run_agent_answer(
            request.query,
            hits,
            generator=generator,
            tool_client=tool_client,
            allowlist=parse_allowlist(settings.agent_tool_allowlist),
        )
    except GenerationError as exc:
        raise HTTPException(status_code=502, detail="生成服务调用失败") from exc
    if outcome is None:
        return AnswerResponse(
            query=request.query, answer=NO_CONTEXT_ANSWER, citations=[]
        )
    return AnswerResponse(
        query=request.query,
        answer=outcome.answer,
        citations=citations,
        external_sources=_external_sources(outcome.sources),
    )
