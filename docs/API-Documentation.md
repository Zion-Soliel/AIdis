## AI 圆桌会谈 — API 接口文档

本文档列出系统全部 REST API 端点和 WebSocket 协议。Base URL: `http://localhost:8000`。启动后访问 `/docs` 可获取交互式 Swagger UI。

### 1. 认证模块

```mermaid
sequenceDiagram
    participant C as Client
    participant A as Auth API

    C->>A: POST /api/auth/register
    A-->>C: 201 {user_id, email, nickname}

    C->>A: POST /api/auth/login
    A-->>C: 200 {access_token, refresh_token, token_type}

    C->>A: POST /api/auth/refresh
    A-->>C: 200 {access_token, refresh_token}

    C->>A: POST /api/auth/logout (Bearer)
    A-->>C: 200 {message: "token revoked"}
```

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | `/api/auth/register` | 无 | 用户注册，需 email + password + nickname |
| POST | `/api/auth/login` | 无 | 用户登录，返回 access_token (30min) + refresh_token (7d) |
| POST | `/api/auth/refresh` | Bearer | 刷新令牌，旧 access_token 加入黑名单 |
| POST | `/api/auth/logout` | Bearer | 注销当前 access_token (JTI 黑名单) |

### 2. 专家认证模块

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | `/api/experts/apply` | Bearer (user) | 提交专家认证申请 |
| GET | `/api/experts/me` | Bearer (user) | 查看自己的专家档案 |
| PATCH | `/api/experts/persona` | Bearer (expert) | 补充 AI 人设参数 |
| GET | `/api/experts` | 无 | 专家列表（支持 tags 筛选、match_score 排序） |
| GET | `/api/experts/{id}` | 无 | 专家详情 |

**申请参数 (POST /api/experts/apply):**
```json
{
    "real_name": "张三",
    "title": "计算机科学教授",
    "bio": "研究方向为自然语言处理...",
    "expertise_tags": ["人工智能", "认知科学"],
    "avatar_url": "https://example.com/avatar.jpg"
}
```

**专家匹配 API:** `GET /api/experts?tags=人工智能,伦理学&limit=10&offset=0&exclude_discussion_ids=1,2` 按 match_score（标签交集数量）降序排列，支持排除已在指定讨论中就座的专家。

### 3. 管理模块

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | `/api/admin/experts?status=pending` | Bearer (admin) | 按状态列出专家申请 |
| GET | `/api/admin/experts/{id}` | Bearer (admin) | 专家申请详情 |
| POST | `/api/admin/experts/{id}/approve` | Bearer (admin) | 批准专家申请 |
| POST | `/api/admin/experts/{id}/reject` | Bearer (admin) | 拒绝（需 reason ≥ 10 字） |
| GET | `/api/admin/users` | Bearer (admin) | 用户列表 |

### 4. 讨论模块

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | `/api/discussions` | Bearer | 创建讨论 |
| GET | `/api/discussions` | 无 | 讨论列表（分页、状态筛选） |
| GET | `/api/discussions/{id}` | 无 | 讨论详情（含座位列表） |
| PUT | `/api/discussions/{id}` | Bearer (host) | 更新讨论信息 |
| DELETE | `/api/discussions/{id}` | Bearer (host) | 删除讨论（仅 draft 状态） |
| POST | `/api/discussions/{id}/seats` | Bearer (host) | 添加座位 / 邀请专家入座 |
| PUT | `/api/discussions/{id}/seats/{seat_id}` | Bearer (host) | 更新座位配置 |
| DELETE | `/api/discussions/{id}/seats/{seat_id}` | Bearer (host) | 移除座位 |

**创建讨论参数:**
```json
{
    "title": "AI 伦理的边界：自动驾驶的道德抉择",
    "topic_description": "当自动驾驶面临不可避免的事故...",
    "visibility": "public",
    "max_seats": 5
}
```

### 5. 消息模块

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | `/api/discussions/{id}/messages` | 无 | 消息列表（分页，按 turn_order） |
| POST | `/api/discussions/{id}/messages` | Bearer | 发布消息（需在对应座位） |

### 6. 分析模块

| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | `/api/discussions/{id}/analysis` | 无 | 分析事件列表 |
| POST | `/api/discussions/{id}/analysis` | Bearer | 手动触发分析 |
| GET | `/api/discussions/{id}/summary` | 无 | 获取讨论摘要 |

### 7. WebSocket 协议 (Studio)

连接地址: `ws://localhost:8000/ws/discussions/{discussion_id}`

#### 客户端发送指令

| 指令 | 参数 | 说明 |
|------|------|------|
| `HAND_RAISE` | `{seat_id}` | 举手申请发言 |
| `HAND_LOWER` | `{seat_id}` | 放下手 |
| `INVITE_TO_SPEAK` | `{seat_id}` | 主持人邀请发言 |
| `END_SPEECH` | `{seat_id}` | 结束发言 |
| `SET_TIMER` | `{remaining}` | 设置当前发言人剩余时间（秒） |
| `START_DISCUSSION` | — | 主持人启动讨论 |
| `END_DISCUSSION` | `{reason?}` | 主持人结束讨论 |

#### 服务端广播事件

| 事件 | 数据 | 说明 |
|------|------|------|
| `DISCUSSION_STARTED` | `{host_seat_id, started_at}` | 讨论开始 |
| `DISCUSSION_ENDED` | `{reason, ended_at}` | 讨论结束 |
| `SPEAKER_CHANGE` | `{seat_id, speaker_name, remaining}` | 发言人变更（null=无人发言） |
| `TIMER_TICK` | `{seat_id, remaining}` | 每秒倒计时更新 |
| `TIMER_WARNING` | `{seat_id, remaining}` | 30秒警告 |
| `USER_HAND_RAISED` | `{seat_id, queue_position}` | 用户举手 |
| `USER_HAND_LOWERED` | `{seat_id}` | 用户放手 |
| `HOST_RECONNECTED` | `{host_seat_id}` | 主持人重连 |

所有 WebSocket 消息统一格式:
```json
{
    "type": "EVENT_TYPE",
    "data": { ... },
    "timestamp": "2026-01-01T00:00:00Z"
}
```

### 8. 错误响应格式

所有 API 错误使用统一格式:
```json
{
    "error": {
        "code": "error_code",
        "message": "Human-readable description",
        "request_id": "uuid"
    }
}
```

**错误码表:**

| code | HTTP Status | 说明 |
|------|-------------|------|
| `invalid_credentials` | 401 | 邮箱或密码错误 |
| `token_expired` | 401 | JWT 已过期 |
| `token_revoked` | 401 | JWT 已被撤销 |
| `cooldown_active` | 403 | 专家申请冷却期内 |
| `expert_approved` | 403 | 已是认证专家 |
| `pending_exists` | 403 | 已有待审申请 |
| `insufficient_permission` | 403 | 权限不足 |
| `discussion_not_found` | 404 | 讨论不存在 |
| `validation_error` | 422 | 请求参数校验失败 |
| `internal_server_error` | 500 | 服务器内部错误 |
