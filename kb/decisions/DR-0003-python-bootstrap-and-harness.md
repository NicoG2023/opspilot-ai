# DR-0003 — Python bootstrap and verification harness

Status: Accepted
Date: 2026-12-11
Decision owner: Project owner

## Context

I00 needs a small Python foundation that can be reproduced and checked by a developer or coding agent from a clean checkout. The repository currently contains project context and planning documents, not an implemented Python package or harness.

## Decision drivers

- Make environment setup and verification explicit and repeatable.
- Give agents one local command that runs the same checks as CI.
- Keep I00 free of product dependencies, paid services, and application behavior.
- Use a Python version that balances current support with ecosystem compatibility.

## Options considered

- Python 3.12 as a conservative compatibility baseline.
- Python 3.14 as the selected baseline.
- The newest Python release, accepting possible compatibility gaps in the future AI/data stack.
- Separate tools and commands versus one project-managed environment and a single check entry point.

## Decision

- Use Python 3.14 for the project baseline.
- Use `uv` to manage the project environment and dependencies. Keep `pyproject.toml` and the generated `uv.lock` in version control.
- Use a `src/opspilot/` package with Hatchling as the build backend.
- Keep I00 runtime dependencies empty. Use pytest for the initial import smoke test, Ruff for linting and formatting, and mypy for static type checking.
- Use GNU Make to expose `make check` as the single local verification entry point. It will run formatting checks, lint, type checking, tests, and package build. GitHub Actions will run the same target.
- Make the first executable product surface in I01 a local HTTP API with `GET /health`. I00's runnable surface is environment setup and verification, not an application CLI.
- Treat a fresh-session handoff and verification as I00's final acceptance exercise. It is not a separate technical issue or PR by default; create corrective work only if the exercise finds a concrete gap.
- Deliver I00 as two technical issues: the Python package and local harness, followed by GitHub Actions integration.

## Consequences / trade-offs

- Changes to dependency declarations must update the lockfile; CI will reject a stale lockfile.
- Python 3.14 compatibility of future product dependencies must be checked when they are introduced. A version change requires an explicit decision based on a demonstrated compatibility constraint.
- Ruff, mypy, pytest, and build checks provide different evidence; passing them does not establish product correctness or RAG quality.
- `make check` assumes `uv` and GNU Make are available locally.
- I00 can be verified without model credentials, cloud resources, or external runtime services.

## Evidence or references

- I00 final acceptance passed on commit `5269fd94ad74284a089c797cc208dc74897bd3b5`: local `make check` passed on Python 3.14, and [GitHub Actions run 48912256192](https://github.com/NicoG2023/opspilot-ai/actions/runs/48912256192) completed successfully for the same commit. The built wheel and source distribution include `LICENSE`; wheel metadata declares `Apache-2.0`.
- [Mission and project boundaries](../mission/CHALLENGE.md)
- [Bootstrap roadmap](../../docs/PROJECT_BLUEPRINT.md#i00--base-técnica-del-aplicativo)
- [Repository structure proposal](../../docs/PROJECT_BLUEPRINT.md#13-estructura-del-repositorio)
- [Verification strategy](../../docs/PROJECT_BLUEPRINT.md#14-estrategia-de-pruebas-y-ci)
- [Agentic Engineering 101, Module 5](https://github.com/theam/agentic-engineering-101/blob/bb4ee65c85067a6c7c05bef90f82ddf3dab50c1b/content/es/05-decompose-into-tracks/README.md)

Security and cost considerations: I00 introduces no runtime credentials, paid API calls, cloud resources, or external service dependencies.

Review trigger: a concrete Python 3.14 incompatibility, a changed project scope, or evidence that the agreed local checks do not provide a useful feedback loop.

Human approval: Approved by the project owner in conversation on 2026-12-11. Implementation and publication of OP-003 and OP-004 were authorized; both issues were created as GitHub issues #1 and #2. PR integration still requires human review and approval.

Supersedes: None
Superseded by: None
