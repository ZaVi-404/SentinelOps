from fastapi import APIRouter, Depends, Query, Request, status

from sentinelops.api.schemas import RunbookCreate, RunbookRead
from sentinelops.application.runbooks import RunbookService

router = APIRouter(tags=["runbooks"])


def get_runbook_service(request: Request) -> RunbookService:
    return request.app.state.runbooks  # type: ignore[no-any-return]


@router.get("/runbooks", response_model=list[RunbookRead])
async def list_runbooks(
    service: RunbookService = Depends(get_runbook_service),
) -> list[RunbookRead]:
    return [RunbookRead.model_validate(item) for item in await service.list_runbooks()]


@router.post("/runbooks", response_model=RunbookRead, status_code=status.HTTP_201_CREATED)
async def create_runbook(
    payload: RunbookCreate,
    service: RunbookService = Depends(get_runbook_service),
) -> RunbookRead:
    item = await service.import_runbook(**payload.model_dump())
    return RunbookRead.model_validate(item)


@router.get("/runbooks/search")
async def search_runbooks(
    query: str = Query(min_length=2),
    target_service: str = Query(alias="service", min_length=2),
    top_k: int = Query(default=3, ge=1, le=10),
    runbooks: RunbookService = Depends(get_runbook_service),
) -> list[dict[str, object]]:
    return await runbooks.search(query, service=target_service, top_k=top_k)
