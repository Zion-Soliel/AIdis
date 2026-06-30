"""ExpertProfileRepository — CRUD, lookup by user_id, paginated by status.

Per data-auth-alignment-fix.md §3: handles core_viewpoints, debate_style,
signature_phrases, rejection_reason, rejected_at.
"""

import json
import sqlite3
from typing import Optional

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.enums.expert_status import ExpertStatus
from app.shared.pagination import PaginatedResult, PaginationParams


class ExpertProfileRepository:
    """Data access for ExpertProfile value object."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection

    def create(self, profile: ExpertProfile) -> ExpertProfile:
        """Insert a new expert profile."""
        cursor = self.conn.execute(
            """INSERT INTO expert_profiles
               (user_id, real_name, title, bio, expertise_tags, avatar_url,
                core_viewpoints, debate_style, signature_phrases, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                profile.user_id,
                profile.real_name,
                profile.title,
                profile.bio,
                json.dumps(profile.expertise_tags, ensure_ascii=False),
                profile.avatar_url,
                profile.core_viewpoints,
                profile.debate_style,
                profile.signature_phrases,
                profile.status.value,
            ),
        )
        profile.id = cursor.lastrowid
        return profile

    def find_by_id(self, expert_id: int) -> Optional[ExpertProfile]:
        """Find expert profile by primary key."""
        row = self.conn.execute(
            "SELECT * FROM expert_profiles WHERE id = ?", (expert_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def find_by_user_id(self, user_id: int) -> Optional[ExpertProfile]:
        """Find expert profile by user_id."""
        row = self.conn.execute(
            "SELECT * FROM expert_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return self._to_entity(row) if row else None

    def update(self, profile: ExpertProfile) -> ExpertProfile:
        """Update expert profile fields including persona and rejection trail."""
        self.conn.execute(
            """UPDATE expert_profiles
               SET real_name=?, title=?, bio=?, expertise_tags=?, avatar_url=?,
                   core_viewpoints=?, debate_style=?, signature_phrases=?,
                   status=?, reviewed_by=?, reviewed_at=?,
                   rejection_reason=?, rejected_at=?,
                   updated_at=datetime('now')
               WHERE id=?""",
            (
                profile.real_name,
                profile.title,
                profile.bio,
                json.dumps(profile.expertise_tags, ensure_ascii=False),
                profile.avatar_url,
                profile.core_viewpoints,
                profile.debate_style,
                profile.signature_phrases,
                profile.status.value,
                profile.reviewed_by,
                profile.reviewed_at,
                profile.rejection_reason,
                profile.rejected_at,
                profile.id,
            ),
        )
        return profile

    def delete(self, expert_id: int) -> None:
        """Delete expert profile by ID."""
        self.conn.execute(
            "DELETE FROM expert_profiles WHERE id = ?", (expert_id,)
        )

    def exists_by_user_id(self, user_id: int) -> bool:
        """Check if user already has an expert profile."""
        row = self.conn.execute(
            "SELECT 1 FROM expert_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        return row is not None

    def list_by_status(
        self,
        status: ExpertStatus,
        pagination: PaginationParams,
    ) -> PaginatedResult:
        """List expert profiles filtered by status with pagination."""
        total = self.conn.execute(
            "SELECT COUNT(*) FROM expert_profiles WHERE status = ?",
            (status.value,),
        ).fetchone()[0]
        rows = self.conn.execute(
            f"""SELECT * FROM expert_profiles
                WHERE status = ?
                ORDER BY created_at DESC
                {pagination.sql_clause}""",
            (status.value, *pagination.sql_params),
        ).fetchall()
        return PaginatedResult(
            items=[self._row_to_dict(r) for r in rows],
            total=total,
            offset=pagination.offset,
            limit=pagination.limit,
        )

    def list_approved(self, pagination: PaginationParams) -> PaginatedResult:
        """List approved expert profiles with pagination."""
        return self.list_by_status(ExpertStatus.APPROVED, pagination)

    def _to_entity(self, row: sqlite3.Row) -> ExpertProfile:
        return ExpertProfile(
            id=row["id"],
            user_id=row["user_id"],
            real_name=row["real_name"],
            title=row["title"],
            bio=row["bio"],
            expertise_tags=json.loads(row["expertise_tags"]),
            avatar_url=row["avatar_url"],
            status=ExpertStatus(row["status"]),
            core_viewpoints=row["core_viewpoints"] if "core_viewpoints" in row.keys() else None,
            debate_style=row["debate_style"] if "debate_style" in row.keys() else None,
            signature_phrases=row["signature_phrases"] if "signature_phrases" in row.keys() else None,
            reviewed_by=row["reviewed_by"],
            reviewed_at=row["reviewed_at"],
            rejection_reason=row["rejection_reason"] if "rejection_reason" in row.keys() else None,
            rejected_at=row["rejected_at"] if "rejected_at" in row.keys() else None,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "real_name": row["real_name"],
            "title": row["title"],
            "bio": row["bio"],
            "expertise_tags": json.loads(row["expertise_tags"]),
            "avatar_url": row["avatar_url"],
            "core_viewpoints": row["core_viewpoints"] if "core_viewpoints" in row.keys() else None,
            "debate_style": row["debate_style"] if "debate_style" in row.keys() else None,
            "signature_phrases": row["signature_phrases"] if "signature_phrases" in row.keys() else None,
            "status": row["status"],
            "reviewed_by": row["reviewed_by"],
            "reviewed_at": row["reviewed_at"],
            "rejection_reason": row["rejection_reason"] if "rejection_reason" in row.keys() else None,
            "rejected_at": row["rejected_at"] if "rejected_at" in row.keys() else None,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }
