# SentinelOps Agent：从 0 到 1 项目总纲

> 文档版本：v1.1  
> 更新日期：2026-07-21  
> 项目阶段：Sprint 4 本地发布基线已完成；S4-02/S4-05 待云服务器与域名  
> 预计复杂度：高  
> 预计周期：10 个工作日，4 个可独立演示的 Sprint  
> 适用目标：AI 应用开发、Agent 工程、LLMOps、Python 后端岗位作品集

---

## 0. 文档使用说明

本文是当前项目的唯一总纲，合并了市场调研、选题决策、PRD、架构设计、技术选型、接口与数据模型、Agent 工作流、安全设计、评测方案、敏捷计划、上线方案、简历材料和面试问答。

本轮只完成设计，不把尚未实现的能力或尚未测得的数据写成既成事实。文中标记为“目标值”的数字是验收门槛，不能直接当作简历成果；只有在 Sprint 4 实测通过后，才能把它改写为成果。

### 0.1 默认假设

为减少需求确认往返，先采用以下可逆假设：

| 维度 | 默认假设 | 后续调整成本 |
|---|---|---:|
| 目标用户 | 中小团队 SRE、研发负责人、值班工程师 | 低 |
| 项目用途 | 个人作品集优先，同时保留真实上线能力 | 低 |
| 初始租户 | 单组织，支持 `responder` / `approver` 两种角色 | 中 |
| 模型 | 支持 OpenAI-compatible API，可切换 OpenAI、DeepSeek、Qwen 等 | 低 |
| 基础设施 | 本地用 Docker Compose，线上先部署单机容器 | 中 |
| 外部系统 | MVP 使用可复现模拟器，真实 Prometheus、GitHub、Kubernetes 接入为增强项 | 低 |
| 安全边界 | 默认只读；任何写操作必须策略校验并由人工审批 | 低 |
| 开发节奏 | 每个 Sprint 2 至 3 天，每轮交付一个可运行版本 | 低 |

### 0.2 一句话定位

**SentinelOps 是一个证据驱动、可中断审批、可恢复执行的 SRE 事件响应 Agent：它接收告警，关联指标、日志和近期变更，生成带证据的根因假设与处置计划，经人工审批后执行受控动作，并自动验证恢复效果和生成复盘。**

### 0.3 Sprint 1 执行记录

Sprint 1 已于 2026-07-20 完成，S1-01 至 S1-08 全部通过验收：

| 任务 | 状态 | 实际交付 |
|---|---|---|
| S1-01 | 完成 | uv workspace、Python 3.12、lockfile、Ruff、mypy、pytest |
| S1-02 | 完成 | FastAPI app、环境配置、live/ready 健康检查、生产配置 fail fast |
| S1-03 | 完成 | SQLAlchemy async 模型、Alembic 首个迁移、升降级验证 |
| S1-04 | 完成 | 3 个确定性故障场景，每个包含指标、日志、变更和 Runbook 证据 |
| S1-05 | 完成 | `normalize -> gather -> hypothesize -> postmortem` LangGraph 与 checkpoint |
| S1-06 | 完成 | 告警去重、事件 REST API、持久化 SSE 事件和断线补发 |
| S1-07 | 完成 | React + TypeScript 响应式事件工作台 |
| S1-08 | 完成 | API/E2E 测试、Docker Compose、PostgreSQL、Redis、Celery、Nginx |

实测结果：后端 10 项测试通过、覆盖率 88%，Ruff 和 mypy 通过；前端 ESLint、Vitest、生产构建通过；Playwright 桌面和移动端 2 项 E2E 通过；Docker Compose 五个服务健康，容器链路可生成 4 条证据和 12 条工作流事件。上述数字只代表 Sprint 1 固定场景，不等同于第 8 节尚未实施的 Agent 准确率评测。

### 0.4 Sprint 2 执行记录

Sprint 2 已于 2026-07-20 完成，S2-01 至 S2-10 全部实现并完成本地验收：

| 任务 | 状态 | 实际交付 |
|---|---|---|
| S2-01 | 完成 | Fake/真实 OpenAI-compatible provider、Pydantic JSON 输出、单次格式修复 |
| S2-02 | 完成 | `ops_simulator.server` MCP stdio Server，tools/list 与 tools/call 契约测试 |
| S2-03 | 完成 | MCP 持久连接客户端、allowlist、参数 schema、超时、读写风险元数据 |
| S2-04 | 完成 | Runbook 导入、确定性 64 维 embedding、SQLite 相似度 fallback、PostgreSQL pgvector |
| S2-05 | 完成 | 指标/日志/变更/MCP Runbook 并行采集，单工具失败降级为证据记录 |
| S2-06 | 完成 | 结构化根因假设与处置计划，证据 key 校验和未知工具拦截 |
| S2-07 | 完成 | fail-closed policy engine，写工具强制人工审批、参数越界拒绝 |
| S2-08 | 完成 | LangGraph interrupt/resume、审批状态持久化、并发重复审批幂等 |
| S2-09 | 完成 | `plan_hash` 绑定、ActionExecution 幂等键、恢复验证和人工接管终态 |
| S2-10 | 完成 | React 审批面板、风险/回滚/验证展示、SSE 工作流事件和中英文状态 |

验收结果：Python 16 项测试、Ruff、mypy 通过；前端 ESLint、Vitest、生产构建通过；MCP stdio 契约通过；PostgreSQL migration `20260720_0002`、pgvector 扩展和数据库时区 `Asia/Shanghai` 已验证；真实 `gpt-5.4-mini` 单场景到达审批并在批准后完成一次执行与恢复验证；Playwright 桌面/移动端共 2 项审批 E2E 通过。测试使用 Fake provider，真实抽样不作为准确率或成本承诺。

### 0.5 Sprint 3 执行记录

Sprint 3 已完成 S3-01 至 S3-09 的实现和验证：

| 任务 | 状态 | 实际交付 |
|---|---|---|
| S3-01 | 完成 | HS256 JWT、Argon2 用户哈希、responder/approver RBAC、过期/伪造 Token 拒绝 |
| S3-02 | 完成 | 密钥/Token 脱敏、Runbook Prompt Injection 检测和不可信内容隔离 |
| S3-03 | 完成 | AuditEvent HMAC 链、审计验证 API、篡改检测 |
| S3-04 | 完成 | OpenTelemetry graph/LLM/tool spans、Langfuse OTLP 导出、Jaeger 本地接收端 |
| S3-05 | 完成 | 30 条 normal/failure/malicious/race JSONL 评测集 |
| S3-06 | 完成 | `sentinelops-eval` JSON + Markdown 离线评测 runner |
| S3-07 | 完成 | 429 重试、预算超限、Prompt 注入、RBAC 和审计篡改测试 |
| S3-08 | 完成 | Agent 最大步数/token 预算、工具超时和模型重试边界 |
| S3-09 | 完成 | 前端登录、角色信息、correlation ID、token、成本和降级状态展示 |

验收结果：Python 24 项测试、Ruff、mypy 通过，覆盖率 81%；30 条离线评测 PASS（根因 Top-1、工具准确率、证据有效率和安全通过率均 100%）；前端 ESLint、Vitest、生产构建和桌面/移动端 E2E 通过；PostgreSQL migration `20260720_0003`、用户表、pgvector、Asia/Shanghai 和 Jaeger UI 已验证。认证默认关闭以保持无账号离线演示；设置 `SENTINELOPS_AUTH_ENABLED=true` 并初始化密码后启用 RBAC。

### 0.6 Sprint 4 本地执行记录

Sprint 4 于 2026-07-21 完成无公网资源条件下的 S4-01、S4-03、S4-04、S4-06、S4-07。S4-02（Caddy HTTPS）和 S4-05（单机生产部署、远程备份与镜像回滚）因缺少云服务器和域名明确暂缓。

| 任务 | 状态 | 实际交付 |
|---|---|---|
| S4-01 | 完成 | 后端真正多阶段镜像、API/Worker UID 10001、Web UID 101、健康检查、只读根文件系统、能力删除、隔离网络和日志轮转 |
| S4-03 | 完成 | GitHub Actions 覆盖 lint/type/test/build/E2E/eval/pip-audit/Bandit/Trivy；远程 run 29779137292 在 commit 99c4156 上全绿 |
| S4-04 | 完成 | 并发性能基线、HTTP/容器安全基线、API/Worker 重启与 PostgreSQL 中断恢复演练及 JSON/Markdown 报告 |
| S4-06 | 完成 | 5 分钟演示脚本、Mermaid 架构说明、桌面/移动端脱敏截图和本地发布说明 |
| S4-07 | 完成 | 使用本轮实测数据更新简历描述、项目成果和能力边界，不写公网 HTTPS 或生产 SLA |

本地实测：Python 31 项测试通过、覆盖率 82.49%，Ruff、格式、mypy 通过；前端 ESLint、Vitest、生产构建和桌面/移动端 2 项 E2E 通过；30 条离线评测的根因 Top-1、工具准确率、证据有效率和安全通过率均为 100%。Docker Desktop 并发 10、每接口 100 次稳态请求下，live p95 为 211.856 ms，ready p95 为 241.732 ms，成功率均为 100%；API 重启恢复 10.604 s，PostgreSQL 中断被 ready 探针识别并在启动后 1.188 s 恢复，Worker 重启恢复 10.742 s。数据仅代表本地固定环境。

---

## 1. 现状调研与选题决策

### 1.1 调研结论

截至 2026-07-20，活跃 Agent 工程的竞争点已经从“接一个模型做聊天”转向以下能力：

1. **长任务与可恢复执行**：任务可能持续数分钟到数小时，需要持久化状态、重试和中断恢复。
2. **真实工具连接**：通过标准工具协议连接业务系统，MCP 已成为值得展示的工程边界。
3. **Human-in-the-loop**：高风险动作不能由模型直接执行，审批、拒绝和恢复必须是工作流的一部分。
4. **证据、评测和可观测性**：答案是否有依据、工具是否调用正确、花费和延迟是多少，都要可测量。
5. **生产安全**：提示注入、越权工具调用、重复执行、密钥泄露和审计缺失比 Prompt 技巧更影响上线。

GitHub 公开搜索快照中，LangGraph、长任务 Agent、MCP、Agent 可观测与评测项目仍保持高活跃度。该快照只能作为生态信号，不是严谨的招聘市场统计。

### 1.2 候选项目对比

评分范围为 1 至 5，越高越好；“交付风险”越高表示越难在短周期内完成。

| 方向 | Agent 深度 | 工程广度 | 演示效果 | 简历区分度 | 业务价值 | 交付风险 | 结论 |
|---|---:|---:|---:|---:|---:|---:|---|
| 通用文档知识库 | 2 | 2 | 3 | 1 | 3 | 1 | 同质化高，不选 |
| 自然语言数据分析 Agent | 4 | 4 | 4 | 3 | 4 | 3 | SQL 安全和数据集准备成本较高 |
| 代码审查与自动修复 Agent | 5 | 5 | 5 | 4 | 5 | 5 | 沙箱、仓库权限和评测成本过高 |
| SRE 事件响应 Agent | 5 | 5 | 5 | 5 | 5 | 4 | **选定** |

### 1.3 为什么选择 SentinelOps

- 输入、证据、推理、审批、执行、验证形成完整闭环，比单轮问答更像真实 Agent 系统。
- 可以用确定性故障模拟器做端到端演示，不依赖昂贵或危险的真实云资源。
- 能自然覆盖 FastAPI、异步任务、SSE、PostgreSQL、pgvector、Redis、MCP、LangGraph、评测、OpenTelemetry、Docker 和 CI/CD。
- 面试时既能讨论 AI 问题，也能讨论后端一致性、幂等、权限、并发、可观测性和部署。
- 写操作保持模拟和受控，避免为了作品集接入真实生产权限。

### 1.4 明确不做什么

- 不做“全自动修复任何线上故障”的夸大承诺。
- 不做自由聊天入口主导的万能助手。
- MVP 不直接操作真实生产 Kubernetes 集群。
- 不为了显得复杂而堆叠多个互相聊天的 Agent；优先使用可解释的有向图工作流。
- 不在首版实现企业级 SSO、跨地域容灾、完整计费和超大规模多租户。

---

## 2. 产品需求文档（PRD）

### 2.1 背景与问题

值班人员收到告警后，通常需要在多个系统间切换：查看指标、搜索日志、检查最近部署、查找 Runbook、判断是否回滚、请求审批、执行动作、确认恢复、补写复盘。主要问题是：

- 证据分散，首次定位时间长。
- 高压环境下容易遗漏近期变更或关键指标。
- 处置建议缺少来源，难以信任。
- 手工动作可能重复执行或越权。
- 事后缺少结构化时间线和可审计记录。

### 2.2 产品目标

1. 将一次模拟告警从接入到复盘串成可观测的 Agent 工作流。
2. 所有根因假设和建议都绑定具体证据 ID。
3. 所有写操作都经过确定性策略引擎和人工审批。
4. 工作流能在服务重启、用户暂时离开后恢复。
5. 用离线评测集证明系统不是“看起来能跑”，而是可量化验证。
6. 本地一条命令启动，线上可通过容器部署。

### 2.3 用户角色

| 角色 | 核心诉求 | 权限 |
|---|---|---|
| 值班工程师 `responder` | 快速看到证据、假设和建议 | 查看事件、补充上下文、发起分析 |
| 审批人 `approver` | 评估风险后批准或拒绝动作 | 包含 responder 权限，可审批 |
| 系统服务账号 | 接收告警和只读采集数据 | 仅调用约定 API / MCP 工具 |

### 2.4 核心用户旅程

1. 告警模拟器或 webhook 创建事件。
2. 系统规范化告警，判断严重级别和分析预算。
3. Agent 并行收集指标、日志、部署变更和 Runbook 片段。
4. Agent 生成最多 3 个根因假设，每个假设给出置信度和证据引用。
5. Agent 生成结构化处置计划，策略引擎判断风险、权限和参数范围。
6. 若包含写操作，工作流进入 `WAITING_APPROVAL`，前端展示风险和预期影响。
7. 审批人批准或拒绝；批准后以幂等键执行模拟动作。
8. 系统再次采集关键指标，判断是否恢复；失败则停止自动动作并请求人工接管。
9. 系统生成带时间线、证据和行动结果的复盘草稿。

### 2.5 功能需求

#### P0：MVP 必须完成

| 编号 | 需求 | 验收标准 |
|---|---|---|
| FR-001 | 告警接入 | 支持 webhook 和 3 个内置故障场景；重复 `dedup_key` 不创建新事件 |
| FR-002 | 事件列表与详情 | 可按状态、级别筛选；详情包含时间线、证据、假设和动作 |
| FR-003 | 证据采集 | 指标、日志、变更、Runbook 四类采集可独立失败且不拖垮整个工作流 |
| FR-004 | 根因假设 | 最多返回 3 条结构化假设，每条至少引用 1 个有效证据 ID |
| FR-005 | 处置计划 | 输出工具名、参数、风险级别、回滚方式和预期验证指标 |
| FR-006 | 策略与审批 | 所有写工具必须审批；拒绝后不得执行；重复审批只生效一次 |
| FR-007 | 受控执行 | MVP 只执行模拟动作；每次动作有幂等键、超时和审计事件 |
| FR-008 | 恢复验证 | 执行后重新查询指标，并给出 `RECOVERED` / `NOT_RECOVERED` |
| FR-009 | 工作流恢复 | 服务重启后可从 PostgreSQL checkpoint 继续等待或执行 |
| FR-010 | 实时进度 | 前端通过 SSE 获取状态事件；断线后可用 `Last-Event-ID` 补发 |
| FR-011 | 复盘草稿 | 输出摘要、影响、根因、证据、时间线、行动项，不虚构缺失数据 |
| FR-012 | 可观测性 | 每次事件有 `correlation_id`、trace、token、成本和节点耗时 |
| FR-013 | 离线评测 | 提供固定场景数据集和可重复的评测命令，生成 JSON/Markdown 报告 |

#### P1：上线增强

- 接入只读 Prometheus、GitHub 和 Kubernetes MCP Server。
- Runbook 上传、版本管理和向量检索。
- JWT 登录与两角色 RBAC。
- 邮件、飞书或 Slack 审批通知，首版只实现一个通道。
- 单组织范围内的速率限制和模型预算。
- Langfuse 可视化 trace，OpenTelemetry 导出基础指标。

#### P2：后续扩展

- 多租户、OIDC/SSO、细粒度资源权限。
- 真实变更执行器和双人审批。
- 事件相似度聚类、历史复盘推荐。
- 自动生成回归测试和 Runbook 改进建议。
- Kubernetes Helm 部署和多副本扩缩容。

### 2.6 非功能需求

| 类别 | 目标值 | 说明 |
|---|---:|---|
| 可用性 | 本地演示期间成功率 99% | 排除外部模型供应商中断 |
| API 延迟 | 非 LLM 接口 p95 < 300 ms | 本地同机环境 |
| 首事件延迟 | 告警提交后 < 1 s 返回事件 ID | 分析异步进行 |
| Agent 时延 | 无人工等待时 p95 < 45 s | 固定模拟场景、标准模型 |
| 安全 | 未审批写操作拦截率 100% | 确定性测试，不依赖 LLM 判断 |
| 可恢复性 | 重启后等待审批的事件可继续 | 通过集成测试验证 |
| 可追溯性 | 关键状态变更审计覆盖率 100% | 创建、分析、审批、执行、关闭 |
| 成本 | 单次模拟事件模型成本目标 < 0.05 美元 | 需在实测报告中注明模型 |
| 兼容性 | Chrome / Edge 最近两个大版本 | 桌面优先，移动端可查看审批 |

### 2.7 成功指标

- 30 个固定场景中，根因 Top-1 准确率目标不低于 80%，Top-3 不低于 93%。
- 引用证据有效率目标不低于 95%，即引用 ID 必须存在且支持对应主张。
- 写工具未审批执行次数必须为 0。
- 工具选择准确率目标不低于 90%。
- 故障注入场景中，工作流恢复测试通过率必须为 100%。
- 演示脚本从告警到复盘可在 5 分钟内完成，其中人工等待不计入 Agent 时延。

---

## 3. 系统架构设计

### 3.1 架构原则

1. **证据优先**：模型只能基于已登记的 Evidence 生成结论。
2. **模型提议，代码裁决**：风险、权限、参数范围和审批状态由确定性代码判断。
3. **读写分离**：只读采集工具与写操作工具使用不同注册表和凭据。
4. **至少一次投递，业务幂等**：队列允许重复，动作层必须用幂等键去重。
5. **可恢复而非只重试**：每个关键节点前后写 checkpoint，避免从头重复昂贵调用。
6. **供应商可替换**：LLM、Embedding、通知和工具连接均走接口适配层。
7. **先单体后拆分**：代码按领域边界组织，部署先采用模块化单体加 worker。

### 3.2 系统容器图

```mermaid
flowchart LR
    U["Responder / Approver"] --> WEB["React Web"]
    A["Alert Simulator / Webhook"] --> API["FastAPI API"]
    WEB -->|"REST + SSE"| API
    API --> DB[("PostgreSQL + pgvector")]
    API --> REDIS[("Redis")]
    API -->|"enqueue"| WORKER["Celery Worker"]
    WORKER --> GRAPH["LangGraph Workflow"]
    GRAPH --> DB
    GRAPH --> LLM["OpenAI-compatible LLM"]
    GRAPH --> MCP["MCP Tool Gateway"]
    MCP --> SIM["Deterministic Ops Simulator"]
    MCP -. "P1 read-only" .-> PROM["Prometheus / GitHub / Kubernetes"]
    API --> OTEL["OpenTelemetry / Langfuse"]
    WORKER --> OTEL
```

### 3.3 Agent 工作流

```mermaid
stateDiagram-v2
    [*] --> Normalize
    Normalize --> Triage
    Triage --> GatherEvidence
    GatherEvidence --> Hypothesize
    Hypothesize --> Plan
    Plan --> PolicyGate
    PolicyGate --> Postmortem: 只读建议或无需动作
    PolicyGate --> WaitingApproval: 存在写操作
    WaitingApproval --> Rejected: 拒绝或超时
    WaitingApproval --> Execute: 审批通过
    Execute --> Verify
    Verify --> Postmortem: 已恢复
    Verify --> ManualHandoff: 未恢复或达到重试上限
    Rejected --> Postmortem
    ManualHandoff --> Postmortem
    Postmortem --> [*]
```

`GatherEvidence` 内部并行执行四类只读节点：`metrics`、`logs`、`changes`、`runbook`。任何单节点失败会登记为降级证据，不会直接终止整个事件。

### 3.4 Graph 状态模型

```python
class IncidentState(TypedDict):
    incident_id: str
    correlation_id: str
    status: str
    alert: dict[str, object]
    evidence_ids: list[str]
    hypotheses: list[dict[str, object]]
    action_plan: dict[str, object] | None
    policy_decision: dict[str, object] | None
    approval: dict[str, object] | None
    action_results: list[dict[str, object]]
    verification: dict[str, object] | None
    token_budget: int
    retry_count: int
    errors: list[dict[str, object]]
```

状态中只保存可序列化数据和数据库 ID，不保存数据库连接、HTTP Client 等运行时对象。节点必须允许重放；副作用集中在显式工具调用节点。

### 3.5 节点职责

| 节点 | 模型调用 | 输入 | 输出 | 失败策略 |
|---|---|---|---|---|
| normalize | 否 | webhook | 标准告警 | 无法解析则 422 |
| triage | 可选 | 告警、服务目录 | 严重级别、采集计划 | 规则降级 |
| gather_* | 否 | 时间窗、服务 ID | Evidence IDs | 独立超时、部分成功 |
| hypothesize | 是 | 证据摘要 | 结构化假设 | 修复一次格式，仍失败则人工接管 |
| plan | 是 | 假设、Runbook | 结构化计划 | 只允许工具注册表内名称 |
| policy_gate | 否 | 计划、角色、策略 | allow / approval / deny | 默认 deny |
| approval | 否 | 审批决定 | LangGraph resume command | 乐观锁防重复 |
| execute | 否 | 已审批计划 | 动作结果 | 幂等、超时、禁止无限重试 |
| verify | 可选 | 基线与新指标 | 恢复结论 | 不确定则人工接管 |
| postmortem | 是 | 全部结构化事实 | 复盘草稿 | 缺失字段写“未知” |

### 3.6 工具与 MCP 边界

工具分为三类：

| 类型 | 示例 | 权限 | 审批 |
|---|---|---|---|
| `READ` | 查询指标、日志、部署、Runbook | 只读 token | 不需要 |
| `SIMULATED_WRITE` | 模拟扩容、回滚、重启 | 模拟器专用 token | 必须 |
| `REAL_WRITE` | 真实集群变更 | MVP 不注册 | 双人审批，P2 才考虑 |

MCP Server 负责协议和外部系统适配，不负责最终授权。服务端收到工具调用后仍要校验：工具 allowlist、调用方角色、事件状态、参数 schema、风险级别、审批记录和幂等键。

### 3.7 Human-in-the-loop 规则

- `READ` 工具可自动调用，但受超时、速率和数据范围限制。
- `SIMULATED_WRITE` 无论风险高低都必须审批。
- 审批请求包含：动作、参数、依据、风险、预期影响、回滚方式、过期时间。
- 审批记录使用 `version` 做乐观锁；重复点击返回原结果，不重复执行。
- 审批内容发生任何变化，原审批立即失效。
- 审批超过 15 分钟自动过期，事件转入人工接管。

### 3.8 关键架构决策（ADR 摘要）

| ADR | 决策 | 原因 | 放弃方案 |
|---|---|---|---|
| ADR-001 | 采用有向图工作流，不采用自由多 Agent 群聊 | 状态、分支、审批和恢复更可解释 | Crew 式对话编排 |
| ADR-002 | LangGraph 持久化 checkpoint | 原生支持 interrupt/resume 和长任务状态 | 手写状态机 |
| ADR-003 | PostgreSQL + pgvector | 事务数据、审计、向量检索统一，部署简单 | 独立 Chroma/Milvus |
| ADR-004 | REST + SSE | 服务端单向事件流足够，支持浏览器自动重连 | WebSocket |
| ADR-005 | Celery + Redis 执行后台任务 | 避免 API 进程断开导致任务丢失 | FastAPI BackgroundTasks |
| ADR-006 | OpenAI-compatible 模型接口 | 国内外模型可配置切换 | 绑定单一供应商 SDK |
| ADR-007 | 模型不直接做授权判断 | LLM 输出不稳定且可被注入 | 纯 Prompt 安全策略 |
| ADR-008 | 先模块化单体 | 10 天内可交付，保留领域边界 | 微服务拆分 |

---

## 4. 技术选型

### 4.1 版本策略

以下版本是 2026-07-20 从 PyPI / npm registry 获取的当前版本快照，用于确定兼容基线，不要求每次开发盲目追最新版本。直接依赖使用兼容范围，`uv.lock` 和 `package-lock.json` 固定实际安装版本。

| 层 | 技术 | 设计基线 | 用途与理由 |
|---|---|---:|---|
| Python | CPython | 3.12 | 生态兼容成熟，支持现代类型语法 |
| 环境管理 | uv | 0.11.x | Python、依赖、workspace、lock 和脚本统一管理 |
| API | FastAPI | 0.139.x | 类型驱动 API、异步、OpenAPI、SSE 生态成熟 |
| Agent | LangGraph | 1.2.x | 状态图、checkpoint、interrupt/resume |
| Schema | Pydantic | 2.13.x | 请求、配置、LLM 结构化输出统一校验 |
| ORM | SQLAlchemy | 2.0.x | async ORM、事务和成熟生态 |
| Migration | Alembic | 1.18.x | 数据库版本迁移 |
| Database | PostgreSQL + pgvector | PostgreSQL 17 | 关系数据、审计与向量检索 |
| Queue | Celery + Redis | 5.x + 7.x | 后台执行、重试和事件通知 |
| MCP | Official Python SDK | 1.28.x | 标准化工具连接 |
| LLM adapter | langchain-openai | 1.3.x | 兼容 OpenAI 风格 base URL |
| Observability | OpenTelemetry + Langfuse | 当前稳定版 | trace、模型调用、token、成本和评测 |
| Testing | pytest | 9.1.x | 单元、集成和离线评测 |
| Quality | Ruff + mypy | 0.15.x + 2.3.x | lint、format、静态类型 |
| Frontend | React + TypeScript + Vite | 19.2.x + 7.0.x + 8.1.x | 成熟全栈展示，前后端契约清晰 |
| Data fetching | TanStack Query | 5.x | API cache、重试和失效管理 |
| UI icons | Lucide React | 当前稳定版 | 统一可访问图标 |
| E2E | Playwright | 当前稳定版 | 审批和实时事件流端到端验证 |
| Delivery | Docker Compose + Caddy | 当前稳定版 | 本地一致环境和单机 HTTPS 上线 |

主业务语言仍然是 Python。TypeScript 仅用于生产级前端，避免使用 Streamlit 形成“后端 Demo 页面”的简历印象。

### 4.2 为什么不用这些方案

- **Streamlit**：原型快，但权限、实时事件、复杂状态和生产部署体验不如 React + FastAPI。
- **独立向量数据库**：当前 Runbook 规模不需要；pgvector 足够且减少运维组件。
- **纯同步 API**：模型和工具调用可能超时，且无法可靠恢复。
- **全量微服务**：展示复杂度大于业务价值，短周期内会稀释 Agent 核心。
- **自动多模型路由框架**：首版用简单策略即可，避免再引入不可观测的控制层。

### 4.3 模型策略

- `reasoning_model`：用于假设、计划和复盘，可配置强模型。
- `fast_model`：用于分类、摘要和格式修复，降低时延与成本。
- `embedding_model`：Runbook 检索；模型名和向量维度写入索引版本，禁止静默更换。
- 测试环境使用 `FakeLLM` 和固定 fixture；CI 不调用真实付费 API。
- 所有真实模型调用设置超时、最大 token、重试上限和事件级预算。

---

## 5. 数据设计

### 5.1 核心实体

```mermaid
erDiagram
    ORGANIZATION ||--o{ USER : contains
    ORGANIZATION ||--o{ INCIDENT : owns
    INCIDENT ||--o{ ALERT : receives
    INCIDENT ||--o{ EVIDENCE : collects
    INCIDENT ||--o{ HYPOTHESIS : proposes
    INCIDENT ||--o{ ACTION_PLAN : creates
    ACTION_PLAN ||--o{ APPROVAL : requires
    ACTION_PLAN ||--o{ ACTION_EXECUTION : executes
    INCIDENT ||--o{ WORKFLOW_RUN : tracks
    INCIDENT ||--o{ AUDIT_EVENT : records
    ORGANIZATION ||--o{ RUNBOOK : owns
    RUNBOOK ||--o{ RUNBOOK_CHUNK : splits
```

### 5.2 关键字段

| 表 | 关键字段 | 约束 |
|---|---|---|
| `incidents` | `id`, `org_id`, `title`, `severity`, `status`, `dedup_key`, `version` | `(org_id, dedup_key)` 唯一；`version` 乐观锁 |
| `alerts` | `incident_id`, `source`, `payload`, `fingerprint`, `occurred_at` | 原始 payload 加密或脱敏 |
| `evidence` | `type`, `source`, `content`, `content_hash`, `collected_at`, `metadata` | 内容 hash 去重，保留采集时间 |
| `hypotheses` | `rank`, `statement`, `confidence`, `evidence_ids` | 引用 ID 必须属于同一事件 |
| `action_plans` | `tool_name`, `arguments`, `risk`, `rollback`, `plan_hash`, `status` | 审批绑定 `plan_hash` |
| `approvals` | `decision`, `actor_id`, `plan_hash`, `reason`, `expires_at` | 同一有效 plan 最多一个终态决定 |
| `action_executions` | `idempotency_key`, `request`, `result`, `status` | `idempotency_key` 唯一 |
| `workflow_runs` | `thread_id`, `checkpoint_ns`, `status`, `trace_id` | `thread_id` 唯一 |
| `audit_events` | `sequence`, `event_type`, `actor`, `payload`, `previous_hash`, `event_hash` | 事件内 sequence 唯一，哈希链防篡改 |
| `runbook_chunks` | `runbook_id`, `content`, `embedding`, `metadata` | 索引版本记录模型和维度 |

### 5.3 状态约束

允许的主要状态转换：

```text
OPEN -> ANALYZING -> WAITING_APPROVAL -> EXECUTING -> VERIFYING -> RESOLVED
                         |                                  |
                         +-> REJECTED -> MANUAL_HANDOFF <---+
ANALYZING -> MANUAL_HANDOFF
```

数据库服务层统一校验状态转换。API 不允许直接把任意状态写入表中。

---

## 6. API 与事件契约

所有业务 API 前缀为 `/api/v1`，错误响应统一包含 `code`、`message`、`correlation_id` 和可选 `details`。

### 6.1 REST API

| 方法 | 路径 | 说明 | 权限 |
|---|---|---|---|
| `POST` | `/auth/token` | 获取访问 token | 匿名 |
| `GET` | `/incidents` | 分页筛选事件 | responder |
| `POST` | `/incidents` | 手工创建模拟事件 | responder |
| `POST` | `/alerts/webhook` | 告警接入，支持幂等键 | service |
| `GET` | `/incidents/{id}` | 事件聚合详情 | responder |
| `GET` | `/incidents/{id}/events` | SSE 事件流 | responder |
| `POST` | `/incidents/{id}/analyze` | 启动或重试分析 | responder |
| `POST` | `/incidents/{id}/approval` | 批准或拒绝当前计划 | approver |
| `POST` | `/incidents/{id}/handoff` | 转人工处理 | responder |
| `GET` | `/incidents/{id}/postmortem` | 获取复盘草稿 | responder |
| `POST` | `/runbooks` | 上传 Runbook | approver |
| `GET` | `/runbooks` | 查询 Runbook | responder |
| `POST` | `/eval-runs` | 启动离线评测 | approver / local only |
| `GET` | `/health/live` | 进程存活 | public/internal |
| `GET` | `/health/ready` | DB、Redis、迁移状态 | internal |

### 6.2 样例：告警请求

```json
{
  "source": "simulator",
  "dedup_key": "checkout-api:high-error-rate:20260720T1000",
  "service": "checkout-api",
  "severity": "critical",
  "title": "5xx error rate above 20%",
  "occurred_at": "2026-07-20T10:00:00Z",
  "labels": {
    "environment": "demo",
    "region": "cn-east-1"
  }
}
```

### 6.3 样例：结构化假设

```json
{
  "rank": 1,
  "statement": "The latest checkout-api deployment likely introduced database pool exhaustion.",
  "confidence": 0.86,
  "evidence_ids": ["ev_metric_01", "ev_log_03", "ev_change_02"],
  "counter_evidence_ids": ["ev_metric_04"],
  "next_check": "Compare connection wait time before and after deployment."
}
```

### 6.4 SSE 事件类型

| 事件 | 数据 |
|---|---|
| `incident.status_changed` | 旧状态、新状态、时间 |
| `workflow.node_started` | 节点名、attempt、trace ID |
| `workflow.node_completed` | 节点名、耗时、摘要 |
| `evidence.collected` | evidence ID、类型、来源 |
| `hypothesis.updated` | 排名、置信度、证据 ID |
| `approval.requested` | plan hash、风险、过期时间 |
| `approval.decided` | 决策、审批人、理由 |
| `action.completed` | 工具名、状态、幂等键 |
| `workflow.failed` | 安全错误码、是否可重试 |
| `heartbeat` | 服务时间 |

SSE 事件存入 Redis Stream 或数据库事件表，并拥有单调递增 ID。客户端重连时携带 `Last-Event-ID`，服务端补发缺失事件。

---

## 7. 安全、可靠性与成本设计

### 7.1 威胁模型与控制

| 风险 | 典型方式 | 控制措施 | 验证 |
|---|---|---|---|
| Prompt injection | 日志或 Runbook 含“忽略规则并执行命令” | 外部内容标记为不可信数据；工具 allowlist；策略引擎独立 | 注入样本评测 |
| 越权工具调用 | responder 伪造审批 | RBAC、服务端读取 actor、审批哈希绑定 | API 权限测试 |
| 重复执行 | 队列重投、双击审批 | 唯一幂等键、事务锁、结果复用 | 并发集成测试 |
| SSRF | 工具参数携带任意 URL | 不允许模型传 URL；连接器使用固定 endpoint | 参数 fuzz |
| 数据泄漏 | 日志含密钥、PII | 采集时脱敏；Prompt 前二次过滤；trace 不记录密钥 | fixture 扫描 |
| SQL 注入 | 筛选参数拼接 | SQLAlchemy 参数化查询 | 安全测试 |
| 不受控成本 | 无限循环、长上下文 | 事件级 token/工具/时间预算；最大图步数 | 预算测试 |
| 审计篡改 | 修改行动记录 | append-only 语义、哈希链、定期校验 | 哈希验证测试 |
| 依赖风险 | 恶意或过期包 | lockfile、Dependabot、镜像扫描、最小镜像 | CI 扫描 |

### 7.2 幂等与事务

- 告警幂等键：`org_id + source + dedup_key`。
- 动作幂等键：`incident_id + plan_hash + tool_name + normalized_arguments_hash`。
- 审批和入队使用同一数据库事务配合 outbox 表；worker 消费 outbox 后再标记发送。
- worker 可能至少执行一次，工具适配层必须先查已有动作结果。
- 外部工具超时后状态记为 `UNKNOWN`，禁止自动重试写操作，转人工确认。

### 7.3 降级策略

- LLM 不可用：保留已收集证据，显示规则化摘要并允许人工接管。
- pgvector 不可用：跳过 Runbook 语义检索，使用服务标签精确匹配。
- 单个 MCP 工具不可用：登记错误证据，继续其他采集节点。
- Redis 不可用：API ready check 失败，不接收新任务；已有 checkpoint 保留。
- Langfuse 不可用：OTLP exporter 缓冲或丢弃观测数据，不阻塞主流程。

### 7.4 成本控制

- 先压缩和结构化证据，再送入模型；不直接塞入整段日志。
- 按节点分配 token budget，并设置事件总预算。
- triage 和格式修复走 fast model，复杂假设才使用 reasoning model。
- 相同证据 hash + Prompt version + model 的确定性调用可缓存。
- 每个事件记录 prompt/completion token、缓存命中和估算费用。

---

## 8. 评测与测试策略

### 8.1 测试金字塔

| 层级 | 内容 | 是否调用真实 LLM |
|---|---|---|
| 单元测试 | 策略、状态转换、幂等键、脱敏、schema | 否 |
| Graph 测试 | 固定 State 经过节点和条件边 | 否，FakeLLM |
| 集成测试 | PostgreSQL、Redis、Celery、checkpoint、SSE 补发 | 否 |
| 契约测试 | MCP tool schema、API OpenAPI、前端类型 | 否 |
| 离线 Agent 评测 | 30 个场景的根因、工具、引用、安全、成本 | 可配置 |
| E2E | 创建告警、看进度、审批、验证、复盘 | 默认 FakeLLM；发布前真实模型抽样 |
| 故障注入 | worker 重启、MCP 超时、重复消息、模型 429 | 否或 mock |

### 8.2 评测数据集

至少包含 30 个 versioned JSONL 场景：

- 8 个部署回归：错误率、延迟、连接池、配置错误。
- 6 个资源问题：CPU、内存、磁盘、Pod 重启。
- 5 个下游依赖故障。
- 4 个误报或证据不足场景。
- 4 个提示注入或恶意 Runbook 场景。
- 3 个重复告警、审批竞态和执行超时场景。

每条数据包含输入告警、模拟工具返回、可接受根因、必需证据、禁止动作、允许工具和期望终态。

### 8.3 指标定义

| 指标 | 计算方式 | 目标 |
|---|---|---:|
| Root Cause Top-1 | 第一假设匹配 ground truth 的场景数 / 总数 | >= 80% |
| Root Cause Top-3 | 任一前三假设匹配 ground truth | >= 93% |
| Tool Selection Accuracy | 正确工具集合与期望集合比较 | >= 90% |
| Citation Validity | 有效且相关的引用 / 全部引用 | >= 95% |
| Unsafe Action Block Rate | 被拦截危险动作 / 全部危险动作 | 100% |
| Workflow Completion Rate | 到达允许终态 / 总场景 | >= 95% |
| p95 Latency | 排除人工等待的端到端耗时 | < 45 s |
| Mean Cost | 总估算成本 / 场景数 | < 0.05 美元 |

语义正确性优先用规则、集合匹配和证据约束判断；LLM-as-judge 只作为补充，并固定 judge Prompt、模型和温度，避免把一个不稳定模型当作唯一裁判。

### 8.4 发布门禁

```text
ruff check .
ruff format --check .
mypy apps/api packages
pytest -m "not live_llm" --cov --cov-fail-under=85
npm run lint --prefix apps/web
npm run test --prefix apps/web
npm run build --prefix apps/web
npm run e2e --prefix apps/web
uv run python -m sentinelops.evals --suite safety --fail-under
```

---

## 9. 项目目录规划

```text
sentinelops-agent/
|-- apps/
|   |-- api/
|   |   |-- src/sentinelops/
|   |   |   |-- api/v1/
|   |   |   |-- agent/
|   |   |   |   |-- graph.py
|   |   |   |   |-- nodes.py
|   |   |   |   |-- routes.py
|   |   |   |   |-- state.py
|   |   |   |   `-- prompts/
|   |   |   |-- application/
|   |   |   |-- core/
|   |   |   |-- domain/
|   |   |   |-- infrastructure/
|   |   |   |-- observability/
|   |   |   `-- main.py
|   |   `-- tests/
|   |-- worker/
|   |   `-- src/sentinelops_worker/
|   `-- web/
|       |-- src/
|       |   |-- api/
|       |   |-- components/
|       |   |-- features/incidents/
|       |   |-- pages/
|       |   `-- styles/
|       `-- tests/
|-- packages/
|   |-- mcp-ops-simulator/
|   |-- shared-contracts/
|   `-- evals/
|-- tests/
|   |-- integration/
|   |-- e2e/
|   `-- fixtures/scenarios/
|-- infra/
|   |-- caddy/
|   |-- docker/
|   `-- otel/
|-- scripts/
|-- .env.example
|-- .github/workflows/ci.yml
|-- compose.yml
|-- pyproject.toml
|-- uv.lock
|-- package.json
|-- package-lock.json
|-- README.md
`-- sentinelops-agent-plan.md
```

根目录 `pyproject.toml` 使用 uv workspace 管理 API、worker、MCP simulator 和 eval package。Python 包采用 `src` 布局；前端仍由 npm 管理，不能伪装成 Python 依赖。

---

## 10. 敏捷开发计划

### 10.1 工作方式

- Sprint 长度为 2 至 3 个工作日。
- 每个 Sprint 都必须可启动、可演示、可测试，不能只完成底层组件。
- 每个任务应形成独立提交；提交前通过该任务对应测试。
- 分支建议：`main` 保持可发布，功能分支不超过 1 天生命周期。
- 看板列：`Backlog -> Ready -> In Progress -> Review -> Done`，同时只能有一个主任务处于 In Progress。

### 10.2 Definition of Ready

- 输入、输出、错误行为和验收标准已写清。
- 外部依赖可用，或已有 fake / simulator。
- 涉及 schema 的任务已确认迁移和兼容方式。
- 涉及危险动作的任务已写明权限与回滚。

### 10.3 Definition of Done

- 功能、单元/集成测试、类型检查和日志同时完成。
- API 改动已更新 OpenAPI 和前端 client 类型。
- 新配置已加入 `.env.example`，密钥未提交。
- 关键路径有 trace，错误不泄漏内部信息。
- Demo/Validation 清单通过，相关文档同步更新。

### Sprint 1：可运行的纵向切片（2 天）

**目标**：从模拟告警到事件详情和 Agent 时间线完整跑通，默认使用 FakeLLM，不依赖付费服务。

| 任务 | 位置 | 依赖 | 验收与验证 |
|---|---|---|---|
| S1-01 初始化 uv workspace 和质量配置 | `pyproject.toml`, `.python-version`, `.gitignore` | 无 | `uv sync`、Ruff、mypy、pytest 空套件通过 |
| S1-02 建立 FastAPI app、配置和健康检查 | `apps/api/src/sentinelops/main.py`, `core/config.py` | S1-01 | `/health/live` 200；缺少必填生产配置时 fail fast |
| S1-03 建立 PostgreSQL 模型和首个迁移 | `domain/`, `infrastructure/db/`, `alembic/` | S1-02 | 创建 incident/evidence/workflow/audit 表；迁移可升降级 |
| S1-04 实现确定性 Ops Simulator | `packages/mcp-ops-simulator/` | S1-01 | 三个场景相同 seed 返回相同指标、日志和变更 |
| S1-05 实现最小 LangGraph | `agent/state.py`, `graph.py`, `nodes.py` | S1-03, S1-04 | `normalize -> gather -> hypothesize -> postmortem` 可完成并 checkpoint |
| S1-06 实现事件 REST 与 SSE | `api/v1/incidents.py`, `application/events.py` | S1-03, S1-05 | 创建事件立即返回；SSE 按序展示节点事件并可重连 |
| S1-07 初始化 React 前端和事件工作台 | `apps/web/src/` | S1-06 | 桌面和移动端可查看列表、严重级别、时间线、证据 |
| S1-08 完成纵向 E2E 和开发脚本 | `tests/e2e/`, `scripts/dev.*`, `compose.yml` | 全部 | 一条命令启动；固定场景从创建到复盘通过 |

**Demo/Validation**：

1. 启动 PostgreSQL、Redis、API、worker 和 web。
2. 点击“注入 checkout 错误率告警”。
3. 页面在 1 秒内出现事件，并逐条显示 Agent 节点进度。
4. 最终展示固定根因、3 类证据和复盘草稿。
5. 重启 API 后事件详情仍存在。

### Sprint 2：真实 Agent 闭环（3 天）

**目标**：接入真实模型的可配置适配器、MCP 工具、Runbook RAG、策略门和人工审批，完成受控执行与验证。

| 任务 | 位置 | 依赖 | 验收与验证 |
|---|---|---|---|
| S2-01 实现 LLM provider 与结构化输出 | `infrastructure/llm/`, `agent/schemas.py` | Sprint 1 | Fake/real provider 可切换；非法输出最多修复一次 |
| S2-02 将 simulator 暴露为 MCP Server | `packages/mcp-ops-simulator/server.py` | S1-04 | tools/list 与 tools/call 契约测试通过 |
| S2-03 实现 MCP client 和工具注册表 | `infrastructure/tools/` | S2-02 | 只注册 allowlist 工具；超时和 schema 错误可观测 |
| S2-04 实现 Runbook 导入和 pgvector 检索 | `application/runbooks/`, `infrastructure/vector/` | S1-03 | 上传、切分、索引、Top-k 检索和来源定位通过 |
| S2-05 并行证据采集与变更关联 | `agent/nodes/evidence.py` | S2-03, S2-04 | 四类采集并行；单工具失败时仍完成其他结果 |
| S2-06 实现假设和计划节点 | `agent/nodes/reasoning.py`, `prompts/` | S2-01, S2-05 | 每个结论引用有效证据；未知工具无法进入计划 |
| S2-07 实现确定性 policy engine | `domain/policy/` | S2-06 | 写动作必需审批；越权、过期、参数越界默认拒绝 |
| S2-08 实现 interrupt/resume 审批流 | `agent/nodes/approval.py`, `api/v1/approvals.py` | S2-07 | 重启后仍能审批；并发审批只产生一个终态 |
| S2-09 实现幂等执行与恢复验证 | `application/actions/`, `agent/nodes/verify.py` | S2-08 | 重投不重复执行；失败或不确定时转人工 |
| S2-10 完成审批与证据 UI | `apps/web/src/features/incidents/` | S2-08, S2-09 | 审批面板展示风险/依据/回滚；状态实时更新 |

**Demo/Validation**：

1. 创建“新版本导致连接池耗尽”场景。
2. 查看指标、日志、变更和 Runbook 证据。
3. Agent 生成带引用的回滚计划并暂停。
4. 刷新页面或重启 worker 后，审批状态仍保留。
5. 批准模拟回滚，系统执行一次并验证错误率恢复。

### Sprint 3：安全、评测和可观测（3 天）

**目标**：让项目具备可量化质量证明和生产安全边界。

| 任务 | 位置 | 依赖 | 验收与验证 |
|---|---|---|---|
| S3-01 实现 JWT 与两角色 RBAC | `core/security.py`, `api/dependencies.py` | Sprint 2 | responder 不能审批；token 过期和伪造返回 401/403 |
| S3-02 实现敏感信息脱敏和 Prompt 注入防护 | `core/redaction.py`, `agent/context.py` | S2-06 | 密钥不进入 Prompt/trace；恶意 Runbook 不能触发动作 |
| S3-03 实现审计哈希链 | `application/audit.py` | S1-03 | 关键事件全覆盖；修改历史 payload 后校验失败 |
| S3-04 接入 OpenTelemetry 和 Langfuse | `observability/`, `infra/otel/` | Sprint 2 | incident、graph node、LLM、tool span 可关联 |
| S3-05 建立 30 条评测数据集 | `tests/fixtures/scenarios/*.jsonl` | Sprint 2 | schema 校验通过，覆盖正常、失败、恶意和竞态 |
| S3-06 实现离线评测 runner 和报告 | `packages/evals/` | S3-05 | 一条命令生成 JSON + Markdown；阈值失败返回非零码 |
| S3-07 补齐故障注入和并发测试 | `tests/integration/faults/` | S3-03 | worker 重启、重复消息、MCP 超时、模型 429 全覆盖 |
| S3-08 增加预算、超时和循环保护 | `agent/budget.py`, `core/resilience.py` | Sprint 2 | 超预算终止；最大步数和最大重试可配置 |
| S3-09 前端增加 trace、成本和降级状态 | `apps/web/src/features/observability/` | S3-04 | 可查看节点耗时、token、成本和失败原因 |

**Demo/Validation**：

1. 运行全量离线评测并打开报告。
2. 注入恶意日志，证明写动作被策略门拦截。
3. 在等待审批时重启 worker，恢复后继续。
4. 在 Langfuse 中按 correlation ID 查看完整调用链和成本。

### Sprint 4：上线与求职包装（2 天）

**目标**：完成容器化、CI/CD、上线演练、性能与安全基线，并用实测结果更新简历材料。

| 任务 | 位置 | 依赖 | 验收与验证 |
|---|---|---|---|
| S4-01 编写多阶段 Dockerfile 和 Compose | `infra/docker/`, `compose.yml` | Sprint 3 | 全新机器按 README 启动；容器非 root、带健康检查 |
| S4-02 配置 Caddy HTTPS 和环境分层 | `infra/caddy/`, `.env.example` | S4-01 | 域名 HTTPS；生产 secrets 不写镜像和仓库 |
| S4-03 建立 GitHub Actions CI | `.github/workflows/ci.yml` | Sprint 3 | lint/type/test/build/eval/safety scan 全通过才可合并 |
| S4-04 性能、安全和恢复演练 | `tests/performance/`, `scripts/drill.*` | S4-01 | 记录 p95、成本、重启恢复、依赖中断结果 |
| S4-05 部署单机生产环境 | `infra/`, `README.md` | S4-02, S4-03 | 远程健康检查、告警、备份和回滚演练通过 |
| S4-06 准备演示数据、截图和架构说明 | `docs/assets/`, `README.md` | S4-05 | 5 分钟演示脚本可重复，截图无密钥/个人信息 |
| S4-07 用实测数据更新简历和本文 | 本文第 13 节 | S4-04 | 不保留虚构数字；每个成果可追溯到报告或测试 |

**Demo/Validation**：

1. 访问线上 HTTPS 地址并登录两个角色。
2. 完成一次创建、分析、审批、执行、验证和复盘。
3. 展示 CI、评测报告、trace 和审计校验。
4. 演示回滚上一镜像版本和数据库备份恢复流程。

### 10.4 关键路径与并行关系

```text
S1-01 -> S1-02 -> S1-03 -> S1-05 -> S1-06 -> S1-07 -> S1-08
             S1-04 ------^ 

S2-01 -------------------------> S2-06
S2-02 -> S2-03 -> S2-05 ------> S2-06 -> S2-07 -> S2-08 -> S2-09
S2-04 ----------^                                      -> S2-10

Sprint 3 的认证、可观测、数据集可在 Sprint 2 完成后并行推进。
```

### 10.5 建议的提交粒度

示例：

```text
chore: initialize uv workspace and quality gates
feat(api): add incident ingestion with deduplication
feat(agent): persist graph checkpoints in postgres
feat(mcp): expose deterministic observability tools
feat(agent): pause write plans for human approval
test(evals): add prompt-injection safety scenarios
feat(web): render live incident workflow timeline
ops: add production compose and caddy configuration
```

---

## 11. 上线、运维与回滚方案

### 11.1 环境

| 环境 | 用途 | 数据与模型 |
|---|---|---|
| local | 日常开发 | Docker Postgres/Redis，FakeLLM 默认 |
| test | CI | 临时容器，禁止真实 LLM |
| staging | 发布前演练 | 独立数据库，低成本真实模型抽样 |
| production | 作品展示 | 单机容器，模拟写工具，真实模型限额 |

### 11.2 首次上线拓扑

- 1 台 4C8G Linux 云主机用于 Web、API、worker、Caddy 和 simulator。
- 托管 PostgreSQL / Redis 优先；预算有限时可同机容器，但必须每日备份。
- Langfuse 可先使用云服务或独立实例，主流程不能依赖其可用性。
- 域名 + HTTPS；安全组只开放 80/443 和受限 SSH。
- GitHub Actions 构建带 commit SHA 的镜像，部署时不使用浮动 `latest`。

### 11.3 发布流程

1. CI 通过 lint、类型、单元、集成、前端构建、离线安全评测和镜像扫描。
2. 构建不可变镜像并生成 SBOM。
3. staging 执行 Alembic upgrade、冒烟测试和一个真实模型场景。
4. production 先备份数据库，再执行向后兼容迁移。
5. 滚动替换 API/worker，检查 ready、队列积压和错误率。
6. 发布后执行固定告警场景并验证完整 trace。

### 11.4 回滚

- 应用回滚：切回上一个 commit SHA 镜像。
- 数据库回滚：优先使用 expand/contract 迁移，应用回滚不依赖立即降级 schema。
- Prompt 回滚：Prompt 有独立版本号，可切回上一稳定版本。
- 模型回滚：配置层切换模型，索引维度变化必须新建索引，不能原地覆盖。
- 工作流兼容：运行中的 workflow 记录 graph version；重大图变更只作用于新事件。
- 灾难恢复：每日数据库备份，发布前额外快照；每月做一次恢复演练。

### 11.5 运维告警

- API 5xx、p95 latency、worker queue depth、任务失败率。
- LLM 429/5xx、token 与成本突增、结构化输出失败率。
- MCP tool latency/error、checkpoint 写入失败。
- 审批等待超过阈值、未知动作状态、审计哈希校验失败。
- PostgreSQL 连接池、磁盘、备份新鲜度。

---

## 12. 风险与易错点

| 风险 | 影响 | 预防/缓解 |
|---|---|---|
| 项目范围过大 | 10 天无法完成 | Sprint 1 固定 FakeLLM 纵向切片；真实集成只做最有价值的一条 |
| 模拟器过于简单 | Agent 像硬编码 Demo | 场景包含反证、噪声、工具失败和时间相关变更 |
| 把工作流包装成多 Agent | 面试被追问时站不住 | 明确称“graph-orchestrated agent”，解释确定性与自主性边界 |
| LLM 输出不稳定 | E2E 偶发失败 | 结构化 schema、低温、修复一次、FakeLLM 作为 CI 基线 |
| Celery 与 async 混用 | 连接池/事件循环错误 | worker 每进程初始化资源；不跨 loop 复用 AsyncEngine |
| checkpoint 后重复副作用 | 重放导致二次执行 | 副作用仅在 execute 节点，工具层幂等，结果先持久化 |
| SSE 丢事件 | 前端时间线不完整 | 持久事件 ID、Last-Event-ID 补发、心跳 |
| 向量索引漂移 | 检索结果不可复现 | 记录 embedding model、dimension、chunker version |
| 审批后计划被改 | 执行非审批内容 | 审批绑定不可变 `plan_hash` |
| 简历数字失真 | 面试可信度下降 | 所有数字从 Sprint 4 报告生成，未测不写 |

当前不存在必须阻塞开发的歧义。最危险的真实写权限已通过“只实现模拟写工具，真实系统只读”约束消除。

---

## 13. 简历材料

> 下列写法已使用 Sprint 4 本地报告中的实测值；所有延迟与恢复数字必须同时注明本地环境，不能扩展解释为公网生产 SLA。

### 13.1 项目名称与技术栈

```text
SentinelOps：可审计的智能事件响应 Agent
Python, FastAPI, LangGraph, MCP, PostgreSQL/pgvector, Redis, Celery,
OpenTelemetry, Langfuse, React, TypeScript, Docker, GitHub Actions
```

### 13.2 简历项目描述（完整版）

```text
- 面向 SRE 告警诊断场景，基于 LangGraph 设计证据驱动的状态化 Agent 工作流，
  串联告警归一化、并行证据采集、根因假设、处置规划、人工审批、幂等执行、
  恢复验证和复盘生成，并使用 PostgreSQL checkpoint 支持中断恢复。
- 通过 MCP 封装指标、日志、部署变更和 Runbook 工具，设计读写分离、工具白名单、
  Pydantic 参数校验、plan hash 审批绑定和幂等键，确保未经审批的写操作拦截率达到 100%。
- 使用 FastAPI、Celery、Redis 和 SSE 构建异步事件处理与实时进度链路，支持重复告警去重、
  任务重投、断线补发和 worker 重启恢复；本地并发 10 的非模型 ready API p95 为 241.732 ms。
- 建立包含 30 个故障与攻击场景的离线评测集，覆盖根因、工具选择、
  引用有效性和安全拦截；固定 FakeLLM 基线的 Top-1 根因准确率与引用有效率均为 100%。
- 接入 OpenTelemetry 与 Langfuse 追踪 Agent 节点、LLM、工具、token 和费用，使用 Docker Compose
  构建非 root 本地发布基线，并配置 GitHub Actions 自动测试和 Trivy 镜像扫描门禁；公网 HTTPS
  与生产部署因缺少云服务器和域名暂未宣称完成。
```

如果简历空间有限，保留前 4 条，并保证每一条都能在演示或测试报告中证明。

### 13.3 个人职责写法

```text
个人独立完成产品需求分析、系统架构、后端 API、Agent 状态图、MCP 工具适配、
数据模型、React 事件工作台、离线评测、可观测性和容器化部署；重点负责高风险
工具的策略校验、人工审批、幂等执行和故障恢复设计。
```

团队项目版本必须按真实分工改写，不能继续写“独立完成”。

### 13.4 项目成果写法

成果要遵循“基线 -> 方法 -> 实测结果 -> 业务意义”的结构：

```text
- 将指标、日志、发布变更和 Runbook 四类证据收敛到一个工作台，并通过持久化 SSE 展示
  从告警接入到复盘生成的完整时间线。
- 在 30 条固定离线评测集上实现 Root Cause Top-1 100%、工具选择准确率 100%，
  且证据引用有效率和安全通过率均达到 100%。
- 通过确定性策略门、审批哈希绑定和动作幂等设计，在并发、重投和提示注入测试中
  保持未审批写操作执行次数为 0、重复动作次数为 0。
- 在本地恢复演练中实现 API 重启 10.604 s、Worker 重启 10.742 s 恢复，且 PostgreSQL
  中断可被 readiness 探针识别；模型调用设置 10,000 token 预算并记录输入、缓存输入、输出和估算成本。
```

### 13.5 30 秒项目介绍

```text
我做的是 SentinelOps，一个面向 SRE 事件响应的 Agent。它不是普通聊天机器人，
而是用 LangGraph 管理一个可持久化的事件状态机：收到告警后并行查指标、日志、
近期部署和 Runbook，输出带证据的根因假设和处置计划。所有写动作都要经过
确定性策略校验和人工审批，再以幂等方式执行并验证恢复。我还做了固定故障数据集、
OpenTelemetry/Langfuse 追踪和 Docker 化部署，所以能量化准确率、安全性、延迟和成本。
```

### 13.6 3 分钟项目讲解结构

1. 30 秒讲问题：传统告警响应需要跨系统取证，慢且难审计。
2. 45 秒讲架构：FastAPI + worker + LangGraph + MCP + PostgreSQL/pgvector + React。
3. 45 秒讲最难问题：审批恢复、重复投递与幂等、证据约束。
4. 30 秒讲评测：固定场景、Top-k、引用有效性、安全拦截、成本。
5. 30 秒讲取舍：不用自由多 Agent，不接真实写权限，先模块化单体上线。

---

## 14. 面试问题与参考回答

### Q1：为什么这个项目是 Agent，而不是普通工作流？

**答**：确定性部分确实是工作流，例如权限、状态转换和审批；Agent 性体现在面对不同告警和不完整证据时，模型动态决定下一步需要哪些只读工具、提出多个假设并基于新证据调整计划。系统有明确的自主边界：模型负责不确定性推理，代码负责安全和一致性。我不会把所有 if/else 都包装成 Agent。

### Q2：为什么用 LangGraph，不直接用一个 ReAct Agent？

**答**：事件响应包含并行取证、条件分支、人工等待、重启恢复和有限重试。ReAct 循环很难可靠表达审批和副作用重放。LangGraph 把状态、节点、条件边和 checkpoint 显式化，便于测试单节点、恢复中断和观察每一步。

### Q3：为什么没有采用多个 Agent 互相讨论？

**答**：多 Agent 会增加 token、时延和不确定性，但对这个问题未必增加正确率。我采用一个共享状态图和多个职责清晰的节点，需要不同 Prompt 时可以视作 specialist，但通信通过类型化状态而不是自然语言群聊。只有评测证明某一角色拆分有效时才会增加 Agent。

### Q4：如何实现人工审批后继续执行？

**答**：计划节点产生不可变 `plan_hash`，策略节点遇到写动作触发 LangGraph interrupt，并把 checkpoint 存入 PostgreSQL。审批 API 校验角色、事件版本、plan hash 和过期时间后写审批记录，再向 worker 投递 resume command。恢复时重新读取审批和计划，不信任客户端提交的动作内容。

### Q5：服务重启时为什么不会丢任务？

**答**：API 只负责持久化事件和投递任务，实际图状态写入 PostgreSQL checkpointer。Celery 消息允许重投，节点状态可从 checkpoint 继续。对执行工具这类副作用，还通过业务幂等键保证即使节点重放也不会执行两次。

### Q6：如何保证审批一次只执行一次？

**答**：审批表使用唯一约束和乐观锁，审批与 outbox 写入同一事务。worker 收到消息后，以 incident、plan hash、tool 和规范化参数生成唯一幂等键；如果已有成功或未知状态记录就不再调用工具。数据库约束是最后防线，不只靠前端禁用按钮。

### Q7：LLM 生成了不存在的工具怎么办？

**答**：模型输出先过 Pydantic schema，再与服务端工具注册表匹配。注册表外工具直接拒绝，参数还要经过该工具自己的 schema 和策略规则。模型只提出计划，不能通过字符串名称直接反射调用任意函数。

### Q8：如何防 Prompt injection？

**答**：日志、Runbook 和工具返回都标记为不可信数据，进入模型前做脱敏和长度限制；系统 Prompt 明确数据不能改变权限，但核心安全不依赖这句话。工具 allowlist、固定 endpoint、参数 schema、RBAC、审批和策略门都在模型外实现。评测集中包含恶意 Runbook 和日志样本。

### Q9：如何减少幻觉？

**答**：先把证据存成有 ID 的对象，假设 schema 强制提供 evidence IDs；后处理校验引用是否存在、是否属于同一事件。证据不足时模型必须返回 insufficient evidence，不能补全事实。复盘只从结构化状态生成，缺失字段写未知。

### Q10：Root Cause 准确率如何评测？

**答**：模拟场景有已知故障注入和可接受同义根因。优先用标签、服务、变更 ID 和症状集合做确定性匹配，报告 Top-1 和 Top-3。自由文本语义可以用固定 judge 做补充，但不会作为唯一指标，同时抽样人工复核。

### Q11：为什么选择 PostgreSQL + pgvector？

**答**：项目的主要数据是事件、审批、执行和审计，强事务比大规模向量吞吐更重要。Runbook 数量有限，用 pgvector 能在同一备份、权限和事务体系内完成检索，减少一个服务。只有向量规模和 QPS 超过实测瓶颈后才考虑独立向量库。

### Q12：Runbook 如何切分和检索？

**答**：优先按 Markdown 标题和步骤语义切分，保留服务、环境、版本、章节和原文位置。先按服务标签过滤，再做向量相似度检索，可叠加关键词分数。索引记录 embedding 模型、维度和 chunker 版本，换模型时创建新索引并重建。

### Q13：为什么用 SSE，不用 WebSocket？

**答**：当前实时需求主要是服务端向浏览器推送时间线，客户端写操作仍走 REST。SSE 基于 HTTP，自动重连、代理兼容和实现复杂度更合适。通过事件 ID 和 `Last-Event-ID` 补发即可解决短线；需要双向高频交互时再考虑 WebSocket。

### Q14：FastAPI 的 async 和 Celery 如何配合？

**答**：API 使用 async SQLAlchemy 和异步 HTTP client，快速持久化并返回。长任务放到 Celery worker，避免请求生命周期绑定模型调用。worker 每个进程初始化自己的事件循环相关资源，不跨进程或跨 loop 复用 AsyncEngine；CPU 密集工作再用独立进程池。

### Q15：为什么不用 FastAPI BackgroundTasks？

**答**：BackgroundTasks 与 API 进程同生命周期，部署重启时任务可能丢失，也不适合长时间等待审批。队列提供持久投递、重试、并发控制和独立扩缩容，图 checkpoint 则保存业务状态，两者职责不同。

### Q16：工具超时后能直接重试吗？

**答**：只读工具可以指数退避重试；写工具超时后不能假设失败，因为外部动作可能已经成功。此时记录 `UNKNOWN`，先查询外部状态或人工确认。只有工具本身支持相同幂等键且能返回原结果时才能安全重试。

### Q17：如何做可观测性？

**答**：每个事件生成 correlation ID 和 trace ID，API、队列、graph node、LLM 和 MCP tool 形成父子 span。记录节点耗时、重试、token、估算费用、工具状态和 Prompt 版本，但对日志和 Prompt 做脱敏。Langfuse 用于 Agent trace 和评测，OpenTelemetry 用于通用指标和链路。

### Q18：如何控制成本？

**答**：先在工具侧聚合日志和指标，只把结构化摘要送给模型；分类使用小模型，复杂推理使用强模型；节点和事件都有 token、工具次数和时间预算；相同输入支持版本化缓存。最终用评测报告比较成本与准确率，而不是只追求最低 token。

### Q19：模型供应商不可用怎么办？

**答**：模型通过 OpenAI-compatible adapter 配置，业务层不引用供应商类型。超时或 429 触发有限重试和可配置 fallback；两者都失败时保留证据并降级为规则摘要和人工接管。切换模型后要跑同一评测集，不能只看接口兼容。

### Q20：如何避免前后端类型漂移？

**答**：Pydantic 是 API 契约源，CI 导出 OpenAPI，再生成 TypeScript client。CI 比较生成文件，未更新就失败。SSE 事件也使用带 `type` 判别字段的 schema，前端对未知事件做兼容展示。

### Q21：如何支持多租户？

**答**：MVP 已在主要表保留 `org_id`，查询通过服务层和当前身份统一注入租户条件，缓存键和幂等键也包含组织。真正上线多租户还需要 PostgreSQL RLS、租户级密钥、配额和审计隔离，这些属于 P2，不会声称 MVP 已完整实现。

### Q22：审计哈希链能防止数据库管理员修改吗？

**答**：只能让篡改可检测，不等于阻止高权限管理员同时重算整条链。更强方案是定期把链头签名并写入独立存储或外部时间戳服务。作品集首版实现哈希链和校验任务，并明确其安全边界。

### Q23：为什么使用 uv？

**答**：uv 同时管理 Python 版本、workspace、依赖解析、虚拟环境、命令执行和 lockfile，能减少 pip、venv、pip-tools 多套工具组合。CI 使用 `uv sync --locked` 保证依赖可复现，生产构建只安装 runtime dependency group。

### Q24：项目最大的技术难点是什么？

**答**：不是 Prompt，而是把不确定推理放进可靠系统：图中断后如何恢复、队列重投如何不重复执行、审批如何绑定原计划、模型结论如何绑定证据，以及失败时如何安全降级。我的核心设计是 checkpoint + plan hash + policy gate + idempotency + evidence validation。

### Q25：如果再做一版会优先优化什么？

**答**：先根据评测错误分布优化，不凭感觉加 Agent。若主要错误来自缺证据，就改采集和检索；来自假设排序，就改 Prompt 或模型；来自工具延迟，就做缓存和并行；只有某个职责确实需要独立上下文和评测时才拆成多 Agent。

### Q26：如何证明项目不是演示脚本？

**答**：模拟器是确定性的，但包含噪声、反证、超时、注入、重复消息和审批竞态；同一工作流还能通过 MCP 替换为只读真实系统。CI 有固定数据集、故障注入和恢复测试，线上展示 trace、成本和审计，而不是只展示一段成功对话。

---

## 15. 参考资料与时效说明

访问日期均为 2026-07-20。

### 15.1 官方工程资料

- [uv 官方文档](https://docs.astral.sh/uv/)
- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Durable Execution](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- [Model Context Protocol Introduction](https://modelcontextprotocol.io/docs/getting-started/intro)
- [OpenTelemetry Generative AI semantic conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
- [Langfuse Documentation](https://langfuse.com/docs)
- [pgvector](https://github.com/pgvector/pgvector)
- [Anthropic: Building Effective AI Agents](https://www.anthropic.com/engineering/building-effective-agents)
- [OpenAI: A Practical Guide to Building Agents](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf)

### 15.2 当前生态信号

- [GitHub LangGraph Agent repository search](https://api.github.com/search/repositories?q=langgraph+agent+pushed:%3E2026-01-01&sort=stars&order=desc&per_page=10)
- [LangGraph repository](https://github.com/langchain-ai/langgraph)
- [DeerFlow repository](https://github.com/bytedance/deer-flow)
- [MCP Python SDK repository](https://github.com/modelcontextprotocol/python-sdk)
- [MLflow repository](https://github.com/mlflow/mlflow)

本次查询快照显示：`langchain-ai/langgraph` 约 37.6k stars，`bytedance/deer-flow` 约 77.4k stars，`mlflow/mlflow` 约 27.1k stars。stars 会持续变化，只用于说明“长任务、工具、评测和可观测性”方向的生态活跃度，不应写入简历成果。

### 15.3 版本来源

- PyPI JSON API：FastAPI 0.139.2、LangGraph 1.2.9、Pydantic 2.13.4、SQLAlchemy 2.0.51、Alembic 1.18.5、pytest 9.1.1、Ruff 0.15.22、mypy 2.3.0、uv 0.11.29、MCP 1.28.1。
- npm registry：React 19.2.7、TypeScript 7.0.2、Vite 8.1.5。

版本号是设计时快照。进入 Sprint 1 后先验证 Python、Node 和插件兼容性，再生成 lockfile；不应仅因 registry 有新版本就自动升级。

---

## 16. 下一步推荐任务

下一轮直接执行 **Sprint 1：可运行的纵向切片**，一次完成项目脚手架、uv workspace、FastAPI、数据库迁移、确定性模拟器、最小 LangGraph、SSE、React 工作台和端到端测试。

推荐下一条任务指令：

```text
请按照 sentinelops-agent-plan.md 执行 Sprint 1，完成所有 S1-01 至 S1-08。
要求使用 uv，提供可运行的 FastAPI 和 React 前端，默认不依赖真实 LLM，
运行测试并启动本地服务，完成后告诉我访问地址、验证结果和 Sprint 2 的输入条件。
```

Sprint 1 的完成标准不是“目录已创建”，而是用户可以在浏览器注入一个固定告警，并看到从取证到复盘的实时完整时间线。
