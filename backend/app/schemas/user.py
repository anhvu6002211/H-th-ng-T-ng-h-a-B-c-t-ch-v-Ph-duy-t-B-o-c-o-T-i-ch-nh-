"""Pydantic schemas for User endpoints."""
from datetime import datetime
from pydantic import BaseModel, EmailStr

from app.models.user import UserRole


# ── Request Schemas ───────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ── Response Schemas ──────────────────────────────────────

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
