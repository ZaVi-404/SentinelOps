import pytest

from sentinelops.infrastructure.tools.client import MCPStdioToolClient


@pytest.mark.integration
async def test_mcp_stdio_list_and_call_contract() -> None:
    async with MCPStdioToolClient(timeout_seconds=10) as client:
        tools = await client.list_tools()
        assert {
            "get_metrics",
            "search_logs",
            "get_recent_changes",
            "simulate_restore_db_pool",
            "simulate_disable_feature_flag",
            "simulate_enable_degraded_mode",
            "verify_recovery",
        }.issubset(tools)
        metric = await client.call_tool(
            "get_metrics",
            {"scenario_id": "checkout-deployment-regression"},
        )
        assert metric["kind"] == "metric"
        assert metric["key"] == "checkout-error-rate"
