from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["search"])


@router.post("/search")
def search() -> None:
    raise HTTPException(status_code=501, detail="Not implemented")
