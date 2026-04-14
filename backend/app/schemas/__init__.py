"""Schemas package."""
from app.schemas.user import UserRegister, UserLogin, UserResponse, TokenResponse
from app.schemas.document import (
    DocumentResponse, DocumentListResponse, DocumentUpdateData,
    ApprovalRequest, ApprovalResponse,
    DashboardStats, WSProgress,
)

__all__ = [
    "UserRegister", "UserLogin", "UserResponse", "TokenResponse",
    "DocumentResponse", "DocumentListResponse", "DocumentUpdateData",
    "ApprovalRequest", "ApprovalResponse",
    "DashboardStats", "WSProgress",
]
