"""Unit tests for UserRepository."""

import pytest

from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.pagination import PaginationParams


class TestUserRepository:
    """Test UserRepository CRUD operations."""

    def test_create_and_find_by_id(self, connection):
        repo = UserRepository(connection)
        user = User(
            id=None,
            email="test@example.com",
            hashed_password="hashed_secret",
            role=UserRole.USER,
        )
        created = repo.create(user)
        connection.commit()

        assert created.id is not None
        assert created.id > 0

        found = repo.find_by_id(created.id)
        assert found is not None
        assert found.email == "test@example.com"
        assert found.role == UserRole.USER

    def test_find_by_email(self, connection):
        repo = UserRepository(connection)
        user = User(
            id=None,
            email="findme@example.com",
            hashed_password="pw",
            role=UserRole.USER,
        )
        repo.create(user)
        connection.commit()

        found = repo.find_by_email("findme@example.com")
        assert found is not None
        assert found.email == "findme@example.com"

        not_found = repo.find_by_email("nobody@example.com")
        assert not_found is None

    def test_exists_by_email(self, connection):
        repo = UserRepository(connection)
        assert not repo.exists_by_email("new@example.com")

        repo.create(User(None, "new@example.com", "pw", UserRole.USER))
        connection.commit()
        assert repo.exists_by_email("new@example.com")

    def test_update(self, connection):
        repo = UserRepository(connection)
        user = User(None, "old@example.com", "pw", UserRole.USER)
        repo.create(user)
        connection.commit()

        user.email = "new@example.com"
        user.role = UserRole.ADMIN
        repo.update(user)
        connection.commit()

        found = repo.find_by_id(user.id)
        assert found.email == "new@example.com"
        assert found.role == UserRole.ADMIN

    def test_delete_cascade(self, connection):
        repo = UserRepository(connection)
        user = User(None, "delete_me@example.com", "pw", UserRole.USER)
        repo.create(user)
        connection.commit()

        repo.delete(user.id)
        connection.commit()

        assert repo.find_by_id(user.id) is None

    def test_list_all_pagination(self, connection):
        repo = UserRepository(connection)
        for i in range(5):
            repo.create(
                User(None, f"user{i}@example.com", "pw", UserRole.USER)
            )
        connection.commit()

        result = repo.list_all(PaginationParams(offset=0, limit=3))
        assert len(result.items) == 3
        assert result.total == 5
        assert result.has_next is True
