"""Token usage normalization and model cost calculation."""

from collections.abc import Mapping
from typing import Any


def _non_negative_int(value: Any) -> int:
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError):
        return 0


def normalize_llm_usage(usage: Mapping[str, Any] | None) -> dict[str, int]:
    """Return a safe, provider-neutral token usage shape."""
    if usage is None:
        usage = {}
    input_tokens = _non_negative_int(usage.get("input_tokens"))
    output_tokens = _non_negative_int(usage.get("output_tokens"))
    cached_input_tokens = min(_non_negative_int(usage.get("cached_input_tokens")), input_tokens)
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached_input_tokens,
    }


def estimate_llm_cost(
    usage: Mapping[str, Any] | None,
    *,
    input_price_per_1m: float | None,
    output_price_per_1m: float | None,
    cached_input_price_per_1m: float | None,
) -> float:
    """Estimate cost when prices are expressed in currency units per 1M tokens."""
    normalized = normalize_llm_usage(usage)
    cached_tokens = normalized["cached_input_tokens"]
    uncached_tokens = normalized["input_tokens"] - cached_tokens
    input_price = input_price_per_1m or 0.0
    output_price = output_price_per_1m or 0.0
    cached_price = (
        cached_input_price_per_1m if cached_input_price_per_1m is not None else input_price
    )
    return (
        uncached_tokens * input_price
        + cached_tokens * cached_price
        + normalized["output_tokens"] * output_price
    ) / 1_000_000
