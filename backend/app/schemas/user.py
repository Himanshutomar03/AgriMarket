from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    role: str = "farmer"


class UserCreate(UserBase):
    password: str


class UserRead(UserBase):
    id: int
    is_active: bool = True
    is_verified: bool = False
