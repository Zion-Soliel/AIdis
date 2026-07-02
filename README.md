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

## Demo 限制说明

以下能力在 Demo 阶段不做：

- Redis 缓存
- Celery 异步任务队列
- 性能监控与 APM
- CI/CD 流水线
- 生产部署配置（Docker 容器化本轮不纳入）
- 数据库迁移工具（Alembic）
