# SentinelOps 架构说明

SentinelOps 将不确定的模型推理限制在可审计的确定性工作流中。模型只生成根因假设和候选计划；认证、策略判断、审批、幂等和工具参数验证均由普通代码执行。

```mermaid
flowchart LR
    Browser["React 事件工作台"] -->|"REST + SSE"| Nginx["非 root Nginx"]
    Nginx --> API["FastAPI API"]
    API --> PG["PostgreSQL + pgvector"]
    API --> Redis["Redis / Celery broker"]
    Redis --> Worker["Celery worker"]
    Worker --> Graph["LangGraph 状态图"]
    Graph --> MCP["MCP 工具网关"]
    MCP --> Simulator["确定性 Ops Simulator"]
    Graph --> LLM["OpenAI-compatible LLM"]
    API --> Trace["OpenTelemetry / Jaeger / Langfuse"]
    Worker --> Trace
```

## 工作流

```mermaid
flowchart TD
    A["告警归一化"] --> B["并行采集指标、日志、变更、Runbook"]
    B --> C["证据约束的根因假设"]
    C --> D["生成候选处置计划"]
    D --> E{"确定性策略门"}
    E -->|"拒绝"| H["人工接管"]
    E -->|"需要审批"| F["LangGraph interrupt"]
    F -->|"approver 批准"| G["幂等模拟执行"]
    F -->|"拒绝"| I["终止执行"]
    G --> J["恢复验证"]
    J --> K["复盘草稿"]
```

## 关键安全边界

- `responder` 可以查看和发起事件，只有 `approver` 可以批准写动作。
- 工具名必须在 allowlist 中，参数通过 Pydantic schema 校验。
- 审批绑定不可变 `plan_hash`，执行使用幂等键去重。
- Prompt Injection 内容在进入模型前隔离；敏感字段在日志和 Prompt 中脱敏。
- 审计事件使用 HMAC 链，可检测中间事件被修改。
- API 和 Web 容器以非 root 用户运行，并启用只读根文件系统、能力删除与日志轮转。

## 当前部署边界

当前完成的是本地 Docker Compose 可发布基线。公网域名、Caddy HTTPS、远程备份与生产镜像回滚属于 S4-02/S4-05，尚未执行，因此不声明公网 SLA 或线上可用性。
