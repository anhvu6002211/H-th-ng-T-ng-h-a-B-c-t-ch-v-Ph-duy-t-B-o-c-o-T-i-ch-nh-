"""Pydantic schemas for Document & Approval endpoints."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.models.document import DocumentStatus, DocumentType
from app.models.approval import ApprovalAction


# ── Document Schemas ──────────────────────────────────────

class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_size: int | None
    page_count: int | None
    status: DocumentStatus
    document_type: DocumentType | None
    confidence_score: float | None
    extracted_data: dict | None = None
    raw_markdown: str | None = None
    approval_flag: str | None = None
    uploaded_by: int
    uploader_name: str | None = None
    created_at: datetime | None
    updated_at: datetime | None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int


class DocumentUpdateData(BaseModel):
    """Schema for manually editing extracted data."""
    extracted_data: dict


# ── Approval Schemas ──────────────────────────────────────

class ApprovalRequest(BaseModel):
    action: ApprovalAction
    comment: str | None = None


class ApprovalResponse(BaseModel):
    id: int
    document_id: int
    approver_id: int | None
    action: ApprovalAction
    comment: str | None
    rule_result: dict | None = None
    created_at: datetime | None

    class Config:
        from_attributes = True


# ── Dashboard Schemas ─────────────────────────────────────

class DashboardStats(BaseModel):
    total_documents: int
    processing: int
    pending_review: int
    approved: int
    rejected: int
    avg_confidence: float
    documents_today: int


# ── WebSocket Schemas ─────────────────────────────────────

class WSProgress(BaseModel):
    document_id: int
    step: str
    progress: int        # 0-100
    message: str = ""
