from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.embedding import EmbeddingError
from app.core.generation import GenerationError
from app.core.rerank import RerankError, RerankResult
from app.core.storage import SearchHit, StorageError
from app.main import app


@pytest.fixture
def application() -> FastAPI:
    return app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


class FakeEmbedder:
    """记录调用；可注入失败。"""

    def __init__(self, *, error: EmbeddingError | None = None) -> None:
        self.calls: list[list[str]] = []
        self.error = error

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        if self.error is not None:
            raise self.error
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
        self.hybrid_calls: list[tuple[list[float], str, int]] = []
        self.hits = hits if hits is not None else []
        self.error = error

    def search_documents(
        self, query_vector: list[float], limit: int
    ) -> list[SearchHit]:
        self.calls.append((query_vector, limit))
        if self.error is not None:
            raise self.error
        return list(self.hits)

    def search_documents_hybrid(
        self, query_vector: list[float], query_text: str, limit: int
    ) -> list[SearchHit]:
        self.hybrid_calls.append((query_vector, query_text, limit))
        if self.error is not None:
            raise self.error
        return list(self.hits)


class FakeReranker:
    """返回预设结果；记录调用；可注入失败。"""

    def __init__(
        self,
        results: list[RerankResult] | None = None,
        *,
        error: RerankError | None = None,
    ) -> None:
        self.calls: list[dict] = []
        self.results = results if results is not None else []
        self.error = error

    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]:
        self.calls.append(
            {"query": query, "documents": list(documents), "top_n": top_n}
        )
        if self.error is not None:
            raise self.error
        return list(self.results)


class FakeGenerator:
    """返回预设答案；记录调用；可注入失败。"""

    def __init__(
        self,
        answer: str = "基于资料的生成答案",
        *,
        error: GenerationError | None = None,
    ) -> None:
        self.calls: list[list[dict]] = []
        self.answer = answer
        self.error = error

    def generate(self, messages: list[dict]) -> str:
        self.calls.append([dict(m) for m in messages])
        if self.error is not None:
            raise self.error
        return self.answer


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
