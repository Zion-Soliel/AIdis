"""JWT authentication middleware for FastAPI.

Provides dependency injection for route handlers:
- get_current_user: Extracts and validates JWT, returns payload.
- require_role: Factory that enforces a minimum role.
"""

from typing import Optional

from fastapi import Depends, Header
from fastapi import HTTPException as FastAPIHTTPException
from fastapi import status

from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import UnauthorizedError
from app.infrastructure.auth.jwt import decode_token


async def get_current_user(
    authorization: Optional[str] = Header(None),
) -> dict:
    """FastAPI dependency: extract and validate JWT from Authorization header.

    Args:
        authorization: Authorization header value (Bearer <token>).

    Returns:
        Decoded JWT payload with keys: sub, role, jti, exp, iat.

    Raises:
        HTTPException 401: If token is missing, invalid, or expired.
    """
    if not authorization:
        raise FastAPIHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise FastAPIHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme. Use: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_token(token)
        return payload
    except UnauthorizedError:
        raise FastAPIHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_role(*allowed_roles: UserRole):
    """Factory: create a dependency that enforces a specific role.

    Usage:
        @router.get("/admin")
        async def admin_endpoint(
            user=Depends(require_role(UserRole.ADMIN))
        ):
            ...

    Args:
        allowed_roles: One or more roles that are permitted.

    Returns:
        Dependency callable.
    """

    async def role_checker(
        payload: dict = Depends(get_current_user),
    ) -> dict:
        user_role = UserRole(payload.get("role", "user"))
        if user_role not in allowed_roles:
            raise FastAPIHTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user_role.value}' not allowed. "
                f"Required: {[r.value for r in allowed_roles]}",
            )
        return payload

    return role_checker
