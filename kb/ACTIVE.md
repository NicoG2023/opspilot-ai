# ACTIVE.md

## Current objective
Complete I00 technical acceptance for the Apache 2.0 change and integrated Python harness/CI.

## Next step
Get the license and metadata change through reviewed integration, confirm green GitHub Actions, and record the result. Do not start I01 before owner direction.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| I00 technical bootstrap and harness | [OP-003](https://github.com/NicoG2023/opspilot-ai/issues/1) (closed), [OP-004](https://github.com/NicoG2023/opspilot-ai/issues/2) (closed) | [OP-003 PR #3](https://github.com/NicoG2023/opspilot-ai/pull/3) (merged), [OP-004 PR #4](https://github.com/NicoG2023/opspilot-ai/pull/4) (merged) | DR-0004 resolves licensing; local `make check` passed on the license and metadata change. | Verify GitHub CI after integration and record the result. |

## Blockers
- GitHub CI is green on the current integrated base ([run](https://github.com/NicoG2023/opspilot-ai/actions/runs/48905800299), SHA `3a5d439`); the uncommitted license and metadata change still needs its own CI run before formal I00 closure.

## References
- [AGENTS.md](../AGENTS.md) — permanent agent instructions.
- [Mission](mission/CHALLENGE.md) — purpose, success criteria, and boundaries.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed design and roadmap.
- [I00 technical foundation](../docs/PROJECT_BLUEPRINT.md#i00--base-técnica-del-aplicativo) — OP-001 through OP-004.
- [Verification strategy](../docs/PROJECT_BLUEPRINT.md#14-estrategia-de-pruebas-y-ci) — product test and CI gate.
- [DR-0001](decisions/DR-0001-rag-evaluation-first.md) — RAG evaluation as the primary success criterion.
- [DR-0002](decisions/DR-0002-context-source-of-truth.md) — project context sources and authority.
- [DR-0003](decisions/DR-0003-python-bootstrap-and-harness.md) — accepted Python bootstrap and verification harness choices.
- [DR-0004](decisions/DR-0004-apache-2-license.md) — Apache 2.0 for project code; third-party materials retain their own terms.
