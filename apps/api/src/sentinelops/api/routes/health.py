from fastapi import APIRouter, Depends
from sqlalchemy import text

from sentinelops import __version__
from sentinelops.api.dependencies import get_database
from sentinelops.api.schemas import HealthRead
from sentinelops.infrastructure.db.database import Database

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_model=HealthRead)
async def live() -> HealthRead:
    return HealthRead(status="ok", service="sentinelops-api", version=__version__)


@router.get("/ready", response_model=HealthRead)
async def ready(database: Database = Depends(get_database)) -> HealthRead:
    async with database.session_factory() as session:
        await session.execute(text("SELECT 1"))
    return HealthRead(
        status="ok",
        service="sentinelops-api",
        version=__version__,
        dependencies={"database": "ok"},
    )
