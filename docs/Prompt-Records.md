## 核心 Prompt 记录 — AI 协同开发演进史

本文档记录了引导 AI（Claude Code + Deepseek V4 Pro）进行工程化开发的核心原始 Prompt，按开发范式分为四个阶段，每段 Prompt 附说明。

---

### Prompt 1 — [SDD 阶段] 数据建模与 API 契约生成

```
你是一个资深后端架构师，正在为"AI 圆桌会谈"项目进行数据层设计。

项目概述：这是一个模拟电视辩论节目的全栈 Web 应用，支持真实专家和 AI 人设专家在结构化主持下展开实时讨论。

请严格遵循 DDD（领域驱动设计）方法论，完成以下任务：

1. **定义统一语言（Ubiquitous Language）**：列出项目中的核心领域术语（至少10个），每个术语给出精确定义和代码中的对应名称。

2. **设计聚合根和实体**：
   - User 聚合根：包含 User 实体和 ExpertProfile 值对象（1:1）
   - Discussion 聚合根：包含 DiscussionSeat、Message、AnalysisEvent 集合和 DiscussionSummary（1:1）
   - AIConfig 值对象：可被多个 DiscussionSeat 共享引用

3. **为每个表生成 SQLite DDL**：
   - 使用 `CREATE TABLE IF NOT EXISTS`，保证幂等
   - 包含 CHECK 约束和 FOREIGN KEY
   - 设计 4 个复合索引覆盖高频查询

4. **定义 18 个 REST API 契约**：
   - 覆盖认证(4)、专家认证(5)、管理(4)、讨论(5) 四大模块
   - 每个端点列出：方法、路径、认证要求、请求体、响应体、错误码

5. **关键设计决策**：
   - User.role 只有 'user' 和 'admin'，专家身份由 ExpertProfile.status 判定
   - 讨论状态机：draft → scheduled → live → ended → archived
   - 不使用任何 ORM（原生 sqlite3 + Repository 模式）

请生成完整的数据层模块文档（Markdown + Mermaid ER 图），作为后续开发的唯一数据契约。
```

**说明**：这是项目的第一个 Prompt，采用 SDD（Schema-Driven Development）范式。核心意图是让 AI 先生成完整的数据模型和 API 契约，作为后续所有开发的"单一真相源"。遇到的主要挑战是 User.role 和 ExpertProfile.status 的关系——AI 最初设计了 `role='expert'` 的方案，经修正后确立了"角色不变、身份由档案状态判定"的核心设计决策，这个决策贯穿了整个后续开发。

---

### Prompt 2 — [SDD 阶段] 数据层与认证模块对齐修正

```
基于上一阶段产出的数据层文档和用户认证模块文档，我发现两者之间存在 4 处不一致，请逐一修正：

1. **role 枚举冲突**：数据层定义 users.role CHECK 约束为 `IN ('user', 'admin')`，但认证模块文档中 login 接口返回的 JWT claims.role 可能为 'expert'。请修正：JWT role 仅反映 users.role 表字段值（user 或 admin），专家身份通过 PermissionService.is_expert() 运行时判定。

2. **缺失字段补充**：users 表缺少 nickname, avatar_url, status, last_login_at 四个字段；expert_profiles 表缺少 core_viewpoints, debate_style, signature_phrases, rejected_at 四个字段。请补充 DDL 并更新所有受影响的 DTO 和 Repository。

3. **令牌策略对齐**：access_token 30 分钟、refresh_token 7 天。logout 行为：将当前 access_token 的 JTI 加入 token_blacklist 表。

4. **生成对齐修正文档**：以 diff 形式列出每项修正的影响范围（涉及哪些模块、哪些文件需要更新）。

请生成 data-auth-alignment-fix.md 文档，作为两份模块文档之间的权威对齐记录。
```

**说明**：这是 SDD 阶段的"对齐修正"环节。在让 AI 分别生成数据层和认证模块的文档后，我发现两份文档之间存在不一致（这是 AI 分模块生成时的常见问题）。这个 Prompt 的核心策略是让 AI 主动检测并修复跨模块不一致，而不是由人逐一排查。最大的收获是让 AI 生成了"对齐修正文档"（而非直接修改代码），这样所有下游模块都能参照这份文档进行同步更新。

---

### Prompt 3 — [DDD 阶段] 用户与专家认证模块完整实现

```
基于已确认的数据层契约（data-layer-infra-doc-part1.md、part2.md）和对齐修正文档（data-auth-alignment-fix.md），请实现用户与专家认证的完整后端模块。

项目结构遵循 DDD 四层架构：
- app/domain/ — 实体、枚举、异常、值对象
- app/application/ — 应用服务 + Pydantic DTO
- app/infrastructure/ — Repository + JWT + 密码哈希
- app/interfaces/ — FastAPI Router + 中间件
- app/shared/ — 日志、错误处理、分页

请实现以下三个领域服务：

1. **AuthService**：register（邮箱校验 + bcrypt 哈希）、login（颁发 access_token + refresh_token）、refresh（旧 token 黑名单）、revoke（JTI → token_blacklist）

2. **CertificationService**：submit（创建 ExpertProfile，校验无重复申请/冷却期）、approve（不可逆）、reject（理由≥10字 + 7天冷却期）、reapply（冷却期后重置）

3. **PermissionService**：is_admin(user)、is_expert(user, profile)、can_create_discussion(user) 三个权限断言

关键要求：
- 所有 Domain 异常继承 DomainError 基类，携带 http_status 属性
- Repository 层使用原生 sqlite3，SQL 写在 Repository 内部
- DTO 分为 Create/Read/Update 三种，Read DTO 隐藏 hashed_password
- 种子数据：1 管理员 + 5 专家，全部预设 persona 字段

请先生成完整的模块文档（user-expert-auth-module-doc.md），然后逐文件实现代码。
```

**说明**：进入 DDD（Domain-Driven Design）阶段，核心意图是让 AI 基于已确认的 SDD 契约文档，按 DDD 四层架构实现完整模块。遇到的挑战是 AI 倾向于把所有逻辑塞进 Service 层，忽略了领域层的异常定义和 Repository 的边界。通过明确要求"先文档后代码"和"异常继承 DomainError"等约束，引导 AI 产出了结构清晰、层次分明的实现。

---

### Prompt 4 — [TDD 阶段] 演播厅实时系统测试驱动开发

```
基于已确认的演播厅设计文档（speech-state-machine-and-queue.md 和 discussion-lifecycle-and-timer.md），请采用 TDD（测试驱动开发）范式实现演播厅实时系统。

**第一步：先写测试（97 项）**

1. **发言状态机测试 (test_speech_state.py)**：
   - IDLE → HAND_RAISE → WAITING → INVITE → SPEAKING → END_SPEECH → IDLE 完整路径
   - 重复 HAND_RAISE 幂等（no-op）
   - SPEAKING 状态下 HAND_LOWER 被忽略
   - 非主持人 INVITE 被拒绝

2. **举手队列测试 (test_hand_raise_queue.py)**：
   - FIFO 顺序验证
   - 重复 push 去重
   - pop_head 返回队首并移除
   - 空队列 pop_head 返回 None

3. **Studio Manager 测试 (test_studio_manager.py)**：
   - 互斥锁：同时只有 1 个 SPEAKING
   - 强制替换：邀请 B 时 A 正在发言 → A 自动结束 → B 入场
   - 断线处理：队列中用户断线 → 自动移除；发言者断线 → 自动接力
   - 计时器：倒计时、30秒警告、归零自动结束

4. **集成测试 (test_discussion_api.py, test_message_api.py)**：
   - 讨论 CRUD + 状态机转换
   - 消息发布 + turn_order 自增 + 分页
   - 权限控制（非主持人不能操作讨论）

**第二步：实现代码使所有测试通过**

实现以下核心组件：
- app/domain/studio/seat_session.py — 发言状态机
- app/domain/studio/hand_raise_queue.py — FIFO 排队
- app/application/services/studio_manager.py — 演播厅管理器
- app/interfaces/websocket/studio.py — WebSocket 端点

每个测试用 fixture 创建隔离的临时 SQLite 数据库。运行 `pytest -v` 确保全部通过。
```

**说明**：TDD 阶段的核心策略是"先写 97 项测试，再实现代码"。演播厅实时系统是项目中最复杂的部分（状态机 + 队列 + 计时器 + WebSocket），如果用传统方式开发很容易遗漏边界情况。遇到的最大挑战是 Windows 下 SQLite 文件锁导致测试间互相干扰，最终通过为每个测试创建独立临时数据库文件解决。AI 在实现代码时多次试图跳过测试直接写业务逻辑，需要在 Prompt 中强调"先红后绿"原则。

---

### Prompt 5 — [TDD 阶段] 讨论生命周期与计时器协程

```
基于 discussion-lifecycle-and-timer.md 设计文档，实现讨论生命周期管理和发言计时器。

**测试先行要求**：

1. **讨论状态机测试 (test_discussion_entity.py)**：
   - 合法转换：DRAFT→SCHEDULED、SCHEDULED→LIVE、LIVE→ENDED、ENDED→ARCHIVED
   - 非法转换抛 DiscussionStatusTransitionError（如 LIVE→DRAFT、ENDED→LIVE）
   - 进入 LIVE 自动记录 started_at
   - 进入 ENDED 自动记录 ended_at

2. **计时器测试**：
   - 默认 180 秒倒计时
   - SET_TIMER 修改当前发言人剩余时间（共享可变引用，非新协程）
   - 30 秒警告触发
   - 归零自动 END_SPEECH + 队列接力

**实现要求**：
- 计时器用 asyncio.Task 协程，每个发言人独立 Task
- SET_TIMER 通过共享 mutable dict 修改 remaining，不创建新协程
- 主持人断线：启动 1 小时 asyncio.Task 倒计时，重连则取消
- WebSocket 广播事件统一格式：{ type, data, timestamp }

请确保所有新测试通过，且不破坏已有的 97 项测试。
```

**说明**：TDD 阶段深化，聚焦在异步计时器和 WebSocket 广播这两个最难测试的部分。挑战在于 asyncio 协程在 pytest 中的测试——需要 `pytest-asyncio` 并正确配置事件循环。SET_TIMER 的实现方案经历了两次迭代：AI 最初建议创建新协程（会导致旧协程泄漏），最终采用了"共享可变引用"方案，在同一个协程内读取被修改的 remaining 值。

---

### Prompt 6 — [E2E 阶段] 端到端集成与质量闭环

```
后端所有模块已实现并通过单元测试。现在进入 E2E（端到端）阶段，完成系统级集成验证和质量闭环。

**1. 端到端流程验证**：
编写以下 E2E 场景测试（使用 FastAPI TestClient + 真实 SQLite 文件）：

- **完整讨论生命周期**：注册→登录→创建讨论→添加座位→启动讨论→发布消息→结束讨论→查看摘要
- **专家申请流程**：注册→申请→管理员审批→专家列表可见
- **拒绝与冷却期**：申请→拒绝（理由≥10字）→冷却期内再次申请返回 403→冷却期后可重新申请
- **权限隔离**：普通用户不能访问 admin 端点；非讨论创建者不能操作讨论

**2. 前端集成**：
- React 前端完整实现（登录、讨论列表、讨论详情+WebSocket、专家申请、管理后台）
- API Client 封装（JWT 自动刷新、统一错误处理）
- WebSocket 客户端（演播厅连接、事件处理、自动重连）

**3. 种子数据完善**：
- seed_experts.py: 1 管理员 + 5 专家（含 persona 字段）
- seed_discussions.py: 5 条预设讨论（含不同状态：draft/scheduled/ended）
- 已结束的讨论包含完整消息历史 + 分析事件 + 讨论摘要

**4. 文档补全**：
- PRD.md（产品需求文档）
- ER-Diagram.md（Mermaid ER 图）
- Architecture.md（系统架构 + Mermaid 图）
- API-Documentation.md（全量接口文档）
- README.md 增加技术选型、API 列表、已完成能力、改进方向

**5. 质量检查**：
- pytest 全部通过
- 前端 `pnpm build` 无错误
- Docker Compose 启动验证
- git commit 历史清晰可追溯

请逐项完成并报告每项的验证结果。
```

**说明**：E2E 阶段是最后的系统级质量闭环。核心策略是让 AI 从"实现单个功能"切换到"验证完整系统"的视角。最大的挑战是前端和后端的联调——JWT 刷新机制在前端和后端之间的边界条件（并发请求时多个 refresh 同时触发）需要在前端 API Client 中加互斥锁。另一个收获是让 AI 在最后阶段回顾所有文档的一致性，发现了多处文档与代码不同步的问题。

---

### Prompt 7 — [E2E 阶段] Git 工作流与部署准备

```
项目代码和文档已基本完成。请帮我做以下收尾工作：

1. **整理 Git commit 历史**：确保每次 commit 有清晰的语义化消息，涵盖：
   - feat: 数据层与项目基建
   - fix: 数据层与用户认证模块对齐修正
   - feat: 用户与专家认证模块
   - feat: 系统配置与运维模块
   - feat: 演播厅实时系统
   - docs: 开发文档（PRD、ER图、架构、API）
   - feat: React 前端应用
   - feat: 预设讨论样例数据
   - docs: Prompt记录与工作流文档
   - feat: README完善

2. **配置 Docker Compose**：
   - API 服务（Python 3.13-slim + uvicorn）
   - SQLite 数据卷持久化
   - 环境变量通过 docker-compose.yml 注入

3. **生成 .gitignore**：排除 __pycache__、.env、*.db、node_modules、logs、.pytest_cache

4. **最终 README**：确保包含完整的运行指南、所有环境变量说明、种子数据账号、故障排查表
```

**说明**：最后一个 Prompt 聚焦于工程化收尾。意图是让 AI 以"交付标准"审视整个项目，而不是继续添加功能。遇到的一个问题是 AI 倾向于把所有文件塞进一个大 commit，通过明确要求"语义化 commit 消息"和列举期望的 commit 列表，引导 AI 产出了有意义的演进历史。
