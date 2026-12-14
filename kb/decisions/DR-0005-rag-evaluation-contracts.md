# DR-0005 — Freeze the report and paired RAG evaluation contracts

Status: Accepted
Date: 2026-12-14
Decision owner: Project owner

## Context

I01 provides an authenticated, scope-filtered incident API. The next three tracks (baseline, retrieval, and evaluation preparation) need stable shared contracts to avoid parallel API, dataset, and evidence assumptions. The project's primary claim is whether RAG improves incident reports over the same model without retrieval (DR-0001).

## Decision

### Provider and model

- Use the direct OpenAI API with the pinned generation model `gpt-6-luna` and embedding model `text-embedding-3-small`.
- Do not add runtime provider/model selection, automatic fallbacks, or silent model upgrades. Changing either model or provider requires explicit project-owner authorization and a new/superseding Decision Record.
- Disable automatic SDK retries for generation requests (`max_retries=0`). Surface sanitized failures and do not repeat a possibly billed request.
- Tests and CI use deterministic fakes and remain offline. Development does not make paid requests by default.
- Reuse stored embeddings when content hash, embedding model, dimensions, and chunking configuration match.
- Keep the initial real-evaluation target below USD 1. Before any paid call, provide the owner a cost estimate including embedding, both report modes, and a safety margin. This decision does not authorize spending; wait for explicit approval of that estimate.

### Report API and data contract

- Endpoint: `POST /api/v1/incidents/{incident_id}/reports`.
- Request: `{"strategy": "baseline" | "rag"}`.
- Response `IncidentReport`: `summary`, `hypotheses`, `abstained`, `missing_information`, `recommended_steps`, and `limitations`. `abstained` is an explicit boolean; evaluation must not infer abstention from free-text limitations.
- Each hypothesis has a statement and zero or more evidence references. A reference is `{source_id, version, locator}`. Baseline receives no retrieved evidence and returns no references. RAG references must resolve to evidence actually returned by the scoped retriever.
- Reports are not persisted as investigation runs in this increment. The route reuses the existing bearer authentication and scope-filtered incident lookup. Cross-scope incidents remain indistinguishable from missing incidents.
- Incident text, documents, and model output are untrusted data. Scope filtering and citation validation run in deterministic code.

### Retrieval contract

- The local retriever accepts a query, scope, and `top_k`, and returns evidence items with `source_id`, `version`, `locator`, and `text`.
- Stable Markdown locators are the heading text without leading `#` markers; text sources use line ranges. Do not use chunk IDs, so evaluation labels survive chunk-size changes.
- Apply scope filters before returning evidence to the generator. Start with local PostgreSQL full-text plus pgvector retrieval.

### Evaluation protocol

- Version 20 development cases and 30 frozen test cases using synthetic or explicitly redistributable material. Cover answerable, insufficient-evidence, and conflicting-evidence cases; keep expected labels outside model input and split by source/incident family.
- Freeze the protocol before the test run. For each case, compare baseline and RAG using the same provider, model, prompt constraints, and generation parameters; retrieval context is the only intended difference.
- Primary metric: blinded human binary report correctness. A case passes when the report follows the reference facts without unsupported conclusions and handles expected abstention correctly.
- Minimum target: RAG improves the test-set pass rate by at least 10 percentage points, with both abstention precision and abstention recall no lower than baseline. Report paired per-case differences and a confidence interval; treat 30 cases as a limited project benchmark, not enterprise validation.
- Secondary metrics: Recall@5; citation validity (all emitted references resolve); abstention precision/recall; tokens, latency, actual/estimated cost, and failures. No LLM judge is the primary scorer.
- The manifest records dataset/protocol version, commit, provider/model, prompt, corpus/retrieval configuration, metrics, usage, cost, latency, failures, and limitations. Do not create result artifacts from unexecuted or fabricated runs.

## Consequences

- The baseline, retrieval, and evaluation tracks can work concurrently against one contract. The baseline track owns the API and report schema; retrieval does not change API routes; evaluation owns only dataset/evaluation files.
- The final RAG integration and test run happen after those tracks merge. No real call occurs until an estimate is approved.
- The 30-case frozen set is intentionally a fast first benchmark. Expand it before making broader generalization claims.

## Evidence and references

- [Mission and success criteria](../mission/CHALLENGE.md)
- [DR-0001 — RAG evaluation is the primary success criterion](DR-0001-rag-evaluation-first.md)
- [Project blueprint, RAG and evaluation](../../docs/PROJECT_BLUEPRINT.md#7-rag-y-llm-engineering)
- [Baseline issue #11](https://github.com/NicoG2023/opspilot-ai/issues/11)
- [Retrieval issue #12](https://github.com/NicoG2023/opspilot-ai/issues/12)
- [Evaluation issue #13](https://github.com/NicoG2023/opspilot-ai/issues/13)
- [RAG integration issue #14](https://github.com/NicoG2023/opspilot-ai/issues/14)

Supersedes: None
Superseded by: None
