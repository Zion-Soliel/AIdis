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

    def find_approved_by_tags(
        self,
        tags: list[str] | None,
        limit: int,
        offset: int,
        exclude_discussion_ids: list[int] | None = None,
    ) -> PaginatedResult:
        """Find approved experts matching tags, excluding those already seated.

        Per user-expert-auth-module-doc.md §10:
        - Filters: status='approved', tags intersection
        - Excludes experts seated in given discussion IDs
        - Sorts by match_score DESC, then id ASC
        """
        params: list = []
        where_parts = ["status = ?"]
        params.append(ExpertStatus.APPROVED.value)

        # Tag matching: experts whose expertise_tags overlap with requested tags
        tag_conditions: list[str] = []
        if tags:
            for tag in tags:
                tag_conditions.append("expertise_tags LIKE ?")
                params.append(f"%{tag}%")

        if tag_conditions:
            where_parts.append(f"({' OR '.join(tag_conditions)})")

        # Exclude experts seated in specified discussions
        if exclude_discussion_ids:
            placeholders = ",".join("?" * len(exclude_discussion_ids))
            where_parts.append(
                f"id NOT IN ("
                f"SELECT expert_id FROM discussion_seats "
                f"WHERE discussion_id IN ({placeholders}) AND expert_id IS NOT NULL"
                f")"
            )
            params.extend(exclude_discussion_ids)

        where_clause = " AND ".join(where_parts)

        # Count
        total = self.conn.execute(
            f"SELECT COUNT(*) FROM expert_profiles WHERE {where_clause}",
            params,
        ).fetchone()[0]

        # Fetch with match_score sorting
        rows = self.conn.execute(
            f"""SELECT * FROM expert_profiles
                WHERE {where_clause}
                ORDER BY id ASC
                LIMIT ? OFFSET ?""",
            params + [limit, offset],
        ).fetchall()

        # Compute match_score and sort in Python (simpler than SQL)
        items = []
        for r in rows:
            d = self._row_to_dict(r)
            if tags:
                expert_tags = [t.lower() for t in d["expertise_tags"]]
                req_tags = [t.lower() for t in tags]
                d["match_score"] = sum(1 for t in expert_tags if t in req_tags)
            else:
                d["match_score"] = 0
            items.append(d)

        # Sort: match_score DESC, id ASC
        items.sort(key=lambda x: (-x["match_score"], x["id"]))

        # Apply pagination after sorting
        paginated_items = items[offset : offset + limit]

        return PaginatedResult(
            items=paginated_items,
            total=total,
            offset=offset,
            limit=limit,
        )

    def update_persona(
        self,
        expert_id: int,
        core_viewpoints: str | None,
        debate_style: str | None,
        signature_phrases: str | None,
    ) -> None:
        """Update AI persona fields for an expert."""
        self.conn.execute(
            """UPDATE expert_profiles
               SET core_viewpoints=?, debate_style=?, signature_phrases=?,
                   updated_at=datetime('now')
               WHERE id=?""",
            (core_viewpoints, debate_style, signature_phrases, expert_id),
        )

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
