"""Allowlisted client for the local synthetic diagnostic MCP server."""

import argparse
import asyncio
import json
from typing import Any

from mcp import Client
from pydantic import ValidationError

from opspilot.infrastructure.mcp_demo.catalog import (
    ALLOWED_TOOLS,
    ListDeploymentsArguments,
    SearchLogsArguments,
)

DEFAULT_PORT = 8765


def _validated_arguments(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name not in ALLOWED_TOOLS:
        raise ValueError(f"tool {name!r} is not allowlisted")
    schema = SearchLogsArguments if name == "search_logs" else ListDeploymentsArguments
    try:
        return schema.model_validate(arguments).model_dump()
    except ValidationError as exc:
        raise ValueError(f"invalid arguments for {name}") from exc


async def call_tool(
    name: str, arguments: dict[str, Any], *, port: int = DEFAULT_PORT
) -> list[dict[str, Any]]:
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    validated = _validated_arguments(name, arguments)
    async with asyncio.timeout(10):
        async with Client(
            f"http://127.0.0.1:{port}/mcp", read_timeout_seconds=10
        ) as client:
            result = await client.call_tool(name, validated)
    if result.is_error:
        raise RuntimeError(f"MCP tool {name!r} failed")
    content = next((item for item in result.content if item.type == "text"), None)
    if content is None:
        raise RuntimeError(f"MCP tool {name!r} returned no text result")
    return _decode_result(name, content.text)


def _decode_result(name: str, text: str) -> list[dict[str, Any]]:
    value = json.loads(text)
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise RuntimeError(f"MCP tool {name!r} returned an invalid result")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    subparsers = parser.add_subparsers(dest="tool", required=True)
    logs = subparsers.add_parser("search_logs")
    logs.add_argument("--service", required=True)
    logs.add_argument("--window-minutes", type=int, required=True)
    logs.add_argument("--limit", type=int, default=5)
    deployments = subparsers.add_parser("list_recent_deployments")
    deployments.add_argument("--service", required=True)
    deployments.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if args.tool == "search_logs":
        arguments = {
            "service": args.service,
            "window_minutes": args.window_minutes,
            "limit": args.limit,
        }
    else:
        arguments = {"service": args.service, "limit": args.limit}
    print(
        json.dumps(
            asyncio.run(call_tool(args.tool, arguments, port=args.port)), indent=2
        )
    )


if __name__ == "__main__":
    main()
