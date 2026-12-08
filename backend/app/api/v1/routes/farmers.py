from fastapi import APIRouter

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.get("/")
def list_farmers() -> dict[str, str]:
    return {"message": "Farmer management endpoints will be implemented here."}
