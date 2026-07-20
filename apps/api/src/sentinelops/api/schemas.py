from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from sentinelops.core.time import ensure_local

LocalDateTime = Annotated[
    datetime,
    PlainSerializer(lambda value: ensure_local(value).isoformat(), return_type=str),
]


class ScenarioRead(BaseModel):
    id: str
    title: str
    service: str
    severity: str
    description: str


class IncidentCreate(BaseModel):
    scenario_id: str
    dedup_key: str | None = Field(default=None, min_length=4, max_length=255)


class ApprovalCreate(BaseModel):
    decision: Literal["approved", "rejected"]
    actor: str = Field(min_length=2, max_length=120)
    reason: str = Field(min_length=3, max_length=1000)


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=200)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    role: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: UserRead


class AuthConfigRead(BaseModel):
    enabled: bool
    issuer: str
    audience: str


class RunbookCreate(BaseModel):
    service: str = Field(min_length=2, max_length=120)
    title: str = Field(min_length=3, max_length=240)
    content: str = Field(min_length=20, max_length=50_000)
    source_key: str = Field(min_length=3, max_length=160)
    version: int = Field(default=1, ge=1)


class RunbookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    service: str
    title: str
    version: int
    source_key: str
    created_at: LocalDateTime


class EvidenceRead(BaseModel):
    id: str
    kind: str
    source: str
    title: str
    content: str
    metadata: dict[str, Any]
    collected_at: LocalDateTime


class IncidentEventRead(BaseModel):
    id: int
    event_type: str
    data: dict[str, Any]
    created_at: LocalDateTime


class ActionPlanRead(BaseModel):
    id: str
    tool_name: str
    arguments: dict[str, Any]
    risk: str
    rationale: str
    rollback: str
    verification: str
    plan_hash: str
    status: str
    expires_at: LocalDateTime
    created_at: LocalDateTime


class ApprovalRead(BaseModel):
    id: str
    decision: str
    actor: str
    reason: str
    plan_hash: str
    decided_at: LocalDateTime


class ActionExecutionRead(BaseModel):
    id: str
    idempotency_key: str
    tool_name: str
    request: dict[str, Any]
    result: dict[str, Any] | None
    status: str
    created_at: LocalDateTime
    completed_at: LocalDateTime | None


class IncidentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    service: str
    severity: str
    status: str
    scenario_id: str
    summary: str | None
    postmortem: str | None
    created_at: LocalDateTime
    updated_at: LocalDateTime


class IncidentDetail(IncidentRead):
    evidence: list[EvidenceRead]
    events: list[IncidentEventRead]
    action_plan: ActionPlanRead | None
    approvals: list[ApprovalRead]
    executions: list[ActionExecutionRead]
    workflow: "WorkflowRead | None"


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    thread_id: str
    correlation_id: str
    status: str
    last_node: str | None
    error: str | None
    llm_input_tokens: int
    llm_cached_input_tokens: int
    llm_output_tokens: int
    estimated_cost: float
    cost_currency: str = "CNY"
    degradation: str | None
    created_at: LocalDateTime
    updated_at: LocalDateTime


class HealthRead(BaseModel):
    status: str
    service: str
    version: str
    dependencies: dict[str, str] | None = None
