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
