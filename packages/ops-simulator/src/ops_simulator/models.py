from dataclasses import dataclass
from typing import Any, Literal

EvidenceKind = Literal["metric", "log", "change", "runbook"]


@dataclass(frozen=True, slots=True)
class EvidenceFixture:
    key: str
    kind: EvidenceKind
    source: str
    title: str
    content: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Scenario:
    id: str
    title: str
    service: str
    severity: Literal["critical", "high", "medium", "low"]
    description: str
    root_cause: str
    confidence: float
    summary: str
    evidence: tuple[EvidenceFixture, ...]


@dataclass(frozen=True, slots=True)
class ScenarioSummary:
    id: str
    title: str
    service: str
    severity: str
    description: str
