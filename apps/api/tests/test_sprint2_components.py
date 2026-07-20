from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from ops_simulator import OpsSimulator
from sentinelops.agent.schemas import ActionPlanDraft
from sentinelops.core.config import Settings
from sentinelops.domain.policy import PolicyEngine
from sentinelops.infrastructure.llm.provider import (
    FakeReasoningProvider,
    OpenAICompatibleReasoningProvider,
)
from sentinelops.infrastructure.tools.client import InProcessToolClient
from sentinelops.infrastructure.tools.registry import ToolRegistry


def registry() -> ToolRegistry:
    return ToolRegistry(InProcessToolClient(OpsSimulator()), timeout_seconds=1)


def test_policy_requires_approval_and_fails_closed() -> None:
    engine = PolicyEngine(registry())
    allowed = engine.evaluate(
        ActionPlanDraft(
            tool_name="simulate_restore_db_pool",
            arguments={
                "scenario_id": "checkout-deployment-regression",
                "service": "checkout-api",
                "previous_pool_size": 80,
            },
            risk="medium",
            rationale="Restore the last known safe pool configuration.",
            rollback="Reapply pool size 20.",
            verification="Verify the error rate.",
        )
    )
    assert allowed.outcome == "approval"
    assert allowed.requires_approval

    denied = engine.evaluate(
        ActionPlanDraft(
            tool_name="delete_production_cluster",
            arguments={},
            risk="high",
            rationale="This unknown action must never be accepted.",
            rollback="No rollback exists.",
            verification="It must be denied.",
        )
    )
    assert denied.outcome == "deny"


@pytest.mark.asyncio
async def test_fake_provider_produces_schema_valid_output() -> None:
    simulator = OpsSimulator()
    provider = FakeReasoningProvider(simulator)
    evidence = simulator.collect_evidence("checkout-deployment-regression")
    hypothesis = await provider.hypothesize(
        "checkout-deployment-regression",
        {"service": "checkout-api"},
        evidence,
    )
    plan = await provider.plan(
        "checkout-deployment-regression",
        {"service": "checkout-api"},
        evidence,
        hypothesis,
        registry().write_tool_context(),
    )
    assert plan.tool_name == "simulate_restore_db_pool"
    assert len(plan.plan_hash()) == 64


def test_tool_arguments_reject_extra_or_out_of_range_values() -> None:
    with pytest.raises(ValidationError):
        registry().validate_arguments(
            "simulate_restore_db_pool",
            {
                "scenario_id": "checkout-deployment-regression",
                "service": "checkout-api",
                "previous_pool_size": 999,
                "shell": "rm -rf /",
            },
        )


@pytest.mark.asyncio
async def test_real_provider_repairs_invalid_json_once() -> None:
    class FakeCompletions:
        def __init__(self) -> None:
            self.calls = 0

        async def create(self, **_kwargs: object) -> object:
            self.calls += 1
            content = (
                "not-json"
                if self.calls == 1
                else '{"statement":"Database pool exhaustion caused elevated errors.",'
                '"confidence":0.9,"evidence_keys":["metric-1"],'
                '"next_check":"Verify the pool wait metric."}'
            )
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
            )

    provider = OpenAICompatibleReasoningProvider(
        Settings(llm_mode="real", openai_api_key="test-only", model_name="test-model")
    )
    completions = FakeCompletions()
    provider._client = SimpleNamespace(  # type: ignore[assignment]
        chat=SimpleNamespace(completions=completions)
    )
    result = await provider.hypothesize(
        "test-scenario",
        {"service": "checkout-api"},
        [{"key": "metric-1", "content": "pool exhausted"}],
    )
    assert result.confidence == 0.9
    assert result.model == "test-model"
    assert completions.calls == 2
