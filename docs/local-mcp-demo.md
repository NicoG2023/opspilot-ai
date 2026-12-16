# Local synthetic MCP demo

This demo starts a local MCP server bound only to `127.0.0.1`. It exposes two
read-only tools over checked-in synthetic data; it does not connect to real
services or call a language model.

Install the locked environment, then start the server in one terminal from the
repository root:

```sh
uv sync --locked
uv run python -m opspilot.infrastructure.mcp_demo.server --port 8765
```

In a second terminal, run the client:

```sh
uv run python -m opspilot.infrastructure.mcp_demo.client search_logs \
  --service payments-api --window-minutes 30 --limit 2
uv run python -m opspilot.infrastructure.mcp_demo.client list_recent_deployments \
  --service payments-api --limit 2
```

The client connects to the MCP server's local Streamable HTTP endpoint, checks
its local tool allowlist and argument schema, calls the tool, and prints JSON.
Available tools are `search_logs` and `list_recent_deployments`. Both return
only fixture records and cap results at 20 items. Unknown tool names, extra
arguments, and values outside the declared bounds are rejected before the
client starts the server.

To use the server from another MCP client, connect to
`http://127.0.0.1:8765/mcp`. The server binds to loopback only. The two tool
names above are the complete server inventory.
