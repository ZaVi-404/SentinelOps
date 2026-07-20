from pydantic import ValidationError

from sentinelops.agent.schemas import ActionPlanDraft, PolicyDecision
from sentinelops.infrastructure.tools.registry import ToolRegistry


class PolicyEngine:
    """Fail-closed deterministic authorization for model-proposed actions."""

    def __init__(self, registry: ToolRegistry) -> None:
        self._registry = registry

    def evaluate(self, plan: ActionPlanDraft) -> PolicyDecision:
        try:
            spec = self._registry.get(plan.tool_name)
            arguments = self._registry.validate_arguments(plan.tool_name, plan.arguments)
        except (ValueError, ValidationError) as exc:
            return PolicyDecision(
                outcome="deny",
                reason=f"Tool or arguments rejected by allowlist policy: {exc}",
                requires_approval=False,
            )
        if spec.mode == "write":
            return PolicyDecision(
                outcome="approval",
                reason="All simulated write actions require explicit human approval.",
                requires_approval=True,
                validated_arguments=arguments,
            )
        return PolicyDecision(
            outcome="allow",
            reason="Allowlisted read-only operation.",
            requires_approval=False,
            validated_arguments=arguments,
        )
