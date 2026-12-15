# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
Push the approved fixes and request independent external re-review. Merge order is A, then B, then C; reconcile `uv.lock` with B. A may merge only after all gates pass, including a non-author independent review of the final snapshot. F5 from #16 is tracked in #18. Start D only after A/B/C integrate, #14's dataset and returned-model preflight checks are satisfied, and the owner explicitly approves the pre-run cost estimate; keep development and CI offline and the initial spend below USD 1.

## Active tracks
- A — [#15 baseline API PR](https://github.com/NicoG2023/opspilot-ai/pull/15), approved fixes and shared locator contract committed locally; `make check` passed. Owner deferred returned-model observation to #14. Merge is blocked until an independent non-author review approves the final snapshot. Worktree: `/tmp/opspilot-ai-a`.
- B — [#16 local retrieval PR](https://github.com/NicoG2023/opspilot-ai/pull/16), F7 complete-section locators implemented and tested; #12 updated to DR-0005. `make check`, `make integration`, and `make integration-isolation` passed. Concurrent-ingestion follow-up: [#18](https://github.com/NicoG2023/opspilot-ai/issues/18), limited to that race. Worktree: `/tmp/opspilot-ai-b`.
- C — [#17 evaluation protocol PR](https://github.com/NicoG2023/opspilot-ai/pull/17), approved fixes and shared locator contract committed locally; `make check` passed, including runner type-check. Owner deferred P3 to #14's pre-evaluation gate. Worktree: `/tmp/opspilot-ai-c`.
- D — [#14 cited RAG report integration and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14); queued on A, B, C and explicit approval of the pre-run cost estimate.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
