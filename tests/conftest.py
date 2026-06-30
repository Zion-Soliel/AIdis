"""Test fixtures: TestClient, isolated database per test, JWT helpers.

Uses unique temporary database files per test to avoid Windows file-locking
issues with SQLite.
"""

import os
import sys
import tempfile

# Ensure app is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from fastapi.testclient import TestClient

from app.domain.enums.user_role import UserRole
from app.infrastructure.auth.jwt import configure_jwt, create_access_token
from app.infrastructure.db.connection import (
    _local,
    close_connection,
    get_connection,
    reset_connection,
)
from app.infrastructure.db.init import initialize_db


@pytest.fixture(autouse=True)
def setup_jwt():
    """Configure JWT with test secret before each test."""
    configure_jwt(
        secret_key="test-secret-key-for-testing-only",
        algorithm="HS256",
        expire_minutes=30,
    )


@pytest.fixture
def test_db_path():
    """Create a unique temporary database file for each test.

    Uses tempfile to avoid Windows file-locking conflicts between tests.
    """
    fd, path = tempfile.mkstemp(suffix=".db", prefix="test_airt_")
    os.close(fd)

    # Override env so all code picks up the test DB
    os.environ["DATABASE_URL"] = path
    os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-testing-only"

    # Ensure no stale connection from previous test
    reset_connection()

    initialize_db(path)

    yield path

    # Cleanup: close all connections, then remove file
    reset_connection()
    try:
        os.unlink(path)
    except (OSError, PermissionError):
        pass


@pytest.fixture
def connection(test_db_path):
    """Get a test database connection (uses the isolated test DB)."""
    conn = get_connection(test_db_path)
    yield conn
    # Don't close here — let reset_connection in test_db_path handle cleanup


@pytest.fixture
def client(test_db_path):
    """FastAPI TestClient with isolated database."""
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    """Generate Authorization headers for different roles."""

    def _make_headers(user_id: int = 1, role: UserRole = UserRole.USER) -> dict:
        token = create_access_token(user_id=user_id, role=role)
        return {"Authorization": f"Bearer {token}"}

    return _make_headers
