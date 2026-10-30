"""storage 纯函数单元测试（§6 用例表）。"""

import re
import uuid

from app.core.chunking import Chunk
from app.core.storage import (
    DocumentRecord,
    _hit_from_payload,
    build_point_payload,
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
