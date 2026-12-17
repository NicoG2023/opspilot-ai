# OpsPilot dashboard

Local React, TypeScript, and Vite portfolio UI for synthetic incident investigation.

## Run the safe demo

```sh
cd frontend
npm ci
npm run dev
```

Prerequisites: Node.js 22.13–22.x, 24.x, or 26+ and npm 10 or newer. `package-lock.json` pins the frontend dependency tree.

The dashboard opens at `http://127.0.0.1:5173`. It starts in **Demo** mode with deterministic synthetic incidents, report, and evidence. This mode does not make network requests. It is safe to use without API credentials.

## Connect to the local API

Start PostgreSQL and the API using the [root README instructions](../README.md#local-api). The Vite development server proxies `/api` and `/health` to the fixed `http://127.0.0.1:8000` target, avoiding browser CORS changes in the backend. Switch the dashboard to **Local API**, enter the bearer token, create an incident or fetch one by UUID. The token stays in page memory and is not written to browser storage. New and fetched incidents are retained in the current page session because the API does not currently offer an incident-list endpoint.

Creating an incident calls the local API. Generating a report requires a separate confirmation. If the local server has provider credentials configured, its report endpoint may incur a paid provider call. No live call is required to run or test the UI. Do not enter production or employer credentials/data.

## Checks

```sh
npm test
npm run lint
npm run typecheck
npm run build
```

The dashboard reports readiness only through the existing API health endpoints when connected. Demo metrics and evidence are illustrative fixtures, not measured production or evaluation results. Approval workflows, persisted incident listing, aggregate observability, and evaluation charts are not implemented by this UI slice.
