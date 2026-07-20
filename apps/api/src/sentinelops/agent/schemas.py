import json
from hashlib import sha256
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class HypothesisDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rank: int = Field(default=1, ge=1, le=3)
    statement: str = Field(min_length=10, max_length=800)
    confidence: float = Field(ge=0, le=1)
    evidence_keys: list[str] = Field(min_length=1)
    counter_evidence_keys: list[str] = Field(default_factory=list)
    next_check: str = Field(min_length=5, max_length=500)
    model: str = "unknown"


class ActionPlanDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    arguments: dict[str, Any]
    risk: Literal["low", "medium", "high"]
    rationale: str = Field(min_length=10, max_length=1000)
    rollback: str = Field(min_length=5, max_length=1000)
    verification: str = Field(min_length=5, max_length=500)

    def plan_hash(self) -> str:
        payload = json.dumps(
            self.model_dump(),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return sha256(payload.encode()).hexdigest()


class PolicyDecision(BaseModel):
    outcome: Literal["allow", "approval", "deny"]
    reason: str
    requires_approval: bool
    validated_arguments: dict[str, Any] = Field(default_factory=dict)


class ApprovalDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    actor: str
    reason: str
    plan_hash: str


class VerificationResult(BaseModel):
    recovered: bool
    status: Literal["recovered", "not_recovered"]
    metric: str
    before: float
    after: float
    verified_at: str
