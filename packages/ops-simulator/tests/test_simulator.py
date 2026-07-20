import pytest

from ops_simulator import OpsSimulator, ScenarioNotFoundError


def test_exposes_three_distinct_scenarios() -> None:
    simulator = OpsSimulator()

    scenarios = simulator.list_scenarios()

    assert len(scenarios) == 3
    assert len({scenario.id for scenario in scenarios}) == 3
    assert {scenario.severity for scenario in scenarios} == {"critical", "high", "medium"}


@pytest.mark.parametrize(
    "scenario_id",
    [
        "checkout-deployment-regression",
        "catalog-memory-pressure",
        "payments-downstream-timeout",
    ],
)
def test_evidence_is_deterministic_for_same_seed(scenario_id: str) -> None:
    simulator = OpsSimulator()

    first = simulator.collect_evidence(scenario_id, seed=42)
    second = simulator.collect_evidence(scenario_id, seed=42)

    assert first == second
    assert {item["kind"] for item in first} == {"metric", "log", "change", "runbook"}


def test_unknown_scenario_is_rejected() -> None:
    with pytest.raises(ScenarioNotFoundError):
        OpsSimulator().get_scenario("missing")
