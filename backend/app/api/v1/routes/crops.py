from fastapi import APIRouter

router = APIRouter(prefix="/crops", tags=["crops"])


@router.get("/")
def list_crops() -> dict[str, str]:
    return {"message": "Crop catalog and crop management endpoints will be implemented here."}
