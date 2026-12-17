"""Run the synthetic diagnostic MCP server on loopback."""

import argparse
import json

from mcp.server.mcpserver import MCPServer

from opspilot.infrastructure.mcp_demo.catalog import (
    ResultLimit,
    ServiceName,
    WindowMinutes,
    call_local_tool,
)

server = MCPServer("opspilot-synthetic-diagnostics", version="0.1.0")


@server.tool(name="search_logs")
async def search_logs_tool(
    service: ServiceName,
    window_minutes: WindowMinutes,
    limit: ResultLimit = 5,
) -> str:
    """Search bounded synthetic logs for one service and recent time window."""
    return json.dumps(
        call_local_tool(
            "search_logs",
            {"service": service, "window_minutes": window_minutes, "limit": limit},
        )
    )


@server.tool(name="list_recent_deployments")
async def list_recent_deployments_tool(
    service: ServiceName,
    limit: ResultLimit = 5,
) -> str:
    """List bounded synthetic deployments for one service."""
    return json.dumps(
        call_local_tool("list_recent_deployments", {"service": service, "limit": limit})
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server.run(
        "streamable-http",
        host="127.0.0.1",
        port=args.port,
        streamable_http_path="/mcp",
        stateless_http=True,
    )


if __name__ == "__main__":
    main()
