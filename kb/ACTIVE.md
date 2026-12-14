# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
Review the completed local implementations in A, B, and C. Merge A first, then B and C; reconcile the shared `uv.lock` change when merging B. Start dependent integration D after all three are integrated. Keep development and CI offline. Before any paid request, present an estimate and wait for explicit approval; target total spend below USD 1.

## Active tracks
- A — [#11 baseline incident reports](https://github.com/NicoG2023/opspilot-ai/issues/11); implementation committed locally, checks passed; owns API/report contract and OpenAI generation adapter. Worktree: `/tmp/opspilot-ai-a`.
- B — [#12 local authorized-document ingestion and scoped retrieval](https://github.com/NicoG2023/opspilot-ai/issues/12); implementation complete locally, checks and integration passed; owns document persistence, pgvector/full-text retrieval, and retrieval tests. Worktree: `/tmp/opspilot-ai-b`.
- C — [#13 paired evaluation dataset, metrics, and protocol](https://github.com/NicoG2023/opspilot-ai/issues/13); implementation complete locally, checks passed; owns `datasets/evaluation/` and `evaluations/`. Worktree: `/tmp/opspilot-ai-c`.
- D — [#14 cited RAG report integration and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14); queued on A, B, C and explicit approval of the pre-run cost estimate.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
