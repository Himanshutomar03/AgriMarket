from fastapi import APIRouter

router = APIRouter(prefix="/markets", tags=["markets"])


@router.get("/")
def list_markets() -> dict[str, str]:
    return {"message": "Market and mandi management endpoints will be implemented here."}
