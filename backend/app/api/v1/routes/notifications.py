from fastapi import APIRouter

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/")
def list_notifications() -> dict[str, str]:
    return {"message": "Notification queue and delivery endpoints will be implemented here."}
