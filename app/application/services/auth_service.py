"""AuthService — registration, login, logout, token refresh.

Per data-auth-alignment-fix.md §4:
- access_token 30min + refresh_token 7d
- logout: JTI → token_blacklist
- register accepts nickname
"""

import sqlite3
from datetime import datetime, timezone

from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import UnauthorizedError
from app.domain.exceptions.user import UserAlreadyExistsError
from app.infrastructure.auth.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_token_jti,
)
from app.infrastructure.auth.password import hash_password, verify_password
from app.infrastructure.repositories.token_blacklist_repo import TokenBlacklistRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.logger import get_logger

logger = get_logger(__name__)

USER_FIELDS = ("id", "email", "nickname", "avatar_url", "role", "status", "created_at")


class AuthService:
    """Authentication and authorization domain service."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.user_repo = UserRepository(connection)
        self.blacklist_repo = TokenBlacklistRepository(connection)

    def register(self, email: str, password: str, nickname: str = "") -> dict:
        """Register a new user account.

        Args:
            email: User email.
            password: Plaintext password.
            nickname: Display name (defaults to empty string).

        Returns:
            Dict with user info and token pair.

        Raises:
            UserAlreadyExistsError: If email is taken.
        """
        if self.user_repo.exists_by_email(email):
            raise UserAlreadyExistsError(email)

        user = User(
            id=None,
            email=email,
            hashed_password=hash_password(password),
            role=UserRole.USER,
            nickname=nickname or "",
        )
        self.user_repo.create(user)
        self.conn.commit()

        logger.info(
            f"event=user_register user_id={user.id} email={email}"
        )

        access_token = create_access_token(user.id, user.role)
        refresh_token = create_refresh_token(user.id, user.role)
        return {
            "user": self._user_dict(user),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    def login(self, email: str, password: str) -> dict:
        """Authenticate user and return token pair.

        Args:
            email: User email.
            password: Plaintext password.

        Returns:
            Dict with user info and token pair.

        Raises:
            UnauthorizedError: If credentials invalid or account disabled.
        """
        user = self.user_repo.find_by_email(email)
        if not user:
            raise UnauthorizedError("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedError("Account is disabled")

        if not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")

        # Record login timestamp
        self.user_repo.record_login(user.id)
        self.conn.commit()

        logger.info(
            f"event=user_login user_id={user.id} email={email}"
        )

        access_token = create_access_token(user.id, user.role)
        refresh_token = create_refresh_token(user.id, user.role)
        return {
            "user": self._user_dict(user),
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    def logout(self, access_token: str) -> None:
        """Logout: blacklist the access token JTI.

        Args:
            access_token: Current access token to revoke.
        """
        try:
            jti = get_token_jti(access_token)
            payload = decode_token(access_token)
            expires_at = datetime.fromtimestamp(
                payload["exp"], tz=timezone.utc
            ).isoformat()
            self.blacklist_repo.add(jti, expires_at)
            self.conn.commit()
            logger.info(
                f"event=token_revoked jti={jti}"
            )
        except Exception as e:
            logger.warning(f"Logout token processing warning: {e}")
            # Logout is best-effort — don't fail if token already expired

    def refresh_token(self, refresh_token: str) -> dict:
        """Refresh access token using a valid refresh token.

        Args:
            refresh_token: Valid refresh token (7d).

        Returns:
            Dict with new access_token.

        Raises:
            UnauthorizedError: If token is invalid, expired, or wrong type.
        """
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise UnauthorizedError("Not a refresh token")

            user_id = int(payload["sub"])
            role = UserRole(payload["role"])

            # Verify user still exists and is active
            user = self.user_repo.find_by_id(user_id)
            if not user or not user.is_active:
                raise UnauthorizedError("User not found or disabled")

            new_access = create_access_token(user_id, role)
            return {
                "access_token": new_access,
                "token_type": "bearer",
            }
        except UnauthorizedError:
            raise
        except Exception:
            raise UnauthorizedError("Invalid or expired refresh token")

    def _user_dict(self, user: User) -> dict:
        return {
            "id": user.id,
            "email": user.email,
            "nickname": user.nickname,
            "avatar_url": user.avatar_url,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at,
        }
