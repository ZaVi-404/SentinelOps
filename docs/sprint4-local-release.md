# Sprint 4 本地发布说明

本轮完成 S4-01、S4-03、S4-04、S4-06、S4-07 的本地范围。S4-02（Caddy HTTPS）和 S4-05（单机生产部署）因缺少云服务器与域名暂缓。

## 可复现验证

```powershell
$env:UV_CACHE_DIR = ".uv-cache"
uv sync --locked
./scripts/check.ps1
uv run sentinelops-eval

$env:DOCKER_CONFIG = (Resolve-Path ".\docker-config").Path
docker compose up -d --build
uv run python scripts/sprint4_report.py
./scripts/drill.ps1
```

## 交付证据

- Docker Compose：非 root、健康检查、只读文件系统、能力删除、日志轮转和隔离网络。
- GitHub Actions：Python/React 质量门禁、离线评测、依赖审计、Bandit、Docker 构建与 Trivy 扫描；远程验证见 `reports/sprint4-ci.md`。
- 性能报告：`reports/sprint4-performance.{json,md}`。
- 恢复报告：`reports/sprint4-drill.{json,md}`。
- 演示截图：`docs/assets/sentinelops-desktop.png` 与 `docs/assets/sentinelops-mobile.png`。

所有报告都标注测试环境，不将本地数据描述为公网生产 SLA。
