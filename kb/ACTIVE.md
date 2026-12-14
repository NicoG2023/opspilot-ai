# ACTIVE.md

## Current objective
Implement I01 backend and local data foundation. The shared incident contract and permanent red/green verification rules are published in `main`.

## Next step
Prepare the synchronized OP-102 implementation for review, then integrate persistence #5 before API #6.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| I01 backend and local data foundation | [OP-101 #6](https://github.com/NicoG2023/opspilot-ai/issues/6); [OP-102 #5](https://github.com/NicoG2023/opspilot-ai/issues/5) | [PR #7](https://github.com/NicoG2023/opspilot-ai/pull/7) (draft) | PR #7 resolves approved ledger findings F1–F4: test URL precedence, duplicate seed assertion, fresh disposable test DB, and UTC assertion. Retrospective mutation checks caught scope, duplicate seed, and naive timestamp regressions. Original test-first chronology remains unverified. OP-101 remains in its worktree. | Review and integrate #5 before wiring and integrating API #6. |

## Blockers
- OP-101 still has uncommitted changes from before the latest verification updates; synchronize it from main before its integration.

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
