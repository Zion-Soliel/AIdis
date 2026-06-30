# AI Roundtable — 数据层与项目基建

AI 圆桌会谈系统后端，采用 DDD 四层架构：领域层 / 基础设施层 / 应用层 / 接口层。

## 技术栈

- **语言**: Python 3.11+
- **Web框架**: FastAPI (异步、自动 OpenAPI)
- **数据校验**: Pydantic v2
- **数据库**: SQLite 3.35+ (WAL 模式)
- **认证**: JWT Bearer Token (HS256)

## 快速启动

```bash
# 1. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 中的 JWT_SECRET_KEY

# 4. 初始化数据库并插入种子数据
python scripts/migrate.py
python scripts/seed_experts.py

# 5. 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 6. 访问 API 文档
# http://localhost:8000/docs
```

## Docker 部署

```bash
docker-compose up -d
```

## 项目结构

```
app/
├── main.py              # 应用入口
├── config.py            # 配置聚合
├── domain/              # 领域层
│   ├── entities/        # 实体
│   ├── value_objects/   # 值对象
│   ├── enums/           # 枚举
│   └── exceptions/      # 领域异常
├── infrastructure/      # 基础设施层
│   ├── db/              # 数据库连接、DDL
│   ├── repositories/    # Repository 实现
│   └── auth/            # JWT + 密码
├── application/         # 应用层
│   ├── services/        # 领域服务
│   └── dtos/            # DTO
├── interfaces/          # 接口层
│   ├── routers/         # REST路由
│   ├── middleware/       # 认证中间件
│   └── websocket/       # WebSocket
└── shared/              # 共享内核
    ├── logger.py
    └── pagination.py

tests/
├── conftest.py
├── unit/
└── integration/

scripts/
├── seed_experts.py
└── migrate.py
```

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| POST | /api/auth/refresh | 刷新Token |
| POST | /api/experts/apply | 提交专家申请 |
| GET | /api/experts/me | 我的专家档案 |
| GET | /api/experts/{id} | 专家公开信息 |
| POST | /api/discussions | 创建讨论 |
| GET | /api/discussions | 讨论列表 |
| GET | /api/discussions/{id} | 讨论详情 |
| PUT | /api/discussions/{id} | 更新讨论 |
| DELETE | /api/discussions/{id} | 删除讨论 |
| POST | /api/discussions/{id}/seats | 添加席位 |
| DELETE | /api/discussions/{id}/seats/{seatId} | 移除席位 |
| POST | /api/discussions/{id}/messages | 发送发言 |
| GET | /api/discussions/{id}/messages | 发言流 |
| GET | /api/discussions/{id}/analysis | 分析事件 |
| GET | /api/discussions/{id}/summary | 讨论摘要 |
