import json

import pytest

import evaluations.run_frozen as frozen_run
import evaluations.runner as evaluation_runner
from evaluations.run_frozen import ROOT, estimate_frozen_run, main


def test_frozen_run_estimate_is_conservative_and_below_the_gate() -> None:
    estimate = estimate_frozen_run()

    assert estimate["test_cases"] == 30
    assert estimate["report_calls"] == 60
    assert estimate["model_identity_preflight_calls"] == 1
    assert estimate["estimated_total_usd"] < 0.99
    assert "one attempt each" in estimate["assumptions"][0]


def test_preflight_output_budget_meets_provider_minimum() -> None:
    assert frozen_run.PREFLIGHT_OUTPUT_TOKENS >= 16


def test_frozen_run_defaults_to_printing_estimate_without_credentials(
    monkeypatch, capsys
) -> None:
    for name in (
        "DATABASE_URL",
        "OPSPILOT_API_TOKEN",
        "OPSPILOT_SCOPE_ID",
        "OPENAI_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)

    main([])

    assert json.loads(capsys.readouterr().out)["report_calls"] == 60


def test_real_frozen_run_rejects_result_key_inside_repository(monkeypatch) -> None:
    for name in (
        "DATABASE_URL",
        "OPSPILOT_API_TOKEN",
        "OPSPILOT_SCOPE_ID",
        "OPENAI_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(SystemExit, match="outside the repository"):
        main(
            [
                "--execute-real",
                "--approved-estimate-usd",
                "0.30",
                "--output-dir",
                str(ROOT / "evaluations" / "results" / "private"),
            ]
        )


def test_corpus_contract_drift_fails_before_provider_call(
    monkeypatch, tmp_path
) -> None:
    protocol = json.loads((ROOT / "evaluations/protocol.json").read_text())
    protocol["retrieval_config"]["corpus_source_id"] = "wrong-source"
    monkeypatch.setattr(evaluation_runner, "_protocol", lambda: protocol)
    monkeypatch.setattr(
        frozen_run, "OpenAI", lambda **_kwargs: pytest.fail("provider was initialized")
    )

    with pytest.raises(ValueError, match="identity does not match"):
        frozen_run._run_frozen(tmp_path)


def test_estimate_rejects_corpus_hash_drift(monkeypatch, tmp_path) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus_dir = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus_dir.mkdir(parents=True)
    (evaluations / "protocol.json").write_text(
        (ROOT / "evaluations/protocol.json").read_text()
    )
    (dataset / "manifest.json").write_text(
        (ROOT / "datasets/evaluation/manifest.json").read_text()
    )
    corpus = corpus_dir / "payments-synthetic.md"
    corpus.write_text("drifted frozen corpus")
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )

    with pytest.raises(ValueError, match="corpus hash"):
        estimate_frozen_run()


def test_real_run_ingests_the_validated_snapshot_after_preflight_edit(
    monkeypatch, tmp_path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus_dir = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus_dir.mkdir(parents=True)
    (evaluations / "protocol.json").write_text(
        (ROOT / "evaluations/protocol.json").read_text()
    )
    (dataset / "manifest.json").write_text(
        (ROOT / "datasets/evaluation/manifest.json").read_text()
    )
    (dataset / "cases.jsonl").write_text(
        (ROOT / "datasets/evaluation/cases.jsonl").read_text()
    )
    (corpus_dir / "payments-synthetic.md").write_text(
        (ROOT / "datasets/corpus/payments-synthetic.md").read_text()
    )
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )
    monkeypatch.setattr(frozen_run, "ROOT", tmp_path)
    identity, snapshot, _ = evaluation_runner._validated_frozen_corpus()
    captured = {}

    class FakeClient:
        def __init__(self, **_kwargs):
            self.responses = self
            self.usage = type("Usage", (), {"input_tokens": 1, "output_tokens": 1})()

        def create(self, **_kwargs):
            (tmp_path / identity["path"]).write_text("edited during preflight")
            self.model = frozen_run.MODEL
            return self

        def close(self):
            pass

    class FakeRepository:
        def __init__(self, *_args, **_kwargs):
            pass

        def is_ready(self):
            return True

        def dispose(self):
            pass

    class FakeEmbedder:
        last_usage_tokens = 1

    class FakeIngestor:
        def __init__(self, *_args):
            pass

        def ingest(self, document):
            captured["document"] = document
            raise RuntimeError("stop after snapshot assertion")

    class FakeReportGenerator:
        def __init__(self, *_args, **_kwargs):
            pass

        def close(self):
            pass

    monkeypatch.setenv("DATABASE_URL", "fake")
    monkeypatch.setenv("OPSPILOT_API_TOKEN", "fake")
    monkeypatch.setenv("OPSPILOT_SCOPE_ID", "fake")
    monkeypatch.setattr(frozen_run, "OpenAI", FakeClient)
    monkeypatch.setattr(frozen_run, "SqlAlchemyIncidentRepository", FakeRepository)
    monkeypatch.setattr(frozen_run, "SqlAlchemyKnowledgeRepository", FakeRepository)
    monkeypatch.setattr(
        frozen_run, "OpenAIEmbeddingProvider", lambda *_args: FakeEmbedder()
    )
    monkeypatch.setattr(frozen_run, "DocumentIngestor", FakeIngestor)
    monkeypatch.setattr(frozen_run, "LocalRetriever", lambda *_args: object())
    monkeypatch.setattr(frozen_run, "OpenAIReportGenerator", FakeReportGenerator)
    monkeypatch.setattr(frozen_run, "create_app", lambda *_args, **_kwargs: object())

    try:
        with pytest.raises(RuntimeError, match="stop after snapshot"):
            frozen_run._run_frozen(tmp_path)
        assert captured["document"].content == snapshot
        assert captured["document"].source_id == identity["source_id"]
        assert captured["document"].source_uri == identity["source_uri"]
    finally:
        (tmp_path / identity["path"]).write_text(snapshot)
