## AI 圆桌会谈 — 产品需求文档 (PRD)

### 1. 产品概述

AI 圆桌会谈 (AI Roundtable) 是一款全栈 Web 应用，模拟电视辩论节目的形式，让真实专家与 AI 人设专家在结构化主持下展开实时讨论。系统通过 WebSocket 实现实时演播厅、举手排队发言、倒计时控制等核心能力，并集成 Deepseek V4 Pro 大模型提供实时分析（共识检测、分歧识别、情绪转折、关键引述）。

### 2. 目标用户

系统的核心用户分为三类。第一类是普通用户，他们可以创建讨论话题、作为观众旁听讨论、举手申请发言。第二类是认证专家，他们拥有专属席位，在讨论中拥有发言优先权，其 AI 人设参数驱动自动分析。第三类是系统管理员，负责审批专家申请、管理用户、强制结束讨论。

### 3. 核心功能

#### 3.1 用户认证与专家申请

用户通过邮箱注册、登录，获取 JWT 令牌（access_token 30 分钟 + refresh_token 7 天）。任何活跃用户均可提交专家认证申请，填写真实姓名、头衔、简介、专业领域标签和头像。管理员在隐藏路由 `/admin` 审批，批准不可逆，拒绝后有 7 天冷却期。

```mermaid
stateDiagram-v2
    [*] --> pending: 提交申请
    pending --> approved: 管理员批准
    pending --> rejected: 管理员拒绝(需理由≥10字)
    rejected --> pending: 7天冷却期后重新申请
    approved --> [*]: 终态(不可逆)
```

#### 3.2 讨论管理

用户可以创建讨论（需设定话题、可见性、最大席位数），为讨论安排专家座位（邀请已认证专家入座），启动和结束讨论。讨论遵循严格的状态机：

```mermaid
stateDiagram-v2
    [*] --> draft: 创建讨论
    draft --> scheduled: 安排座位
    scheduled --> live: 主持人启动
    live --> ended: 主持人结束 / 超时 / 系统强制
    ended --> archived: 归档
    archived --> [*]
```

#### 3.3 演播厅实时系统 (Studio)

讨论进入 live 状态后，WebSocket 房间开放，支持以下核心能力：

举手发言排队：观众席用户举手进入 FIFO 队列，主持人邀请后进入发言状态。每个讨论同时只允许一人发言（互斥锁），新发言人入场时自动强制结束当前发言。

发言倒计时：每位发言人获得独立的 asyncio 协程计时器，默认 180 秒。主持人可通过 SET_TIMER 调整当前发言人剩余时间。计时器在最后 30 秒发出警告，归零时自动结束发言并从队列自动接力下一位。

主持人断线处理：非主持人操作（举手、结束发言等）继续正常。主持人专属操作暂停。启动 1 小时倒计时，超时则自动结束讨论。主持人重连后恢复全部控制权。

```mermaid
stateDiagram-v2
    IDLE --> WAITING: HAND_RAISE
    WAITING --> IDLE: HAND_LOWER
    WAITING --> SPEAKING: INVITE_TO_SPEAK
    SPEAKING --> IDLE: END_SPEECH / 超时 / 断线

    note right of SPEAKING: 每个讨论同时只有1人\n可以处于此状态
    note right of WAITING: FIFO 排队等候区
```

#### 3.4 AI 实时分析

系统集成 Deepseek V4 Pro 模型，对讨论内容进行实时分析，生成四类分析事件：共识检测（CONSENSUS）、分歧识别（DIVERGENCE）、情绪转折（EMOTION_SHIFT）、关键引述（KEY_QUOTE）。分析事件关联特定座位 ID，支持事后回顾。讨论结束后自动生成讨论摘要。

### 4. 非功能需求

技术选型：后端 Python 3.11+ / FastAPI / SQLite（零运维），前端 React / Vite / Tailwind CSS。采用 DDD 四层架构，Repository 模式隔离数据访问，便于未来迁移 PostgreSQL。

性能预期：Demo 级别，支持 10 并发用户、约 0.3 写请求/秒。SQLite WAL 模式满足并发读，单写锁在 Demo 规模下不构成瓶颈。

安全：JWT 无状态认证，JTI 黑名单支持主动撤销。bcrypt 密码哈希（12 轮）。CORS 白名单限制。

### 5. Demo 边界（本期不做）

以下能力明确排除在本 Demo 之外：Redis 缓存、Celery 异步队列、APM 性能监控、CI/CD 流水线、生产 Docker 部署、Alembic 数据库迁移。
