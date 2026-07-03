#!/usr/bin/env python3
"""Seed discussions: 5 high-quality preset discussions with topics and guest lineups.

Prerequisites: Run seed_experts.py first to create admin and expert accounts.

This script creates:
- 5 preset discussions (various statuses for demo purposes)
- Expert seats for each discussion
- Sample messages for the 'ended' discussion
- A discussion summary for the 'ended' discussion

Idempotent: skips if discussion title already exists.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.domain.entities.analysis_event import AnalysisEvent
from app.domain.entities.discussion import Discussion
from app.domain.entities.discussion_seat import DiscussionSeat
from app.domain.entities.discussion_summary import DiscussionSummary
from app.domain.entities.message import Message
from app.domain.enums.analysis_event_type import AnalysisEventType
from app.domain.enums.discussion_status import DiscussionStatus
from app.domain.enums.discussion_visibility import DiscussionVisibility
from app.domain.enums.seat_type import SeatType
from app.domain.enums.sentiment import Sentiment
from app.infrastructure.db.connection import close_connection, get_connection
from app.infrastructure.db.init import initialize_db
from app.infrastructure.repositories.analysis_repo import AnalysisEventRepository
from app.infrastructure.repositories.discussion_repo import DiscussionRepository
from app.infrastructure.repositories.discussion_seat_repo import DiscussionSeatRepository
from app.infrastructure.repositories.message_repo import MessageRepository
from app.infrastructure.repositories.summary_repo import DiscussionSummaryRepository
from app.infrastructure.repositories.expert_repo import ExpertProfileRepository
from app.infrastructure.repositories.user_repo import UserRepository
from app.shared.logger import setup_logger

logger = setup_logger("seed_discussions")


PRESET_DISCUSSIONS = [
    {
        "title": "AI 伦理的边界：自动驾驶的道德抉择",
        "description": (
            "当自动驾驶汽车面临不可避免的交通事故时，它应该如何做出道德选择？"
            "是保护车内乘客还是路上的行人？这个经典的'电车难题'在 AI 时代有了全新的维度。"
            "本次讨论将深入探讨算法道德决策的伦理框架、法律责任归属、以及社会接受度等核心问题。"
        ),
        "topic": "人工智能伦理",
        "status": DiscussionStatus.SCHEDULED,
        "max_seats": 5,
        "visibility": DiscussionVisibility.PUBLIC,
        "guests": ["陈思远", "林晓涵", "王知行"],
        "guest_emails": [
            "chen_siyuan@example.com",
            "lin_xiaohan@example.com",
            "wang_zhixing@example.com",
        ],
    },
    {
        "title": "数字时代的隐私权：安全与自由的永恒博弈",
        "description": (
            "从棱镜计划到大规模数据监控，数字技术正在重新定义'隐私'的边界。"
            "政府在维护公共安全时是否有权大规模收集公民数据？科技公司对用户数据的商业化利用是否构成侵犯？"
            "在'便利性'与'隐私权'的张力中，我们需要怎样的制度设计？"
        ),
        "topic": "科技与社会",
        "status": DiscussionStatus.DRAFT,
        "max_seats": 6,
        "visibility": DiscussionVisibility.PUBLIC,
        "guests": ["张若溪", "林晓涵"],
        "guest_emails": [
            "zhang_ruoxi@example.com",
            "lin_xiaohan@example.com",
        ],
    },
    {
        "title": "语言、思维与实在：认知科学的哲学追问",
        "description": (
            "维特根斯坦说'我的语言的界限就是我的世界的界限'。在 AI 大语言模型时代，"
            "这个问题变得更加深刻：机器能'理解'语言吗？语言是否决定了我们的思维方式？"
            "跨文化语境下，不同语言体系是否真的塑造了不同的认知模式？"
            "本场讨论将从语言学、认知科学和哲学的交叉视角展开深度对话。"
        ),
        "topic": "哲学与认知",
        "status": DiscussionStatus.ENDED,
        "max_seats": 5,
        "visibility": DiscussionVisibility.PUBLIC,
        "guests": ["王知行", "苏明远", "陈思远", "张若溪"],
        "guest_emails": [
            "wang_zhixing@example.com",
            "su_mingyuan@example.com",
            "chen_siyuan@example.com",
            "zhang_ruoxi@example.com",
        ],
        "messages": [
            {
                "speaker_idx": 0,
                "content": "今天我想从一个基本的逻辑问题出发：我们如何定义'理解'？维特根斯坦后期的'语言游戏'理论提示我们，语言的意义在于其使用，而非某种内在的心理状态。这对 AI 理解语言有深刻的启示。",
            },
            {
                "speaker_idx": 1,
                "content": "我完全同意王教授的出发点。从符号学的角度来看，大语言模型实际上是在进行一种极其复杂的符号运算，但这种运算是否等同于'理解'，取决于我们如何界定'理解'的标准。索绪尔区分了语言(langue)和言语(parole)，AI 可能掌握了前者，却缺乏后者中的创造性。",
            },
            {
                "speaker_idx": 2,
                "content": "让我追问一个更根本的问题：如果一个人也只是在进行符号运算——就像塞尔的'中文房间'论证所揭示的那样——那么人类的理解和机器的'理解'之间的本质区别到底是什么？功利主义可能会说：如果效果一样，区分就无意义。",
            },
            {
                "speaker_idx": 3,
                "content": "但我们不能忽视社会维度。语言不仅是认知工具，更是社会契约的一部分。当我们说一个人'理解'了某个概念时，这不仅是对其认知状态的描述，更包含了一种社会承认。AI 是否能获得这种社会承认，是一个制度性问题而非技术问题。",
            },
            {
                "speaker_idx": 1,
                "content": "张教授的观点很有启发性。让我补充一个跨学科的视角：在语言学中，我们知道不同语言编码世界的方式截然不同——比如汉语没有时态标记，而英语有严格的时态系统。如果 AI 在多种语言间切换时表现一致，这是否说明它超越了特定语言框架的认知局限？",
            },
            {
                "speaker_idx": 0,
                "content": "苏教授提出了一个精彩的论点。但我需要指出一个逻辑上的潜在问题：多语言能力不等于超越语言框架。一个人精通五种语言，并不意味着他超越了语言本身。也许我们需要回到海德格尔的问题：语言是存在之家，AI 住在哪个'家'里？",
            },
            {
                "speaker_idx": 2,
                "content": "这场讨论已经触及了核心问题。我想做一个小结：我们似乎在'功能主义'和'本质主义'之间摇摆。功能主义认为只要行为等价就是理解，本质主义认为还需要某种内在条件。也许真正的突破在于重新定义'理解'本身。",
            },
        ],
        "summary": {
            "key_agreements": [
                "语言的意义在于使用而非内在状态（维特根斯坦'语言游戏'共识）",
                "AI 的'理解'问题需要从多维度而非单一定义来分析",
                "跨语言能力是 AI 相较于人类认知的独特优势",
            ],
            "key_disagreements": [
                "功能主义 vs 本质主义：行为等价是否等同于真正理解",
                "AI 能否获得社会承认是一个技术问题还是制度问题",
                "多语言能力是否意味着超越特定语言框架的认知局限",
            ],
            "highlights": [
                "王知行教授引用维特根斯坦'语言游戏'理论作为讨论起点",
                "苏明远教授提出跨语言 AI 可能超越单一语言认知框架的观点",
                "陈思远教授引入'中文房间'论证质疑人机理解的区别",
                "张若溪教授从社会契约角度重新定义'理解'的社会维度",
            ],
        },
        "analysis_events": [
            {
                "msg_idx": 0,
                "type": AnalysisEventType.KEY_QUOTE,
                "severity": 0.8,
                "summary": "王知行引用维特根斯坦'语言游戏'理论定义讨论框架",
                "related_seat_emails": ["wang_zhixing@example.com"],
            },
            {
                "msg_idx": 2,
                "type": AnalysisEventType.DIVERGENCE,
                "severity": 0.7,
                "summary": "陈思远引入'中文房间'论证，对功能主义立场提出质疑",
                "related_seat_emails": ["chen_siyuan@example.com", "wang_zhixing@example.com"],
            },
            {
                "msg_idx": 3,
                "type": AnalysisEventType.CONSENSUS,
                "severity": 0.6,
                "summary": "张若溪提出'理解'包含社会承认维度，获得广泛共鸣",
                "related_seat_emails": ["zhang_ruoxi@example.com"],
            },
            {
                "msg_idx": 5,
                "type": AnalysisEventType.EMOTION_SHIFT,
                "severity": 0.75,
                "summary": "王知行对苏明远的多语言论点提出逻辑质疑，讨论氛围转为严肃",
                "related_seat_emails": ["wang_zhixing@example.com", "su_mingyuan@example.com"],
            },
        ],
    },
    {
        "title": "社会正义的算法表达：AI 能否实现公平分配？",
        "description": (
            "罗尔斯的'无知之幕'假设每个人在不知道自己社会位置的情况下会选择最有利于弱势群体的分配方案。"
            "当我们将这个思想实验交给 AI 时，算法能否比人类更好地实现'作为公平的正义'？"
            "算法分配是否会引入新的偏见？从福利政策到医疗资源分配，AI 辅助决策的公平性如何保证？"
        ),
        "topic": "政治哲学与AI",
        "status": DiscussionStatus.SCHEDULED,
        "max_seats": 6,
        "visibility": DiscussionVisibility.PUBLIC,
        "guests": ["张若溪", "陈思远", "林晓涵", "王知行"],
        "guest_emails": [
            "zhang_ruoxi@example.com",
            "chen_siyuan@example.com",
            "lin_xiaohan@example.com",
            "wang_zhixing@example.com",
        ],
    },
    {
        "title": "美的本质再审视：从古典美学到大模型生成艺术",
        "description": (
            "当 DALL-E、Midjourney 和大语言模型可以创作出令人惊叹的艺术作品时，我们不得不重新思考'美'的本质。"
            "康德认为审美判断是'无目的的合目的性'，AI 生成的作品是否具有这种特质？"
            "如果一幅画让你感动落泪，而它出自算法之手，这份感动是否有所不同？"
            "本场讨论将从美学、符号学和语言哲学的角度重新审视创作与美的关系。"
        ),
        "topic": "美学与技术",
        "status": DiscussionStatus.DRAFT,
        "max_seats": 5,
        "visibility": DiscussionVisibility.PUBLIC,
        "guests": ["苏明远", "陈思远"],
        "guest_emails": [
            "su_mingyuan@example.com",
            "chen_siyuan@example.com",
        ],
    },
]


def find_admin_id(user_repo: UserRepository) -> int:
    """Find the admin user ID."""
    admin = user_repo.find_by_email("admin@ai-roundtable.dev")
    if not admin:
        raise RuntimeError("Admin user not found. Run seed_experts.py first.")
    return admin.id


def find_expert_id(
    user_repo: UserRepository, expert_repo: ExpertProfileRepository, email: str
) -> int | None:
    """Find expert profile ID by email."""
    user = user_repo.find_by_email(email)
    if not user:
        return None
    profile = expert_repo.find_by_user_id(user.id)
    return profile.id if profile else None


def discussion_exists(discussion_repo: DiscussionRepository, title: str) -> bool:
    """Check if a discussion with the given title already exists."""
    result = discussion_repo.list_discussions()
    for item in result.items:
        if item["title"] == title:
            return True
    return False


def seed() -> None:
    """Insert seed discussions. Idempotent."""
    initialize_db()

    conn = get_connection()
    user_repo = UserRepository(conn)
    expert_repo = ExpertProfileRepository(conn)
    disc_repo = DiscussionRepository(conn)
    seat_repo = DiscussionSeatRepository(conn)
    msg_repo = MessageRepository(conn)
    analysis_repo = AnalysisEventRepository(conn)
    summary_repo = DiscussionSummaryRepository(conn)

    admin_id = find_admin_id(user_repo)

    created_count = 0
    for preset in PRESET_DISCUSSIONS:
        if discussion_exists(disc_repo, preset["title"]):
            logger.info(f"event=seed_skipped discussion already exists: {preset['title']}")
            continue

        # Resolve guest expert IDs
        expert_ids = []
        for email in preset["guest_emails"]:
            eid = find_expert_id(user_repo, expert_repo, email)
            if eid:
                expert_ids.append(eid)
            else:
                logger.warning(f"Expert not found for email: {email}")

        # Create discussion
        discussion = Discussion(
            id=None,
            title=preset["title"],
            description=preset["description"],
            topic=preset["topic"],
            status=DiscussionStatus.DRAFT,  # Start as draft, transition later
            max_seats=preset["max_seats"],
            visibility=preset["visibility"],
            created_by=admin_id,
        )
        disc_repo.create(discussion)
        logger.info(f"Discussion created: {preset['title']} (id={discussion.id})")

        # Create seats for each expert guest
        seats = []
        for idx, expert_id in enumerate(expert_ids):
            seat = DiscussionSeat(
                id=None,
                discussion_id=discussion.id,
                type=SeatType.EXPERT,
                expert_id=expert_id,
                ai_config_id=None,
                display_name=preset["guests"][idx],
                seat_order=idx + 1,
            )
            seat_repo.create(seat)
            seats.append(seat)
            logger.info(f"  Seat created: {seat.display_name} (order={seat.seat_order})")

        # Transition to target status
        target_status = preset["status"]
        if target_status == DiscussionStatus.SCHEDULED:
            discussion.transition_to(DiscussionStatus.SCHEDULED)
            disc_repo.update(discussion)
        elif target_status == DiscussionStatus.ENDED:
            discussion.transition_to(DiscussionStatus.SCHEDULED)
            disc_repo.update(discussion)
            discussion.transition_to(DiscussionStatus.LIVE)
            disc_repo.update(discussion)
            discussion.transition_to(DiscussionStatus.ENDED)
            disc_repo.update(discussion)

        # Add messages for ENDED discussions
        if target_status == DiscussionStatus.ENDED and "messages" in preset:
            message_entities = []
            for msg_data in preset["messages"]:
                speaker_idx = msg_data["speaker_idx"]
                if speaker_idx < len(seats):
                    seat = seats[speaker_idx]
                    turn = msg_repo.get_next_turn_order(discussion.id)
                    msg = Message(
                        id=None,
                        discussion_id=discussion.id,
                        seat_id=seat.id,
                        content=msg_data["content"],
                        turn_order=turn,
                    )
                    msg_repo.create(msg)
                    message_entities.append(msg)
                    logger.info(f"  Message created: turn={turn} by {seat.display_name}")

            # Add analysis events
            if "analysis_events" in preset:
                for ae_data in preset["analysis_events"]:
                    msg_idx = ae_data["msg_idx"]
                    if msg_idx < len(message_entities):
                        msg = message_entities[msg_idx]
                        # Resolve related seat IDs from emails
                        related_ids = []
                        for email in ae_data.get("related_seat_emails", []):
                            eid = find_expert_id(user_repo, expert_repo, email)
                            if eid:
                                for s in seats:
                                    if s.expert_id == eid:
                                        related_ids.append(s.id)
                        event = AnalysisEvent(
                            id=None,
                            discussion_id=discussion.id,
                            message_id=msg.id,
                            type=ae_data["type"],
                            severity=ae_data["severity"],
                            summary=ae_data["summary"],
                            related_seat_ids=related_ids,
                        )
                        analysis_repo.create(event)
                        logger.info(f"  Analysis event: {event.type.value} - {event.summary}")

            # Add discussion summary
            if "summary" in preset:
                summary = DiscussionSummary(
                    id=None,
                    discussion_id=discussion.id,
                    key_agreements=preset["summary"]["key_agreements"],
                    key_disagreements=preset["summary"]["key_disagreements"],
                    overall_sentiment=Sentiment.POSITIVE,
                    highlights=preset["summary"]["highlights"],
                )
                summary_repo.create(summary)
                logger.info(f"  Summary created for discussion: {preset['title']}")

        created_count += 1

    conn.commit()
    close_connection()
    logger.info(f"event=seed_completed discussions_inserted={created_count}")


if __name__ == "__main__":
    seed()
