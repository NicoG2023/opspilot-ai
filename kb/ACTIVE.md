# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
Approved review fixes are committed locally in A, B, and C; push them and request external re-review. After re-review, merge A first, then B and C, reconciling `uv.lock` with B. F5 from #16 is tracked in #18. Start D only after integration and explicit approval of a pre-run estimate; keep development and CI offline and the initial spend below USD 1.

## Active tracks
- A — [#15 baseline API PR](https://github.com/NicoG2023/opspilot-ai/pull/15), fix round committed locally; `make check` passed. Worktree: `/tmp/opspilot-ai-a`.
- B — [#16 local retrieval PR](https://github.com/NicoG2023/opspilot-ai/pull/16), fix round committed locally; `make check`, `make integration`, and `make integration-isolation` passed. Concurrent-ingestion follow-up: [#18](https://github.com/NicoG2023/opspilot-ai/issues/18). Worktree: `/tmp/opspilot-ai-b`.
- C — [#17 evaluation protocol PR](https://github.com/NicoG2023/opspilot-ai/pull/17), fix round committed locally; `make check` passed, including runner type-check. Worktree: `/tmp/opspilot-ai-c`.
- D — [#14 cited RAG report integration and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14); queued on A, B, C and explicit approval of the pre-run cost estimate.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
