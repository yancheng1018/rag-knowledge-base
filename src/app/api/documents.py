from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("")
def upload_document() -> None:
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("")
def list_documents() -> None:
    raise HTTPException(status_code=501, detail="Not implemented")


@router.get("/{doc_id}")
def get_document(doc_id: str) -> None:
    raise HTTPException(status_code=501, detail="Not implemented")


@router.delete("/{doc_id}")
def delete_document(doc_id: str) -> None:
    raise HTTPException(status_code=501, detail="Not implemented")
