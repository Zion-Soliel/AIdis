#!/usr/bin/env python3
"""Seed data: 5 approved experts with diverse domain expertise.

Creates User accounts + ExpertProfile records.
All expert accounts use a known password for Demo convenience.

Idempotent: skips if the expert email already exists.

Expert domains:
1. 伦理学 (Ethics)
2. 政治哲学 (Political Philosophy)
3. 人工智能 (Artificial Intelligence)
4. 认知科学 (Cognitive Science)
5. 逻辑学 (Logic)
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

# Common password for all Demo expert accounts
DEMO_PASSWORD = "demo123456"

EXPERTS = [
    {
        "email": "zhang_ethics@example.com",
        "real_name": "张明远",
        "title": "伦理学教授",
        "bio": "北京大学哲学系伦理学教授，主要研究方向为道德哲学与应用伦理学。出版《现代伦理学导论》等著作，在国内外学术期刊发表论文80余篇。",
        "expertise_tags": ["伦理学", "道德哲学", "应用伦理学", "政治伦理"],
        "avatar_url": None,
    },
    {
        "email": "wang_politics@example.com",
        "real_name": "王思睿",
        "title": "政治哲学研究员",
        "bio": "中国社会科学院政治学研究所研究员，专注于政治哲学与比较政治理论研究。主持多项国家社科基金项目，著有《正义与社会秩序》。",
        "expertise_tags": ["政治哲学", "比较政治", "社会正义", "公共政策"],
        "avatar_url": None,
    },
    {
        "email": "li_ai@example.com",
        "real_name": "李智远",
        "title": "人工智能首席科学家",
        "bio": "某头部科技公司AI研究院首席科学家，前MIT计算机科学与人工智能实验室研究员。研究方向包括大语言模型、机器学习与AI伦理。",
        "expertise_tags": ["人工智能", "机器学习", "大语言模型", "AI伦理"],
        "avatar_url": None,
    },
    {
        "email": "chen_cognitive@example.com",
        "real_name": "陈晓楠",
        "title": "认知科学教授",
        "bio": "清华大学心理学系教授，脑与认知科学研究中心主任。研究领域包括认知心理学、决策科学与人机交互。在Nature Human Behaviour等顶刊发表论文。",
        "expertise_tags": ["认知科学", "认知心理学", "决策科学", "人机交互"],
        "avatar_url": None,
    },
    {
        "email": "zhao_logic@example.com",
        "real_name": "赵思哲",
        "title": "逻辑学副教授",
        "bio": "复旦大学哲学学院逻辑学副教授，研究方向为哲学逻辑、论证理论与批判性思维。著有《逻辑与论证》教材，致力于逻辑学的普及教育。",
        "expertise_tags": ["逻辑学", "哲学逻辑", "论证理论", "批判性思维"],
        "avatar_url": None,
    },
]


def seed() -> None:
    """Insert seed expert data. Idempotent — skips existing emails."""
    # Ensure database and tables exist
    initialize_db()

    conn = get_connection()
    user_repo = UserRepository(conn)
    expert_repo = ExpertProfileRepository(conn)

    created_count = 0

    for expert_data in EXPERTS:
        email = expert_data["email"]

        # Check if user already exists
        if user_repo.exists_by_email(email):
            logger.info(f"User already exists: {email} — skipping")
            continue

        # Create user account
        user = User(
            id=None,
            email=email,
            hashed_password=hash_password(DEMO_PASSWORD),
            role=UserRole.EXPERT,
        )
        user_repo.create(user)
        logger.info(f"User created: {email} (id={user.id})")

        # Create approved expert profile
        profile = ExpertProfile(
            id=None,
            user_id=user.id,
            real_name=expert_data["real_name"],
            title=expert_data["title"],
            bio=expert_data["bio"],
            expertise_tags=expert_data["expertise_tags"],
            status=ExpertStatus.APPROVED,
            avatar_url=expert_data["avatar_url"],
        )
        expert_repo.create(profile)

        # Mark as reviewed (self-approved for seed data)
        profile.approve(reviewer_id=user.id)
        expert_repo.update(profile)

        created_count += 1
        logger.info(
            f"Expert profile created: {profile.real_name} "
            f"tags={profile.expertise_tags}"
        )

    conn.commit()
    close_connection()

    logger.info(
        f"Seed complete: {created_count} experts created "
        f"(password: {DEMO_PASSWORD})"
    )


if __name__ == "__main__":
    seed()
