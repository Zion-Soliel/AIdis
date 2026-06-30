"""AuthService — registration, login, token refresh."""

import sqlite3
from datetime import datetime, timezone

from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import UnauthorizedError
from app.domain.exceptions.user import UserAlreadyExistsError, UserNotFoundError
from app.infrastructure.auth.jwt import (
    create_access_token,
    decode_token,
    get_token_jti,
)
from app.infrastructure.auth.password import hash_password, verify_password
from app.infrastructure.repositories.token_blacklist_repo import TokenBlacklistRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.logger import get_logger

logger = get_logger(__name__)


class AuthService:
    """Authentication and authorization domain service."""

    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.user_repo = UserRepository(connection)
        self.blacklist_repo = TokenBlacklistRepository(connection)

    def register(self, email: str, password: str) -> dict:
        """Register a new user account.

        Args:
            email: User email.
            password: Plaintext password.

        Returns:
            Dict with user info and tokens.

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
        )
        self.user_repo.create(user)
        self.conn.commit()

        logger.info(f"User registered: id={user.id} email={email}")

        token = create_access_token(user.id, user.role)
        return {
            "user": {
                "id": user.id,
                "email": user.email,
                "role": user.role.value,
                "created_at": user.created_at,
            },
            "access_token": token,
            "token_type": "bearer",
        }

    def login(self, email: str, password: str) -> dict:
        """Authenticate user and return JWT.

        Args:
            email: User email.
            password: Plaintext password.

        Returns:
            Dict with user info and tokens.

        Raises:
            UnauthorizedError: If credentials are invalid.
        """
        user = self.user_repo.find_by_email(email)
        if not user:
            raise UnauthorizedError("Invalid email or password")

        if not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")

        logger.info(f"User logged in: id={user.id} email={email}")

        token = create_access_token(user.id, user.role)
        return {
            "user": {
                "id": user.id,
                "email": user.email,
                "role": user.role.value,
                "created_at": user.created_at,
            },
            "access_token": token,
            "token_type": "bearer",
        }

    def refresh_token(self, old_token: str) -> dict:
        """Refresh an access token by revoking the old one and issuing a new one.

        Args:
            old_token: Current valid JWT.

        Returns:
            Dict with new access_token.

        Raises:
            UnauthorizedError: If token is invalid or expired.
        """
        try:
            payload = decode_token(old_token)
            jti = get_token_jti(old_token)

            # Blacklist the old token
            expires_at = datetime.fromtimestamp(
                payload["exp"], tz=timezone.utc
            ).isoformat()
            self.blacklist_repo.add(jti, expires_at)
            self.conn.commit()

            user_id = int(payload["sub"])
            role = UserRole(payload["role"])

            new_token = create_access_token(user_id, role)
            return {
                "access_token": new_token,
                "token_type": "bearer",
            }
        except Exception:
            raise UnauthorizedError("Invalid or expired token")
