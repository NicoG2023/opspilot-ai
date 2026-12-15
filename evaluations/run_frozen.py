"""Explicitly gated runner for the frozen baseline-versus-RAG test set."""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
from datetime import date
from pathlib import Path
from typing import Any, cast

from fastapi.testclient import TestClient
from openai import OpenAI

from evaluations.runner import (
    EMBEDDING_INPUT_USD_PER_MILLION,
    MODEL_INPUT_USD_PER_MILLION,
    MODEL_OUTPUT_USD_PER_MILLION,
    PRICING_CHECKED_AT,
    PRICING_SOURCE_URL,
    ModelOutput,
    frozen_corpus_identity,
    load_cases,
    model_output_from_api,
    run_paired,
    validate_evaluation_contract,
    write_run,
)
from opspilot.api import create_app
from opspilot.application.knowledge import DocumentInput
from opspilot.infrastructure.knowledge.embeddings import OpenAIEmbeddingProvider
from opspilot.infrastructure.knowledge.ingestion import DocumentIngestor
from opspilot.infrastructure.knowledge.retrieval import LocalRetriever
from opspilot.infrastructure.llm import API_BASE_URL, MODEL, OpenAIReportGenerator
from opspilot.infrastructure.persistence.incidents import SqlAlchemyIncidentRepository
from opspilot.infrastructure.persistence.knowledge import SqlAlchemyKnowledgeRepository

ROOT = Path(__file__).resolve().parent.parent
ESTIMATED_INPUT_TOKENS_PER_REPORT = 10_000
PREFLIGHT_INPUT_TOKENS = 512
PREFLIGHT_OUTPUT_TOKENS = 8
SAFETY_MARGIN = 3
SPEND_LIMIT_USD = 0.99


def _token_estimate(text: str) -> int:
    return math.ceil(len(text) / 3)


def estimate_frozen_run() -> dict[str, object]:
    """Return a conservative estimate without credentials or provider calls."""
    cases = [
        case
        for case in load_cases(ROOT / "datasets" / "evaluation" / "cases.jsonl")
        if case.split == "test"
    ]
    corpus = (ROOT / frozen_corpus_identity()["path"]).read_text()
    report_calls = len(cases) * 2
    input_tokens = report_calls * ESTIMATED_INPUT_TOKENS_PER_REPORT
    output_tokens = report_calls * 1024
    embedding_tokens = _token_estimate(corpus) + sum(
        _token_estimate(json.dumps(case.incident, sort_keys=True)) for case in cases
    )
    generation_cost = (
        (input_tokens + PREFLIGHT_INPUT_TOKENS) * MODEL_INPUT_USD_PER_MILLION
        + (output_tokens + PREFLIGHT_OUTPUT_TOKENS) * MODEL_OUTPUT_USD_PER_MILLION
    ) / 1_000_000
    embedding_cost = embedding_tokens * EMBEDDING_INPUT_USD_PER_MILLION / 1_000_000
    subtotal = generation_cost + embedding_cost
    return {
        "test_cases": len(cases),
        "report_calls": report_calls,
        "model_identity_preflight_calls": 1,
        "maximum_report_output_tokens": output_tokens,
        "estimated_report_input_tokens": input_tokens,
        "estimated_embedding_tokens_if_corpus_uncached": embedding_tokens,
        "estimated_subtotal_usd": round(subtotal, 6),
        "safety_margin_multiplier": SAFETY_MARGIN,
        "estimated_total_usd": round(subtotal * SAFETY_MARGIN, 4),
        "prices_usd_per_million_tokens": {
            "model_input": MODEL_INPUT_USD_PER_MILLION,
            "model_output": MODEL_OUTPUT_USD_PER_MILLION,
            "embedding_input": EMBEDDING_INPUT_USD_PER_MILLION,
        },
        "pricing_checked_at": PRICING_CHECKED_AT,
        "pricing_source": PRICING_SOURCE_URL,
        "assumptions": [
            "60 report calls, one attempt each; automatic retries are disabled.",
            "10,000 input tokens per report, including retrieved evidence; 1,024 output tokens per report.",
            "Corpus embeddings are uncached; one query embedding per RAG case.",
            "Standard uncached rates; recheck official pricing before authorization.",
        ],
    }


def _run_frozen(output_dir: Path) -> None:
    evidence_allowlist = validate_evaluation_contract()
    database_url = os.environ["DATABASE_URL"]
    bearer_token = os.environ["OPSPILOT_API_TOKEN"]
    scope_id = os.environ["OPSPILOT_SCOPE_ID"]
    client = OpenAI(
        timeout=30.0,
        max_retries=0,
        base_url=API_BASE_URL,
    )
    incident_repository = SqlAlchemyIncidentRepository(database_url)
    knowledge_repository = SqlAlchemyKnowledgeRepository(database_url)
    embedder = OpenAIEmbeddingProvider(cast(Any, client))
    ingestor = DocumentIngestor(knowledge_repository, embedder)
    retriever = LocalRetriever(knowledge_repository, embedder)
    report_generator = OpenAIReportGenerator(
        cast(Any, client),
        retriever=retriever,
        evidence_allowlist=evidence_allowlist,
    )
    app = create_app(
        incident_repository,
        bearer_token=bearer_token,
        scope_id=scope_id,
        database_ready=incident_repository.is_ready,
        report_generator=report_generator,
    )
    try:
        preflight = client.responses.create(
            model=MODEL,
            input="Reply OK.",
            reasoning={"effort": "low"},
            max_output_tokens=PREFLIGHT_OUTPUT_TOKENS,
            store=False,
        )
        if preflight.model != MODEL:
            raise RuntimeError("preflight returned a model other than the pinned model")
        if preflight.usage is None:
            raise RuntimeError("preflight did not return token usage")
        preflight_usage = {
            "input_tokens": preflight.usage.input_tokens,
            "output_tokens": preflight.usage.output_tokens,
        }

        corpus_identity = frozen_corpus_identity()
        corpus_text = (ROOT / corpus_identity["path"]).read_text()
        embedding_result = ingestor.ingest(
            DocumentInput(
                source_id=corpus_identity["source_id"],
                scope_id=scope_id,
                source_uri=corpus_identity["source_uri"],
                license="Apache-2.0 synthetic",
                captured_at=date.today(),
                content=corpus_text,
            )
        )
        corpus_embedding_tokens = embedder.last_usage_tokens
        cases = [
            case
            for case in load_cases(ROOT / "datasets" / "evaluation" / "cases.jsonl")
            if case.split == "test"
        ]
        incident_ids: dict[str, str] = {}

        with TestClient(app) as api:

            def generate(incident: dict[str, str], strategy: str) -> ModelOutput:
                key = json.dumps(incident, sort_keys=True)
                if key not in incident_ids:
                    created = api.post(
                        "/api/v1/incidents",
                        headers={"Authorization": f"Bearer {bearer_token}"},
                        json=incident,
                    )
                    if created.status_code != 201:
                        raise RuntimeError(
                            f"incident creation failed: HTTP {created.status_code}"
                        )
                    incident_ids[key] = created.json()["id"]
                response = api.post(
                    f"/api/v1/incidents/{incident_ids[key]}/reports",
                    headers={"Authorization": f"Bearer {bearer_token}"},
                    json={"strategy": strategy},
                )
                if response.status_code != 200:
                    raise RuntimeError(
                        f"report generation failed: HTTP {response.status_code}"
                    )
                return model_output_from_api(response.json(), response.headers)

            results = run_paired(cases, generate)
        protocol = json.loads((ROOT / "evaluations" / "protocol.json").read_text())
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            cwd=ROOT,
        ).stdout.strip()
        query_embedding_tokens = sum(
            result.rag.embedding_tokens or 0
            for result in results
            if result.rag is not None
        )
        write_run(
            output_dir,
            results,
            dataset_version=protocol["dataset_version"],
            protocol_version=protocol["protocol_version"],
            commit=commit,
            corpus_version=protocol["retrieval_config"]["corpus_version"],
            retrieval_config=protocol["retrieval_config"],
            embedding_usage={
                "corpus_tokens": corpus_embedding_tokens,
                "query_tokens": query_embedding_tokens,
                "corpus_chunks_embedded": embedding_result.embedded_count,
            },
            preflight_usage=preflight_usage,
            real_execution=True,
        )
    finally:
        report_generator.close()
        knowledge_repository.dispose()
        incident_repository.dispose()
        client.close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute-real", action="store_true")
    parser.add_argument("--approved-estimate-usd", type=float)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args(argv)
    estimate = estimate_frozen_run()
    if not args.execute_real:
        print(json.dumps(estimate, indent=2, sort_keys=True))
        return
    approved = args.approved_estimate_usd
    if (
        approved is None
        or not estimate["estimated_total_usd"] <= approved < SPEND_LIMIT_USD
    ):
        raise SystemExit(
            "pass the owner-approved estimate, which must remain below USD 1"
        )
    if args.output_dir is None:
        raise SystemExit("--output-dir is required for a real run")
    try:
        args.output_dir.resolve().relative_to(ROOT.resolve())
    except ValueError:
        pass
    else:
        raise SystemExit("--output-dir must be outside the repository")
    if any(
        not os.environ.get(name, "").strip()
        for name in (
            "DATABASE_URL",
            "OPSPILOT_API_TOKEN",
            "OPSPILOT_SCOPE_ID",
            "OPENAI_API_KEY",
        )
    ):
        raise SystemExit("database, API, scope, and OpenAI settings are required")
    _run_frozen(args.output_dir)


if __name__ == "__main__":
    main()
