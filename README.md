# OpsPilot AI

OpsPilot AI is a project to help software engineers, SREs, and support teams investigate technical incidents with evidence-grounded reports. Its central goal is to rigorously evaluate whether retrieval-augmented generation (RAG) improves those reports compared with the same model answering without retrieved documents.

The planned demo uses authorized documentation and synthetic incident data. Reports will include citations, hypotheses, missing information, and recommended diagnostic steps. The system is designed to assist human investigation; it will not autonomously change production systems.

The application is still at the design stage; the Python package and local development harness are bootstrapped. See [`docs/PROJECT_BLUEPRINT.md`](docs/PROJECT_BLUEPRINT.md) for the product specification and technical roadmap, and [`kb/mission/CHALLENGE.md`](kb/mission/CHALLENGE.md) for the mission, success criteria, and scope boundaries.

## Development

The Python project targets Python 3.14 and uses `uv` and GNU Make. From the repository root, run `make check` to synchronize the locked environment, check formatting and lint, check types, run tests, and build the package. Run `make format` to apply Ruff formatting.

## License

OpsPilot AI code is distributed under the [Apache License 2.0](LICENSE). Datasets, models, documentation, and other third-party materials retain their respective licenses and terms of use.
