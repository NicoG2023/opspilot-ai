# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
PRs #36–#41 are integrated; the final joint gates pass. Corpus snapshot prerequisite [#35](https://github.com/NicoG2023/opspilot-ai/issues/35) is closed, so #14 is no longer blocked on implementation. Official prices were rechecked 2026-12-16; the no-call estimate remains USD 0.2725. No provider call has been made. The 30-case preflight/run still requires separate explicit owner authorization before any paid call. Do not change provider/model without explicit authorization.

## Active tracks
- D — [#14 cited RAG reports and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14). Offline implementation and gates are complete. Pending: one model-identity preflight, paired 30-case run, blinded human scoring, and evaluation against the preregistered improvement/abstention thresholds. Current no-call estimate: USD 0.2725; obtain separate explicit owner approval before any provider call. Stop on a model mismatch; keep provider/model pins unchanged. No paid call has been made.

## Deferred backlog
- [#42](https://github.com/NicoG2023/opspilot-ai/issues/42) — cover dialog focus-trap boundary behavior in dashboard tests.
- [#43](https://github.com/NicoG2023/opspilot-ai/issues/43) — record the security advisory baseline disposition across dependency alignment and audit.
- Agentic investigation beyond OP-402's local read-only MCP tools, including workflow orchestration, checkpoints, approvals, and write actions — defer until the core RAG comparison is complete.
- Dashboard, traditional ML, and AWS deployment remain later optional roadmap tracks.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate. Retrieval and evaluation both use `sections-400-40-complete-section-v3`.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
