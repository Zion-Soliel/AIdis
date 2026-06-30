"""SQLite connection management.

Thread-local connections, WAL mode, busy_timeout, foreign_keys enforcement.
"""

import os
import sqlite3
import threading
from typing import Optional

# Thread-local storage for connections
_local = threading.local()

# Default database path
DEFAULT_DB_PATH = os.environ.get("DATABASE_URL", "./data/ai_roundtable.db")


def get_db_path() -> str:
    """Get the database file path from environment or default."""
    return os.environ.get("DATABASE_URL", DEFAULT_DB_PATH)


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Get a thread-local database connection.

    Creates a new connection if one doesn't exist for the current thread.
    Configures WAL mode, busy_timeout, and foreign key enforcement.

    Args:
        db_path: Database file path. Uses DATABASE_URL env var or default if None.

    Returns:
        sqlite3.Connection configured for the current thread.
    """
    path = db_path or get_db_path()

    # Return existing connection for this thread if available
    if hasattr(_local, "connection") and _local.connection is not None:
        return _local.connection

    # Ensure data directory exists
    db_dir = os.path.dirname(path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row

    # Performance & concurrency settings
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")

    _local.connection = conn
    return conn


def close_connection() -> None:
    """Close the thread-local connection if open."""
    if hasattr(_local, "connection") and _local.connection is not None:
        _local.connection.close()
        _local.connection = None


def reset_connection() -> None:
    """Reset (close and remove) the thread-local connection."""
    close_connection()
    if hasattr(_local, "connection"):
        del _local.connection
