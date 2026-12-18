# ACTIVE.md

## Current objective
Improve report usefulness without weakening abstention, informed by the completed AI-assisted exploratory benchmark. The benchmark did not meet the preregistered RAG improvement threshold; do not claim success.

## Next step
Review the proposed over-abstention experiment draft before publishing it. Use only the development split for tuning, keep provider/model pins unchanged, and preregister a new held-out benchmark with an independent human scorer before a confirmatory claim.

## Active tracks
- No published issue is active for the over-abstention experiment; issue [#14](https://github.com/NicoG2023/opspilot-ai/issues/14) is closed with the threshold not met and AI-assisted scoring disclosed in [DR-0006](decisions/DR-0006-ai-assisted-scoring-for-issue14.md).

## Deferred backlog
- [#42](https://github.com/NicoG2023/opspilot-ai/issues/42) — cover dialog focus-trap boundary behavior in dashboard tests.
- [#43](https://github.com/NicoG2023/opspilot-ai/issues/43) — record the security advisory baseline disposition across dependency alignment and audit.
- Agentic investigation beyond OP-402's local read-only MCP tools, including workflow orchestration, checkpoints, approvals, and write actions — defer until the core RAG comparison is complete.
- Dashboard, traditional ML, and AWS deployment remain later optional roadmap tracks.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate. Retrieval and evaluation both use `sections-400-40-complete-section-v3`.
- [DR-0006](decisions/DR-0006-ai-assisted-scoring-for-issue14.md) — owner-approved AI-assisted scoring exception and outcome for issue #14; DR-0005 remains unchanged.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
