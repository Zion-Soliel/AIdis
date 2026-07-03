## AI 圆桌会谈 — 系统架构文档

### 1. 技术栈选型

后端采用 Python 3.11+ 搭配 FastAPI 框架，选用 SQLite 3.35+ 作为数据库（WAL 模式），ORM 刻意选择原生 `sqlite3` + Repository 模式而非 SQLAlchemy，目的是保持零运维依赖并为未来迁移 PostgreSQL 预留隔离层。认证使用 PyJWT + passlib/bcrypt，数据校验使用 Pydantic v2 + pydantic-settings。前端采用 React 18 + Vite 6 构建工具链 + Tailwind CSS 样式框架。AI 分析集成 Deepseek V4 Pro API。

### 2. DDD 四层架构

```mermaid
graph TB
    subgraph "接口层 (interfaces)"
        R[REST Routers]
        WS[WebSocket Studio]
        MW[Middleware]
    end

    subgraph "应用层 (application)"
        SVC[Application Services]
        DTO[Pydantic DTOs]
    end

    subgraph "领域层 (domain)"
        ENT[Entities]
        VO[Value Objects]
        ENUM[Enums]
        EXC[Domain Exceptions]
        STD[Studio Domain]
        CONST[Constants/Tags]
    end

    subgraph "基础设施层 (infrastructure)"
        REPO[Repositories]
        DB[SQLite Connection]
        AUTH[JWT/Password]
    end

    subgraph "共享层 (shared)"
        LOG[Logger]
        ERR[Error Handlers]
        PAG[Pagination]
    end

    R --> SVC
    WS --> SVC
    SVC --> DTO
    SVC --> ENT
    SVC --> REPO
    REPO --> DB
    MW --> AUTH
    ENT --> EXC
    STD --> ENT
    SVC --> LOG
    R --> ERR
```

各层的依赖方向严格单向：接口层 → 应用层 → 领域层，基础设施层实现领域层定义的 Repository 接口。共享层被所有层引用。

### 3. 数据流架构

```mermaid
sequenceDiagram
    participant C as Client (React)
    participant MW as Middleware
    participant R as Router
    participant S as Service
    participant REPO as Repository
    participant DB as SQLite

    C->>MW: HTTP Request + JWT
    MW->>MW: RequestID + Auth
    MW->>R: Forward
    R->>R: Validate DTO
    R->>S: Call Service
    S->>REPO: Domain Operation
    REPO->>DB: SQL Query
    DB-->>REPO: Row Data
    REPO-->>S: Domain Entity
    S-->>R: Result DTO
    R-->>C: JSON Response
```

### 4. WebSocket 实时通信架构

```mermaid
graph LR
    subgraph "Client"
        H[Host 主持人]
        A[Audience 观众]
        E[Expert 专家]
    end

    subgraph "WebSocket Server"
        CONN[Connection Manager]
        SM[Studio Manager]
        HRQ[Hand-Raise Queue]
        STM[Speech Timer]
    end

    subgraph "Domain"
        SS[Seat Session FSM]
        DISC[Discussion State]
    end

    H -->|WebSocket| CONN
    A -->|WebSocket| CONN
    E -->|WebSocket| CONN
    CONN --> SM
    SM --> HRQ
    SM --> STM
    SM --> SS
    SM --> DISC
    STM -->|TIMER_TICK| CONN
    HRQ -->|USER_HAND_RAISED| CONN
    SS -->|SPEAKER_CHANGE| CONN
    DISC -->|DISCUSSION_STARTED/ENDED| CONN
```

### 5. 项目目录结构

```
ai-roundtable/
├── app/
│   ├── main.py                 # FastAPI 应用工厂
│   ├── config.py               # 环境变量配置
│   ├── domain/                 # 领域层
│   │   ├── entities/           # 聚合根、实体、值对象
│   │   ├── enums/              # 领域枚举
│   │   ├── exceptions/         # 领域异常
│   │   ├── constants/          # 常量（标签库）
│   │   ├── studio/             # 演播厅领域模型
│   │   └── value_objects/      # 值对象（Email, Tags）
│   ├── application/            # 应用层
│   │   ├── services/           # 应用服务
│   │   └── dtos/               # 数据传输对象
│   ├── infrastructure/         # 基础设施层
│   │   ├── auth/               # JWT / 密码
│   │   ├── db/                 # SQLite 连接 / 初始化
│   │   └── repositories/       # 8个 Repository
│   ├── interfaces/             # 接口层
│   │   ├── routers/            # REST API 路由
│   │   ├── websocket/          # WebSocket 端点
│   │   └── middleware/         # 请求ID / 认证中间件
│   └── shared/                 # 共享层
│       ├── logger.py           # 结构化日志
│       ├── error_handlers.py   # 全局异常处理
│       └── pagination.py       # 分页工具
├── frontend/                   # React 前端
├── scripts/                    # 种子数据 / 迁移脚本
├── tests/                      # 单元 + 集成测试
├── docs/                       # 开发文档
├── data/                       # SQLite 数据库文件
├── logs/                       # 应用日志
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── package.json
```

### 6. 部署架构

```mermaid
graph TB
    subgraph "Development"
        FE[Vite Dev Server :5173]
        BE[Uvicorn :8000]
        SQ[SQLite File]
    end

    subgraph "Production (Docker)"
        NGINX[Nginx :80]
        API[FastAPI Container :8000]
        VOL[Docker Volume /data]
    end

    FE -->|API Proxy| BE
    BE --> SQ

    NGINX -->|/api proxy_pass| API
    API --> VOL
```

开发模式下，`npm run dev` 通过 concurrently 并行启动前后端。生产模式下，Docker Compose 编排 API 容器，Nginx 反向代理，SQLite 文件挂载到 Docker Volume 持久化。
