# AI Roundtable — AI 圆桌会谈

基于 DDD 四层架构的 AI 圆桌会谈全栈 Demo 项目。后端 Python 3.11+ / FastAPI / SQLite，前端 React / Vite / Tailwind。

## 环境要求

- **Python 3.11+** — 后端运行环境
- **Node.js 18+** — 前端构建工具链
- **pnpm** — 前端包管理器（安装：`npm install -g pnpm`）

## 快速开始

### 1. 克隆仓库

```bash
git clone <repo-url>
cd ai-roundtable
```

### 2. 后端准备

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入必填项：
#   JWT_SECRET_KEY — 生成命令: python -c "import secrets; print(secrets.token_urlsafe(32))"
#   DEEPSEEK_API_KEY — Deepseek API 密钥

# 初始化数据库与种子数据
python scripts/seed_experts.py
```

### 3. 前端准备

```bash
cd frontend
cp .env.example .env          # 通常无需修改
pnpm install
cd ..
```

### 4. 安装根目录依赖并启动

```bash
npm install                   # 安装 concurrently
npm run dev                   # 并行启动前后端
```

### 5. 访问地址

| 服务 | 地址 |
|------|------|
| 后端 API 文档 (OpenAPI) | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/health |
| 前端应用 | http://localhost:5173 |

## 环境变量说明

### 后端（`.env`）

| 变量 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `JWT_SECRET_KEY` | **是** | — | JWT 签名密钥，启动时为空则拒绝启动 |
| `JWT_ALGORITHM` | 否 | `HS256` | JWT 签名算法 |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | 否 | `30` | access_token 有效期（分钟） |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | 否 | `7` | refresh_token 有效期（天） |
| `DATABASE_URL` | 否 | `./data/ai_roundtable.db` | SQLite 文件路径 |
| `BCRYPT_ROUNDS` | 否 | `12` | 密码哈希计算成本 |
| `LOG_LEVEL` | 否 | `INFO` | 日志级别（DEBUG/INFO/WARNING/ERROR） |
| `LOG_FILE` | 否 | `logs/app.log` | 日志文件路径 |
| `CORS_ORIGINS` | 否 | `http://localhost:5173` | 前端来源地址 |
| `DEEPSEEK_API_KEY` | **是** | — | Deepseek V4 Pro API 密钥 |
| `DEEPSEEK_MODEL` | 否 | `deepseek-chat` | Deepseek 模型标识 |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com/v1` | Deepseek API 端点 |

### 前端（`frontend/.env`）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `VITE_API_BASE_URL` | `http://localhost:8000` | 后端 REST API 基址 |
| `VITE_WS_URL` | `ws://localhost:8000/ws` | WebSocket 端点地址 |

## 种子数据

| 角色 | 邮箱 | 密码 |
|------|------|------|
| 管理员 | `admin@ai-roundtable.dev` | `admin123` |
| 专家 陈思远 | `chen_siyuan@example.com` | `demo123456` |
| 专家 林晓涵 | `lin_xiaohan@example.com` | `demo123456` |
| 专家 王知行 | `wang_zhixing@example.com` | `demo123456` |
| 专家 张若溪 | `zhang_ruoxi@example.com` | `demo123456` |
| 专家 苏明远 | `su_mingyuan@example.com` | `demo123456` |

> ⚠️ 以上账号仅供本地开发使用，生产部署禁止使用。

## 故障排查

| 问题 | 排查方向 |
|------|----------|
| 端口 8000 占用 | 检查其他进程占用，或修改 uvicorn 启动端口 |
| 端口 5173 占用 | Vite 开发服务器默认端口被占，修改 `package.json` 中的启动命令 |
| SQLite 权限错误 | 检查项目目录写入权限，确认 `logs/` 目录已创建 |
| `JWT_SECRET_KEY` 缺失 | 确认 `.env` 已填入有效值，应用启动时会立即终止并报错 |
| 前端跨域 (CORS) | 确认 `CORS_ORIGINS` 包含前端实际地址 |
| Deepseek API 调用失败 | 确认 `DEEPSEEK_API_KEY` 有效、`DEEPSEEK_BASE_URL` 可达 |
| 种子数据重复执行 | 正常现象，脚本有幂等保护，重复执行无害 |

## 开发指南

- **日志文件**：`logs/app.log`，格式为 `timestamp=... level=... event=... message=...`
- **调试模式**：将 `.env` 中 `LOG_LEVEL` 设为 `DEBUG` 后重启
- **数据库重置**：删除 `ai_roundtable.db` 后重新执行 `npm run seed`
- **API 文档**：启动后访问 `http://localhost:8000/docs` 查看所有端点

## 技术选型说明

本项目在技术选型上遵循"零运维、易迁移、高可读"三大原则。后端选用 Python 3.11+ 与 FastAPI 框架，原因是 FastAPI 原生支持 async/await、自动生成 OpenAPI 文档、Pydantic v2 数据校验开箱即用，极大降低了全栈 Demo 的开发成本。数据库选用 SQLite 3.35+（WAL 模式），目的是零运维部署——无需安装任何数据库服务，单文件即可运行；通过 Repository 模式隔离 SQL，未来可平滑迁移到 PostgreSQL。刻意排除了 SQLAlchemy 和 Alembic，因为 Demo 阶段的 9 张表用原生 DDL 更加直观透明。前端选用 React 18 + Vite 6 + Tailwind CSS，Vite 的热更新速度远超 CRA，Tailwind 的 utility-first 模式避免了 CSS 文件管理负担。AI 分析集成 Deepseek V4 Pro，通过 OpenAI 兼容 API 格式调用，降低模型切换成本。认证选用 JWT 无状态方案（access_token 30min + refresh_token 7d + JTI 黑名单），搭配 bcrypt 密码哈希（12 轮），在安全性和性能之间取得平衡。

## 主要 API 列表

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 认证 | POST | `/api/auth/register` | 用户注册 |
| 认证 | POST | `/api/auth/login` | 用户登录 |
| 认证 | POST | `/api/auth/refresh` | 刷新令牌 |
| 认证 | POST | `/api/auth/logout` | 注销令牌 |
| 专家 | POST | `/api/experts/apply` | 提交专家认证申请 |
| 专家 | GET | `/api/experts/me` | 查看自己的专家档案 |
| 专家 | PATCH | `/api/experts/persona` | 补充 AI 人设参数 |
| 专家 | GET | `/api/experts` | 专家列表（标签筛选+匹配度排序） |
| 管理 | GET | `/api/admin/experts?status=` | 按状态列出申请 |
| 管理 | POST | `/api/admin/experts/{id}/approve` | 批准专家 |
| 管理 | POST | `/api/admin/experts/{id}/reject` | 拒绝专家 |
| 讨论 | POST | `/api/discussions` | 创建讨论 |
| 讨论 | GET | `/api/discussions` | 讨论列表（分页+状态筛选） |
| 讨论 | GET | `/api/discussions/{id}` | 讨论详情（含座位） |
| 座位 | POST | `/api/discussions/{id}/seats` | 添加座位/邀请专家 |
| 消息 | GET | `/api/discussions/{id}/messages` | 消息列表（按轮次） |
| 消息 | POST | `/api/discussions/{id}/messages` | 发布消息 |
| 分析 | GET | `/api/discussions/{id}/analysis` | 分析事件列表 |
| 分析 | GET | `/api/discussions/{id}/summary` | 获取讨论摘要 |
| 实时 | WS | `/ws/discussions/{id}` | 演播厅 WebSocket |

完整 API 文档（含请求/响应示例）见 [docs/API-Documentation.md](docs/API-Documentation.md)，启动后访问 `/docs` 获取交互式 Swagger UI。

## 已完成能力

- DDD 四层架构（domain/application/infrastructure/interfaces）完整实现
- 9 张数据库表 DDL + 4 个复合索引，幂等初始化
- JWT 双令牌认证（access + refresh + JTI 黑名单撤销）
- 用户注册/登录 + 专家申请/审批/冷却期完整流程
- 讨论 CRUD + 状态机（draft→scheduled→live→ended→archived）
- 座位管理 + 专家匹配（标签交集排序）
- 消息发布与分页（turn_order 自增保证顺序）
- AI 分析事件（共识/分歧/情绪转折/关键引述）+ 讨论摘要
- 演播厅 WebSocket 实时系统：举手排队(FIFO)、发言互斥锁、倒计时协程、主持人断线处理
- 97 项单元+集成测试（pytest，隔离 SQLite 实例）
- React 前端：登录/注册、讨论列表/详情/创建、专家申请、管理后台
- 5 条预设讨论话题 + 5 位专家人设种子数据
- 结构化日志（key=value 格式）+ 全局异常处理 + 统一错误响应
- Docker Compose 部署配置

## 后续改进方向

- 数据库迁移工具（Alembic）集成
- Redis 缓存层（专家列表、讨论摘要）
- Celery 异步任务队列（AI 分析异步化、讨论摘要生成）
- 前端 WebSocket 实时交互完善（举手动画、发言接力 UI）
- AI 人设系统深化（core_viewpoints/debate_style 驱动实时分析）
- 生产 Docker 部署 + Nginx 反向代理 + HTTPS
- CI/CD 流水线（GitHub Actions: lint + test + build + deploy）
- APM 性能监控（OpenTelemetry + Prometheus）
- PostgreSQL 迁移（Repository 模式已隔离 SQL，迁移成本可控）
- 讨论录制回放功能
- 观众评分与讨论质量排行

## 开发文档

| 文档 | 说明 |
|------|------|
| [PRD](docs/PRD.md) | 产品需求文档 |
| [ER 图](docs/ER-Diagram.md) | 数据模型与实体关系图 (Mermaid) |
| [架构文档](docs/Architecture.md) | DDD 四层架构 + 部署架构 (Mermaid) |
| [API 文档](docs/API-Documentation.md) | 全量 REST + WebSocket 接口文档 |
| [Prompt 记录](docs/Prompt-Records.md) | AI 协同开发核心 Prompt 演进记录 |
| [开发工作流](docs/Development-Workflow.md) | 开发流程与工作流说明 |

## Demo 限制说明

以下能力在 Demo 阶段不做：

- Redis 缓存
- Celery 异步任务队列
- 性能监控与 APM
- CI/CD 流水线
- 生产部署配置（Docker 容器化本轮不纳入）
- 数据库迁移工具（Alembic）
