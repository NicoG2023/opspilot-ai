# DR-0006 — AI-assisted scoring deviation for the frozen RAG evaluation

Status: Accepted for issue #14 only  
Date: 2026-12-17  
Decision owner: Project owner

## Context

DR-0005 preregistered blinded human report correctness as the primary metric and excluded an LLM judge as the primary scorer. The owner explicitly accepted AI-assisted scoring as a methodological change for issue #14. This is a scoped exception for interpreting this run; it does not amend DR-0005, the dataset, or the success threshold.

## Decision

- Accept the AI-assisted scores supplied for this run as an exploratory substitute for the planned human scoring step.
- Validate all 60 report scores and calculate paired metrics with the official evaluation runner.
- Report the method as AI-assisted, not as a completed blinded-human review. The supplied scoring notes disclose that aggregate results and part of the key were known earlier; complete blinding is not claimed.
- Keep the frozen dataset, model, prompt, protocol, and preregistered threshold unchanged.

## Results

The complete 30-case paired run has zero generation failures. Baseline correctness is 18/30 (60.0%); RAG correctness is 19/30 (63.3%). The paired difference is +3.33 percentage points, with the official 95% paired bootstrap percentile interval [−6.67, +13.33] percentage points (2,000 replicates, seed 0). The preregistered +10-point improvement threshold is not met.

The abstention gate passes: precision is 66.7% for baseline and 69.0% for RAG; recall is 100% for both. Over-abstention remains high on answerable cases: 10/10 baseline reports and 9/10 RAG reports abstain. RAG Recall@5 and validity of emitted citations are both 100%.

The token-usage-based cost estimate is USD 0.013432; this is not a billing reconciliation. The initial approved estimate was USD 0.2725 including a 3× safety margin.

## Limitations and consequences

- The scoring method differs from the preregistered human primary scorer and is not confirmatory human evidence.
- The evaluation covers 30 synthetic cases only and does not establish enterprise generalization.
- The result does not demonstrate the project's target RAG improvement. Issue #14 was closed on 2026-12-17 as an executed and reported evaluation with a negative threshold result; this does not close the broader RAG success objective.
- Further tuning must use the development split only. A new held-out set and an independent human scorer are required for a confirmatory follow-up.

Supersedes: None  
Superseded by: None
