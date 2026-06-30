"""UserRepository — CRUD, lookup by email, role check."""

import sqlite3
from typing import Optional

from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.shared.pagination import PaginatedResult, PaginationParams


class UserRepository:
    """Data access for User aggregate root."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, user: User) -> User:
        """Insert a new user."""
        cursor = self.conn.execute(
            """INSERT INTO users (email, hashed_password, role)
               VALUES (?, ?, ?)""",
            (user.email, user.hashed_password, user.role.value),
        )
        user.id = cursor.lastrowid
        return user

    def find_by_id(self, user_id: int) -> Optional[User]:
        """Find user by primary key."""
        row = self.conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email (used for login)."""
        row = self.conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def update(self, user: User) -> User:
        """Update user fields."""
        self.conn.execute(
            """UPDATE users SET email=?, hashed_password=?, role=?
               WHERE id=?""",
            (user.email, user.hashed_password, user.role.value, user.id),
        )
        return user

    def delete(self, user_id: int) -> None:
        """Delete user by ID (cascades to expert_profile)."""
        self.conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    def exists_by_email(self, email: str) -> bool:
        """Check if a user with the given email exists."""
        row = self.conn.execute(
            "SELECT 1 FROM users WHERE email = ?", (email,)
        ).fetchone()
        return row is not None

    def list_all(self, pagination: PaginationParams) -> PaginatedResult:
        """List all users with pagination."""
        total = self.conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]
        rows = self.conn.execute(
            f"SELECT * FROM users ORDER BY id {pagination.sql_clause}",
            pagination.sql_params,
        ).fetchall()
        return PaginatedResult(
            items=[self._row_to_dict(r) for r in rows],
            total=total,
            offset=pagination.offset,
            limit=pagination.limit,
        )

    def _to_entity(self, row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            email=row["email"],
            hashed_password=row["hashed_password"],
            role=UserRole(row["role"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "email": row["email"],
            "role": row["role"],
            "created_at": row["created_at"],
        }
