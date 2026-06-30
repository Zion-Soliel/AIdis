#!/usr/bin/env python3
"""Seed data: 1 admin + 5 approved experts with persona fields.

Per data-auth-alignment-fix.md §1-3:
- Experts have UserRole.USER + approved ExpertProfile (not role='expert')
- Persona fields (core_viewpoints, debate_style, signature_phrases) pre-filled
- Admin account for management

Idempotent: skips if email already exists.
"""

import os
import sys

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.domain.entities.expert_profile import ExpertProfile
from app.domain.entities.user import User
from app.domain.enums.expert_status import ExpertStatus
from app.domain.enums.user_role import UserRole
from app.infrastructure.auth.password import hash_password
from app.infrastructure.db.connection import get_connection, close_connection
from app.infrastructure.db.init import initialize_db
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.logger import setup_logger

logger = setup_logger("seed_experts")

DEMO_PASSWORD = "demo123456"
ADMIN_PASSWORD = "admin123"

ADMIN = {
    "email": "admin@ai-roundtable.dev",
    "nickname": "系统管理员",
}

EXPERTS = [
    {
        "email": "chen_siyuan@example.com",
        "real_name": "陈思远",
        "title": "哲学系教授",
        "bio": "功利主义研究方向，关注技术伦理。长期从事道德哲学与科技伦理交叉领域研究，在伦理学期刊发表论文50余篇。",
        "expertise_tags": ["伦理学", "政治哲学"],
        "core_viewpoints": "道德判断应基于后果评估而非先验原则。在技术伦理问题上，功利主义提供了最清晰的分析框架。",
        "debate_style": "苏格拉底式追问",
        "signature_phrases": "让我们回到最基本的问题...；从功利主义的角度来看...",
        "avatar_url": None,
    },
    {
        "email": "lin_xiaohan@example.com",
        "real_name": "林晓涵",
        "title": "AI 伦理研究员",
        "bio": "专注于AI对齐问题与算法偏见研究，曾在多家科技公司担任AI伦理顾问。致力于构建可解释、公平且安全的人工智能系统。",
        "expertise_tags": ["人工智能", "科技哲学"],
        "core_viewpoints": "AI系统必须内嵌伦理约束。算法偏见不是技术问题而是社会问题的映射，需要跨学科协作解决。",
        "debate_style": "案例驱动论证",
        "signature_phrases": "从实际案例来看...；这个算法的偏见体现在...",
        "avatar_url": None,
    },
    {
        "email": "wang_zhixing@example.com",
        "real_name": "王知行",
        "title": "逻辑学副教授",
        "bio": "研究方向为非形式谬误分析与批判性思维教育。出版《逻辑与论证》教材，致力于逻辑学的普及教育与日常推理的规范化。",
        "expertise_tags": ["逻辑学", "认知科学"],
        "core_viewpoints": "良好的论证是理性对话的基础。大多数日常争论中的问题不在于事实分歧，而在于逻辑结构混乱。",
        "debate_style": "形式逻辑推演",
        "signature_phrases": "这个论证的逻辑结构是...；此处存在一个...谬误",
        "avatar_url": None,
    },
    {
        "email": "zhang_ruoxi@example.com",
        "real_name": "张若溪",
        "title": "社科院研究员",
        "bio": "中国社会科学院研究员，专注于社会契约论与公共理性研究。著有《正义与社会秩序》，主持多项国家社科基金项目。",
        "expertise_tags": ["政治哲学", "社会学"],
        "core_viewpoints": "社会正义的实现需要制度保障。罗尔斯'作为公平的正义'为分析框架提供了坚实的基础，但必须结合具体社会语境。",
        "debate_style": "思想实验构建",
        "signature_phrases": "让我们设想这样一个场景...；从社会契约的角度来看...",
        "avatar_url": None,
    },
    {
        "email": "su_mingyuan@example.com",
        "real_name": "苏明远",
        "title": "独立学者",
        "bio": "符号学与意义理论研究者，跨学科独立学者。关注语言、符号与文化之间的互动关系，探索意义构建的多维路径。",
        "expertise_tags": ["美学", "语言学"],
        "core_viewpoints": "意义不是固定的，而是在符号互动中不断生成的。跨学科视角能揭示单一学科无法触及的深层问题。",
        "debate_style": "跨学科比照",
        "signature_phrases": "从符号学的角度来看...；不同学科对此有截然不同的理解...",
        "avatar_url": None,
    },
]


def seed_admin(user_repo: UserRepository) -> User:
    """Create admin user if not exists."""
    if user_repo.exists_by_email(ADMIN["email"]):
        admin = user_repo.find_by_email(ADMIN["email"])
        logger.info(f"Admin already exists: {ADMIN['email']}")
        return admin

    admin = User(
        id=None,
        email=ADMIN["email"],
        hashed_password=hash_password(ADMIN_PASSWORD),
        role=UserRole.ADMIN,
        nickname=ADMIN["nickname"],
    )
    user_repo.create(admin)
    logger.info(f"Admin created: {ADMIN['email']} (password: {ADMIN_PASSWORD})")
    return admin


def seed() -> None:
    """Insert seed data. Idempotent."""
    initialize_db()

    conn = get_connection()
    user_repo = UserRepository(conn)
    expert_repo = ExpertProfileRepository(conn)

    # Create admin
    admin = seed_admin(user_repo)

    created_count = 0
    for expert_data in EXPERTS:
        email = expert_data["email"]

        if user_repo.exists_by_email(email):
            logger.info(f"User already exists: {email} — skipping")
            continue

        # User with USER role — expert identity via ExpertProfile.status
        user = User(
            id=None,
            email=email,
            hashed_password=hash_password(DEMO_PASSWORD),
            role=UserRole.USER,
            nickname=expert_data["real_name"],
        )
        user_repo.create(user)
        logger.info(f"User created: {email} (id={user.id})")

        # Approved expert profile with persona fields
        profile = ExpertProfile(
            id=None,
            user_id=user.id,
            real_name=expert_data["real_name"],
            title=expert_data["title"],
            bio=expert_data["bio"],
            expertise_tags=expert_data["expertise_tags"],
            status=ExpertStatus.APPROVED,
            avatar_url=expert_data["avatar_url"],
            core_viewpoints=expert_data.get("core_viewpoints"),
            debate_style=expert_data.get("debate_style"),
            signature_phrases=expert_data.get("signature_phrases"),
        )
        expert_repo.create(profile)

        # Mark as admin-reviewed
        profile.approve(reviewer_id=admin.id)
        expert_repo.update(profile)

        created_count += 1
        logger.info(
            f"Expert profile created: {profile.real_name} "
            f"tags={profile.expertise_tags}"
        )

    conn.commit()
    close_connection()

    logger.info(
        f"Seed complete: {created_count} experts + 1 admin created "
        f"(expert password: {DEMO_PASSWORD}, admin password: {ADMIN_PASSWORD})"
    )


if __name__ == "__main__":
    seed()
