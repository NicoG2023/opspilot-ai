# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
PRs #25, #26, #30, and #27 are integrated; joint gates pass. Keep #14 blocked until corpus artifact follow-up [#35](https://github.com/NicoG2023/opspilot-ai/issues/35) is independently reviewed and closed. Then recheck pricing, refresh the USD 0.2725 no-call estimate, and obtain separate explicit owner approval before any provider call. Do not change provider/model without explicit authorization.

## Active tracks
- D — [#14 cited RAG reports and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14). The 30-case real run remains pending. The no-call estimate is USD 0.2725; recheck pricing and obtain separate explicit owner approval before any provider call. Stop on a model mismatch; keep provider/model pins unchanged. No paid call has been made.

## Deferred backlog
- [#28](https://github.com/NicoG2023/opspilot-ai/issues/28) — persistence lock cleanup test hardening.
- [#31](https://github.com/NicoG2023/opspilot-ai/issues/31) — MCP client error tests and advertised tool schema bounds.
- [#32](https://github.com/NicoG2023/opspilot-ai/issues/32) — dashboard accessibility audit.
- [#33](https://github.com/NicoG2023/opspilot-ai/issues/33) — dashboard dependency-major alignment.
- [#34](https://github.com/NicoG2023/opspilot-ai/issues/34) — independent frontend dependency security audit; run after #33 to classify remaining advisories.
- [#35](https://github.com/NicoG2023/opspilot-ai/issues/35) — corpus snapshot integrity through evaluation artifact validation; blocks the #14 real run.
- Agentic investigation beyond OP-402's local read-only MCP tools, including workflow orchestration, checkpoints, approvals, and write actions — defer until the core RAG comparison is complete.
- Dashboard, traditional ML, and AWS deployment remain later optional roadmap tracks.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate. Retrieval and evaluation both use `sections-400-40-complete-section-v3`.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
