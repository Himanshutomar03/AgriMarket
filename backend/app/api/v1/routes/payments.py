from fastapi import APIRouter

router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("/")
def list_payments() -> dict[str, str]:
    return {"message": "Payment tracking endpoints will be implemented here."}
