# API routes package
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.dashboard import router as dashboard_router

__all__ = ["auth_router", "documents_router", "dashboard_router"]
