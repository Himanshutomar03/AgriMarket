from fastapi import APIRouter

router = APIRouter(prefix="/quality", tags=["quality"])


@router.get("/")
def list_quality() -> dict[str, str]:
    return {"message": "Quality grading and verification endpoints will be implemented here."}
