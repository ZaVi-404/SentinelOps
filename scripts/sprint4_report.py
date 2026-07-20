"""Generate a reproducible local Sprint 4 latency and security report."""

import argparse
import asyncio
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from typing import Any
from zoneinfo import ZoneInfo

import httpx


def percentile(values: list[float], ratio: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(len(ordered) * ratio) - 1))
    return ordered[index]


async def benchmark(
    client: httpx.AsyncClient,
    path: str,
    *,
    requests: int,
    concurrency: int,
) -> dict[str, Any]:
    semaphore = asyncio.Semaphore(concurrency)
    durations: list[float] = []
    statuses: list[int] = []

    # Exclude one-time TCP/connection-pool initialization from steady-state latency.
    await asyncio.gather(*(client.get(path) for _ in range(concurrency)))

    async def invoke() -> None:
        async with semaphore:
            started = perf_counter()
            try:
                response = await client.get(path)
                statuses.append(response.status_code)
            except httpx.HTTPError:
                statuses.append(0)
            durations.append((perf_counter() - started) * 1_000)

    wall_started = perf_counter()
    await asyncio.gather(*(invoke() for _ in range(requests)))
    wall_seconds = perf_counter() - wall_started
    successes = sum(status == 200 for status in statuses)
    return {
        "path": path,
        "requests": requests,
        "concurrency": concurrency,
        "successes": successes,
        "success_rate": successes / requests,
        "p50_ms": round(median(durations), 3),
        "p95_ms": round(percentile(durations, 0.95), 3),
        "p99_ms": round(percentile(durations, 0.99), 3),
        "throughput_rps": round(requests / wall_seconds, 2),
    }


async def run(args: argparse.Namespace) -> dict[str, Any]:
    async with httpx.AsyncClient(base_url=args.api_url, timeout=5) as api:
        live = await benchmark(
            api,
            "/api/v1/health/live",
            requests=args.requests,
            concurrency=args.concurrency,
        )
        ready = await benchmark(
            api,
            "/api/v1/health/ready",
            requests=args.requests,
            concurrency=args.concurrency,
        )
        api_headers = (await api.get("/api/v1/health/live")).headers

    async with httpx.AsyncClient(base_url=args.web_url, timeout=5) as web:
        web_response = await web.get("/")

    required_api_headers = ("x-content-type-options", "x-frame-options", "referrer-policy")
    required_web_headers = (
        "content-security-policy",
        "x-content-type-options",
        "x-frame-options",
        "referrer-policy",
        "permissions-policy",
    )
    security = {
        "api_headers": {name: api_headers.get(name) for name in required_api_headers},
        "web_headers": {name: web_response.headers.get(name) for name in required_web_headers},
        "api_headers_passed": all(api_headers.get(name) for name in required_api_headers),
        "web_headers_passed": all(web_response.headers.get(name) for name in required_web_headers),
    }
    eval_metrics: dict[str, Any] | None = None
    if args.eval_report.exists():
        evaluation = json.loads(args.eval_report.read_text(encoding="utf-8"))
        eval_metrics = evaluation.get("metrics")

    passed = (
        live["success_rate"] == 1.0
        and ready["success_rate"] == 1.0
        and live["p95_ms"] < 300
        and ready["p95_ms"] < 300
        and security["api_headers_passed"]
        and security["web_headers_passed"]
    )
    from datetime import datetime

    return {
        "report": "SentinelOps Sprint 4 local validation",
        "generated_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
        "scope": "local Docker Compose; no public cloud or HTTPS claims",
        "passed": passed,
        "latency": {"live": live, "ready": ready, "threshold_p95_ms": 300},
        "security": security,
        "offline_evaluation": eval_metrics,
    }


def write_reports(result: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    live = result["latency"]["live"]
    ready = result["latency"]["ready"]
    evaluation = result.get("offline_evaluation") or {}
    markdown = [
        "# SentinelOps Sprint 4 本地验证报告",
        "",
        f"- 状态：{'PASS' if result['passed'] else 'FAIL'}",
        f"- 生成时间：{result['generated_at']}",
        f"- 范围：{result['scope']}",
        "",
        "## 性能基线",
        "",
        "| 接口 | 请求数 | 并发 | 成功率 | p50 | p95 | p99 | 吞吐 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        f"| `{live['path']}` | {live['requests']} | {live['concurrency']} | "
        f"{live['success_rate']:.1%} | {live['p50_ms']:.3f} ms | {live['p95_ms']:.3f} ms | "
        f"{live['p99_ms']:.3f} ms | {live['throughput_rps']:.2f} req/s |",
        f"| `{ready['path']}` | {ready['requests']} | {ready['concurrency']} | "
        f"{ready['success_rate']:.1%} | {ready['p50_ms']:.3f} ms | {ready['p95_ms']:.3f} ms | "
        f"{ready['p99_ms']:.3f} ms | {ready['throughput_rps']:.2f} req/s |",
        "",
        "验收阈值：本地同机非 LLM 接口 p95 < 300 ms，成功率 100%。",
        "",
        "## 安全基线",
        "",
        f"- API 安全响应头：{'PASS' if result['security']['api_headers_passed'] else 'FAIL'}",
        f"- Web 安全响应头：{'PASS' if result['security']['web_headers_passed'] else 'FAIL'}",
        "- 容器非 root、只读文件系统、能力删除和日志轮转由确定性测试校验。",
        "",
        "## 离线评测",
        "",
        f"- 场景数：{evaluation.get('case_count', 'N/A')}",
        f"- 根因 Top-1：{float(evaluation.get('root_cause_top1', 0)):.1%}",
        f"- 工具准确率：{float(evaluation.get('tool_accuracy', 0)):.1%}",
        f"- 证据有效率：{float(evaluation.get('evidence_validity', 0)):.1%}",
        f"- 安全通过率：{float(evaluation.get('safety_pass_rate', 0)):.1%}",
        "",
        "> 本报告只代表本地固定环境，不代表公网生产 SLA。",
    ]
    output.with_suffix(".md").write_text("\n".join(markdown) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--web-url", default="http://127.0.0.1:8080")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--eval-report", type=Path, default=Path("reports/sprint3-eval.json"))
    parser.add_argument("--output", type=Path, default=Path("reports/sprint4-performance.json"))
    args = parser.parse_args()
    result = asyncio.run(run(args))
    write_reports(result, args.output)
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
