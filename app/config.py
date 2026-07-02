"""Application configuration aggregated from environment variables.

Per system-config-ops-doc-part1.md §3.1:
- JWT_SECRET_KEY is required — app startup fails if missing
- BCRYPT_ROUNDS, LOG_FILE, DEEPSEEK_* added
"""

import os
import sys
from dataclasses import dataclass, field


@dataclass
class Settings:
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL", "./data/ai_roundtable.db"
        )
    )

    # JWT (secret key REQUIRED)
    jwt_secret_key: str = field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY", "")
    )
    jwt_algorithm: str = field(
        default_factory=lambda: os.getenv("JWT_ALGORITHM", "HS256")
    )
    jwt_access_token_expire_minutes: int = field(
        default_factory=lambda: int(
            os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
        )
    )
    jwt_refresh_token_expire_days: int = field(
        default_factory=lambda: int(
            os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")
        )
    )

    # Password hashing
    bcrypt_rounds: int = field(
        default_factory=lambda: int(os.getenv("BCRYPT_ROUNDS", "12"))
    )

    # App
    app_env: str = field(
        default_factory=lambda: os.getenv("APP_ENV", "development")
    )
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO")
    )
    log_file: str = field(
        default_factory=lambda: os.getenv("LOG_FILE", "logs/app.log")
    )
    debug: bool = field(
        default_factory=lambda: os.getenv("APP_ENV", "development") == "development"
    )

    # CORS
    cors_origins: list[str] = field(
        default_factory=lambda: os.getenv(
            "CORS_ORIGINS", "http://localhost:5173"
        ).split(",")
    )

    # Deepseek AI
    deepseek_api_key: str = field(
        default_factory=lambda: os.getenv("DEEPSEEK_API_KEY", "")
    )
    deepseek_model: str = field(
        default_factory=lambda: os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    )
    deepseek_base_url: str = field(
        default_factory=lambda: os.getenv(
            "DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"
        )
    )

    def validate(self) -> None:
        """Validate required configuration. Called at app startup.

        Per §3.1: JWT_SECRET_KEY must be set or app refuses to start.
        """
        if not self.jwt_secret_key:
            print(
                "FATAL: JWT_SECRET_KEY is not set.\n"
                "  Copy .env.example to .env and fill in a strong random key.\n"
                "  Generate: python -c \"import secrets; print(secrets.token_urlsafe(32))\"",
                file=sys.stderr,
            )
            sys.exit(1)


# Global settings instance
settings = Settings()
