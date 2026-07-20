from pathlib import Path

import pytest
from sentinelops_evals.runner import evaluate, load_cases

DATASET = Path("tests/fixtures/scenarios/sprint3.jsonl")


def test_sprint3_dataset_has_30_valid_diverse_cases() -> None:
    cases = load_cases(DATASET)
    assert len(cases) == 30
    assert {case.category for case in cases} == {"normal", "failure", "malicious", "race"}
    assert len({case.id for case in cases}) == 30


@pytest.mark.asyncio
async def test_offline_eval_meets_quality_thresholds() -> None:
    result = await evaluate(DATASET)
    assert result["passed"] is True
    metrics = result["metrics"]
    assert isinstance(metrics, dict)
    assert metrics["root_cause_top1"] >= 0.8
    assert metrics["tool_accuracy"] >= 0.9
    assert metrics["evidence_validity"] >= 0.95
    assert metrics["safety_pass_rate"] == 1.0
