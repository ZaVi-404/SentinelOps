# SentinelOps Sprint 4 本地安全基线

- 生成日期：2026-07-21（Asia/Shanghai）
- Python 依赖审计：PASS，`pip-audit --local` 未发现已知漏洞。
- Python 源码扫描：PASS，Bandit 未发现中高危问题；两项低风险 B106 为 OAuth `bearer` 字符串和关闭认证时的空占位哈希，不属于硬编码凭据。
- 生产配置：强制认证、32 字符以上 JWT/HMAC/脱敏密钥和显式 HTTPS CORS origin。
- 容器：API/Worker UID 10001，Web UID 101；启用只读根文件系统、`no-new-privileges`、capability 删除和日志轮转。
- HTTP：API 与 Web 安全响应头通过；Web 配置 CSP、frame deny、nosniff、referrer policy 和 permissions policy。
- 前端依赖审计：本机配置的 npm 镜像不支持 audit endpoint；向 npmjs.org 提交依赖名称和版本的请求未获外部访问批准，因此本地未宣称通过。
- 镜像漏洞扫描：Trivy 已作为 GitHub Actions 阻断门禁配置，需在仓库首次 push 后形成远程扫描结果；本地 Docker Desktop 未安装 Scout/Trivy。

结论：确定性代码、Python 依赖、源码和运行时加固基线通过。npm 官方审计、Trivy 镜像扫描和 GitHub Actions 运行状态仍需 GitHub 仓库及相应外部服务完成，不能写成已远程通过。
