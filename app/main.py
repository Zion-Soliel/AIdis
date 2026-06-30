"""Application entry point — FastAPI app factory with lifecycle management."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.infrastructure.auth.jwt import configure_jwt
from app.infrastructure.db.connection import close_connection, get_connection
from app.infrastructure.db.init import initialize_db
from app.interfaces.routers import (
    admin,
    analysis,
    auth,
    discussions,
    experts,
    messages,
)
from app.interfaces.websocket import studio
from app.shared.logger import get_logger, setup_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle: startup and shutdown events."""
    # ── Startup ──────────────────────────────────────────────
    setup_logger(level=settings.log_level)

    # Configure JWT from settings
    configure_jwt(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=settings.jwt_access_token_expire_minutes,
        refresh_expire_days=settings.jwt_refresh_token_expire_days,
    )

    # Initialize database (idempotent)
    initialize_db(settings.database_url)
    logger.info(
        f"Application started: env={settings.app_env} "
        f"db={settings.database_url}"
    )

    yield

    # ── Shutdown ─────────────────────────────────────────────
    close_connection()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        Configured FastAPI app instance.
    """
    app = FastAPI(
        title="AI Roundtable API",
        description="AI 圆桌会谈系统 — 数据层与项目基建",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register REST routers
    app.include_router(admin.router)
    app.include_router(auth.router)
    app.include_router(experts.router)
    app.include_router(discussions.router)
    app.include_router(messages.router)
    app.include_router(analysis.router)

    # Register WebSocket router
    app.include_router(studio.router)

    return app


# Application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
