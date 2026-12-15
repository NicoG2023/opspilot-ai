# ACTIVE.md

## Current objective
Complete the paired, reproducible baseline-versus-RAG evaluation on authorized/synthetic incident cases. GPT-6 Luna and text-embedding-3-small are pinned; any provider/model change needs explicit owner authorization.

## Next step
Begin #14's integration work offline now that A, B, and C are merged. Before any paid call, provide an estimate covering the minimal model-identity preflight, cache-aware embeddings, both report modes, zero retries, and a safety margin; wait for explicit owner approval and keep the total below USD 1. Stop if the returned model identifier differs from `gpt-6-luna`; do not change provider/model without explicit authorization.

## Active tracks
- D — [#14 cited RAG reports and frozen comparison](https://github.com/NicoG2023/opspilot-ai/issues/14), ready to start offline. Dependencies A (#15), B (#16), and C (#17) are merged. Before a paid preflight, the owner must approve an estimate covering that request, cache-aware embeddings, both report modes, zero retries, and margin. Validate the canonical dataset and reject retrieval evidence on baseline before the frozen run.

## Shared contract
- [DR-0005](decisions/DR-0005-rag-evaluation-contracts.md) — provider/model, API/report/retrieval schemas, dataset fields, evaluation metrics, threshold, and paid-call gate. Retrieval and evaluation both use `sections-400-40-complete-section-v3`.
- [Mission](mission/CHALLENGE.md) and [DR-0001](decisions/DR-0001-rag-evaluation-first.md) remain canonical for the product goal.

## References
- [AGENTS.md](../AGENTS.md) — permanent working and verification rules.
- [Project blueprint](../docs/PROJECT_BLUEPRINT.md) — proposed product scope and roadmap.
- [Incident application contract](../src/opspilot/application/incidents.py) — I01 incident repository contract.
