import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import asdict
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sse_starlette.sse import EventSourceResponse

from ops_simulator import OpsSimulator, ScenarioNotFoundError
from sentinelops.api.dependencies import (
    get_app_settings,
    get_database,
    get_dispatcher,
    get_session,
)
from sentinelops.api.schemas import (
    ActionExecutionRead,
    ActionPlanRead,
    ApprovalCreate,
    ApprovalRead,
    EvidenceRead,
    IncidentCreate,
    IncidentDetail,
    IncidentEventRead,
    IncidentRead,
    ScenarioRead,
    WorkflowRead,
)
from sentinelops.application.analysis import AnalysisDispatcher
from sentinelops.application.approvals import (
    ApprovalConflictError,
    ApprovalExpiredError,
    ApprovalService,
)
from sentinelops.application.audit import AuditChain
from sentinelops.application.events import EventPublisher
from sentinelops.core.config import Settings
from sentinelops.core.security import require_role
from sentinelops.core.time import ensure_local, now_local
from sentinelops.domain.enums import IncidentStatus
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.db.models import Incident, IncidentEvent, User

router = APIRouter(tags=["incidents"])
simulator = OpsSimulator()


def to_incident_read(incident: Incident) -> IncidentRead:
    return IncidentRead.model_validate(incident)


def to_incident_detail(incident: Incident, cost_currency: str = "CNY") -> IncidentDetail:
    return IncidentDetail(
        **IncidentRead.model_validate(incident).model_dump(),
        evidence=[
            EvidenceRead(
                id=item.id,
                kind=item.kind,
                source=item.source,
                title=item.title,
                content=item.content,
                metadata=item.metadata_json,
                collected_at=item.collected_at,
            )
            for item in sorted(incident.evidence, key=lambda evidence: evidence.collected_at)
        ],
        events=[
            IncidentEventRead(
                id=item.id,
                event_type=item.event_type,
                data=item.data,
                created_at=item.created_at,
            )
            for item in sorted(incident.events, key=lambda event: event.id)
        ],
        action_plan=(
            ActionPlanRead(
                id=incident.action_plan.id,
                tool_name=incident.action_plan.tool_name,
                arguments=incident.action_plan.arguments,
                risk=incident.action_plan.risk,
                rationale=incident.action_plan.rationale,
                rollback=incident.action_plan.rollback,
                verification=incident.action_plan.verification,
                plan_hash=incident.action_plan.plan_hash,
                status=incident.action_plan.status,
                expires_at=incident.action_plan.expires_at,
                created_at=incident.action_plan.created_at,
            )
            if incident.action_plan is not None
            else None
        ),
        approvals=[
            ApprovalRead(
                id=item.id,
                decision=item.decision,
                actor=item.actor,
                reason=item.reason,
                plan_hash=item.plan_hash,
                decided_at=item.decided_at,
            )
            for item in sorted(incident.approvals, key=lambda approval: approval.decided_at)
        ],
        executions=[
            ActionExecutionRead(
                id=item.id,
                idempotency_key=item.idempotency_key,
                tool_name=item.tool_name,
                request=item.request,
                result=item.result,
                status=item.status,
                created_at=item.created_at,
                completed_at=item.completed_at,
            )
            for item in sorted(incident.executions, key=lambda execution: execution.created_at)
        ],
        workflow=(
            WorkflowRead.model_validate(incident.workflow).model_copy(
                update={"cost_currency": cost_currency}
            )
            if incident.workflow
            else None
        ),
    )


@router.get("/scenarios", response_model=list[ScenarioRead])
async def list_scenarios() -> list[ScenarioRead]:
    return [ScenarioRead(**asdict(item)) for item in simulator.list_scenarios()]


@router.get("/incidents", response_model=list[IncidentRead])
async def list_incidents(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[IncidentRead]:
    incidents = (
        await session.scalars(select(Incident).order_by(Incident.created_at.desc()).limit(limit))
    ).all()
    return [to_incident_read(incident) for incident in incidents]


@router.post("/incidents", response_model=IncidentRead, status_code=status.HTTP_202_ACCEPTED)
async def create_incident(
    payload: IncidentCreate,
    session: AsyncSession = Depends(get_session),
    dispatcher: AnalysisDispatcher = Depends(get_dispatcher),
    settings: Settings = Depends(get_app_settings),
) -> IncidentRead:
    try:
        scenario = simulator.get_scenario(payload.scenario_id)
    except ScenarioNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Scenario not found") from exc

    dedup_key = payload.dedup_key or f"demo:{scenario.id}:{uuid4()}"
    existing = await session.scalar(select(Incident).where(Incident.dedup_key == dedup_key))
    if existing is not None:
        return to_incident_read(existing)

    incident = Incident(
        title=scenario.title,
        service=scenario.service,
        severity=scenario.severity,
        status=IncidentStatus.OPEN.value,
        dedup_key=dedup_key,
        scenario_id=scenario.id,
    )
    session.add(incident)
    await session.flush()
    await EventPublisher(settings).publish(
        session,
        incident.id,
        "incident.created",
        {
            "status": IncidentStatus.OPEN.value,
            "label": "Alert received",
            "scenario_id": scenario.id,
        },
        actor="demo-user",
    )
    await session.commit()
    await session.refresh(incident)
    dispatcher.dispatch(incident.id)
    return to_incident_read(incident)


@router.get("/incidents/{incident_id}", response_model=IncidentDetail)
async def get_incident(
    incident_id: str,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_app_settings),
) -> IncidentDetail:
    incident = await session.scalar(
        select(Incident)
        .where(Incident.id == incident_id)
        .options(
            selectinload(Incident.evidence),
            selectinload(Incident.events),
            selectinload(Incident.action_plan),
            selectinload(Incident.approvals),
            selectinload(Incident.executions),
            selectinload(Incident.workflow),
        )
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return to_incident_detail(incident, settings.llm_price_currency)


@router.post("/incidents/{incident_id}/approval", response_model=ApprovalRead)
async def decide_approval(
    incident_id: str,
    payload: ApprovalCreate,
    database: Database = Depends(get_database),
    dispatcher: AnalysisDispatcher = Depends(get_dispatcher),
    approver: User = Depends(require_role("approver")),
    settings: Settings = Depends(get_app_settings),
) -> ApprovalRead:
    actor = approver.username if settings.auth_enabled else payload.actor
    try:
        approval, created = await ApprovalService(database, settings).decide(
            incident_id,
            decision=payload.decision,
            actor=actor,
            reason=payload.reason,
        )
    except ApprovalExpiredError as exc:
        raise HTTPException(status_code=410, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if created:
        dispatcher.resume(incident_id, ApprovalService.graph_decision(approval))
    return ApprovalRead(
        id=approval.id,
        decision=approval.decision,
        actor=approval.actor,
        reason=approval.reason,
        plan_hash=approval.plan_hash,
        decided_at=approval.decided_at,
    )


@router.get("/incidents/{incident_id}/audit/verify")
async def verify_audit_chain(
    incident_id: str,
    database: Database = Depends(get_database),
    settings: Settings = Depends(get_app_settings),
) -> dict[str, Any]:
    async with database.session_factory() as session:
        if await session.get(Incident, incident_id) is None:
            raise HTTPException(status_code=404, detail="Incident not found")
    return await AuditChain(database, settings).verify(incident_id)


@router.get("/incidents/{incident_id}/events")
async def stream_incident_events(
    incident_id: str,
    request: Request,
    database: Database = Depends(get_database),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    after: int = Query(default=0, ge=0),
) -> EventSourceResponse:
    async with database.session_factory() as session:
        if await session.get(Incident, incident_id) is None:
            raise HTTPException(status_code=404, detail="Incident not found")

    cursor = max(after, int(last_event_id or 0))

    async def event_stream() -> AsyncIterator[dict[str, str]]:
        nonlocal cursor
        idle_rounds = 0
        while not await request.is_disconnected():
            async with database.session_factory() as session:
                events = (
                    await session.scalars(
                        select(IncidentEvent)
                        .where(
                            IncidentEvent.incident_id == incident_id,
                            IncidentEvent.id > cursor,
                        )
                        .order_by(IncidentEvent.id)
                    )
                ).all()
                incident_status = await session.scalar(
                    select(Incident.status).where(Incident.id == incident_id)
                )
            if events:
                idle_rounds = 0
                for event in events:
                    cursor = event.id
                    yield {
                        "id": str(event.id),
                        "event": event.event_type,
                        "data": json.dumps(
                            {
                                "id": event.id,
                                "event_type": event.event_type,
                                "data": event.data,
                                "created_at": ensure_local(event.created_at).isoformat(),
                            },
                            ensure_ascii=False,
                        ),
                    }
            else:
                idle_rounds += 1
            if (
                incident_status
                in {
                    IncidentStatus.RESOLVED.value,
                    IncidentStatus.REJECTED.value,
                    IncidentStatus.MANUAL_HANDOFF.value,
                    IncidentStatus.FAILED.value,
                }
                and idle_rounds >= 2
            ):
                yield {
                    "event": "stream.closed",
                    "data": json.dumps(
                        {"status": incident_status, "closed_at": now_local().isoformat()}
                    ),
                }
                break
            await asyncio.sleep(0.25)

    return EventSourceResponse(
        event_stream(),
        ping=10,
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
