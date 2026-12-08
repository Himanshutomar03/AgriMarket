from fastapi import APIRouter

router = APIRouter(prefix="/buyers", tags=["buyers"])


@router.get("/")
def list_buyers() -> dict[str, str]:
    return {"message": "Buyer verification and buyer management endpoints will be implemented here."}
