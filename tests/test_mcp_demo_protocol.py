import asyncio
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx2
import pytest
from mcp import Client as MCPClient

import opspilot.infrastructure.mcp_demo.client as demo_client
from opspilot.infrastructure.mcp_demo.client import _decode_result, call_tool

ROOT = Path(__file__).resolve().parents[1]
SERVER_MODULE = "opspilot.infrastructure.mcp_demo.server"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def local_server():
    port = _free_port()
    env = {name: os.environ[name] for name in ("PATH", "HOME") if name in os.environ}
    env["PYTHONPATH"] = str(ROOT / "src")
    process = subprocess.Popen(
        [sys.executable, "-m", SERVER_MODULE, "--port", str(port)],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if process.poll() is not None:
            pytest.fail(f"local MCP server exited with status {process.returncode}")
        with socket.socket() as sock:
            sock.settimeout(0.1)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.05)
    else:
        process.terminate()
        process.wait(timeout=2)
        pytest.fail("local MCP server did not start within 5 seconds")
    try:
        yield port
    finally:
        process.terminate()
        process.wait(timeout=5)


def test_client_calls_synthetic_tool_through_local_mcp_server(
    local_server: int,
) -> None:
    result = asyncio.run(
        call_tool(
            "search_logs",
            {"service": "payments-api", "window_minutes": 30, "limit": 2},
            port=local_server,
        )
    )

    assert len(result) == 2
    assert all(item["service"] == "payments-api" for item in result)
    deployments = asyncio.run(
        call_tool(
            "list_recent_deployments",
            {"service": "payments-api", "limit": 2},
            port=local_server,
        )
    )
    assert len(deployments) == 2
    assert all(item["service"] == "payments-api" for item in deployments)


def test_server_rejects_invalid_arguments(local_server: int) -> None:
    async def call() -> bool:
        async with MCPClient(f"http://127.0.0.1:{local_server}/mcp") as client:
            result = await client.call_tool(
                "search_logs", {"service": "payments-api", "window_minutes": 0}
            )
        return result.is_error

    assert asyncio.run(call())


def test_client_rejects_unknown_tool_before_connecting() -> None:
    with pytest.raises(ValueError, match="not allowlisted"):
        asyncio.run(call_tool("run_shell", {}))


def test_client_rejects_invalid_arguments_before_connecting() -> None:
    with pytest.raises(ValueError, match="invalid arguments"):
        asyncio.run(
            call_tool("search_logs", {"service": "payments-api", "window_minutes": 0})
        )


def test_client_reports_server_disconnect() -> None:
    port = _free_port()
    with pytest.raises(ExceptionGroup) as caught:
        asyncio.run(
            call_tool(
                "search_logs",
                {"service": "payments-api", "window_minutes": 30},
                port=port,
            )
        )
    pending = [caught.value]
    while pending:
        error = pending.pop()
        if isinstance(error, httpx2.ConnectError):
            return
        if isinstance(error, BaseExceptionGroup):
            pending.extend(error.exceptions)
    pytest.fail("connection failure was not reported by the MCP client")


def test_client_timeout_bounds_server_that_accepts_without_reply(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def run() -> None:
        accepted = asyncio.Event()
        stop_server = asyncio.Event()

        async def stall(
            reader: asyncio.StreamReader, writer: asyncio.StreamWriter
        ) -> None:
            await reader.read(65_536)
            accepted.set()
            await stop_server.wait()
            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_server(stall, "127.0.0.1", 0)
        port = int(server.sockets[0].getsockname()[1])

        class ClientWithoutReadTimeout:
            def __init__(self, url: str, **_: object) -> None:
                self.client = MCPClient(url, read_timeout_seconds=None)

            async def __aenter__(self) -> MCPClient:
                return await self.client.__aenter__()

            async def __aexit__(self, *args: object) -> bool | None:
                return await self.client.__aexit__(*args)  # type: ignore[arg-type]

        monkeypatch.setattr(demo_client, "Client", ClientWithoutReadTimeout)
        started = time.monotonic()
        try:
            with pytest.raises(TimeoutError):
                await asyncio.wait_for(
                    call_tool(
                        "search_logs",
                        {"service": "payments-api", "window_minutes": 30},
                        port=port,
                    ),
                    timeout=12,
                )
        finally:
            stop_server.set()
            server.close()
            await server.wait_closed()

        elapsed = time.monotonic() - started
        assert accepted.is_set()
        assert elapsed < 11.5

    asyncio.run(run())


def test_client_rejects_malformed_tool_results() -> None:
    with pytest.raises(ValueError):
        _decode_result("search_logs", "not-json")
    with pytest.raises(RuntimeError, match="invalid result"):
        _decode_result("search_logs", '{"unexpected": true}')
