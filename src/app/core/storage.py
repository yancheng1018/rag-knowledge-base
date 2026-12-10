"""Qdrant 存储层：chunk 向量 + 文档元数据（payload 冗余存储）。"""

import uuid
from typing import Protocol

from pydantic import BaseModel
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    IsEmptyCondition,
    MatchValue,
    PayloadField,
    PointStruct,
    Prefetch,
    Rrf,
    RrfQuery,
    TextIndexParams,
    TextIndexType,
    TextQuery,
    TokenizerType,
    VectorParams,
)

from app.config import settings
from app.core.chunking import Chunk


class DocumentRecord(BaseModel):
    doc_id: str  # uuid4().hex，32 字符
    filename: str
    size_bytes: int
    chunk_count: int
    total_chars: int
    uploaded_at: str  # datetime.now(timezone.utc).isoformat()
    corpus: str = "default"  # 文档级语料标签（corpus-grouping）；旧数据缺标签按 default


class SearchHit(BaseModel):
    doc_id: str
    filename: str
    chunk_index: int
    chunk_text: str
    char_start: int
    char_end: int
    score: float  # rerank 开=TEI score，关=混合检索 RRF 融合分（越大越相关）


class StorageError(RuntimeError):
    """Qdrant 操作失败（连接/超时/意外响应）。"""


class VectorStore(Protocol):
    def upsert_document(
        self, record: DocumentRecord, chunks: list[Chunk], vectors: list[list[float]]
    ) -> None: ...

    def list_documents(self) -> list[DocumentRecord]: ...

    def get_document(self, doc_id: str) -> DocumentRecord | None: ...

    def delete_document(self, doc_id: str) -> bool: ...

    def search_documents(
        self, query_vector: list[float], limit: int
    ) -> list[SearchHit]: ...

    def search_documents_hybrid(
        self,
        query_vector: list[float],
        query_text: str,
        limit: int,
        corpus: str | None = None,
    ) -> list[SearchHit]: ...

    def search_documents_hybrid_multi(
        self,
        query_vectors: list[list[float]],
        query_texts: list[str],
        limit: int,
        corpus: str | None = None,
    ) -> list[SearchHit]: ...


def chunk_point_id(doc_id: str, chunk_index: int) -> str:
    """确定性 point id：同 doc 同 chunk 恒同 id（重传即覆盖）。"""
    return str(
        uuid.uuid5(uuid.NAMESPACE_URL, f"rag-knowledge-base:{doc_id}:{chunk_index}")
    )


def build_point_payload(record: DocumentRecord, chunk: Chunk) -> dict:
    """chunk 原文 + doc 级元数据冗余进每个 point 的 payload（值全来自入参）。"""
    return {
        "doc_id": record.doc_id,
        "filename": record.filename,
        "size_bytes": record.size_bytes,
        "chunk_count": record.chunk_count,
        "total_chars": record.total_chars,
        "uploaded_at": record.uploaded_at,
        "chunk_index": chunk.index,
        "chunk_text": chunk.text,
        "char_start": chunk.char_start,
        "char_end": chunk.char_end,
        "corpus": record.corpus,
    }


# Qdrant 单请求体上限约 32MB（1024 维约 2500 chunks 即触顶）；按点数分批规避
_UPSERT_BATCH_SIZE = 500


class QdrantStore:
    """VectorStore 的 Qdrant 实现；构造不发网络请求，upsert 前惰性建库。"""

    def __init__(
        self,
        *,
        url: str,
        collection: str,
        dimensions: int,
        vector_name: str = "text",
        api_key: str | None = None,
    ) -> None:
        self._client = QdrantClient(url=url, api_key=api_key or None)
        self._collection = collection
        self._dimensions = dimensions
        self._vector_name = vector_name
        self._ensured = False

    def ensure_collection(self) -> None:
        """幂等建库；实例内 _ensured 标记，进程内只真查一次。"""
        if self._ensured:
            return
        if not self._client.collection_exists(self._collection):
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config={
                    self._vector_name: VectorParams(
                        size=self._dimensions, distance=Distance.COSINE
                    )
                },
            )
        self._ensure_fulltext_index()
        self._ensured = True

    def _ensure_fulltext_index(self) -> None:
        """chunk_text 全文索引（BM25）；已存在类异常静默跳过（幂等）。"""
        try:
            self._client.create_payload_index(
                collection_name=self._collection,
                field_name="chunk_text",
                field_schema=TextIndexParams(
                    type=TextIndexType.TEXT,
                    tokenizer=TokenizerType.MULTILINGUAL,
                    # bool 形态经 client 校验，服务端落地为 bm25（研究 F5 实测）
                    scoring=True,
                ),
            )
        except Exception as exc:
            if "already exists" in repr(exc).lower():
                return
            raise StorageError(f"Qdrant 建全文索引失败: {exc!r}") from exc

    def upsert_document(
        self, record: DocumentRecord, chunks: list[Chunk], vectors: list[list[float]]
    ) -> None:
        if len(vectors) != len(chunks):
            raise StorageError(
                f"向量条数与 chunk 数不符: vectors={len(vectors)}, chunks={len(chunks)}"
            )
        try:
            self.ensure_collection()
            points = [
                PointStruct(
                    id=chunk_point_id(record.doc_id, c.index),
                    vector={self._vector_name: vectors[c.index]},
                    payload=build_point_payload(record, c),
                )
                for c in chunks
            ]
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(f"Qdrant upsert 失败: {exc!r}") from exc
        for start in range(0, len(points), _UPSERT_BATCH_SIZE):
            batch = points[start : start + _UPSERT_BATCH_SIZE]
            try:
                self._client.upsert(
                    collection_name=self._collection, points=batch, wait=True
                )
            except Exception as exc:
                try:
                    self._delete_doc_points(record.doc_id)
                except StorageError as cleanup_exc:
                    # 清理失败不得掩盖原始异常（cause 仍是 upsert 异常）
                    raise StorageError(
                        f"Qdrant upsert 失败: {exc!r}；"
                        f"清理已写入 points 失败: {cleanup_exc}"
                    ) from exc
                raise StorageError(f"Qdrant upsert 失败: {exc!r}") from exc

    def _delete_doc_points(self, doc_id: str) -> None:
        """按 doc_id 删除该文档全部 points；失败包装 StorageError。"""
        try:
            self._client.delete(
                collection_name=self._collection,
                points_selector=_doc_id_filter(doc_id),
                wait=True,
            )
        except Exception as exc:
            raise StorageError(f"Qdrant delete 失败: {exc!r}") from exc

    def search_documents(
        self, query_vector: list[float], limit: int
    ) -> list[SearchHit]:
        try:
            if not self._client.collection_exists(self._collection):
                return []
            response = self._client.query_points(
                collection_name=self._collection,
                query=query_vector,
                using=self._vector_name,
                limit=limit,
                with_payload=True,
            )
            hits = [
                _hit_from_payload(point.payload or {}, point.score)
                for point in response.points
            ]
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(f"Qdrant search 失败: {exc!r}") from exc
        # query_points 服务端已按 score 降序，客户端显式排序防御供方行为变化
        return sorted(hits, key=lambda h: h.score, reverse=True)

    def search_documents_hybrid(
        self,
        query_vector: list[float],
        query_text: str,
        limit: int,
        corpus: str | None = None,
    ) -> list[SearchHit]:
        """dense+BM25 双 prefetch → 服务端 RRF 融合；limit 同值双路（≥ 主 limit+offset）。

        corpus=None 不带过滤（全库，行为同现状）；显式值只有在 Qdrant 侧过滤，
        两个 prefetch 与顶层查询共用同一 Filter，防 prefetch 绕过过滤。
        """
        corpus_filter = _corpus_filter(corpus)
        try:
            if not self._client.collection_exists(self._collection):
                return []
            response = self._client.query_points(
                collection_name=self._collection,
                prefetch=[
                    Prefetch(
                        query=query_vector,
                        using=self._vector_name,
                        limit=limit,
                        filter=corpus_filter,
                    ),
                    Prefetch(
                        query=TextQuery(text=query_text),
                        using="chunk_text",
                        limit=limit,
                        filter=corpus_filter,
                    ),
                ],
                query=RrfQuery(rrf=Rrf()),  # 服务端默认 k=2，不调参（决策 D2）
                query_filter=corpus_filter,
                limit=limit,
                with_payload=True,
            )
            hits = [
                _hit_from_payload(point.payload or {}, point.score)
                for point in response.points
            ]
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(f"Qdrant hybrid search 失败: {exc!r}") from exc
        # 服务端 RRF 已按融合分降序，客户端显式排序防御供方行为变化
        return sorted(hits, key=lambda h: h.score, reverse=True)

    def search_documents_hybrid_multi(
        self,
        query_vectors: list[list[float]],
        query_texts: list[str],
        limit: int,
        corpus: str | None = None,
    ) -> list[SearchHit]:
        """多 variant 扁平 2N prefetch（每 variant 一对 dense+BM25）→ 服务端 RRF。

        每个 variant 各贡献 dense Prefetch 与 TextQuery Prefetch（limit 同值），
        共 2N 条，等权 RRF k=2 由服务端默认（不调参）。空入参返回 [] 不发查询；
        两列表长度不等直接 ValueError（调用方编程错误，不属存储失败）。
        """
        if not query_vectors and not query_texts:
            return []
        if len(query_vectors) != len(query_texts):
            raise ValueError("query_vectors 与 query_texts 长度必须一致")
        corpus_filter = _corpus_filter(corpus)
        try:
            if not self._client.collection_exists(self._collection):
                return []
            prefetch: list[Prefetch] = []
            for vector, text in zip(query_vectors, query_texts, strict=True):
                prefetch.append(
                    Prefetch(
                        query=vector,
                        using=self._vector_name,
                        limit=limit,
                        filter=corpus_filter,
                    )
                )
                prefetch.append(
                    Prefetch(
                        query=TextQuery(text=text),
                        using="chunk_text",
                        limit=limit,
                        filter=corpus_filter,
                    )
                )
            response = self._client.query_points(
                collection_name=self._collection,
                prefetch=prefetch,
                query=RrfQuery(rrf=Rrf()),  # 服务端默认 k=2，不调参（决策 D2）
                query_filter=corpus_filter,
                limit=limit,
                with_payload=True,
            )
            hits = [
                _hit_from_payload(point.payload or {}, point.score)
                for point in response.points
            ]
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(f"Qdrant hybrid multi search 失败: {exc!r}") from exc
        # 服务端 RRF 已按融合分降序，客户端显式排序防御供方行为变化
        return sorted(hits, key=lambda h: h.score, reverse=True)

    def list_documents(self) -> list[DocumentRecord]:
        try:
            if not self._client.collection_exists(self._collection):
                return []
            seen: dict[str, DocumentRecord] = {}
            offset: object | None = None
            while True:
                points, next_offset = self._client.scroll(
                    collection_name=self._collection,
                    limit=256,
                    offset=offset,
                    with_payload=True,
                    with_vectors=False,
                )
                for point in points:
                    payload = point.payload or {}
                    doc_id = payload.get("doc_id")
                    if doc_id is None or doc_id in seen:
                        continue
                    seen[doc_id] = _record_from_payload(payload)
                if next_offset is None:
                    break
                offset = next_offset
        except Exception as exc:
            raise StorageError(f"Qdrant list 失败: {exc!r}") from exc
        # 稳定排序两次：先 doc_id 升，再 uploaded_at 降 → 同时刻并列 doc_id 升
        records = sorted(seen.values(), key=lambda r: r.doc_id)
        records.sort(key=lambda r: r.uploaded_at, reverse=True)
        return records

    def get_document(self, doc_id: str) -> DocumentRecord | None:
        try:
            if not self._client.collection_exists(self._collection):
                return None
            points, _ = self._client.scroll(
                collection_name=self._collection,
                scroll_filter=_doc_id_filter(doc_id),
                limit=1,
                with_payload=True,
                with_vectors=False,
            )
        except Exception as exc:
            raise StorageError(f"Qdrant get 失败: {exc!r}") from exc
        if not points:
            return None
        return _record_from_payload(points[0].payload or {})

    def delete_document(self, doc_id: str) -> bool:
        if self.get_document(doc_id) is None:
            return False
        try:
            self._client.delete(
                collection_name=self._collection,
                points_selector=_doc_id_filter(doc_id),
                wait=True,
            )
        except Exception as exc:
            raise StorageError(f"Qdrant delete 失败: {exc!r}") from exc
        return True


def _doc_id_filter(doc_id: str) -> Filter:
    return Filter(must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))])


def _corpus_filter(corpus: str | None) -> Filter | None:
    """corpus 过滤形态：None 不过滤；显式 must match；default 兼容旧点（should-only）。

    default = should[match(default), is_empty(corpus)]：覆盖旧 payload 缺键/null/[]；
    is_empty 不匹配空字符串（空串不算 default），故写入侧 corpus 恒非空。
    """
    if corpus is None:
        return None
    if corpus == "default":
        return Filter(
            should=[
                FieldCondition(key="corpus", match=MatchValue(value="default")),
                IsEmptyCondition(is_empty=PayloadField(key="corpus")),
            ]
        )
    return Filter(must=[FieldCondition(key="corpus", match=MatchValue(value=corpus))])


def _record_from_payload(payload: dict) -> DocumentRecord:
    return DocumentRecord(
        doc_id=payload["doc_id"],
        filename=payload["filename"],
        size_bytes=payload["size_bytes"],
        chunk_count=payload["chunk_count"],
        total_chars=payload["total_chars"],
        uploaded_at=payload["uploaded_at"],
        corpus=payload.get("corpus", "default"),
    )


def _hit_from_payload(payload: dict, score: float) -> SearchHit:
    return SearchHit(
        doc_id=payload["doc_id"],
        filename=payload["filename"],
        chunk_index=payload["chunk_index"],
        chunk_text=payload["chunk_text"],
        char_start=payload["char_start"],
        char_end=payload["char_end"],
        score=score,
    )


def build_qdrant_store() -> QdrantStore:
    """读 app.config.settings 装配；模块内唯一触碰全局配置的位置。"""
    return QdrantStore(
        url=settings.qdrant_url,
        collection=settings.qdrant_collection,
        dimensions=settings.embedding_dimensions,
        api_key=settings.qdrant_api_key,
    )
