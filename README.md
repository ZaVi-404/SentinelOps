<<<<<<< HEAD
# SentinelOps
SentinelOps 是一个证据驱动、可中断审批、可恢复执行的 SRE 事件响应 Agent：它接收告警，关联指标、日志和近期变更，生成带证据的根因假设与处置计划，经人工审批后执行受控动作，并自动验证恢复效果和生成复盘。
=======
# SentinelOps Agent

SentinelOps 是一个证据驱动的 SRE 事件响应 Agent 纵向切片。它接收可复现的模拟告警，运行一个带 PostgreSQL/SQLite checkpoint 的 LangGraph 工作流，采集指标、日志、变更和 Runbook 证据，生成根因假设与复盘草稿，并通过 FastAPI + SSE + React 工作台实时展示。

Sprint 2 已加入可切换的 OpenAI-compatible 结构化推理、MCP stdio 工具网关、Runbook pgvector 检索、确定性策略引擎、人工审批 interrupt/resume、幂等模拟执行和恢复验证。Fake provider 仍是测试与离线演示默认值；Compose 读取 `.env` 后使用真实供应商，但只允许调用模拟写工具。

Sprint 4 本地发布基线已完成：API/Worker 和 Web 均以非 root 用户运行，Compose 启用健康检查、只读文件系统、能力删除、网络隔离和日志轮转；GitHub Actions 已远程验证质量门禁、离线评测、依赖审计和 Trivy 镜像扫描全绿。由于当前没有云服务器和域名，Caddy HTTPS 与真实生产部署尚未宣称完成。

## 快速启动

### 方式一：本机开发（最快）

需要 Python 3.12（由 uv 管理）、uv 和 Node 20。3.12 已由 `.python-version` 固定。

```powershell
$env:UV_CACHE_DIR = ".uv-cache"
uv sync

# 终端一：后端，默认 SQLite + inline worker
uv run uvicorn sentinelops.main:app --host 127.0.0.1 --port 8000 --reload

# 终端二：前端
cd apps/web
npm ci
npm run dev
```

打开 <http://127.0.0.1:5173>，选择故障场景并点击“注入告警”，等待审批面板出现后选择批准或拒绝。API 文档在 <http://127.0.0.1:8000/docs>。

### 方式二：Docker Compose（PostgreSQL + Redis + worker）

```powershell
docker compose up -d --build
docker compose ps
```

打开前端 <http://127.0.0.1:8080>、FastAPI 文档 <http://127.0.0.1:8000/docs> 和 Jaeger <http://127.0.0.1:16686>。Compose 会启动 PostgreSQL、Redis、FastAPI、Celery worker、Jaeger 和 Nginx 静态前端，并执行 Alembic migration。

Compose 默认保持登录关闭，便于离线演示；Sprint 3 的 JWT/RBAC 已实现。要启用演示账号，请在 `.env` 设置 `SENTINELOPS_AUTH_ENABLED=true` 并填写两个密码。初始化账号的命令为：

```powershell
uv run python -m sentinelops.cli init-demo-users `
  --responder-password "至少 8 位的 responder 密码" `
  --approver-password "至少 8 位的 approver 密码"
```

登录接口为 `POST /api/v1/auth/token`。`responder-demo` 不能审批，`approver-demo` 可以审批；密码只保存为 Argon2 哈希。

## 质量检查

```powershell
$env:UV_CACHE_DIR = ".uv-cache"
uv run ruff check .
uv run ruff format --check .
uv run mypy apps/api/src apps/worker/src packages/ops-simulator/src
uv run pytest -m "not e2e" --cov

cd apps/web
npm run lint
npm run test
npm run build
npm run e2e
```

Windows 下若 Playwright 的 webServer 子进程无法自动回收，可使用仓库根目录的 `scripts/e2e.ps1`；它会启动隔离的 Fake provider API、执行桌面和移动端用例，并在结束时回收明确的进程。

### Sprint 4 本地验收

```powershell
uv run sentinelops-eval
uv run python scripts/sprint4_report.py
./scripts/drill.ps1
```

实测报告：

- [性能与安全响应头](reports/sprint4-performance.md)
- [重启与依赖中断恢复](reports/sprint4-drill.md)
- [本地安全基线](reports/sprint4-security.md)
- [Sprint 3 离线评测](reports/sprint3-eval.md)

本地 Docker Desktop 并发 10、每接口 100 次稳态请求下，live p95 为 211.856 ms，ready p95 为 241.732 ms；API 和 Worker 重启恢复分别为 10.604 s 和 10.742 s。上述数字只代表本地固定环境。

## 项目结构

- `apps/api`：FastAPI、SQLAlchemy、Alembic、LangGraph 和 SSE。
- `apps/worker`：Celery 长任务执行器。
- `packages/ops-simulator`：三个确定性故障场景、MCP Server 及四类证据。
- `packages/evals`：30 条安全/故障/竞态场景的离线评测 runner。
- `apps/web`：React + TypeScript + Vite 事件工作台。
- `infra`：后端镜像、Nginx、Jaeger/OTel 和 Compose 运行配置。
- `.github/workflows/ci.yml`：Python/React、E2E、离线评测、依赖与镜像扫描门禁。
- `docs`：架构说明、5 分钟演示脚本、本地发布说明和桌面/移动端截图。
- `sentinelops-agent-plan.md`：PRD、架构、敏捷计划、评测、上线和面试材料。

## 当前能力边界

所有时间统一使用 `Asia/Shanghai`，API 和 SSE 返回带 `+08:00` 的 ISO-8601 时间。模型只负责证据范围内的假设和候选计划；未知工具、越界参数、未审批写操作、过期计划和重复执行均由确定性代码拒绝或去重。

Sprint 3 增加 JWT/RBAC、Argon2、Prompt Injection 隔离、HMAC 审计链、OpenTelemetry/Langfuse、Jaeger、token/成本显示和 30 条离线评测。运行 `uv run sentinelops-eval` 会在 `reports/` 生成 JSON 和 Markdown 报告，任何质量阈值不达标都会返回非零退出码。

Sprint 4 当前完成本地发布范围，并已通过 GitHub Actions 远程验证；CI 结果记录在 `reports/sprint4-ci.md`。公网 HTTPS、数据库远程备份恢复和上一镜像回滚属于待完成的 S4-02/S4-05。

## 演示与架构资料

- [5 分钟演示脚本](docs/demo-script.md)
- [系统架构与安全边界](docs/architecture.md)
- [Sprint 4 本地发布说明](docs/sprint4-local-release.md)
- [桌面端截图](docs/assets/sentinelops-desktop.png)
- [移动端截图](docs/assets/sentinelops-mobile.png)
>>>>>>> e2a1e54 (first commit)
