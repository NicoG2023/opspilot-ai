# ACTIVE.md

## Current objective
Implement I01 backend and local data foundation. The shared incident contract and permanent red/green verification rules are published in `main`.

## Next step
Sync the preserved OP-101 worktree from `main`, then continue the API track.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| OP-101 API | [OP-101 #6](https://github.com/NicoG2023/opspilot-ai/issues/6) | — | Persistence (#5/#7) and integration isolation (#8/#9) are delivered; API implementation remains active. | Sync the preserved worktree from `main`, then resume implementation. |

## Blockers
- OP-101 #6 has a preserved worktree based on pre-merge history; retain its changes while syncing from `main`.

## References
- [AGENTS.md](../AGENTS.md) — permanent agent instructions.
- [Mission](mission/CHALLENGE.md) — purpose, success criteria, and boundaries.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed design and roadmap.
- [I01 backend and local data foundation](../docs/PROJECT_BLUEPRINT.md#i01--python-y-backend-foundation) — OP-101 through OP-104.
- [Verification strategy](../docs/PROJECT_BLUEPRINT.md#14-estrategia-de-pruebas-y-ci) — product test and CI gate.
- [Incident application contract](../src/opspilot/application/incidents.py) — shared incident record and repository interface for I01 tracks.
- [DR-0001](decisions/DR-0001-rag-evaluation-first.md) — RAG evaluation as the primary success criterion.
- [DR-0002](decisions/DR-0002-context-source-of-truth.md) — project context sources and authority.
- [DR-0003](decisions/DR-0003-python-bootstrap-and-harness.md) — accepted Python bootstrap and verification harness choices.
- [DR-0004](decisions/DR-0004-apache-2-license.md) — Apache 2.0 for project code; third-party materials retain their own terms.
