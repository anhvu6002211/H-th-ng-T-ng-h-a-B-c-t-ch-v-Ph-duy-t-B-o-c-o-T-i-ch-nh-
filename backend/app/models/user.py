"""User model for authentication and role-based access."""
import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class UserRole(str, enum.Enum):
    """User roles for approval hierarchy."""
    STAFF = "staff"
    MANAGER = "manager"
    DIRECTOR = "director"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.STAFF, nullable=False)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    documents = relationship("Document", back_populates="uploader", foreign_keys="Document.uploaded_by")
    approvals = relationship("Approval", back_populates="approver")

    def __repr__(self):
        return f"<User {self.email} ({self.role.value})>"
