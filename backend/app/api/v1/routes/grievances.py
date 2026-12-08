from fastapi import APIRouter

router = APIRouter(prefix="/grievances", tags=["grievances"])


@router.get("/")
def list_grievances() -> dict[str, str]:
    return {"message": "Grievance management endpoints will be implemented here."}
