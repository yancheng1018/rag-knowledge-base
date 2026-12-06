"""文档管理端点：上传入库 / 列表 / 详情 / 删除。"""

from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel

from app.config import settings
from app.core.chunking import chunk_text_structure_aware
from app.core.embedding import EmbeddingClient, EmbeddingError, build_embedding_client
from app.core.parsing import (
    EpubParseError,
    UnsupportedFileTypeError,
    parse_document,
)
from app.core.storage import DocumentRecord, StorageError, VectorStore

router = APIRouter(prefix="/api/documents", tags=["documents"])


class DocumentList(BaseModel):
    items: list[DocumentRecord]


def get_embedding_client() -> EmbeddingClient:
    return build_embedding_client()  # 纯配置对象，每请求新建，开销可忽略


def get_store(request: Request) -> VectorStore:
    return request.app.state.store


@router.post("", status_code=201, response_model=DocumentRecord)
def upload_document(
    file: UploadFile,
    embedding_client: Annotated[EmbeddingClient, Depends(get_embedding_client)],
    store: Annotated[VectorStore, Depends(get_store)],
    corpus: Annotated[str | None, Form()] = None,
) -> DocumentRecord:
    if settings.read_only:
        raise HTTPException(status_code=403, detail="只读实例不允许上传文档")
    # corpus 在只读 403 之后处理：strip 后空→default，超 64→422（D1/D7）
    corpus_value = (corpus or "").strip() or "default"
    if len(corpus_value) > 64:
        raise HTTPException(status_code=422, detail="corpus 长度不能超过 64 字符")
    content = file.file.read()
    filename = file.filename or ""
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="文件超过大小上限")
    try:
        text = parse_document(filename=filename, content=content)
    except UnsupportedFileTypeError as exc:
        raise HTTPException(
            status_code=415, detail=f"仅支持 pdf/md/txt/epub: {filename}"
        ) from exc
    except EpubParseError as exc:
        raise HTTPException(status_code=400, detail="EPUB 解析失败") from exc
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="md/txt 内容编码不受支持（md 仅 UTF-8，txt 亦接受 GBK）",
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="PDF 解析失败") from exc
    chunks = chunk_text_structure_aware(
        text, chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap
    )
    if not chunks:
        raise HTTPException(status_code=422, detail="文档为空或无可提取文本")
    try:
        vectors = embedding_client.embed_texts([c.text for c in chunks])
    except EmbeddingError as exc:
        raise HTTPException(status_code=502, detail="embedding 服务调用失败") from exc
    if len(vectors) != len(chunks) or any(
        len(v) != settings.embedding_dimensions for v in vectors
    ):
        raise HTTPException(status_code=502, detail="embedding 向量条数/维度不符")
    record = DocumentRecord(
        doc_id=uuid4().hex,
        filename=filename,
        size_bytes=len(content),
        chunk_count=len(chunks),
        total_chars=len(text),
        uploaded_at=datetime.now(UTC).isoformat(),
        corpus=corpus_value,
    )
    try:
        store.upsert_document(record, chunks, vectors)
    except StorageError as exc:
        raise HTTPException(status_code=503, detail="存储服务暂不可用") from exc
    return record


@router.get("", response_model=DocumentList)
def list_documents(
    store: Annotated[VectorStore, Depends(get_store)],
) -> DocumentList:
    return DocumentList(items=store.list_documents())


@router.get("/{doc_id}", response_model=DocumentRecord)
def get_document(
    doc_id: str,
    store: Annotated[VectorStore, Depends(get_store)],
) -> DocumentRecord:
    record = store.get_document(doc_id)
    if record is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    return record


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: str,
    store: Annotated[VectorStore, Depends(get_store)],
) -> None:
    if settings.read_only:
        raise HTTPException(status_code=403, detail="只读实例不允许删除文档")
    if not store.delete_document(doc_id):
        raise HTTPException(status_code=404, detail="文档不存在")
