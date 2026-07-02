"""Health check endpoint — GET /health

Per system-config-ops-doc-part1.md §4.4.
"""

from fastapi import APIRouter

from app.infrastructure.db.connection import get_connection
from app.shared.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """Health check: verifies API and database connectivity."""
    db_status = "connected"
    try:
        conn = get_connection()
        conn.execute("SELECT 1")
    except Exception as e:
        db_status = "error"
        logger.error(f"event=health_check_failed error={e}")

    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "db": db_status,
    }
