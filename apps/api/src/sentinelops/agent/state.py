from typing import Any, TypedDict


class IncidentState(TypedDict, total=False):
    incident_id: str
    scenario_id: str
    alert: dict[str, Any]
    normalized_alert: dict[str, Any]
    evidence: list[dict[str, Any]]
    hypothesis: dict[str, Any]
    action_plan: dict[str, Any]
    plan_hash: str
    policy_decision: dict[str, Any]
    approval: dict[str, Any]
    action_result: dict[str, Any]
    idempotency_key: str
    verification: dict[str, Any]
    postmortem: str
    correlation_id: str
    usage: dict[str, int]
    degradation: str
    status: str
