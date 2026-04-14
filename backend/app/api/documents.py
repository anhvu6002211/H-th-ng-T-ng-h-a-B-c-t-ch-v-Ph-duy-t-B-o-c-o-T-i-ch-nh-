"""Documents API — upload, list, detail, update, approve/reject."""
import hashlib
import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentStatus
from app.models.approval import Approval, ApprovalAction
from app.schemas.document import (
    DocumentResponse, DocumentListResponse, DocumentUpdateData,
    ApprovalRequest, ApprovalResponse, DashboardStats,
)
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/documents", tags=["Documents"])


def _file_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _validate_file(file: UploadFile):
    """Validate file type and size."""
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' không được hỗ trợ. Chỉ chấp nhận: {settings.ALLOWED_EXTENSIONS}",
        )


# ── Upload ────────────────────────────────────────────────

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a PDF/image file for extraction."""
    _validate_file(file)

    content = await file.read()

    # Check file size
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File quá lớn ({size_mb:.1f}MB). Giới hạn: {settings.MAX_FILE_SIZE_MB}MB",
        )

    # Anti-duplicate check
    file_hash = _file_hash(content)
    existing = await db.execute(select(Document).where(Document.file_hash == file_hash))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="File này đã được upload trước đó (trùng nội dung)",
        )

    # Save file to local storage
    upload_dir = settings.upload_path / str(current_user.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / f"{file_hash}{Path(file.filename).suffix}"
    with open(file_path, "wb") as f:
        f.write(content)

    # Create document record
    doc = Document(
        filename=file.filename,
        file_path=str(file_path),
        file_hash=file_hash,
        file_size=len(content),
        uploaded_by=current_user.id,
        status=DocumentStatus.UPLOADED,
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)

    # Dispatch Celery task
    from app.workers.extraction_task import extract_document
    task = extract_document.delay(doc.id, str(file_path))
    doc.celery_task_id = task.id
    doc.status = DocumentStatus.PROCESSING

    return DocumentResponse.model_validate(doc)


# ── List Documents ────────────────────────────────────────

@router.get("/", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: DocumentStatus | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get paginated list of documents."""
    query = select(Document).order_by(desc(Document.created_at))

    # Non-admin users only see their own documents
    if current_user.role.value == "staff":
        query = query.where(Document.uploaded_by == current_user.id)

    if status_filter:
        query = query.where(Document.status == status_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar()

    # Paginate
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    docs = result.scalars().all()

    return DocumentListResponse(
        items=[DocumentResponse.model_validate(d) for d in docs],
        total=total,
        page=page,
        page_size=page_size,
    )


# ── Get Document Detail ──────────────────────────────────

@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get document details including extracted data."""
    result = await db.execute(
        select(Document)
        .options(joinedload(Document.uploader))
        .where(Document.id == document_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="Tài liệu không tồn tại")

    resp = DocumentResponse.model_validate(doc)
    resp.uploader_name = doc.uploader.full_name if doc.uploader else None
    return resp


# ── Update Extracted Data (manual edit) ───────────────────

@router.put("/{document_id}/data", response_model=DocumentResponse)
async def update_extracted_data(
    document_id: int,
    data: DocumentUpdateData,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow a reviewer to manually edit the extracted data."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Tài liệu không tồn tại")

    doc.extracted_data = data.extracted_data
    return DocumentResponse.model_validate(doc)


# ── Approve / Reject ─────────────────────────────────────

@router.post("/{document_id}/review", response_model=ApprovalResponse)
async def review_document(
    document_id: int,
    data: ApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve or reject a document."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Tài liệu không tồn tại")

    # Create approval record
    approval = Approval(
        document_id=document_id,
        approver_id=current_user.id,
        action=data.action,
        comment=data.comment,
    )
    db.add(approval)

    # Update document status
    status_map = {
        ApprovalAction.APPROVED: DocumentStatus.APPROVED,
        ApprovalAction.REJECTED: DocumentStatus.REJECTED,
        ApprovalAction.REQUEST_EDIT: DocumentStatus.PENDING_REVIEW,
    }
    new_status = status_map.get(data.action)
    if new_status:
        doc.status = new_status

    await db.flush()
    await db.refresh(approval)
    return ApprovalResponse.model_validate(approval)


# ── Get Approval History ──────────────────────────────────

@router.get("/{document_id}/approvals", response_model=list[ApprovalResponse])
async def get_approval_history(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all approval/rejection actions for a document."""
    result = await db.execute(
        select(Approval)
        .where(Approval.document_id == document_id)
        .order_by(desc(Approval.created_at))
    )
    return [ApprovalResponse.model_validate(a) for a in result.scalars().all()]


# ── Serve PDF File ────────────────────────────────────────

@router.get("/{document_id}/file")
async def get_document_file(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Serve the original uploaded file."""
    from fastapi.responses import FileResponse

    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Tài liệu không tồn tại")

    if not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="File không tồn tại trên server")

    return FileResponse(
        path=doc.file_path,
        filename=doc.filename,
        media_type="application/pdf",
    )
