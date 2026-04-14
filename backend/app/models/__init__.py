"""Models package — import all models so Alembic can detect them."""
from app.models.user import User, UserRole
from app.models.document import Document, DocumentStatus, DocumentType
from app.models.approval import Approval, ApprovalAction

__all__ = [
    "User", "UserRole",
    "Document", "DocumentStatus", "DocumentType",
    "Approval", "ApprovalAction",
]
