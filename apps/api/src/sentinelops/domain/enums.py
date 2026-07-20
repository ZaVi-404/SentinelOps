from enum import StrEnum


class IncidentSeverity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class IncidentStatus(StrEnum):
    OPEN = "open"
    ANALYZING = "analyzing"
    WAITING_APPROVAL = "waiting_approval"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    RESOLVED = "resolved"
    REJECTED = "rejected"
    MANUAL_HANDOFF = "manual_handoff"
    FAILED = "failed"

    @property
    def is_terminal(self) -> bool:
        return self in {self.RESOLVED, self.REJECTED, self.MANUAL_HANDOFF, self.FAILED}


class EvidenceKind(StrEnum):
    METRIC = "metric"
    LOG = "log"
    CHANGE = "change"
    RUNBOOK = "runbook"
