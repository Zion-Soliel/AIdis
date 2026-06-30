"""JWT token creation, verification, and decoding.

Per data-auth-alignment-fix.md §4:
- access_token: 30min
- refresh_token: 7d
- logout: JTI blacklist
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt

from app.domain.enums.user_role import UserRole

# Default values — overridden by config in production
DEFAULT_SECRET = "change-me-in-production-use-a-strong-random-key"
DEFAULT_ALGORITHM = "HS256"
DEFAULT_ACCESS_EXPIRE_MINUTES = 30
DEFAULT_REFRESH_EXPIRE_DAYS = 7


class JWTConfig:
    """JWT configuration holder."""

    def __init__(
        self,
        secret_key: str = DEFAULT_SECRET,
        algorithm: str = DEFAULT_ALGORITHM,
        access_token_expire_minutes: int = DEFAULT_ACCESS_EXPIRE_MINUTES,
        refresh_token_expire_days: int = DEFAULT_REFRESH_EXPIRE_DAYS,
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days


# Global config — updated at app startup from environment
jwt_config = JWTConfig()


def configure_jwt(
    secret_key: str,
    algorithm: str = DEFAULT_ALGORITHM,
    expire_minutes: int = DEFAULT_ACCESS_EXPIRE_MINUTES,
    refresh_expire_days: int = DEFAULT_REFRESH_EXPIRE_DAYS,
) -> None:
    """Update global JWT configuration. Called at app startup."""
    global jwt_config
    jwt_config = JWTConfig(
        secret_key=secret_key,
        algorithm=algorithm,
        access_token_expire_minutes=expire_minutes,
        refresh_token_expire_days=refresh_expire_days,
    )


def create_access_token(
    user_id: int,
    role: UserRole,
) -> str:
    """Create a JWT access token (30min expiry).

    Args:
        user_id: User ID for 'sub' claim.
        role: User role for 'role' claim.

    Returns:
        Encoded JWT string.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "jti": str(uuid.uuid4()),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=jwt_config.access_token_expire_minutes),
    }
    return jwt.encode(payload, jwt_config.secret_key, algorithm=jwt_config.algorithm)


def create_refresh_token(
    user_id: int,
    role: UserRole,
) -> str:
    """Create a JWT refresh token (7d expiry).

    Args:
        user_id: User ID for 'sub' claim.
        role: User role for 'role' claim.

    Returns:
        Encoded JWT string.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "jti": str(uuid.uuid4()),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=jwt_config.refresh_token_expire_days),
    }
    return jwt.encode(payload, jwt_config.secret_key, algorithm=jwt_config.algorithm)


def decode_token(token: str) -> dict:
    """Decode and verify a JWT token.

    Args:
        token: JWT token string.

    Returns:
        Decoded payload dict with claims: sub, role, jti, type, exp, iat.

    Raises:
        jwt.ExpiredSignatureError: If token is expired.
        jwt.InvalidTokenError: If token is invalid.
    """
    return jwt.decode(
        token,
        jwt_config.secret_key,
        algorithms=[jwt_config.algorithm],
    )


def get_token_jti(token: str) -> str:
    """Extract JTI from a token without full verification.

    Args:
        token: JWT token string.

    Returns:
        JTI string.
    """
    payload = jwt.decode(
        token,
        jwt_config.secret_key,
        algorithms=[jwt_config.algorithm],
        options={"verify_exp": False},
    )
    return payload["jti"]
