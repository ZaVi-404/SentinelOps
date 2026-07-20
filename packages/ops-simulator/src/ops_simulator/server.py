from typing import Any

from mcp.server.fastmcp import FastMCP

from ops_simulator.simulator import OpsSimulator

mcp = FastMCP("sentinelops-ops-simulator", json_response=True)
simulator = OpsSimulator()


@mcp.tool()
def get_metrics(scenario_id: str) -> dict[str, Any]:
    """Return metric evidence for a deterministic incident scenario."""
    return simulator.call_tool("get_metrics", {"scenario_id": scenario_id})


@mcp.tool()
def search_logs(scenario_id: str) -> dict[str, Any]:
    """Return log evidence for a deterministic incident scenario."""
    return simulator.call_tool("search_logs", {"scenario_id": scenario_id})


@mcp.tool()
def get_recent_changes(scenario_id: str) -> dict[str, Any]:
    """Return recent deployment or configuration change evidence."""
    return simulator.call_tool("get_recent_changes", {"scenario_id": scenario_id})


@mcp.tool()
def simulate_restore_db_pool(
    scenario_id: str,
    service: str,
    previous_pool_size: int,
    idempotency_key: str,
) -> dict[str, Any]:
    """Simulate restoring a service database pool configuration."""
    return simulator.call_tool(
        "simulate_restore_db_pool",
        {
            "scenario_id": scenario_id,
            "service": service,
            "previous_pool_size": previous_pool_size,
            "idempotency_key": idempotency_key,
        },
    )


@mcp.tool()
def simulate_disable_feature_flag(
    scenario_id: str,
    service: str,
    flag_name: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """Simulate disabling a feature flag for a service."""
    return simulator.call_tool(
        "simulate_disable_feature_flag",
        {
            "scenario_id": scenario_id,
            "service": service,
            "flag_name": flag_name,
            "idempotency_key": idempotency_key,
        },
    )


@mcp.tool()
def simulate_enable_degraded_mode(
    scenario_id: str,
    service: str,
    mode: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """Simulate enabling a documented degraded service mode."""
    return simulator.call_tool(
        "simulate_enable_degraded_mode",
        {
            "scenario_id": scenario_id,
            "service": service,
            "mode": mode,
            "idempotency_key": idempotency_key,
        },
    )


@mcp.tool()
def verify_recovery(scenario_id: str, action_result: dict[str, Any]) -> dict[str, Any]:
    """Verify whether the simulated remediation recovered the scenario."""
    return simulator.call_tool(
        "verify_recovery",
        {"scenario_id": scenario_id, "action_result": action_result},
    )


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
