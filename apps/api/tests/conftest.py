from pathlib import Path

import pytest

from sentinelops.core.config import Settings
from sentinelops.main import create_app


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        environment="test",
        debug=False,
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'sentinelops-test.db').as_posix()}",
        checkpoint_database_url=(tmp_path / "checkpoints-test.db").as_posix(),
        execution_mode="inline",
        llm_mode="fake",
        tool_transport="inprocess",
        otel_enabled=False,
        langfuse_tracing_enabled=False,
        analysis_delay_ms=0,
        cors_origins=[],
    )


@pytest.fixture
def app(test_settings: Settings):  # type: ignore[no-untyped-def]
    return create_app(test_settings)
