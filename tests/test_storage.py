"""storage 单元测试：纯函数（§6 用例表）+ QdrantClient 桩注入（T1-T5）。"""

import re
import uuid

import pytest

from app.config import settings
from app.core.chunking import Chunk
from app.core.storage import (
    DocumentRecord,
    FieldCondition,
    IsEmptyCondition,
    MatchValue,
    QdrantStore,
    RrfQuery,
    StorageError,
    TextIndexType,
    TokenizerType,
    _hit_from_payload,
    _record_from_payload,
    build_point_payload,
    build_qdrant_store,
    chunk_point_id,
)


def _record() -> DocumentRecord:
    return DocumentRecord(
        doc_id="d" * 32,
        filename="a.txt",
        size_bytes=42,
        chunk_count=1,
        total_chars=11,
        uploaded_at="2026-10-23T00:00:00+00:00",
    )


def _chunk() -> Chunk:
    return Chunk(index=0, text="hello 世界", char_start=0, char_end=8)


def test_chunk_point_id_deterministic_and_distinct():
    same = chunk_point_id("abc", 0)
    assert same == chunk_point_id("abc", 0)
    assert chunk_point_id("abc", 1) != same
    assert chunk_point_id("abd", 0) != same
    # uuid5 格式合法（8-4-4-4-12 hex）
    assert re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", same
    )
    assert uuid.UUID(same).version == 5


def test_build_point_payload_fields():
    payload = build_point_payload(_record(), _chunk())
    # payload 恰 11 键（corpus-grouping 增 corpus）
    assert set(payload) == {
        "doc_id",
        "filename",
        "size_bytes",
        "chunk_count",
        "total_chars",
        "uploaded_at",
        "chunk_index",
        "chunk_text",
        "char_start",
        "char_end",
        "corpus",
    }
    assert payload["doc_id"] == "d" * 32
    assert payload["filename"] == "a.txt"
    assert payload["size_bytes"] == 42
    assert payload["chunk_count"] == 1
    assert payload["total_chars"] == 11
    assert payload["uploaded_at"] == "2026-10-23T00:00:00+00:00"
    assert payload["chunk_index"] == 0
    assert payload["chunk_text"] == "hello 世界"
    assert payload["char_start"] == 0
    assert payload["char_end"] == 8
    assert payload["corpus"] == "default"


def test_build_point_payload_writes_custom_corpus():
    record = _record().model_copy(update={"corpus": "alpha"})

    assert build_point_payload(record, _chunk())["corpus"] == "alpha"


def test_record_from_payload_legacy_defaults_corpus():
    # 旧点 payload 无 corpus 键 → 读回 default
    payload = build_point_payload(_record(), _chunk())
    payload.pop("corpus")

    record = _record_from_payload(payload)

    assert record.corpus == "default"
    assert set(record.model_dump()) == {
        "doc_id",
        "filename",
        "size_bytes",
        "chunk_count",
        "total_chars",
        "uploaded_at",
        "corpus",
    }


def test_hit_from_payload_fields():
    payload = build_point_payload(_record(), _chunk())
    hit = _hit_from_payload(payload, 0.87)
    # SearchHit 七字段全断言
    assert hit.doc_id == "d" * 32
    assert hit.filename == "a.txt"
    assert hit.chunk_index == 0
    assert hit.chunk_text == "hello 世界"
    assert hit.char_start == 0
    assert hit.char_end == 8
    assert hit.score == 0.87
    assert set(hit.model_dump()) == {
        "doc_id",
        "filename",
        "chunk_index",
        "chunk_text",
        "char_start",
        "char_end",
        "score",
    }


class _FakePoint:
    """query_points 返回桩：payload + score 两属性。"""

    def __init__(self, payload: dict, score: float) -> None:
        self.payload = payload
        self.score = score


class _FakeQueryResponse:
    """QueryResponse 桩：仅 .points 属性（storage 只消费它）。"""

    def __init__(self, points: list[_FakePoint]) -> None:
        self.points = points


class FakeQdrantClient:
    """QdrantClient 桩：记录调用；可注入索引/查询/upsert/delete 异常与预设 points。"""

    def __init__(
        self,
        *,
        exists: bool = True,
        index_error: Exception | None = None,
        query_error: Exception | None = None,
        upsert_error: Exception | None = None,
        upsert_error_call: int | None = None,
        delete_error: Exception | None = None,
        points: list[_FakePoint] | None = None,
    ) -> None:
        self.create_payload_index_calls: list[dict] = []
        self.query_points_calls: list[dict] = []
        self.upsert_calls: list[dict] = []
        self.delete_calls: list[dict] = []
        self._exists = exists
        self._index_error = index_error
        self._query_error = query_error
        self._upsert_error = upsert_error
        self._upsert_error_call = upsert_error_call
        self._delete_error = delete_error
        self._points = points if points is not None else []

    def collection_exists(self, collection_name: str) -> bool:
        return self._exists

    def create_payload_index(self, **kwargs):
        self.create_payload_index_calls.append(kwargs)
        if self._index_error is not None:
            raise self._index_error

    def query_points(self, **kwargs):
        self.query_points_calls.append(kwargs)
        if self._query_error is not None:
            raise self._query_error
        return _FakeQueryResponse(self._points)

    def upsert(self, **kwargs):
        self.upsert_calls.append(kwargs)
        if (
            self._upsert_error_call is not None
            and len(self.upsert_calls) == self._upsert_error_call
        ):
            raise self._upsert_error

    def delete(self, **kwargs):
        self.delete_calls.append(kwargs)
        if self._delete_error is not None:
            raise self._delete_error


def _store_with_client(monkeypatch, client: FakeQdrantClient) -> QdrantStore:
    monkeypatch.setattr(
        "app.core.storage.QdrantClient", lambda *, url, api_key=None: client
    )
    return QdrantStore(url="http://fake", collection="c", dimensions=2)


def _capturing_client(monkeypatch, captured: dict) -> None:
    def fake_client(*, url: str, api_key: str | None):
        captured["url"] = url
        captured["api_key"] = api_key
        return FakeQdrantClient()

    monkeypatch.setattr("app.core.storage.QdrantClient", fake_client)


def test_store_passes_api_key_to_client(monkeypatch):
    captured: dict = {}
    _capturing_client(monkeypatch, captured)

    QdrantStore(url="http://fake", collection="c", dimensions=2, api_key="ro-key")

    assert captured == {"url": "http://fake", "api_key": "ro-key"}


def test_store_empty_api_key_becomes_none(monkeypatch):
    captured: dict = {}
    _capturing_client(monkeypatch, captured)

    QdrantStore(url="http://fake", collection="c", dimensions=2, api_key="")

    # 空串不得当 Authorization 传（无鉴权客户端保持 None）
    assert captured["api_key"] is None


def test_build_qdrant_store_reads_settings_api_key(monkeypatch):
    captured: dict = {}
    _capturing_client(monkeypatch, captured)
    monkeypatch.setattr(settings, "qdrant_api_key", "from-settings")

    build_qdrant_store()

    assert captured["api_key"] == "from-settings"


def test_ensure_collection_creates_text_index(monkeypatch):
    client = FakeQdrantClient(exists=True)
    store = _store_with_client(monkeypatch, client)

    store.ensure_collection()

    # 全文索引恰建一次，参数锁定：collection/field/TEXT/MULTILINGUAL/scoring 启用
    assert len(client.create_payload_index_calls) == 1
    call = client.create_payload_index_calls[0]
    assert call["collection_name"] == "c"
    assert call["field_name"] == "chunk_text"
    schema = call["field_schema"]
    assert schema.type == TextIndexType.TEXT
    assert schema.tokenizer == TokenizerType.MULTILINGUAL
    assert schema.scoring is True


def test_ensure_collection_index_idempotent(monkeypatch):
    client = FakeQdrantClient(
        exists=True, index_error=Exception("payload index already exists")
    )
    store = _store_with_client(monkeypatch, client)

    store.ensure_collection()  # 已存在类异常静默
    assert store._ensured is True

    store.ensure_collection()  # 二次 ensure 走 _ensured 短路
    assert len(client.create_payload_index_calls) == 1


def test_search_documents_hybrid_query_shape(monkeypatch):
    payload = build_point_payload(_record(), _chunk())
    client = FakeQdrantClient(
        points=[_FakePoint(payload, 1.5), _FakePoint(payload, 0.7)]
    )
    store = _store_with_client(monkeypatch, client)

    hits = store.search_documents_hybrid([0.1, 0.2], "諸葛亮", limit=5)

    # 单次 query_points 调用
    assert len(client.query_points_calls) == 1
    call = client.query_points_calls[0]
    assert call["collection_name"] == "c"
    # prefetch 恰 2 条：dense using="text" + text using="chunk_text"，limit 同值
    dense, text = call["prefetch"]
    assert len(call["prefetch"]) == 2
    assert dense.query == [0.1, 0.2]
    assert dense.using == "text"
    assert dense.limit == 5
    assert text.query.text == "諸葛亮"
    assert text.using == "chunk_text"
    assert text.limit == 5
    assert isinstance(call["query"], RrfQuery)
    assert call["limit"] == 5
    assert call["with_payload"] is True
    # 无 corpus：顶层与两个 prefetch 都不带过滤
    assert call["query_filter"] is None
    assert dense.filter is None
    assert text.filter is None
    # points → SearchHit 七字段，score 降序
    assert [h.score for h in hits] == [1.5, 0.7]
    for hit in hits:
        assert set(hit.model_dump()) == {
            "doc_id",
            "filename",
            "chunk_index",
            "chunk_text",
            "char_start",
            "char_end",
            "score",
        }


def test_search_documents_hybrid_explicit_corpus_uses_must_match(monkeypatch):
    payload = build_point_payload(_record(), _chunk())
    client = FakeQdrantClient(points=[_FakePoint(payload, 1.0)])
    store = _store_with_client(monkeypatch, client)

    store.search_documents_hybrid([0.1, 0.2], "諸葛亮", limit=5, corpus="alpha")

    call = client.query_points_calls[0]
    corpus_filter = call["query_filter"]
    # 显式语料：仅 must=[match]，无 should/must_not
    assert corpus_filter.should is None
    assert corpus_filter.must_not is None
    assert len(corpus_filter.must) == 1
    cond = corpus_filter.must[0]
    assert isinstance(cond, FieldCondition)
    assert cond.key == "corpus"
    assert cond.match == MatchValue(value="alpha")
    # 两个 prefetch 与顶层共用同一过滤形态
    dense, text = call["prefetch"]
    assert dense.filter == corpus_filter
    assert text.filter == corpus_filter


def test_search_documents_hybrid_default_corpus_is_should_only(monkeypatch):
    payload = build_point_payload(_record(), _chunk())
    client = FakeQdrantClient(points=[_FakePoint(payload, 1.0)])
    store = _store_with_client(monkeypatch, client)

    store.search_documents_hybrid([0.1, 0.2], "諸葛亮", limit=5, corpus="default")

    call = client.query_points_calls[0]
    corpus_filter = call["query_filter"]
    # default：should-only（不写 must），match(default) + is_empty(corpus) 兼容旧点
    assert corpus_filter.must is None
    assert corpus_filter.must_not is None
    assert len(corpus_filter.should) == 2
    match_cond, empty_cond = corpus_filter.should
    assert isinstance(match_cond, FieldCondition)
    assert match_cond.key == "corpus"
    assert match_cond.match == MatchValue(value="default")
    assert isinstance(empty_cond, IsEmptyCondition)
    assert empty_cond.is_empty.key == "corpus"
    # 两个 prefetch 同样带上 should-only 过滤
    dense, text = call["prefetch"]
    assert dense.filter == corpus_filter
    assert text.filter == corpus_filter


def test_search_documents_hybrid_none_corpus_has_no_filter(monkeypatch):
    payload = build_point_payload(_record(), _chunk())
    client = FakeQdrantClient(points=[_FakePoint(payload, 1.0)])
    store = _store_with_client(monkeypatch, client)

    store.search_documents_hybrid([0.1, 0.2], "諸葛亮", limit=5, corpus=None)

    call = client.query_points_calls[0]
    assert call["query_filter"] is None
    dense, text = call["prefetch"]
    assert dense.filter is None
    assert text.filter is None


def test_search_documents_hybrid_missing_collection(monkeypatch):
    client = FakeQdrantClient(exists=False)
    store = _store_with_client(monkeypatch, client)

    assert store.search_documents_hybrid([0.1, 0.2], "諸葛亮", limit=5) == []
    assert client.query_points_calls == []  # collection 不存在不发查询


def test_search_documents_hybrid_wraps_errors(monkeypatch):
    err = ValueError("boom")
    client = FakeQdrantClient(query_error=err)
    store = _store_with_client(monkeypatch, client)

    with pytest.raises(StorageError) as exc_info:
        store.search_documents_hybrid([0.1, 0.2], "諸葛亮", limit=5)
    assert exc_info.value.__cause__ is err  # from 原始异常


def test_search_documents_hybrid_multi_query_shape(monkeypatch):
    payload = build_point_payload(_record(), _chunk())
    client = FakeQdrantClient(
        points=[_FakePoint(payload, 0.4), _FakePoint(payload, 1.2)]
    )
    store = _store_with_client(monkeypatch, client)

    hits = store.search_documents_hybrid_multi(
        [[0.1, 0.2], [0.3, 0.4]], ["諸葛亮", "孔明"], limit=5
    )

    # 单次 query_points；2 variants → 4 条 prefetch（dense+text 各一对）
    assert len(client.query_points_calls) == 1
    call = client.query_points_calls[0]
    assert call["collection_name"] == "c"
    assert len(call["prefetch"]) == 4
    dense0, text0, dense1, text1 = call["prefetch"]
    assert dense0.query == [0.1, 0.2]
    assert dense0.using == "text"
    assert dense0.limit == 5
    assert text0.query.text == "諸葛亮"
    assert text0.using == "chunk_text"
    assert text0.limit == 5
    assert dense1.query == [0.3, 0.4]
    assert text1.query.text == "孔明"
    # 无 corpus：顶层与全部 prefetch 都不带过滤
    assert call["query_filter"] is None
    assert all(item.filter is None for item in call["prefetch"])
    assert isinstance(call["query"], RrfQuery)
    assert call["limit"] == 5
    assert call["with_payload"] is True
    # points → SearchHit，score 降序
    assert [h.score for h in hits] == [1.2, 0.4]


def test_search_documents_hybrid_multi_explicit_corpus_shared_filter(monkeypatch):
    payload = build_point_payload(_record(), _chunk())
    client = FakeQdrantClient(points=[_FakePoint(payload, 1.0)])
    store = _store_with_client(monkeypatch, client)

    store.search_documents_hybrid_multi(
        [[0.1, 0.2], [0.3, 0.4]], ["諸葛亮", "孔明"], limit=5, corpus="alpha"
    )

    call = client.query_points_calls[0]
    corpus_filter = call["query_filter"]
    assert len(call["prefetch"]) == 4
    # 4 条 prefetch 与顶层共用同一 Filter 对象（防 prefetch 绕过过滤）
    assert all(item.filter is corpus_filter for item in call["prefetch"])
    assert len(corpus_filter.must) == 1
    assert corpus_filter.must[0].match == MatchValue(value="alpha")


def test_search_documents_hybrid_multi_empty_input_returns_empty(monkeypatch):
    client = FakeQdrantClient()
    store = _store_with_client(monkeypatch, client)

    assert store.search_documents_hybrid_multi([], [], limit=5) == []
    assert client.query_points_calls == []


def test_search_documents_hybrid_multi_length_mismatch_raises_value_error(
    monkeypatch,
):
    client = FakeQdrantClient()
    store = _store_with_client(monkeypatch, client)

    with pytest.raises(ValueError, match="长度必须一致") as exc_info:
        store.search_documents_hybrid_multi([[0.1, 0.2]], ["a", "b"], limit=5)

    assert not isinstance(exc_info.value, StorageError)  # 编程错误不包成 StorageError
    assert client.query_points_calls == []


def test_search_documents_hybrid_multi_missing_collection(monkeypatch):
    client = FakeQdrantClient(exists=False)
    store = _store_with_client(monkeypatch, client)

    assert store.search_documents_hybrid_multi([[0.1, 0.2]], ["諸葛亮"], limit=5) == []
    assert client.query_points_calls == []


def test_search_documents_hybrid_multi_wraps_errors(monkeypatch):
    err = ValueError("boom")
    client = FakeQdrantClient(query_error=err)
    store = _store_with_client(monkeypatch, client)

    with pytest.raises(StorageError) as exc_info:
        store.search_documents_hybrid_multi([[0.1, 0.2]], ["諸葛亮"], limit=5)
    assert exc_info.value.__cause__ is err


def _large_doc(
    chunk_count: int,
) -> tuple[DocumentRecord, list[Chunk], list[list[float]]]:
    record = DocumentRecord(
        doc_id="e" * 32,
        filename="big.epub",
        size_bytes=1024,
        chunk_count=chunk_count,
        total_chars=chunk_count * 7,
        uploaded_at="2026-12-06T00:00:00+00:00",
    )
    chunks = [
        Chunk(index=i, text=f"chunk-{i}", char_start=i * 7, char_end=i * 7 + 6)
        for i in range(chunk_count)
    ]
    vectors = [[float(i), 0.5] for i in range(chunk_count)]
    return record, chunks, vectors


def test_upsert_document_splits_batches(monkeypatch):
    record, chunks, vectors = _large_doc(1201)
    client = FakeQdrantClient()
    store = _store_with_client(monkeypatch, client)

    store.upsert_document(record, chunks, vectors)

    # 1201 点 → 500/500/201 三批，每批 wait=True
    assert [len(call["points"]) for call in client.upsert_calls] == [500, 500, 201]
    assert all(
        call["collection_name"] == "c" and call["wait"] is True
        for call in client.upsert_calls
    )
    ids = [point.id for call in client.upsert_calls for point in call["points"]]
    assert len(ids) == 1201
    assert len(set(ids)) == 1201  # point id 唯一
    assert set(ids) == {chunk_point_id(record.doc_id, i) for i in range(1201)}  # 全覆盖
    assert client.delete_calls == []  # 全成功不清理


def test_upsert_document_cleans_up_when_batch_fails(monkeypatch):
    record, chunks, vectors = _large_doc(1201)
    err = ConnectionError("WinError 10053")
    client = FakeQdrantClient(upsert_error=err, upsert_error_call=2)
    store = _store_with_client(monkeypatch, client)

    with pytest.raises(StorageError) as exc_info:
        store.upsert_document(record, chunks, vectors)

    assert exc_info.value.__cause__ is err  # from 原始异常
    assert len(client.upsert_calls) == 2  # 第 2 批失败后无第 3 批
    assert len(client.delete_calls) == 1
    call = client.delete_calls[0]
    assert call["collection_name"] == "c"
    assert call["wait"] is True
    selector = call["points_selector"]
    assert [cond.key for cond in selector.must] == ["doc_id"]
    assert selector.must[0].match.value == record.doc_id


def test_upsert_document_cleanup_failure_keeps_original_cause(monkeypatch):
    record, chunks, vectors = _large_doc(1201)
    err = ConnectionError("WinError 10053")
    delete_err = RuntimeError("delete boom")
    client = FakeQdrantClient(
        upsert_error=err, upsert_error_call=1, delete_error=delete_err
    )
    store = _store_with_client(monkeypatch, client)

    with pytest.raises(StorageError) as exc_info:
        store.upsert_document(record, chunks, vectors)

    # 清理失败不掩盖原始 upsert 异常
    assert exc_info.value.__cause__ is err
    assert "delete boom" in str(exc_info.value)
