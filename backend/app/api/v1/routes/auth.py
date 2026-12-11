"""Authentication routes – signup, signin, profile lookup, and JWT issuance."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from passlib.context import CryptContext
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, get_db
from backend.app.core.security import create_access_token
from backend.app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Pydantic schemas ──────────────────────────────────────────────

class SignUpRequest(BaseModel):
    full_name: str
    email: str
    phone: str
    password: str
    role: Literal["farmer", "buyer"] = "farmer"


class SignInRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class UserProfileResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    role: str
    is_active: bool
    is_verified: bool

    model_config = ConfigDict(from_attributes=True)


# ── Endpoints ─────────────────────────────────────────────────────

@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(body: SignUpRequest, db: Session = Depends(get_db)):
    """Register a new user and return a JWT."""
    # Check duplicate email
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    # Check duplicate phone
    if db.query(User).filter(User.phone == body.phone).first():
        raise HTTPException(status_code=400, detail="Phone number already registered")

    user = User(
        full_name=body.full_name,
        email=body.email,
        phone=body.phone,
        hashed_password=pwd_context.hash(body.password),
        role=body.role,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id))
    return TokenResponse(
        access_token=token,
        user={"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role},
    )


@router.post("/signin", response_model=TokenResponse)
def signin(body: SignInRequest, db: Session = Depends(get_db)):
    """Authenticate an existing user and return a JWT."""
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not pwd_context.verify(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    token = create_access_token(str(user.id))
    return TokenResponse(
        access_token=token,
        user={"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role},
    )


@router.get("/me", response_model=UserProfileResponse)
def get_me(user: User = Depends(get_current_user)) -> User:
    """Return the authenticated user's profile."""
    return user
