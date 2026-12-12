# ACTIVE.md

## Current objective
Complete I00 acceptance after integrating the Python project, local harness, and CI workflow.

## Next step
Run the final I00 acceptance exercise from a fresh session: resume from the versioned context,
run `make check`, review CI, and record sanitized evidence.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| I00 technical bootstrap and harness | [OP-003](https://github.com/NicoG2023/opspilot-ai/issues/1) (closed), [OP-004](https://github.com/NicoG2023/opspilot-ai/issues/2) (closed) | [OP-003 PR #3](https://github.com/NicoG2023/opspilot-ai/pull/3) (merged), [OP-004 PR #4](https://github.com/NicoG2023/opspilot-ai/pull/4) (merged) | OP-003 and OP-004 are integrated; final I00 acceptance remains. | Run and document the fresh-session acceptance exercise. |

## Blockers
- Final I00 acceptance awaits the fresh-session exercise and sanitized evidence.

## References
- [AGENTS.md](../AGENTS.md) — permanent agent instructions.
- [Mission](mission/CHALLENGE.md) — purpose, success criteria, and boundaries.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed design and roadmap.
- [I00 bootstrap and harness](../docs/PROJECT_BLUEPRINT.md#i00--bootstrap-y-agentic-engineering) — OP-003 and OP-004.
- [Verification strategy](../docs/PROJECT_BLUEPRINT.md#15-estrategia-de-pruebas-y-ci) — proposed test and CI layers.
- [DR-0001](decisions/DR-0001-rag-evaluation-first.md) — RAG evaluation as the primary success criterion.
- [DR-0002](decisions/DR-0002-context-source-of-truth.md) — project context sources and authority.
- [DR-0003](decisions/DR-0003-python-bootstrap-and-harness.md) — accepted Python bootstrap and verification harness choices.
