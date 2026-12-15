# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
Run the combined checks on the B-synced C snapshot, then merge C if they pass. Start D only after #14's dataset and returned-model preflight checks are satisfied and the owner explicitly approves the pre-run cost estimate. Keep development and CI offline and the initial spend below USD 1.

## Active tracks
- A — [#15 baseline API PR](https://github.com/NicoG2023/opspilot-ai/pull/15), merged as `c5e242b`; returned-model observation remains a #14 pre-evaluation gate. No model/provider change.
- B — [#16 local retrieval PR](https://github.com/NicoG2023/opspilot-ai/pull/16), merged as `fbcfd65`. `CHUNKING_VERSION` is `sections-400-40-complete-section-v3`, and retrieval excludes older indexed versions until re-ingestion. `make check` (53 passed), `make integration` (15 passed), `make integration-isolation` (exit 0), and GitHub CI passed. [#18](https://github.com/NicoG2023/opspilot-ai/issues/18) remains limited to concurrent ingestion.
- C — [#17 evaluation protocol PR](https://github.com/NicoG2023/opspilot-ai/pull/17); protocol and generated run manifests use `sections-400-40-complete-section-v3`. The frozen dataset manifest records the corpus/dataset version, not the chunking version; corpus and labels are unchanged. Owner deferred P3 to #14's pre-evaluation gate. Worktree: `/tmp/opspilot-ai-c`.
- D — [#14 cited RAG report integration and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14); queued on A, B, C and explicit approval of the pre-run cost estimate.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
