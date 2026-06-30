"""Unit tests for CertificationService."""

import pytest
from datetime import datetime, timezone, timedelta

from app.application.services.certification_service import CertificationService
from app.domain.entities.expert_profile import ExpertProfile
from app.domain.entities.user import User
from app.domain.enums.expert_status import ExpertStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.auth import ForbiddenError
from app.domain.exceptions.expert import ExpertAlreadyExistsError
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository


class TestCertificationService:
    """Test certification lifecycle."""

    def test_submit_creates_pending_profile(self, connection):
        svc = CertificationService(connection)
        # Create a user first
        user_repo = UserRepository(connection)
        user = User(None, "test@example.com", "pw", UserRole.USER)
        user_repo.create(user)
        connection.commit()

        result = svc.submit(
            user_id=user.id,
            real_name="Test Expert",
            title="Professor",
            bio="A test bio for expert application.",
            expertise_tags=["ethics", "logic"],
        )
        assert result["status"] == "pending"
        assert result["real_name"] == "Test Expert"
        assert result["expertise_tags"] == ["ethics", "logic"]

    def test_submit_duplicate_pending_fails(self, connection):
        svc = CertificationService(connection)
        user_repo = UserRepository(connection)
        user = User(None, "dup@example.com", "pw", UserRole.USER)
        user_repo.create(user)
        connection.commit()

        svc.submit(user.id, "E1", "T", "Bio bio bio test text.", ["tag"])
        with pytest.raises(ExpertAlreadyExistsError):
            svc.submit(user.id, "E2", "T", "Bio bio bio test text.", ["tag"])

    def test_approve_sets_status(self, connection):
        svc = CertificationService(connection)
        user_repo = UserRepository(connection)
        admin = User(None, "admin@test.com", "pw", UserRole.ADMIN)
        user = User(None, "expert@test.com", "pw", UserRole.USER)
        user_repo.create(admin)
        user_repo.create(user)
        connection.commit()

        result = svc.submit(user.id, "E", "T", "Bio text here.", ["tag"])
        approved = svc.approve(expert_id=result["id"], reviewer_id=admin.id)
        assert approved["status"] == "approved"
        assert approved["reviewed_by"] == admin.id

    def test_reject_sets_cooldown(self, connection):
        svc = CertificationService(connection)
        user_repo = UserRepository(connection)
        admin = User(None, "admin2@test.com", "pw", UserRole.ADMIN)
        user = User(None, "expert2@test.com", "pw", UserRole.USER)
        user_repo.create(admin)
        user_repo.create(user)
        connection.commit()

        result = svc.submit(user.id, "E", "T", "Bio text here.", ["tag"])
        rejected = svc.reject(
            expert_id=result["id"],
            reviewer_id=admin.id,
            reason="Insufficient qualifications for expert certification",
        )
        assert rejected["status"] == "rejected"
        assert rejected["rejection_reason"] is not None
        assert rejected["rejected_at"] is not None

    def test_reject_short_reason_fails(self, connection):
        svc = CertificationService(connection)
        user_repo = UserRepository(connection)
        admin = User(None, "admin3@test.com", "pw", UserRole.ADMIN)
        user = User(None, "expert3@test.com", "pw", UserRole.USER)
        user_repo.create(admin)
        user_repo.create(user)
        connection.commit()

        result = svc.submit(user.id, "E", "T", "Bio text here.", ["tag"])
        with pytest.raises(ValueError, match="at least 10"):
            svc.reject(expert_id=result["id"], reviewer_id=admin.id, reason="short")

    def test_supplement_persona_approved_only(self, connection):
        svc = CertificationService(connection)
        user_repo = UserRepository(connection)
        admin = User(None, "admin4@test.com", "pw", UserRole.ADMIN)
        user = User(None, "expert4@test.com", "pw", UserRole.USER)
        user_repo.create(admin)
        user_repo.create(user)
        connection.commit()

        result = svc.submit(user.id, "E", "T", "Bio text here.", ["tag"])
        # Not approved yet — should fail
        with pytest.raises(ForbiddenError):
            svc.supplement_persona(user.id, core_viewpoints="Test")

        svc.approve(result["id"], admin.id)
        updated = svc.supplement_persona(
            user.id,
            core_viewpoints="AI should be regulated carefully.",
            debate_style="Socratic questioning",
        )
        assert updated["core_viewpoints"] == "AI should be regulated carefully."
        assert updated["debate_style"] == "Socratic questioning"

    def test_reapply_after_cooldown(self, connection):
        svc = CertificationService(connection)
        user_repo = UserRepository(connection)
        expert_repo = ExpertProfileRepository(connection)
        admin = User(None, "admin5@test.com", "pw", UserRole.ADMIN)
        user = User(None, "expert5@test.com", "pw", UserRole.USER)
        user_repo.create(admin)
        user_repo.create(user)
        connection.commit()

        result = svc.submit(user.id, "E", "T", "Bio text here.", ["tag"])
        svc.reject(
            expert_id=result["id"],
            reviewer_id=admin.id,
            reason="Need more experience in the field",
        )

        # Manually backdate rejected_at to simulate cooldown expiry
        profile = expert_repo.find_by_id(result["id"])
        profile.rejected_at = datetime.now(timezone.utc) - timedelta(days=8)
        expert_repo.update(profile)
        connection.commit()

        reapplied = svc.reapply(
            user.id,
            real_name="E Updated",
            title="T2",
            bio="Updated bio with more details.",
            expertise_tags=["new_tag"],
        )
        assert reapplied["status"] == "pending"
        assert reapplied["rejection_reason"] is None
        assert reapplied["rejected_at"] is None
        assert reapplied["real_name"] == "E Updated"
