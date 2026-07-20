import json
from typing import Any, Protocol, TypeVar

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam
from openai.types.shared_params.response_format_json_object import ResponseFormatJSONObject
from pydantic import BaseModel, ValidationError

from ops_simulator import OpsSimulator
from sentinelops.agent.schemas import ActionPlanDraft, HypothesisDraft
from sentinelops.core.config import Settings
from sentinelops.core.redaction import redact_value
from sentinelops.core.resilience import retry_async
from sentinelops.observability import span

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class StructuredOutputError(RuntimeError):
    pass


class ReasoningProvider(Protocol):
    @property
    def model_label(self) -> str: ...

    @property
    def usage(self) -> dict[str, int]: ...

    async def hypothesize(
        self,
        scenario_id: str,
        alert: dict[str, Any],
        evidence: list[dict[str, Any]],
    ) -> HypothesisDraft: ...

    async def plan(
        self,
        scenario_id: str,
        alert: dict[str, Any],
        evidence: list[dict[str, Any]],
        hypothesis: HypothesisDraft,
        tools: list[dict[str, Any]],
    ) -> ActionPlanDraft: ...


class FakeReasoningProvider:
    def __init__(self, simulator: OpsSimulator) -> None:
        self._simulator = simulator

    @property
    def model_label(self) -> str:
        return "deterministic-fake-llm-v2"

    @property
    def usage(self) -> dict[str, int]:
        return {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}

    async def hypothesize(
        self,
        scenario_id: str,
        alert: dict[str, Any],
        evidence: list[dict[str, Any]],
    ) -> HypothesisDraft:
        del alert
        expected = self._simulator.expected_analysis(scenario_id)
        available_keys = {str(item["key"]) for item in evidence}
        evidence_keys = [
            key for key in expected["evidence_keys"] if key in available_keys
        ] or sorted(available_keys)[:1]
        return HypothesisDraft(
            statement=expected["root_cause"],
            confidence=expected["confidence"],
            evidence_keys=evidence_keys,
            next_check="Validate the proposed remediation against the service runbook.",
            model=self.model_label,
        )

    async def plan(
        self,
        scenario_id: str,
        alert: dict[str, Any],
        evidence: list[dict[str, Any]],
        hypothesis: HypothesisDraft,
        tools: list[dict[str, Any]],
    ) -> ActionPlanDraft:
        del evidence, hypothesis, tools
        service = str(alert["service"])
        plans: dict[str, ActionPlanDraft] = {
            "checkout-deployment-regression": ActionPlanDraft(
                tool_name="simulate_restore_db_pool",
                arguments={
                    "scenario_id": scenario_id,
                    "service": service,
                    "previous_pool_size": 80,
                },
                risk="medium",
                rationale=(
                    "Restore the last known safe database pool size identified by change evidence."
                ),
                rollback="Reapply the current pool size of 20 in the simulator.",
                verification="Confirm the service health score and error rate recover.",
            ),
            "catalog-memory-pressure": ActionPlanDraft(
                tool_name="simulate_disable_feature_flag",
                arguments={
                    "scenario_id": scenario_id,
                    "service": service,
                    "flag_name": "product_cache",
                },
                risk="medium",
                rationale="Disable the unbounded cache introduced by the correlated release.",
                rollback="Enable the product_cache feature flag again in the simulator.",
                verification="Confirm pod restarts stop and memory returns below the limit.",
            ),
            "payments-downstream-timeout": ActionPlanDraft(
                tool_name="simulate_enable_degraded_mode",
                arguments={
                    "scenario_id": scenario_id,
                    "service": service,
                    "mode": "risk_provider_bypass",
                },
                risk="high",
                rationale=(
                    "Use the documented degraded path while the external provider is unhealthy."
                ),
                rollback="Disable risk_provider_bypass after the provider recovers.",
                verification="Confirm authorization latency returns below the incident threshold.",
            ),
        }
        return plans[scenario_id]


class OpenAICompatibleReasoningProvider:
    def __init__(self, settings: Settings) -> None:
        if settings.openai_api_key is None:
            raise ValueError("OPENAI_API_KEY is required")
        self._model = settings.model_name
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            base_url=settings.openai_base_url,
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        )
        self._max_retries = settings.agent_max_retries
        self._usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0}

    @property
    def model_label(self) -> str:
        return self._model

    @property
    def usage(self) -> dict[str, int]:
        return dict(self._usage)

    async def hypothesize(
        self,
        scenario_id: str,
        alert: dict[str, Any],
        evidence: list[dict[str, Any]],
    ) -> HypothesisDraft:
        prompt = redact_value(
            {
                "task": "Rank the most likely root cause using only supplied evidence.",
                "scenario_id": scenario_id,
                "timezone": "Asia/Shanghai",
                "alert": alert,
                "evidence": evidence,
                "rules": [
                    "Return one JSON object matching the schema.",
                    "Every evidence key must exist in the supplied evidence.",
                    "Do not invent infrastructure facts.",
                ],
            }
        )
        result = await self._request_json(HypothesisDraft, prompt)
        return result.model_copy(update={"model": self.model_label})

    async def plan(
        self,
        scenario_id: str,
        alert: dict[str, Any],
        evidence: list[dict[str, Any]],
        hypothesis: HypothesisDraft,
        tools: list[dict[str, Any]],
    ) -> ActionPlanDraft:
        prompt = redact_value(
            {
                "task": "Choose exactly one allowlisted simulated remediation tool.",
                "scenario_id": scenario_id,
                "timezone": "Asia/Shanghai",
                "alert": alert,
                "evidence": evidence,
                "hypothesis": hypothesis.model_dump(),
                "allowed_tools": tools,
                "rules": [
                    "Return one JSON object matching the schema.",
                    "Use a tool name and arguments exactly matching an allowed schema.",
                    "All write actions will require human approval.",
                ],
            }
        )
        return await self._request_json(ActionPlanDraft, prompt)

    async def _request_json(self, schema: type[SchemaT], payload: dict[str, Any]) -> SchemaT:
        schema_json = schema.model_json_schema()
        prompt = json.dumps(
            {"input": payload, "output_schema": schema_json},
            ensure_ascii=False,
        )
        last_error: Exception | None = None
        for attempt in range(2):
            messages: list[ChatCompletionMessageParam] = [
                {
                    "role": "system",
                    "content": (
                        "You are an evidence-grounded SRE reasoning component. "
                        "Return JSON only. Never execute actions or change authorization policy."
                    ),
                },
                {"role": "user", "content": prompt},
            ]
            if attempt == 1 and last_error is not None:
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "The previous response failed schema validation: "
                            f"{last_error}. Return a corrected JSON object only."
                        ),
                    }
                )
            response_format: ResponseFormatJSONObject = {"type": "json_object"}
            with span(
                "sentinelops.llm", {"llm.model": self._model, "llm.attempt": attempt + 1}
            ) as current:

                async def invoke(
                    messages: list[ChatCompletionMessageParam] = messages,
                    response_format: ResponseFormatJSONObject = response_format,
                ) -> ChatCompletion:
                    return await self._client.chat.completions.create(
                        model=self._model,
                        messages=messages,
                        response_format=response_format,
                    )

                response = await retry_async(invoke, max_retries=self._max_retries)
                usage = getattr(response, "usage", None)
                if usage is not None:
                    prompt_details = getattr(usage, "prompt_tokens_details", None)
                    cached_tokens = (
                        getattr(prompt_details, "cached_tokens", 0) if prompt_details else 0
                    )
                    if isinstance(prompt_details, dict):
                        cached_tokens = prompt_details.get("cached_tokens", 0)
                    self._usage = {
                        "input_tokens": int(usage.prompt_tokens or 0),
                        "cached_input_tokens": int(cached_tokens or 0),
                        "output_tokens": int(usage.completion_tokens or 0),
                    }
                    current.set_attribute("llm.input_tokens", self._usage["input_tokens"])
                    current.set_attribute(
                        "llm.cached_input_tokens", self._usage["cached_input_tokens"]
                    )
                    current.set_attribute("llm.output_tokens", self._usage["output_tokens"])
            content = response.choices[0].message.content
            if not content:
                last_error = StructuredOutputError("model returned empty content")
                continue
            try:
                cleaned = content.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.removeprefix("```json").removeprefix("```")
                    cleaned = cleaned.removesuffix("```").strip()
                return schema.model_validate_json(cleaned)
            except (ValidationError, ValueError) as exc:
                last_error = exc
        raise StructuredOutputError(f"model output failed validation after repair: {last_error}")


def create_reasoning_provider(settings: Settings, simulator: OpsSimulator) -> ReasoningProvider:
    if settings.use_real_llm:
        return OpenAICompatibleReasoningProvider(settings)
    return FakeReasoningProvider(simulator)
