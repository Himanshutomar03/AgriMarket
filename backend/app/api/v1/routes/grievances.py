from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, get_db, require_admin
from backend.app.models.grievance import Grievance
from backend.app.models.user import User

router = APIRouter(prefix="/grievances", tags=["grievances"])


class GrievanceCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=255)
    description: str = Field(min_length=1, max_length=2000)

    model_config = ConfigDict(str_strip_whitespace=True)


class GrievanceStatus(str, Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


class GrievanceStatusUpdate(BaseModel):
    status: GrievanceStatus


class GrievanceResponse(BaseModel):
    id: int
    user_id: int
    subject: str
    description: str
    status: str

    model_config = ConfigDict(from_attributes=True)


@router.post(
    "/",
    response_model=GrievanceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_grievance(
    body: GrievanceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Grievance:
    grievance = Grievance(
        user_id=user.id,
        subject=body.subject,
        description=body.description,
        status="open",
    )
    db.add(grievance)
    db.commit()
    db.refresh(grievance)
    return grievance


@router.get("/", response_model=list[GrievanceResponse])
def list_grievances(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Grievance]:
    query = db.query(Grievance)
    if user.role != "admin":
        query = query.filter(Grievance.user_id == user.id)
    return (
        query.order_by(Grievance.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get("/{grievance_id}", response_model=GrievanceResponse)
def get_grievance(
    grievance_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Grievance:
    grievance = db.query(Grievance).filter(Grievance.id == grievance_id).first()
    if grievance is None or (
        user.role != "admin" and grievance.user_id != user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )
    return grievance


@router.patch(
    "/{grievance_id}/status",
    response_model=GrievanceResponse,
)
def update_grievance_status(
    grievance_id: int,
    body: GrievanceStatusUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> Grievance:
    grievance = db.query(Grievance).filter(Grievance.id == grievance_id).first()
    if grievance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )
    grievance.status = body.status.value
    db.commit()
    db.refresh(grievance)
    return grievance
