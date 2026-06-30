"""TokenBlacklistRepository — write JTI, check revocation."""

import sqlite3


class TokenBlacklistRepository:
    """Data access for JWT token blacklist (Demo: optional)."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def add(self, jti: str, expires_at: str) -> None:
        """Add a JTI to the blacklist."""
        self.conn.execute(
            "INSERT OR IGNORE INTO token_blacklist (jti, expires_at) VALUES (?, ?)",
            (jti, expires_at),
        )

    def is_blacklisted(self, jti: str) -> bool:
        """Check if a JTI has been revoked."""
        row = self.conn.execute(
            "SELECT 1 FROM token_blacklist WHERE jti = ?", (jti,)
        ).fetchone()
        return row is not None

    def cleanup_expired(self) -> int:
        """Remove expired tokens. Returns count of deleted rows."""
        cursor = self.conn.execute(
            "DELETE FROM token_blacklist WHERE expires_at < datetime('now')"
        )
        return cursor.rowcount
