## AI 圆桌会谈 — 数据模型与 ER 图

### 1. 聚合根与实体关系总览

系统基于 DDD 领域驱动设计，包含两个聚合根：**User**（用户聚合根，内含 ExpertProfile 值对象）和 **Discussion**（讨论聚合根，内含 DiscussionSeat、Message、AnalysisEvent 集合和 DiscussionSummary）。

```mermaid
erDiagram
    users {
        INTEGER id PK "自增主键"
        TEXT email UK "唯一邮箱"
        TEXT hashed_password "bcrypt哈希"
        TEXT nickname "显示昵称"
        TEXT avatar_url "头像URL(可空)"
        TEXT role "user|admin"
        TEXT status "active|disabled"
        TEXT created_at "ISO8601"
        TEXT updated_at "ISO8601"
        TEXT last_login_at "最后登录时间(可空)"
    }

    expert_profiles {
        INTEGER id PK "自增主键"
        INTEGER user_id FK "关联用户"
        TEXT real_name "真实姓名"
        TEXT title "职称头衔"
        TEXT bio "个人简介"
        TEXT avatar_url "专家头像"
        TEXT expertise_tags "JSON数组-专业标签"
        TEXT status "pending|approved|rejected"
        INTEGER reviewed_by FK "审核人(可空)"
        TEXT reviewed_at "审核时间(可空)"
        TEXT rejection_reason "拒绝理由(可空)"
        TEXT rejected_at "拒绝时间(可空)"
        TEXT core_viewpoints "AI核心观点(可空)"
        TEXT debate_style "AI辩论风格(可空)"
        TEXT signature_phrases "AI标志性语句(可空)"
        TEXT created_at "申请时间"
        TEXT updated_at "更新时间"
    }

    discussions {
        INTEGER id PK "自增主键"
        INTEGER host_user_id FK "主持人用户ID"
        TEXT title "讨论标题"
        TEXT topic_description "话题详细描述"
        TEXT status "draft|scheduled|live|ended|archived"
        TEXT visibility "public|private"
        INTEGER max_seats "最大席位数"
        TEXT started_at "实际开始时间(可空)"
        TEXT ended_at "实际结束时间(可空)"
        TEXT created_at "创建时间"
        TEXT updated_at "更新时间"
    }

    discussion_seats {
        INTEGER id PK "自增主键"
        INTEGER discussion_id FK "所属讨论"
        INTEGER expert_id FK "入座专家(可空)"
        INTEGER seat_order UK "座位序号(讨论内唯一)"
        TEXT seat_type "host|expert|audience"
        TEXT speech_state "idle|waiting|speaking"
        TEXT display_name "显示名称"
        TEXT created_at "创建时间"
    }

    ai_configs {
        INTEGER id PK "自增主键"
        TEXT model_name "模型名称"
        TEXT system_prompt "系统提示词"
        REAL temperature "温度参数"
        INTEGER max_tokens "最大token数"
        TEXT style "analytical|socratic|balanced"
        TEXT created_at "创建时间"
    }

    messages {
        INTEGER id PK "自增主键"
        INTEGER discussion_id FK "所属讨论"
        INTEGER seat_id FK "发言座位"
        INTEGER turn_order "发言轮次(自增)"
        TEXT content "发言内容"
        TEXT message_type "speech|system|analysis"
        TEXT created_at "发言时间"
    }

    analysis_events {
        INTEGER id PK "自增主键"
        INTEGER discussion_id FK "所属讨论"
        TEXT event_type "consensus|divergence|emotion_shift|key_quote"
        TEXT summary "分析摘要"
        TEXT detail "详细分析内容"
        TEXT related_seat_ids "JSON数组-关联座位ID"
        TEXT created_at "分析时间"
    }

    discussion_summaries {
        INTEGER id PK "自增主键"
        INTEGER discussion_id FK_UK "所属讨论(一对一)"
        TEXT overall_summary "整体摘要"
        TEXT key_points "JSON数组-关键要点"
        TEXT consensus_points "JSON数组-共识点"
        TEXT divergence_points "JSON数组-分歧点"
        TEXT created_at "生成时间"
    }

    token_blacklist {
        INTEGER id PK "自增主键"
        TEXT jti UK "JWT唯一标识"
        TEXT expires_at "令牌过期时间"
        TEXT revoked_at "撤销时间"
    }

    users ||--o| expert_profiles : "1:1 拥有"
    users ||--o{ discussions : "1:N 主持"
    discussions ||--|{ discussion_seats : "1:N 包含"
    expert_profiles ||--o{ discussion_seats : "1:N 入座"
    discussions ||--|{ messages : "1:N 包含"
    discussions ||--|{ analysis_events : "1:N 包含"
    discussions ||--o| discussion_summaries : "1:1 总结"
    discussion_seats ||--o{ messages : "1:N 发言"
    discussion_seats }o--o| ai_configs : "N:1 配置"
    users ||--o| token_blacklist : "1:N 令牌撤销"
```

### 2. 聚合根设计说明

**User 聚合根** 管理用户基本身份和认证信息。ExpertProfile 是值对象，不能独立于 User 存在，删除用户时级联删除其专家档案。核心设计决策：`User.role` 字段仅有 `user` 和 `admin` 两个值，专家身份通过 `ExpertProfile.status == approved` 判定，批准专家时不改变用户角色。

**Discussion 聚合根** 是系统的核心业务实体，管理座位集合、消息集合、分析事件集合和一个可选的讨论摘要。讨论状态遵循严格的状态机（draft → scheduled → live → ended → archived），状态转换不可逆（ended 后不能回到 live）。

### 3. 关键约束

系统有以下核心不变量约束。`discussion_seats.seat_order` 在同一个讨论中必须唯一。`messages.turn_order` 在同一讨论内自增，保证发言顺序。`expert_profiles.status` 状态变更必须记录审核人（`reviewed_by`）。`analysis_events.related_seat_ids` 必须存储为有效的 JSON 数组。`token_blacklist.jti` 全局唯一，防止令牌重放。

### 4. 索引策略

```mermaid
graph TD
    A[idx_messages_discussion_turn] --> B["messages(discussion_id, turn_order)"]
    C[idx_analysis_discussion] --> D["analysis_events(discussion_id, created_at)"]
    E[idx_experts_status] --> F["expert_profiles(status)"]
    G[idx_discussions_status_visibility] --> H["discussions(status, visibility)"]
```

以上四个复合索引覆盖了高频查询路径：消息分页、分析事件查询、专家状态筛选和讨论列表筛选。
