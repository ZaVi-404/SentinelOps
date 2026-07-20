import asyncio
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from sentinelops.infrastructure.tools.client import ToolClient
from sentinelops.observability import span


class ScenarioArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str


class RestorePoolArgs(ScenarioArgs):
    service: str
    previous_pool_size: int = Field(ge=10, le=200)
    idempotency_key: str | None = None


class DisableFlagArgs(ScenarioArgs):
    service: str
    flag_name: str = Field(min_length=2, max_length=80)
    idempotency_key: str | None = None


class DegradedModeArgs(ScenarioArgs):
    service: str
    mode: Literal["risk_provider_bypass"]
    idempotency_key: str | None = None


class VerifyArgs(ScenarioArgs):
    action_result: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    description: str
    arguments_model: type[BaseModel]
    mode: Literal["read", "write"]
    risk: Literal["low", "medium", "high"]


class ToolRegistry:
    def __init__(self, client: ToolClient, timeout_seconds: float) -> None:
        self._client = client
        self._timeout = timeout_seconds
        self._specs = {
            "get_metrics": ToolSpec(
                "get_metrics", "Query service metrics", ScenarioArgs, "read", "low"
            ),
            "search_logs": ToolSpec(
                "search_logs", "Search service logs", ScenarioArgs, "read", "low"
            ),
            "get_recent_changes": ToolSpec(
                "get_recent_changes", "Read recent deployments", ScenarioArgs, "read", "low"
            ),
            "simulate_restore_db_pool": ToolSpec(
                "simulate_restore_db_pool",
                "Restore the previous database pool size in the simulator",
                RestorePoolArgs,
                "write",
                "medium",
            ),
            "simulate_disable_feature_flag": ToolSpec(
                "simulate_disable_feature_flag",
                "Disable a feature flag in the simulator",
                DisableFlagArgs,
                "write",
                "medium",
            ),
            "simulate_enable_degraded_mode": ToolSpec(
                "simulate_enable_degraded_mode",
                "Enable the documented degraded mode in the simulator",
                DegradedModeArgs,
                "write",
                "high",
            ),
            "verify_recovery": ToolSpec(
                "verify_recovery", "Verify service recovery", VerifyArgs, "read", "low"
            ),
        }

    def get(self, name: str) -> ToolSpec:
        try:
            return self._specs[name]
        except KeyError as exc:
            raise ValueError(f"tool is not allowlisted: {name}") from exc

    def validate_arguments(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        spec = self.get(name)
        return spec.arguments_model.model_validate(arguments).model_dump(exclude_none=True)

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        validated = self.validate_arguments(name, arguments)
        with span("sentinelops.tool", {"tool.name": name, "tool.mode": self.get(name).mode}):
            return await asyncio.wait_for(
                self._client.call_tool(name, validated),
                timeout=self._timeout,
            )

    def write_tool_context(self) -> list[dict[str, Any]]:
        return [
            {
                "name": spec.name,
                "description": spec.description,
                "risk": spec.risk,
                "arguments_schema": spec.arguments_model.model_json_schema(),
            }
            for spec in self._specs.values()
            if spec.mode == "write"
        ]
