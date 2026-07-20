import asyncio
from collections.abc import Callable
from hashlib import sha256
from typing import Any

from langgraph.types import interrupt

from ops_simulator import OpsSimulator
from sentinelops.agent.schemas import ActionPlanDraft, ApprovalDecision, HypothesisDraft
from sentinelops.agent.state import IncidentState
from sentinelops.application.runbooks import RunbookService
from sentinelops.core.redaction import sanitize_evidence
from sentinelops.domain.policy import PolicyEngine
from sentinelops.infrastructure.llm.provider import ReasoningProvider
from sentinelops.infrastructure.tools.registry import ToolRegistry

Node = Callable[[IncidentState], Any]


def build_nodes(
    simulator: OpsSimulator,
    provider: ReasoningProvider,
    registry: ToolRegistry,
    runbooks: RunbookService,
) -> dict[str, Node]:
    def normalize(state: IncidentState) -> dict[str, Any]:
        alert = state["alert"]
        return {
            "normalized_alert": {
                "title": str(alert["title"]).strip(),
                "service": str(alert["service"]).strip().lower(),
                "severity": str(alert["severity"]).strip().lower(),
                "source": "ops-simulator",
            },
            "status": "normalized",
        }

    async def gather_evidence(state: IncidentState) -> dict[str, Any]:
        scenario_id = state["scenario_id"]
        service = str(state["normalized_alert"]["service"])

        async def safe_tool(name: str) -> dict[str, Any]:
            try:
                return await registry.call(name, {"scenario_id": scenario_id})
            except Exception as exc:
                return {
                    "key": f"{name}:unavailable",
                    "kind": "error",
                    "source": name,
                    "title": f"{name} unavailable",
                    "content": type(exc).__name__,
                    "metadata": {"degraded": True},
                }

        metric, log, change, runbook_matches = await asyncio.gather(
            safe_tool("get_metrics"),
            safe_tool("search_logs"),
            safe_tool("get_recent_changes"),
            runbooks.search(
                f"{state['normalized_alert']['title']} {service}",
                service=service,
                top_k=1,
            ),
        )
        return {
            "evidence": sanitize_evidence([metric, log, change, *runbook_matches]),
            "status": "evidence_collected",
        }

    async def hypothesize(state: IncidentState) -> dict[str, Any]:
        draft = await provider.hypothesize(
            state["scenario_id"],
            state["normalized_alert"],
            state["evidence"],
        )
        valid_keys = {str(item["key"]) for item in state["evidence"]}
        if not set(draft.evidence_keys).issubset(valid_keys):
            raise ValueError("hypothesis referenced evidence outside the collected context")
        return {
            "hypothesis": draft.model_dump(),
            "usage": provider.usage,
            "status": "hypothesis_ready",
        }

    async def plan(state: IncidentState) -> dict[str, Any]:
        draft = await provider.plan(
            state["scenario_id"],
            state["normalized_alert"],
            state["evidence"],
            HypothesisDraft.model_validate(state["hypothesis"]),
            registry.write_tool_context(),
        )
        return {
            "action_plan": draft.model_dump(),
            "plan_hash": draft.plan_hash(),
            "usage": provider.usage,
            "status": "plan_ready",
        }

    def policy_gate(state: IncidentState) -> dict[str, Any]:
        decision = PolicyEngine(registry).evaluate(
            ActionPlanDraft.model_validate(state["action_plan"])
        )
        return {"policy_decision": decision.model_dump(), "status": decision.outcome}

    def approval(state: IncidentState) -> dict[str, Any]:
        raw = interrupt(
            {
                "incident_id": state["incident_id"],
                "plan_hash": state["plan_hash"],
                "action_plan": state["action_plan"],
                "policy_decision": state["policy_decision"],
            }
        )
        decision = ApprovalDecision.model_validate(raw)
        if decision.plan_hash != state["plan_hash"]:
            raise ValueError("approval does not match the immutable action plan")
        return {"approval": decision.model_dump(), "status": decision.decision}

    async def execute(state: IncidentState) -> dict[str, Any]:
        plan = ActionPlanDraft.model_validate(state["action_plan"])
        arguments = dict(state["policy_decision"]["validated_arguments"])
        idempotency_key = sha256(
            f"{state['incident_id']}:{state['plan_hash']}".encode()
        ).hexdigest()
        arguments["idempotency_key"] = idempotency_key
        result = await registry.call(plan.tool_name, arguments)
        return {
            "action_result": result,
            "idempotency_key": idempotency_key,
            "status": "executed",
        }

    async def verify(state: IncidentState) -> dict[str, Any]:
        result = await registry.call(
            "verify_recovery",
            {
                "scenario_id": state["scenario_id"],
                "action_result": state["action_result"],
            },
        )
        return {
            "verification": result,
            "status": "recovered" if result["recovered"] else "manual_handoff",
        }

    def postmortem(state: IncidentState) -> dict[str, Any]:
        expected = simulator.expected_analysis(state["scenario_id"])
        verification = state.get("verification")
        approval_decision = state.get("approval", {}).get("decision", "not_required")
        outcome = (
            "Recovered after the approved simulated remediation."
            if verification and verification.get("recovered")
            else "Automation stopped safely; manual ownership is required."
        )
        if approval_decision == "rejected":
            outcome = "The proposed remediation was rejected and was not executed."
        report = (
            "## Incident summary\n\n"
            f"{expected['summary']}\n\n"
            "## Root cause\n\n"
            f"{state['hypothesis']['statement']}\n\n"
            "## Controlled action\n\n"
            f"Approval: {approval_decision}. {outcome}\n\n"
            "## Evidence\n\n"
            f"{len(state.get('evidence', []))} source-linked records were evaluated."
        )
        return {"postmortem": report, "status": "completed"}

    return {
        "normalize": normalize,
        "gather_evidence": gather_evidence,
        "hypothesize": hypothesize,
        "plan": plan,
        "policy_gate": policy_gate,
        "approval": approval,
        "execute": execute,
        "verify": verify,
        "postmortem": postmortem,
    }
