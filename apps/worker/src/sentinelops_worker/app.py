import asyncio

from celery import Celery

from ops_simulator import OpsSimulator
from sentinelops.agent.graph import GraphRuntime
from sentinelops.application.analysis import AnalysisRunner
from sentinelops.application.runbooks import RunbookService
from sentinelops.core.config import get_settings
from sentinelops.infrastructure.db.database import Database

settings = get_settings()
celery_app = Celery(
    "sentinelops-worker",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
)


async def run_analysis(incident_id: str) -> None:
    settings.ensure_runtime_directories()
    database = Database(
        settings.database_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
    )
    await database.create_schema()
    simulator = OpsSimulator()
    await RunbookService(database).seed_from_simulator(simulator)
    async with GraphRuntime(settings, simulator, database) as graph_runtime:
        runner = AnalysisRunner(database, graph_runtime, settings)
        await runner.run(incident_id)
    await database.dispose()


@celery_app.task(name="sentinelops.analyze_incident")  # type: ignore[untyped-decorator]
def analyze_incident(incident_id: str) -> None:
    asyncio.run(run_analysis(incident_id))


@celery_app.task(name="sentinelops.resume_incident")  # type: ignore[untyped-decorator]
def resume_incident(incident_id: str, decision: dict[str, str]) -> None:
    asyncio.run(run_resume(incident_id, decision))


async def run_resume(incident_id: str, decision: dict[str, str]) -> None:
    settings.ensure_runtime_directories()
    database = Database(
        settings.database_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
    )
    simulator = OpsSimulator()
    async with GraphRuntime(settings, simulator, database) as graph_runtime:
        runner = AnalysisRunner(database, graph_runtime, settings)
        await runner.resume(incident_id, decision)
    await database.dispose()
