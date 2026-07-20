from collections.abc import AsyncIterator
from typing import cast

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops.application.analysis import AnalysisDispatcher
from sentinelops.core.config import Settings
from sentinelops.infrastructure.db.database import Database


def get_database(request: Request) -> Database:
    return cast(Database, request.app.state.database)


def get_dispatcher(request: Request) -> AnalysisDispatcher:
    return cast(AnalysisDispatcher, request.app.state.dispatcher)


def get_app_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    database: Database = request.app.state.database
    async with database.session_factory() as session:
        yield session
