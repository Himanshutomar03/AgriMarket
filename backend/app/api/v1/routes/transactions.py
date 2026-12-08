from fastapi import APIRouter

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("/")
def list_transactions() -> dict[str, str]:
    return {"message": "Transaction management endpoints will be implemented here."}
