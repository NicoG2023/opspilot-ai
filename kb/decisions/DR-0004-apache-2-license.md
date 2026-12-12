# DR-0004 — Apache License 2.0 for OpsPilot AI code

Status: Accepted
Date: 2026-12-11
Decision owner: Project owner

## Context

The OpsPilot AI repository is public, but its own code had no declared license. The project needs explicit terms for distributing its original code while keeping third-party materials under their own terms.

## Decision drivers

- State clear, reusable terms for the project's own code.
- Make the repository and Python package metadata consistent.
- Avoid implying that the project can relicense third-party datasets, models, or other materials.

## Decision

- Distribute code written for OpsPilot AI under the Apache License, Version 2.0.
- Identify the package license as `Apache-2.0` in `pyproject.toml` and link the repository license from the README.
- Datasets, models, documentation, and other third-party materials retain their respective licenses and terms of use; this decision does not grant rights to them.

## Consequences / trade-offs

- Distributions of the project's code must include the Apache 2.0 license text and comply with its terms.
- Third-party content must be reviewed and attributed according to its own license and usage conditions before distribution.

## Evidence or references

- [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0)
- [Project license file](../../LICENSE)
- [README license statement](../../README.md#license)
- [Package metadata](../../pyproject.toml)

Security and cost considerations: none. This decision adds no runtime dependency, credential, paid service, or cloud resource.

Human approval: Approved by the project owner in conversation on 2026-12-11.

Supersedes: None
Superseded by: None
