import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluations.runner import (
    ModelOutput,
    PairResult,
    _validate_real_run,
    citation_validity,
    create_blinded_review,
    human_scores_from_blind_review,
    load_cases,
    recall_at_k,
    run_paired,
    summarize,
    write_run,
)

CASES = ROOT / "datasets/evaluation/cases.jsonl"


def test_dataset_has_versioned_splits_and_no_family_leakage() -> None:
    cases = load_cases(CASES)

    assert len(cases) == 50
    assert sum(case.split == "dev" for case in cases) == 20
    assert sum(case.split == "test" for case in cases) == 30
    assert {case.family for case in cases if case.split == "dev"}.isdisjoint(
        case.family for case in cases if case.split == "test"
    )
    assert any(case.answerable for case in cases)
    assert any(case.expected_abstention for case in cases)
    assert any(len(case.relevant_evidence) > 1 for case in cases)


def test_dataset_locators_match_plain_retriever_headings() -> None:
    expected = {
        "Database connection pool exhaustion",
        "Deployment readiness checks",
        "Dependency outage",
    }
    manifest = json.loads((ROOT / "datasets/evaluation/manifest.json").read_text())
    manifest_locators = set(manifest["corpus_references"][0]["locators"])
    case_locators = {
        locator
        for case in load_cases(CASES)
        for _source_id, _version, locator in case.relevant_evidence
    }

    assert manifest_locators == expected
    assert case_locators == expected
    assert all(not locator.startswith("#") for locator in case_locators)


def test_protocol_pins_models_budget_and_paired_gate() -> None:
    protocol = json.loads((ROOT / "evaluations/protocol.json").read_text())

    assert protocol["model"] == "gpt-6-luna"
    assert protocol["embedding_model"] == "text-embedding-3-small"
    assert protocol["primary_metric"]["minimum_rag_improvement"] == 0.1
    assert (
        "precision and recall must both"
        in protocol["primary_metric"]["abstention_gate"]
    )
    assert protocol["real_run_gate"]["offline_default"] is True
    assert protocol["real_run_gate"]["calls_allowed_without_owner_approval"] is False
    assert protocol["real_run_gate"]["spend_target_usd"] == 0.99
    assert (
        "zero automatic retries" in protocol["real_run_gate"]["estimate_must_include"]
    )


def test_dataset_rejects_family_overlap(tmp_path: Path) -> None:
    row = {
        "case_id": "dev-1",
        "split": "dev",
        "family": "same-family",
        "incident": {"description": "synthetic"},
        "answerable": True,
        "expected_abstention": False,
        "reference_facts": ["fact"],
        "relevant_evidence": [],
    }
    path = tmp_path / "cases.jsonl"
    path.write_text(
        "\n".join(
            json.dumps({**row, "case_id": f"{split}-1", "split": split})
            for split in ("dev", "test")
        )
    )

    with pytest.raises(ValueError, match="appears in both splits"):
        load_cases(path)


def test_dataset_rejects_incomplete_evidence_reference(tmp_path: Path) -> None:
    row = {
        "case_id": "dev-1",
        "split": "dev",
        "family": "dev-family",
        "incident": {"description": "synthetic"},
        "answerable": True,
        "expected_abstention": False,
        "reference_facts": ["fact"],
        "relevant_evidence": [{"source_id": "runbook", "version": "1"}],
    }
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps(row))

    with pytest.raises(ValueError, match="evidence references require"):
        load_cases(path)


def test_paired_runner_sends_only_incident_input_and_same_values() -> None:
    case = load_cases(CASES)[0]
    calls: list[tuple[dict[str, str], str]] = []

    def generate(incident: dict[str, str], strategy: str) -> ModelOutput:
        calls.append((incident, strategy))
        return ModelOutput(report={"abstained": False, "hypotheses": []})

    paired = run_paired([case], generate)

    assert len(paired) == 1
    assert [strategy for _, strategy in calls] == ["baseline", "rag"]
    assert calls[0][0] == calls[1][0] == case.incident
    assert all(set(incident) == set(case.incident) for incident, _ in calls)


def test_paired_runner_refuses_to_mix_dev_and_test_splits() -> None:
    cases = load_cases(CASES)
    one_dev = next(case for case in cases if case.split == "dev")
    one_test = next(case for case in cases if case.split == "test")

    with pytest.raises(ValueError, match="one dataset split"):
        run_paired(
            [one_dev, one_test],
            lambda _incident, _strategy: ModelOutput(report={"abstained": False}),
        )


def test_blind_review_hides_case_and_strategy_then_maps_scores() -> None:
    case = load_cases(CASES)[0]
    result = run_paired(
        [case],
        lambda _incident, _strategy: ModelOutput(
            report={"abstained": False, "hypotheses": []}
        ),
    )[0]

    packets, key = create_blinded_review([result], seed=7)

    assert len(packets) == 2
    assert all(set(packet) == {"review_id", "incident", "report"} for packet in packets)
    assert {reference["strategy"] for reference in key.values()} == {
        "baseline",
        "rag",
    }
    scores = {packet["review_id"]: True for packet in packets}
    assert human_scores_from_blind_review(key, scores) == {
        (case.case_id, "baseline"): True,
        (case.case_id, "rag"): True,
    }


def test_paired_runner_records_strategy_failures_without_stopping() -> None:
    case = load_cases(CASES)[0]

    def generate(_incident: dict[str, str], strategy: str) -> ModelOutput:
        if strategy == "baseline":
            raise TimeoutError("secret error detail")
        return ModelOutput(report={"abstained": False, "hypotheses": []})

    result = run_paired([case], generate)[0]

    assert result.baseline is None
    assert result.rag is not None
    assert result.failures == ("baseline: TimeoutError",)
    assert "secret error detail" not in str(result.failures)


def test_recall_at_five_uses_stable_source_locators() -> None:
    target = ("runbook", "1", "## Pool exhaustion")
    retrieved = [
        {"source_id": "other", "version": "1", "locator": "## Other"},
        {"source_id": "runbook", "version": "1", "locator": "## Pool exhaustion"},
    ]

    assert recall_at_k([target], retrieved) == 1.0
    assert recall_at_k([], retrieved) is None
    with pytest.raises(ValueError, match="positive"):
        recall_at_k([target], retrieved, k=0)


def test_citation_validity_counts_missing_or_malformed_refs_as_invalid() -> None:
    valid = {"source_id": "runbook", "version": "1", "locator": "## Pool"}
    report = {
        "hypotheses": [
            {"statement": "supported", "evidence": [valid]},
            {
                "statement": "fabricated",
                "evidence": [
                    {"source_id": "missing", "version": "1", "locator": "## Nope"},
                    "malformed",
                ],
            },
        ]
    }
    retrieved = [{**valid, "text": "source text"}]

    assert citation_validity(report, retrieved) == pytest.approx(1 / 3)
    assert citation_validity({"hypotheses": []}, retrieved) is None


def test_summary_reports_abstention_and_paired_human_correctness() -> None:
    first = PairResult(
        case_id="case-1",
        expected_abstention=True,
        relevant_evidence=(),
        baseline=ModelOutput(report={"abstained": True, "hypotheses": []}),
        rag=ModelOutput(report={"abstained": True, "hypotheses": []}),
    )
    second = PairResult(
        case_id="case-2",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=ModelOutput(report={"abstained": True, "hypotheses": []}),
        rag=ModelOutput(report={"abstained": False, "hypotheses": []}),
    )
    correctness = {
        ("case-1", "baseline"): True,
        ("case-1", "rag"): True,
        ("case-2", "baseline"): False,
        ("case-2", "rag"): True,
    }

    metrics = summarize([first, second], correctness)

    assert metrics["strategies"]["baseline"]["abstention"] == {
        "precision": 0.5,
        "recall": 1.0,
    }
    assert metrics["human_correctness"]["paired_difference"] == 0.5
    assert len(metrics["human_correctness"]["bootstrap_95_ci"]) == 2
    assert metrics["human_correctness"]["abstention_not_worse"] is True
    assert metrics["human_correctness"]["target_met"] is True
    assert metrics["by_split"]["test"]["strategies"]["baseline"]["abstention"] == {
        "precision": 0.5,
        "recall": 1.0,
    }


def test_summary_requires_complete_human_review() -> None:
    result = PairResult(
        case_id="case-1",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=ModelOutput(report={"abstained": False, "hypotheses": []}),
        rag=ModelOutput(report={"abstained": False, "hypotheses": []}),
    )

    with pytest.raises(ValueError, match="missing human review scores"):
        summarize([result], {("case-1", "baseline"): True})


def test_fake_outputs_cannot_be_written_as_real_result_artifacts(
    tmp_path: Path,
) -> None:
    result = PairResult(
        case_id="case-1",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=ModelOutput(report={"abstained": False, "hypotheses": []}),
        rag=ModelOutput(report={"abstained": False, "hypotheses": []}),
    )
    output = tmp_path / "results" / "run-1"

    with pytest.raises(ValueError, match="explicitly real run"):
        write_run(
            output,
            [result],
            dataset_version="0.1.0",
            protocol_version="0.1.0",
            commit="fake",
            prompt_version="v1",
            corpus_version="v1",
            retrieval_config={"top_k": 5},
        )
    assert not output.exists()


def test_empty_run_cannot_create_real_result_artifacts(tmp_path: Path) -> None:
    output = tmp_path / "results" / "empty"

    with pytest.raises(ValueError, match="non-empty explicitly real run"):
        write_run(
            output,
            [],
            dataset_version="0.1.0",
            protocol_version="0.1.0",
            commit="test",
            prompt_version="v1",
            corpus_version="v1",
            retrieval_config={"top_k": 5},
            real_execution=True,
        )
    assert not output.exists()


def test_missing_outputs_need_recorded_real_failures() -> None:
    missing = PairResult(
        case_id="case-1",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=None,
        rag=None,
        split="test",
        incident={"description": "synthetic"},
    )
    failed = PairResult(
        case_id="case-1",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=None,
        rag=None,
        failures=("baseline: TimeoutError", "rag: ConnectionError"),
        split="test",
        incident={"description": "synthetic"},
    )

    with pytest.raises(ValueError, match="must be recorded as a failure"):
        _validate_real_run([missing], real_execution=True)
    _validate_real_run([failed], real_execution=True)
