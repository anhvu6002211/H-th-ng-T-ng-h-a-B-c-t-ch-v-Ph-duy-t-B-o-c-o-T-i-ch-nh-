"""
Financial Extraction System — FastAPI Application Entry Point.

Hệ thống Tự động hóa Bóc tách và Phê duyệt Báo cáo Tài chính
"""
import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.config import settings
from app.database import engine, Base
from app.api.auth import router as auth_router
from app.api.documents import router as documents_router
from app.api.dashboard import router as dashboard_router
from app.core.websocket import ws_manager

# ── Logging ───────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup."""
    logger.info("🚀 Starting Financial Extraction System...")
    async with engine.begin() as conn:
        # Import all models so they are registered
        from app.models import User, Document, Approval  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Database tables created")
    yield
    logger.info("👋 Shutting down...")


# ── App ───────────────────────────────────────────────────
app = FastAPI(
    title="Financial Extraction System",
    description="Hệ thống Tự động hóa Bóc tách và Phê duyệt Báo cáo Tài chính",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API Routes ────────────────────────────────────────────
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(documents_router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard_router, prefix=settings.API_V1_PREFIX)


# ── WebSocket ─────────────────────────────────────────────
@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int):
    """WebSocket endpoint for realtime progress updates."""
    await ws_manager.connect(websocket, user_id)
    try:
        while True:
            # Keep connection alive, receive any client messages
            data = await websocket.receive_text()
            # Echo back for ping/pong
            await websocket.send_json({"type": "pong", "data": data})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, user_id)
        logger.info(f"WebSocket disconnected: user {user_id}")


# ── Health Check ──────────────────────────────────────────
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "financial-extraction-api"}


@app.get("/")
async def root():
    return {
        "name": "Financial Extraction System",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "running",
    }
