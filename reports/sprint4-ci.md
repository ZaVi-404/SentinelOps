# Sprint 4 GitHub Actions 远程验证

- 验证时间：中国大陆时间 2026-07-21 05:10:31 至 05:14:44
- 仓库：ZaVi-404/SentinelOps
- 分支：main
- Commit：99c415636a3cb1117081df0f7c02889356446704
- Run：[SentinelOps CI #21](https://github.com/ZaVi-404/SentinelOps/actions/runs/29779137292)
- 结论：PASS

| Job | 结果 | 中国大陆时间 |
|---|---|---|
| Lint, type, test and build | success | 2026-07-21 05:10:34 至 05:12:41 |
| Offline agent evaluation | success | 2026-07-21 05:10:34 至 05:10:54 |
| Dependency and source security | success | 2026-07-21 05:10:34 至 05:11:02 |
| Container build and vulnerability scan | success | 2026-07-21 05:12:44 至 05:14:43 |

## 本轮远程修复记录

- 将性能基准从主覆盖率门禁中移出，避免 GitHub Runner 调度抖动误伤；性能数据仍由本地 Sprint 4 报告和 Docker 压测记录。
- 修复审计链写入端使用全局 settings 的问题，确保 CI、测试和应用运行时使用一致的 HMAC key 解析逻辑。
- 修正 Trivy Action tag 为官方存在的 `aquasecurity/trivy-action@v0.36.0`。
- 升级 Web runtime 镜像到 `nginxinc/nginx-unprivileged:1.29-alpine`，并在构建时执行 `apk upgrade --no-cache`；本地 Trivy 复扫 HIGH/CRITICAL 为 0。
