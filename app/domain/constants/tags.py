"""Preset tag library — constants, not a database table.

Per user-expert-auth-module-doc.md §7:
- 15 domain tags for expert expertise areas
- 6 debate style tags for AI persona configuration
"""

DOMAIN_TAGS: list[str] = [
    "伦理学",
    "政治哲学",
    "认知科学",
    "人工智能",
    "逻辑学",
    "科技哲学",
    "法律哲学",
    "经济学",
    "心理学",
    "社会学",
    "历史学",
    "美学",
    "语言学",
    "环境伦理",
    "形而上学",
]

DEBATE_STYLE_TAGS: list[str] = [
    "苏格拉底式追问",
    "案例驱动论证",
    "形式逻辑推演",
    "经验实证导向",
    "思想实验构建",
    "跨学科比照",
]
