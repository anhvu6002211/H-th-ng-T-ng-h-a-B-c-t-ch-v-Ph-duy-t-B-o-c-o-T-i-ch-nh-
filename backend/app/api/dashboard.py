"""Dashboard API — statistics and analytics."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.schemas.document import DashboardStats
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get dashboard statistics."""
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    # Total documents
    total = (await db.execute(select(func.count(Document.id)))).scalar() or 0

    # By status
    async def count_status(*statuses):
        result = await db.execute(
            select(func.count(Document.id)).where(Document.status.in_(statuses))
        )
        return result.scalar() or 0

    processing = await count_status(DocumentStatus.PROCESSING)
    pending = await count_status(
        DocumentStatus.PENDING_REVIEW,
        DocumentStatus.PENDING_MANAGER,
        DocumentStatus.PENDING_DIRECTOR,
    )
    approved = await count_status(DocumentStatus.APPROVED)
    rejected = await count_status(DocumentStatus.REJECTED)

    # Avg confidence
    avg_conf = (await db.execute(
        select(func.avg(Document.confidence_score)).where(Document.confidence_score.isnot(None))
    )).scalar() or 0.0

    # Documents today
    docs_today = (await db.execute(
        select(func.count(Document.id)).where(Document.created_at >= today_start)
    )).scalar() or 0

    return DashboardStats(
        total_documents=total,
        processing=processing,
        pending_review=pending,
        approved=approved,
        rejected=rejected,
        avg_confidence=round(avg_conf, 2),
        documents_today=docs_today,
    )
