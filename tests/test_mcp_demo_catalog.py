import pytest
from pydantic import ValidationError

from opspilot.infrastructure.mcp_demo.catalog import (
    ALLOWED_TOOLS,
    call_local_tool,
)


def test_allowlisted_tools_return_bounded_synthetic_diagnostics() -> None:
    logs = call_local_tool(
        "search_logs",
        {"service": "payments-api", "window_minutes": 30, "limit": 2},
    )
    deployments = call_local_tool(
        "list_recent_deployments", {"service": "payments-api", "limit": 1}
    )

    assert set(ALLOWED_TOOLS) == {"search_logs", "list_recent_deployments"}
    assert len(logs) == 2
    assert len(deployments) == 1
    assert all(item["service"] == "payments-api" for item in logs + deployments)


def test_unknown_tool_is_rejected() -> None:
    with pytest.raises(ValueError, match="not allowlisted"):
        call_local_tool("run_shell", {})


def test_invalid_arguments_are_rejected() -> None:
    with pytest.raises(ValidationError):
        call_local_tool("search_logs", {"service": "payments-api", "window_minutes": 0})


def test_non_fixture_service_returns_no_results() -> None:
    assert (
        call_local_tool(
            "search_logs", {"service": "unknown", "window_minutes": 15, "limit": 5}
        )
        == []
    )
