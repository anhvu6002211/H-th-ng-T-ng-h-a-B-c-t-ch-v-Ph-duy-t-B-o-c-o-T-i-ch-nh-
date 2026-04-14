"""Document model — stores uploaded files and their extracted data."""
import enum
from datetime import datetime

from sqlalchemy import (
    Column, DateTime, Enum, Float, ForeignKey, Integer, String, Text, func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from app.database import Base


class DocumentStatus(str, enum.Enum):
    """Document processing & approval lifecycle."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTION_FAILED = "extraction_failed"
    EXTRACTED = "extracted"
    PENDING_REVIEW = "pending_review"
    PENDING_MANAGER = "pending_manager"
    PENDING_DIRECTOR = "pending_director"
    APPROVED = "approved"
    REJECTED = "rejected"


class DocumentType(str, enum.Enum):
    """Supported financial document types (MVP: quotation + invoice)."""
    QUOTATION = "quotation"      # Báo giá
    INVOICE = "invoice"          # Hóa đơn
    UNKNOWN = "unknown"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    # ── File info ─────────────────────────────────────────
    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_hash = Column(String(64), unique=True, index=True)   # SHA256
    file_size = Column(Integer)                                # bytes
    page_count = Column(Integer, default=0)

    # ── Processing ────────────────────────────────────────
    status = Column(
        Enum(DocumentStatus),
        default=DocumentStatus.UPLOADED,
        nullable=False,
        index=True,
    )
    celery_task_id = Column(String(255), nullable=True)
    processing_error = Column(Text, nullable=True)

    # ── Extraction results ────────────────────────────────
    document_type = Column(Enum(DocumentType), default=DocumentType.UNKNOWN)
    extracted_data = Column(JSONB, nullable=True)       # Flexible schema
    raw_markdown = Column(Text, nullable=True)          # Docling output
    confidence_score = Column(Float, default=0.0)

    # ── Approval ──────────────────────────────────────────
    approval_flag = Column(String(50), nullable=True)   # e.g. HIGH_VALUE
    approval_note = Column(Text, nullable=True)

    # ── Relations ─────────────────────────────────────────
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    uploader = relationship("User", back_populates="documents", foreign_keys=[uploaded_by])
    approvals = relationship("Approval", back_populates="document", order_by="Approval.created_at.desc()")

    # ── Timestamps ────────────────────────────────────────
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Document {self.id}: {self.filename} [{self.status.value}]>"
