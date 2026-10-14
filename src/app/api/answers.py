from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["answers"])


@router.post("/answers")
def create_answer() -> None:
    raise HTTPException(status_code=501, detail="Not implemented")
