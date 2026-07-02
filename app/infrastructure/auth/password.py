"""Password hashing and verification using passlib bcrypt.

Per system-config-ops-doc-part1.md §3.1: BCRYPT_ROUNDS controls hashing cost.
"""

from passlib.context import CryptContext

from app.config import settings

# Use BCRYPT_ROUNDS from config, default 12
_bcrypt_rounds = settings.bcrypt_rounds

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=_bcrypt_rounds,
)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt.

    Args:
        password: Plaintext password.

    Returns:
        Hashed password string.
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a hashed one.

    Args:
        plain_password: Plaintext password to check.
        hashed_password: Stored bcrypt hash.

    Returns:
        True if the password matches.
    """
    return pwd_context.verify(plain_password, hashed_password)
