import asyncio
from pathlib import Path
from time import perf_counter

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from sentinelops.core.config import Settings
from sentinelops.main import create_app

STEADY_STATE_P95_THRESHOLD_MS = 1_000


def percentile(values: list[float], ratio: float) -> float:
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(len(ordered) * ratio) - 1))
    return ordered[index]


@pytest.mark.performance
async def test_non_llm_health_endpoint_has_bounded_p95_latency(tmp_path: Path) -> None:
    settings = Settings(
        environment="test",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'performance.db').as_posix()}",
        checkpoint_database_url=(tmp_path / "performance-checkpoints.db").as_posix(),
        execution_mode="inline",
        llm_mode="fake",
        tool_transport="inprocess",
        analysis_delay_ms=0,
        cors_origins=[],
    )
    app = create_app(settings)
    async with (
        LifespanManager(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        warmup = await client.get("/api/v1/health/ready")
        assert warmup.status_code == 200

        durations: list[float] = []

        async def request() -> None:
            started = perf_counter()
            response = await client.get("/api/v1/health/ready")
            durations.append((perf_counter() - started) * 1_000)
            assert response.status_code == 200

        for _ in range(5):
            await asyncio.gather(*(request() for _ in range(20)))

    assert len(durations) == 100
    assert percentile(durations, 0.95) < STEADY_STATE_P95_THRESHOLD_MS
