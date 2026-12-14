# ACTIVE.md

## Current objective
Implement I01 backend and local data foundation. The shared incident contract and permanent red/green verification rules are published in `main`.

## Next step
PR #10 has owner dispositions for its review comments and fixes for R1/R2. Rebase on the current `main`, run the new integration harness, then request external DeepSeek re-review. Await owner authorization before integration.

## Active tracks

| Track | Issue | Pull request | Status | Next gate |
|---|---|---|---|---|
| I01 backend follow-ups | [OP-101 #6](https://github.com/NicoG2023/opspilot-ai/issues/6); [integration isolation #8](https://github.com/NicoG2023/opspilot-ai/issues/8) | [PR #10](https://github.com/NicoG2023/opspilot-ai/pull/10) | #6 ledger: R1 accepted with per-test DB cleanup, R2 fixed with whitespace validation, R3 discarded. The `main` harness and external DeepSeek re-review are pending. #8 is implemented in PR #9. | Complete checks under the updated harness and request external re-review; await owner authorization before integration. |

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
