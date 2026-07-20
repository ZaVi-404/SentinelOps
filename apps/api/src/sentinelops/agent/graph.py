from contextlib import AbstractAsyncContextManager
from types import TracebackType
from typing import Any, Self, cast

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph

from ops_simulator import OpsSimulator
from sentinelops.agent.nodes import build_nodes
from sentinelops.agent.state import IncidentState
from sentinelops.application.runbooks import RunbookService
from sentinelops.core.config import Settings
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.llm.provider import create_reasoning_provider
from sentinelops.infrastructure.tools.client import (
    InProcessToolClient,
    MCPStdioToolClient,
    ToolClient,
)
from sentinelops.infrastructure.tools.registry import ToolRegistry


def build_incident_graph(
    simulator: OpsSimulator,
    registry: ToolRegistry,
    runbooks: RunbookService,
    settings: Settings,
    checkpointer: Any,
) -> Any:
    provider = create_reasoning_provider(settings, simulator)
    nodes = build_nodes(simulator, provider, registry, runbooks)
    builder = StateGraph(IncidentState)
    for name, node in nodes.items():
        builder.add_node(name, cast(Any, node))
    builder.add_edge(START, "normalize")
    builder.add_edge("normalize", "gather_evidence")
    builder.add_edge("gather_evidence", "hypothesize")
    builder.add_edge("hypothesize", "plan")
    builder.add_edge("plan", "policy_gate")
    builder.add_conditional_edges(
        "policy_gate",
        lambda state: "approval" if state["policy_decision"]["requires_approval"] else "postmortem",
        {"approval": "approval", "postmortem": "postmortem"},
    )
    builder.add_conditional_edges(
        "approval",
        lambda state: "execute" if state["approval"]["decision"] == "approved" else "postmortem",
        {"execute": "execute", "postmortem": "postmortem"},
    )
    builder.add_edge("execute", "verify")
    builder.add_edge("verify", "postmortem")
    builder.add_edge("postmortem", END)
    return builder.compile(checkpointer=checkpointer)


class GraphRuntime:
    def __init__(
        self,
        settings: Settings,
        simulator: OpsSimulator,
        database: Database,
    ) -> None:
        self._settings = settings
        self._simulator = simulator
        self._database = database
        self._checkpoint_manager: AbstractAsyncContextManager[Any] | None = None
        self._tool_manager: MCPStdioToolClient | None = None
        self.checkpointer: Any = None
        self.graph: Any = None

    async def __aenter__(self) -> Self:
        url = self._settings.checkpoint_database_url
        if url.startswith(("postgresql://", "postgres://")):
            self._checkpoint_manager = AsyncPostgresSaver.from_conn_string(url)
        else:
            self._checkpoint_manager = AsyncSqliteSaver.from_conn_string(url)
        self.checkpointer = await self._checkpoint_manager.__aenter__()
        await self.checkpointer.setup()

        if self._settings.tool_transport == "mcp_stdio":
            self._tool_manager = MCPStdioToolClient(self._settings.tool_timeout_seconds)
            client: ToolClient = await self._tool_manager.__aenter__()
        else:
            client = InProcessToolClient(self._simulator)
        registry = ToolRegistry(client, self._settings.tool_timeout_seconds)
        runbooks = RunbookService(self._database)
        self.graph = build_incident_graph(
            self._simulator,
            registry,
            runbooks,
            self._settings,
            self.checkpointer,
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._tool_manager is not None:
            await self._tool_manager.__aexit__(exc_type, exc_value, traceback)
        if self._checkpoint_manager is not None:
            await self._checkpoint_manager.__aexit__(exc_type, exc_value, traceback)
