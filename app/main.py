"""Application entry point — FastAPI app factory with lifecycle management.

Per system-config-ops-doc-part2.md §7-8:
- Global error handlers with unified {error: {code, message, request_id}} format
- RequestID middleware for log correlation
- Health check at GET /health
- Structured app_startup / app_shutdown log events
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.domain.exceptions.base import DomainError
from app.infrastructure.auth.jwt import configure_jwt
from app.infrastructure.db.connection import close_connection
from app.infrastructure.db.init import initialize_db
from app.interfaces.middleware.request_id import RequestIDMiddleware
from app.interfaces.routers import (
    admin,
    analysis,
    auth,
    discussions,
    experts,
    health,
    messages,
)
from app.interfaces.websocket import studio
from app.shared.error_handlers import (
    domain_error_handler,
    generic_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from app.shared.logger import get_logger, setup_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle: startup and shutdown events."""
    # ── Startup ──────────────────────────────────────────────
    # Validate required config (JWT_SECRET_KEY)
    settings.validate()

    setup_logger(
        level=settings.log_level,
        log_file=settings.log_file,
    )

    configure_jwt(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=settings.jwt_access_token_expire_minutes,
        refresh_expire_days=settings.jwt_refresh_token_expire_days,
    )

    initialize_db(settings.database_url)

    logger.info(
        f"event=app_startup db_path={settings.database_url} "
        f"log_level={settings.log_level} cors_origins={settings.cors_origins}"
    )

    yield

    # ── Shutdown ─────────────────────────────────────────────
    close_connection()
    logger.info("event=app_shutdown")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="AI Roundtable API",
        description="AI 圆桌会谈系统",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Request ID middleware (first, so all requests get an ID)
    app.add_middleware(RequestIDMiddleware)

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers
    app.add_exception_handler(DomainError, domain_error_handler)
    from fastapi import HTTPException as FastAPIHTTPException
    from fastapi.exceptions import RequestValidationError
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(FastAPIHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # Register REST routers
    app.include_router(health.router)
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
