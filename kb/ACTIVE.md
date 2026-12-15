# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
The #14/#18 implementation is integrated. Before any real provider call, the owner must review and explicitly approve the current estimate and gate in [the evaluation README](../evaluations/README.md). The frozen runner stops on a model mismatch and refuses an estimate below its computed cost or at/above USD 1. Do not change provider/model without explicit authorization.

## Active tracks
- No implementation track is active. The next gate is separate owner approval for the real frozen evaluation; no paid call has been made.

## Deferred backlog
- [#21 concurrent-ingestion robustness](https://github.com/NicoG2023/opspilot-ai/issues/21) — pool pressure, cleanup-error preservation, and bounded lock-release verification.
- [#22 canonical frozen-corpus identity](https://github.com/NicoG2023/opspilot-ai/issues/22) — remove duplicated corpus identity literals from the runner.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate. Retrieval and evaluation both use `sections-400-40-complete-section-v3`.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
