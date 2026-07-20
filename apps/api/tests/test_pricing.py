import pytest
from pydantic import ValidationError

from sentinelops.core.config import Settings
from sentinelops.core.pricing import estimate_llm_cost, normalize_llm_usage


def test_cached_tokens_use_cached_price_and_are_capped() -> None:
    usage = normalize_llm_usage(
        {"input_tokens": 1_000_000, "cached_input_tokens": 1_200_000, "output_tokens": 500_000}
    )

    assert usage["cached_input_tokens"] == 1_000_000
    assert estimate_llm_cost(
        usage,
        input_price_per_1m=0.06,
        cached_input_price_per_1m=0.006,
        output_price_per_1m=0.36,
    ) == pytest.approx(0.186)


def test_missing_cached_price_falls_back_to_input_price() -> None:
    assert estimate_llm_cost(
        {"input_tokens": 1_000_000, "cached_input_tokens": 500_000, "output_tokens": 0},
        input_price_per_1m=0.06,
        cached_input_price_per_1m=None,
        output_price_per_1m=0.36,
    ) == pytest.approx(0.06)


def test_price_currency_is_normalized_and_validated() -> None:
    assert Settings(llm_price_currency=" usd ").llm_price_currency == "USD"
    with pytest.raises(ValidationError):
        Settings(llm_price_currency="yuan")
