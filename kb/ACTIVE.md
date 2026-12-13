# ACTIVE.md

## Current objective
Prepare I01 implementation: backend and local data foundation. I00 closed at `5269fd9` after local acceptance and green CI; the shared incident contract is now defined in the package.

## Next step
Start the API and persistence tracks in separate worktrees from updated `origin/main`. Merge persistence first, then update and merge the API track.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| I01 backend and local data foundation | [OP-101 #6](https://github.com/NicoG2023/opspilot-ai/issues/6); [OP-102 #5](https://github.com/NicoG2023/opspilot-ai/issues/5) | — | Contract published; both issues are open. No I01 implementation has started. | Implement persistence and API in parallel against the shared contract; merge #5 before #6. |

## Blockers
- None. The two tracks share a committed contract; the accepted dependency and lockfile overlap is documented in both issues.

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
