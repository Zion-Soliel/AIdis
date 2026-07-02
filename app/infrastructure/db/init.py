"""Database initialization: DDL table creation and indexing.

Idempotent — uses IF NOT EXISTS for safe re-runs.
"""

import sqlite3

from app.infrastructure.db.connection import get_connection
from app.shared.logger import get_logger

logger = get_logger(__name__)

DDL_STATEMENTS = [
    # Users
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE,
        hashed_password TEXT NOT NULL,
        nickname TEXT NOT NULL DEFAULT '',
        avatar_url TEXT,
        role TEXT NOT NULL DEFAULT 'user'
            CHECK(role IN ('user', 'admin')),
        status TEXT NOT NULL DEFAULT 'active'
            CHECK(status IN ('active', 'disabled')),
        last_login_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    # Expert Profiles
    """
    CREATE TABLE IF NOT EXISTS expert_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        real_name TEXT NOT NULL,
        title TEXT NOT NULL,
        bio TEXT NOT NULL DEFAULT '',
        avatar_url TEXT,
        expertise_tags TEXT NOT NULL DEFAULT '[]',
        core_viewpoints TEXT,
        debate_style TEXT,
        signature_phrases TEXT,
        status TEXT NOT NULL DEFAULT 'pending'
            CHECK(status IN ('pending', 'approved', 'rejected')),
        reviewed_by INTEGER,
        reviewed_at TEXT,
        rejection_reason TEXT,
        rejected_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL
    )
    """,
    # AI Configs
    """
    CREATE TABLE IF NOT EXISTS ai_configs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        system_prompt TEXT NOT NULL,
        style TEXT NOT NULL DEFAULT 'neutral'
            CHECK(style IN ('neutral', 'aggressive', 'socratic', 'humorous')),
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    # Discussions
    """
    CREATE TABLE IF NOT EXISTS discussions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        topic TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'draft'
            CHECK(status IN ('draft', 'scheduled', 'live', 'ended', 'archived')),
        max_seats INTEGER NOT NULL DEFAULT 6,
        visibility TEXT NOT NULL DEFAULT 'public'
            CHECK(visibility IN ('public', 'private')),
        created_by INTEGER NOT NULL,
        started_at TEXT,
        ended_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    # Discussion Seats
    """
    CREATE TABLE IF NOT EXISTS discussion_seats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_id INTEGER NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('expert', 'ai')),
        expert_id INTEGER,
        ai_config_id INTEGER,
        display_name TEXT NOT NULL,
        seat_order INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (discussion_id) REFERENCES discussions(id) ON DELETE CASCADE,
        FOREIGN KEY (expert_id) REFERENCES expert_profiles(id) ON DELETE CASCADE,
        FOREIGN KEY (ai_config_id) REFERENCES ai_configs(id) ON DELETE SET NULL
    )
    """,
    # Messages
    """
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_id INTEGER NOT NULL,
        seat_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        turn_order INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (discussion_id) REFERENCES discussions(id) ON DELETE CASCADE,
        FOREIGN KEY (seat_id) REFERENCES discussion_seats(id) ON DELETE CASCADE
    )
    """,
    # Analysis Events
    """
    CREATE TABLE IF NOT EXISTS analysis_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        type TEXT NOT NULL
            CHECK(type IN ('consensus', 'divergence', 'emotion_shift', 'key_quote')),
        severity REAL NOT NULL DEFAULT 0.5 CHECK(severity >= 0 AND severity <= 1),
        summary TEXT NOT NULL,
        related_seat_ids TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (discussion_id) REFERENCES discussions(id) ON DELETE CASCADE,
        FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE CASCADE
    )
    """,
    # Discussion Summaries
    """
    CREATE TABLE IF NOT EXISTS discussion_summaries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        discussion_id INTEGER NOT NULL UNIQUE,
        key_agreements TEXT NOT NULL DEFAULT '[]',
        key_disagreements TEXT NOT NULL DEFAULT '[]',
        overall_sentiment TEXT NOT NULL DEFAULT 'neutral'
            CHECK(overall_sentiment IN ('positive', 'neutral', 'negative')),
        highlights TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (discussion_id) REFERENCES discussions(id) ON DELETE CASCADE
    )
    """,
    # Token Blacklist
    """
    CREATE TABLE IF NOT EXISTS token_blacklist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        jti TEXT NOT NULL UNIQUE,
        expires_at TEXT NOT NULL
    )
    """,
]

INDEX_STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS idx_messages_discussion_turn "
    "ON messages(discussion_id, turn_order)",
    "CREATE INDEX IF NOT EXISTS idx_analysis_events_discussion "
    "ON analysis_events(discussion_id)",
    "CREATE INDEX IF NOT EXISTS idx_expert_profiles_status "
    "ON expert_profiles(status)",
    "CREATE INDEX IF NOT EXISTS idx_discussions_status_visibility "
    "ON discussions(status, visibility)",
]


def initialize_db(db_path: str | None = None) -> None:
    """Execute DDL and create indexes. Idempotent (IF NOT EXISTS).

    Args:
        db_path: Optional database path override.
    """
    conn = get_connection(db_path)
    try:
        for stmt in DDL_STATEMENTS:
            conn.execute(stmt)
        for stmt in INDEX_STATEMENTS:
            conn.execute(stmt)
        conn.commit()
        logger.info("Database initialized successfully")
    except sqlite3.Error as e:
        logger.error(f"Database initialization failed: {e}")
        conn.rollback()
        raise


def reset_db(db_path: str | None = None) -> None:
    """Drop all tables and re-initialize. For testing and --reset flag."""
    conn = get_connection(db_path)
    try:
        conn.execute("PRAGMA foreign_keys=OFF")
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = [row[0] for row in cursor.fetchall()]
        for table in tables:
            conn.execute(f"DROP TABLE IF EXISTS {table}")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.commit()
        logger.info("Database reset complete")
    except sqlite3.Error as e:
        logger.error(f"Database reset failed: {e}")
        conn.rollback()
        raise
    finally:
        close_connection()

    # Re-initialize
    initialize_db(db_path)
