from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserCreate, UserProfile

Password = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterRequest(UserCreate):
    password: Password


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]

    model_config = ConfigDict(extra="forbid")


class AuthResponse(BaseModel):
    token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfile
