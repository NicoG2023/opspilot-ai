"""Allowlisted, deterministic diagnostic functions for the local MCP demo."""

import json
from importlib.resources import files
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field

ServiceName = Annotated[str, Field(min_length=1, max_length=100)]
WindowMinutes = Annotated[int, Field(ge=1, le=60)]
ResultLimit = Annotated[int, Field(ge=1, le=20)]


class SearchLogsArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service: ServiceName
    window_minutes: WindowMinutes
    limit: ResultLimit = 5


class ListDeploymentsArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service: ServiceName
    limit: ResultLimit = 5


_DATA = json.loads(
    files(__package__).joinpath("synthetic_diagnostics.json").read_text()
)
ALLOWED_TOOLS = frozenset({"search_logs", "list_recent_deployments"})


def search_logs(
    service: str, window_minutes: int, limit: int = 5
) -> list[dict[str, Any]]:
    args = SearchLogsArguments(
        service=service, window_minutes=window_minutes, limit=limit
    )
    return [
        dict(item)
        for item in _DATA["logs"]
        if item["service"] == args.service
        and item["minutes_ago"] <= args.window_minutes
    ][: args.limit]


def list_recent_deployments(service: str, limit: int = 5) -> list[dict[str, Any]]:
    args = ListDeploymentsArguments(service=service, limit=limit)
    return [
        dict(item) for item in _DATA["deployments"] if item["service"] == args.service
    ][: args.limit]


def call_local_tool(name: str, arguments: dict[str, Any]) -> list[dict[str, Any]]:
    if name not in ALLOWED_TOOLS:
        raise ValueError(f"tool {name!r} is not allowlisted")
    if name == "search_logs":
        return search_logs(**SearchLogsArguments.model_validate(arguments).model_dump())
    return list_recent_deployments(
        **ListDeploymentsArguments.model_validate(arguments).model_dump()
    )
