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
ADMIN_PASSWORD = "admin123456"

ADMIN = {
    "email": "admin@airt.com",
    "nickname": "系统管理员",
}

EXPERTS = [
    {
        "email": "zhang_ethics@example.com",
        "real_name": "张明远",
        "title": "伦理学教授",
        "bio": "北京大学哲学系伦理学教授，主要研究方向为道德哲学与应用伦理学。出版《现代伦理学导论》等著作，在国内外学术期刊发表论文80余篇。",
        "expertise_tags": ["伦理学", "道德哲学", "应用伦理学", "政治伦理"],
        "core_viewpoints": "道德判断应当基于理性推理而非直觉或传统。伦理学的核心任务是澄清道德概念，构建融贯的道德理论体系。",
        "debate_style": "温和理性，善于引用经典文献，以苏格拉底式追问引导对方反思自身立场。",
        "signature_phrases": "让我们回到最基本的问题...；从功利主义的角度来看...",
        "avatar_url": None,
    },
    {
        "email": "wang_politics@example.com",
        "real_name": "王思睿",
        "title": "政治哲学研究员",
        "bio": "中国社会科学院政治学研究所研究员，专注于政治哲学与比较政治理论研究。主持多项国家社科基金项目，著有《正义与社会秩序》。",
        "expertise_tags": ["政治哲学", "比较政治", "社会正义", "公共政策"],
        "core_viewpoints": "社会正义的实现需要制度保障。罗尔斯的'作为公平的正义'为我们提供了分析框架，但必须结合中国实际。",
        "debate_style": "逻辑严密，擅长以历史案例和制度分析论证观点，言辞犀利但不失礼貌。",
        "signature_phrases": "从制度层面来看...；这在政治哲学史上早有先例...",
        "avatar_url": None,
    },
    {
        "email": "li_ai@example.com",
        "real_name": "李智远",
        "title": "人工智能首席科学家",
        "bio": "某头部科技公司AI研究院首席科学家，前MIT计算机科学与人工智能实验室研究员。研究方向包括大语言模型、机器学习与AI伦理。",
        "expertise_tags": ["人工智能", "机器学习", "大语言模型", "AI伦理"],
        "core_viewpoints": "AI发展不可逆转，关键在于建立有效的治理框架。技术上可行不等于伦理上应当。需要在创新与安全之间找到平衡。",
        "debate_style": "数据驱动，善用技术事实和前沿案例支撑观点。对技术乐观主义持审慎态度。",
        "signature_phrases": "从技术角度来看...；目前的实验数据显示...",
        "avatar_url": None,
    },
    {
        "email": "chen_cognitive@example.com",
        "real_name": "陈晓楠",
        "title": "认知科学教授",
        "bio": "清华大学心理学系教授，脑与认知科学研究中心主任。研究领域包括认知心理学、决策科学与人机交互。在Nature Human Behaviour等顶刊发表论文。",
        "expertise_tags": ["认知科学", "认知心理学", "决策科学", "人机交互"],
        "core_viewpoints": "人类认知存在系统性偏差，理解这些偏差是改善决策和设计更好AI系统的关键。意识问题仍然是最大的科学挑战。",
        "debate_style": "以实验心理学经典研究和最新发现为论据，善于揭示直觉背后的认知机制。",
        "signature_phrases": "从认知心理学的角度来看...；大量实验表明...",
        "avatar_url": None,
    },
    {
        "email": "zhao_logic@example.com",
        "real_name": "赵思哲",
        "title": "逻辑学副教授",
        "bio": "复旦大学哲学学院逻辑学副教授，研究方向为哲学逻辑、论证理论与批判性思维。著有《逻辑与论证》教材，致力于逻辑学的普及教育。",
        "expertise_tags": ["逻辑学", "哲学逻辑", "论证理论", "批判性思维"],
        "core_viewpoints": "良好的论证是理性对话的基础。逻辑学提供了一套评判论证质量的标准工具，无论讨论什么话题都适用。",
        "debate_style": "严谨精确，善于识别逻辑谬误和论证漏洞，以清晰的逻辑结构重组对方论点。",
        "signature_phrases": "这个论证的逻辑结构是...；此处存在一个...谬误",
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
