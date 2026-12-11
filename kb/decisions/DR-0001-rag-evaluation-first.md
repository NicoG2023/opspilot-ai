# DR-0001 — RAG evaluation is the primary success criterion

Status: Accepted
Date: 2026-12-11
Decision owner: Project owner

## Context

OpsPilot AI could expand across agent workflows, tools, dashboards, cloud deployment, and traditional ML. The project owner prioritized rigorous evidence that retrieval-augmented generation (RAG) improves incident reports over a model answering without retrieved documents.

## Decision drivers

- Make the project's main claim testable and reproducible.
- Keep the comparison fair enough to attribute differences to retrieval.
- Prioritize evidence over feature breadth or persuasive demo examples.

## Options considered

- Prioritize a useful incident-investigation demo and broader feature coverage.
- Prioritize rigorous evidence about whether RAG improves incident reports.

## Decision

The project's primary success criterion is a reproducible evaluation showing whether and when RAG improves incident reports. Compare the RAG system with a no-retrieval baseline on the same cases, using the same model and configuration except for retrieval. Define the evaluation set and minimum acceptable improvement before running the comparison.

## Consequences / trade-offs

- Core RAG and evaluation take priority over dashboard, traditional ML, AWS, and additional agent features.
- Report citation support, correctness, abstention, failures, cost, and latency as relevant to the experiment.
- If the agreed improvement is not demonstrated, report that result clearly; do not claim the main success criterion was met.
- The evaluation set size and numerical improvement threshold remain open until agreed before the experiment.

## Evidence or references

- [Mission and success criteria](../mission/CHALLENGE.md)
- [Evaluation and LLMOps proposal](../../docs/PROJECT_BLUEPRINT.md#10-evaluación-y-llmops)

Supersedes: None
Superseded by: None
