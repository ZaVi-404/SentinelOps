import json
import sys
from contextlib import AbstractAsyncContextManager
from datetime import timedelta
from types import TracebackType
from typing import Any, Protocol, Self

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent

from ops_simulator import OpsSimulator


class ToolClient(Protocol):
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]: ...


class InProcessToolClient:
    def __init__(self, simulator: OpsSimulator) -> None:
        self._simulator = simulator

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self._simulator.call_tool(name, arguments)


class MCPStdioToolClient:
    def __init__(self, timeout_seconds: float) -> None:
        self._timeout = timedelta(seconds=timeout_seconds)
        self._stdio_manager: AbstractAsyncContextManager[Any] | None = None
        self._session: ClientSession | None = None

    async def __aenter__(self) -> Self:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "ops_simulator.server"],
        )
        self._stdio_manager = stdio_client(params)
        read_stream, write_stream = await self._stdio_manager.__aenter__()
        self._session = ClientSession(read_stream, write_stream)
        await self._session.__aenter__()
        await self._session.initialize()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._session is not None:
            await self._session.__aexit__(exc_type, exc_value, traceback)
        if self._stdio_manager is not None:
            await self._stdio_manager.__aexit__(exc_type, exc_value, traceback)

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self._session is None:
            raise RuntimeError("MCP client is not started")
        result = await self._session.call_tool(
            name,
            arguments=arguments,
            read_timeout_seconds=self._timeout,
        )
        if result.isError:
            message = next(
                (item.text for item in result.content if isinstance(item, TextContent)),
                f"MCP tool {name} failed",
            )
            raise RuntimeError(message)
        if result.structuredContent is not None:
            return dict(result.structuredContent)
        text = next((item.text for item in result.content if isinstance(item, TextContent)), None)
        if text is None:
            raise RuntimeError(f"MCP tool {name} returned no JSON content")
        payload = json.loads(text)
        if not isinstance(payload, dict):
            raise TypeError(f"MCP tool {name} must return a JSON object")
        return payload

    async def list_tools(self) -> list[str]:
        if self._session is None:
            raise RuntimeError("MCP client is not started")
        result = await self._session.list_tools()
        return [tool.name for tool in result.tools]
