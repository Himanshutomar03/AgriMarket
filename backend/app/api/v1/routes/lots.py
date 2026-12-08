from fastapi import APIRouter

router = APIRouter(prefix="/lots", tags=["lots"])


@router.get("/")
def list_lots() -> dict[str, str]:
    return {"message": "Digital lot creation and lot lifecycle management endpoints will be implemented here."}
