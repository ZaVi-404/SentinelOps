# SentinelOps 5 分钟演示脚本

## 演示前准备（约 1 分钟，不计入正式讲解）

```powershell
$env:DOCKER_CONFIG = (Resolve-Path ".\docker-config").Path
docker compose up -d
docker compose ps
```

确认以下地址可访问：

- 前端：<http://127.0.0.1:8080>
- FastAPI 文档：<http://127.0.0.1:8000/docs>
- Jaeger：<http://127.0.0.1:16686>

若开启认证，使用 `.env` 中配置的密码，不在演示文档、终端历史或截图中展示密码。

## 0:00–0:40：问题与定位

打开事件工作台并说明：传统事件响应需要在指标、日志、发布记录和 Runbook 之间切换，SentinelOps 把取证、推理、审批、执行和验证放入一个可恢复且可审计的状态图。

## 0:40–1:30：角色与权限

1. 使用 `responder-demo` 登录。
2. 说明 responder 可以发起和查看事件，但不能批准高风险动作。
3. 注入 `Checkout API 5xx error rate spike` 场景。

## 1:30–2:30：证据驱动推理

展示工作台中的四类证据：指标、日志、变更和 Runbook。指出根因结论携带证据 key，模型不能引用不存在的证据；恶意 Runbook 会在进入模型前被隔离。

## 2:30–3:30：人工审批与幂等执行

1. responder 尝试审批时应得到 403。
2. 退出后使用 `approver-demo` 登录。
3. 检查工具名、风险、参数、回滚和验证条件，再批准计划。
4. 说明审批绑定 `plan_hash`，重复请求不会造成重复执行。

## 3:30–4:20：恢复验证与可观测性

展示执行结果、验证节点和复盘草稿，然后打开 Jaeger，按 `sentinelops` 服务查看 graph、LLM 和 tool span。工作台同时展示 correlation ID、token、缓存 token、估算成本和降级状态。

## 4:20–5:00：工程质量证据

打开以下报告：

- `reports/sprint3-eval.md`：30 条离线评测。
- `reports/sprint4-performance.md`：本地非 LLM API p95。
- `reports/sprint4-drill.md`：API/Worker 重启和 PostgreSQL 中断恢复。
- `.github/workflows/ci.yml`：lint、类型、测试、构建、评测和安全扫描门禁。

最后明确边界：当前所有写工具都是模拟动作；没有云服务器和域名，因此 HTTPS 与生产备份恢复没有被描述为已完成。

## 演示失败时的安全降级

- 真实模型不可用：将 `SENTINELOPS_LLM_MODE=fake` 后重新创建 API 和 Worker。
- Web 返回 502：执行 `docker compose restart web`。
- API 不健康：查看 `docker compose logs --tail 100 api`。
- Worker 不健康：查看 Redis 状态和 `docker compose logs --tail 100 worker`。
