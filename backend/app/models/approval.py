"""Approval model — tracks every approval/rejection action with audit trail."""
import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class ApprovalAction(str, enum.Enum):
    """Actions a reviewer can take."""
    APPROVED = "approved"
    REJECTED = "rejected"
    REQUEST_EDIT = "request_edit"
    AUTO_APPROVED = "auto_approved"
    AUTO_FLAGGED = "auto_flagged"


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)

    # ── References ────────────────────────────────────────
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True)
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # null for auto-actions

    # ── Action ────────────────────────────────────────────
    action = Column(Enum(ApprovalAction), nullable=False)
    comment = Column(Text, nullable=True)

    # ── Rule engine result (for auto-actions) ─────────────
    rule_result = Column(JSONB, nullable=True)

    # ── Timestamps ────────────────────────────────────────
    created_at = Column(DateTime, server_default=func.now())

    # ── Relations ─────────────────────────────────────────
    document = relationship("Document", back_populates="approvals")
    approver = relationship("User", back_populates="approvals")

    def __repr__(self):
        return f"<Approval doc={self.document_id} action={self.action.value}>"
