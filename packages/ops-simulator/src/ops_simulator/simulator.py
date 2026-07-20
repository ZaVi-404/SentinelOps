from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
from typing import Any
from zoneinfo import ZoneInfo

from ops_simulator.models import Scenario, ScenarioSummary
from ops_simulator.scenarios import SCENARIOS


class ScenarioNotFoundError(KeyError):
    pass


class OpsSimulator:
    def __init__(self) -> None:
        self._scenarios = {scenario.id: scenario for scenario in SCENARIOS}

    def list_scenarios(self) -> list[ScenarioSummary]:
        return [
            ScenarioSummary(
                id=scenario.id,
                title=scenario.title,
                service=scenario.service,
                severity=scenario.severity,
                description=scenario.description,
            )
            for scenario in self._scenarios.values()
        ]

    def get_scenario(self, scenario_id: str) -> Scenario:
        try:
            return self._scenarios[scenario_id]
        except KeyError as exc:
            raise ScenarioNotFoundError(scenario_id) from exc

    def collect_evidence(self, scenario_id: str, *, seed: int = 0) -> list[dict[str, Any]]:
        scenario = self.get_scenario(scenario_id)
        evidence: list[dict[str, Any]] = []
        for fixture in scenario.evidence:
            item = asdict(fixture)
            item["fingerprint"] = sha256(
                f"{scenario_id}:{seed}:{fixture.key}:{fixture.content}".encode()
            ).hexdigest()
            evidence.append(item)
        return evidence

    def expected_analysis(self, scenario_id: str) -> dict[str, Any]:
        scenario = self.get_scenario(scenario_id)
        return {
            "root_cause": scenario.root_cause,
            "confidence": scenario.confidence,
            "summary": scenario.summary,
            "evidence_keys": [item.key for item in scenario.evidence],
        }

    def collect_kind(self, scenario_id: str, kind: str) -> dict[str, Any]:
        for item in self.collect_evidence(scenario_id, seed=0):
            if item["kind"] == kind:
                return item
        raise ValueError(f"scenario {scenario_id} has no {kind} evidence")

    def execute_action(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        idempotency_key: str,
    ) -> dict[str, Any]:
        expected = {
            "checkout-deployment-regression": "simulate_restore_db_pool",
            "catalog-memory-pressure": "simulate_disable_feature_flag",
            "payments-downstream-timeout": "simulate_enable_degraded_mode",
        }
        scenario_id = str(arguments["scenario_id"])
        if expected.get(scenario_id) != tool_name:
            raise ValueError(f"{tool_name} is not valid for scenario {scenario_id}")
        return {
            "status": "completed",
            "tool_name": tool_name,
            "idempotency_key": idempotency_key,
            "service": arguments["service"],
            "effect": "The simulated remediation was applied.",
            "executed_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
        }

    def verify_recovery(
        self,
        scenario_id: str,
        action_result: dict[str, Any],
    ) -> dict[str, Any]:
        expected = {
            "checkout-deployment-regression": "simulate_restore_db_pool",
            "catalog-memory-pressure": "simulate_disable_feature_flag",
            "payments-downstream-timeout": "simulate_enable_degraded_mode",
        }
        recovered = action_result.get("status") == "completed" and action_result.get(
            "tool_name"
        ) == expected.get(scenario_id)
        return {
            "recovered": recovered,
            "status": "recovered" if recovered else "not_recovered",
            "metric": "service_health_score",
            "before": 0.31,
            "after": 0.98 if recovered else 0.35,
            "verified_at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(),
        }

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "get_metrics":
            return self.collect_kind(str(arguments["scenario_id"]), "metric")
        if name == "search_logs":
            return self.collect_kind(str(arguments["scenario_id"]), "log")
        if name == "get_recent_changes":
            return self.collect_kind(str(arguments["scenario_id"]), "change")
        if name in {
            "simulate_restore_db_pool",
            "simulate_disable_feature_flag",
            "simulate_enable_degraded_mode",
        }:
            return self.execute_action(
                name,
                arguments,
                idempotency_key=str(arguments["idempotency_key"]),
            )
        if name == "verify_recovery":
            return self.verify_recovery(
                str(arguments["scenario_id"]),
                dict(arguments["action_result"]),
            )
        raise ValueError(f"unknown tool: {name}")
