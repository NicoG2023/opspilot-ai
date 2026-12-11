# ACTIVE.md

## Current objective
Complete I00 by establishing a minimal, reproducible Python project and development harness.

## Next step
Implement OP-003 in its own branch and pull request. After it is integrated, implement
OP-004 in a separate branch and pull request, then run the I00 acceptance exercise.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| I00 technical bootstrap and harness | [OP-003](https://github.com/NicoG2023/opspilot-ai/issues/1), [OP-004](https://github.com/NicoG2023/opspilot-ai/issues/2) | — | Issues created; implementation in progress. | Review and approve OP-003 PR; OP-004 follows after integration. |

## Blockers
- OP-004 depends on OP-003 integration.

## References
- [AGENTS.md](../AGENTS.md) — permanent agent instructions.
- [Mission](mission/CHALLENGE.md) — purpose, success criteria, and boundaries.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed design and roadmap.
- [I00 bootstrap and harness](../docs/PROJECT_BLUEPRINT.md#i00-bootstrap-y-agentic-engineering) — OP-003 and OP-004.
- [Verification strategy](../docs/PROJECT_BLUEPRINT.md#15-estrategia-de-pruebas-y-ci) — proposed test and CI layers.
- [DR-0001](decisions/DR-0001-rag-evaluation-first.md) — RAG evaluation as the primary success criterion.
- [DR-0002](decisions/DR-0002-context-source-of-truth.md) — project context sources and authority.
- [DR-0003](decisions/DR-0003-python-bootstrap-and-harness.md) — accepted Python bootstrap and verification harness choices.
