import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import evaluations.runner as evaluation_runner
from evaluations.runner import (
    EvaluationCase,
    ModelOutput,
    PairResult,
    _validate_real_run,
    citation_validity,
    create_blinded_review,
    finalize_human_review,
    generation_parameters_from_headers,
    human_scores_from_blind_review,
    load_cases,
    model_output_from_api,
    recall_at_k,
    run_paired,
    summarize,
    validate_evaluation_contract,
    write_run,
)

CASES = ROOT / "datasets/evaluation/cases.jsonl"
PROTOCOL = json.loads((ROOT / "evaluations/protocol.json").read_text())
RETRIEVAL_CONFIG = PROTOCOL["retrieval_config"]
CORPUS_VERSION = RETRIEVAL_CONFIG["corpus_version"]


def real_output(strategy: str) -> ModelOutput:
    return ModelOutput(
        report={
            "abstained": False,
            "hypotheses": [
                {
                    "statement": "diagnostic hypothesis",
                    "evidence": [],
                }
            ],
        },
        retrieved_evidence=(),
        execution_mode="real",
        provider="openai",
        model="gpt-6-luna",
        prompt_version="report-v1",
        prompt_sha256="f654ebbde9768b883e739fc240124222bf71b655458beb69e410923241c82bd5",
        generation_parameters=generation_parameters_from_headers(
            {
                "X-OpsPilot-Reasoning-Effort": "low",
                "X-OpsPilot-Max-Output-Tokens": "1024",
                "X-OpsPilot-Store": "false",
            }
        ),
        input_tokens=100,
        output_tokens=50,
        cost_usd=0.000035,
        cost_basis="actual",
        elapsed_ms=25,
    )


def real_pair(case: EvaluationCase) -> PairResult:
    return PairResult(
        case_id=case.case_id,
        expected_abstention=case.expected_abstention,
        relevant_evidence=case.relevant_evidence,
        baseline=real_output("baseline"),
        rag=real_output("rag"),
        split=case.split,
        incident=case.incident,
        family=case.family,
        case_type=case.case_type,
        answerable=case.answerable,
        reference_facts=case.reference_facts,
    )


def test_dataset_has_versioned_splits_and_no_family_leakage() -> None:
    cases = load_cases(CASES)

    assert len(cases) == 50
    assert sum(case.split == "dev" for case in cases) == 20
    assert sum(case.split == "test" for case in cases) == 30
    assert {case.family for case in cases if case.split == "dev"}.isdisjoint(
        case.family for case in cases if case.split == "test"
    )
    assert {case.family for case in cases if case.split == "test"} == {
        "test-dependency-timeout",
        "test-insufficient-evidence",
        "test-conflicting-signals",
    }
    assert any(case.answerable for case in cases)
    assert any(case.expected_abstention for case in cases)
    assert any(len(case.relevant_evidence) > 1 for case in cases)
    assert {
        kind: sum(case.split == "dev" and case.case_type == kind for case in cases)
        for kind in ("answerable", "insufficient", "conflicting")
    } == {"answerable": 7, "insufficient": 7, "conflicting": 6}


def test_dataset_evidence_uses_content_hash_and_unambiguous_section_locators() -> None:
    expected = {"lines:7-14", "lines:16-22", "lines:24-31"}
    expected_version = (
        "a241a1fd6570879d979bf440d2a85daefa0f7d9b40e7b37c4350a3349e6f7dae"
    )
    manifest = json.loads((ROOT / "datasets/evaluation/manifest.json").read_text())
    manifest_locators = set(manifest["corpus_references"][0]["locators"])
    references = {
        (source_id, version, locator)
        for case in load_cases(CASES)
        for source_id, version, locator in case.relevant_evidence
    }

    assert manifest_locators == expected
    assert {locator for _source, _version, locator in references} == expected
    assert all(version == expected_version for _source, version, _loc in references)
    assert manifest["corpus_references"][0]["version"] == expected_version


def test_runtime_chunking_corpus_and_evidence_match_frozen_protocol(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    validate_evaluation_contract()

    monkeypatch.setattr(evaluation_runner, "CHUNKING_VERSION", "stale-version")
    with pytest.raises(ValueError, match="runtime chunking version"):
        validate_evaluation_contract()


@pytest.mark.parametrize(
    ("protocol_field", "wrong"),
    [
        ("corpus_path", "datasets/corpus/other.md"),
        ("corpus_uri", "other://corpus"),
        ("corpus_source_id", "wrong-source"),
        ("corpus_version", "0" * 64),
    ],
)
def test_frozen_corpus_identity_rejects_protocol_drift(
    monkeypatch: pytest.MonkeyPatch, protocol_field: str, wrong: str
) -> None:
    identity = evaluation_runner.frozen_corpus_identity()

    assert identity["source_id"] == RETRIEVAL_CONFIG["corpus_source_id"]
    assert identity["path"] == "datasets/corpus/payments-synthetic.md"
    assert identity["source_uri"] == identity["path"]
    assert identity["version"] == RETRIEVAL_CONFIG["corpus_version"]

    protocol = dict(PROTOCOL)
    protocol["retrieval_config"] = dict(RETRIEVAL_CONFIG, **{protocol_field: wrong})
    monkeypatch.setattr(evaluation_runner, "_protocol", lambda: protocol)
    with pytest.raises(ValueError, match="identity does not match"):
        evaluation_runner.frozen_corpus_identity()


@pytest.mark.parametrize(
    ("field", "wrong"),
    [
        ("path", "datasets/corpus/other.md"),
        ("source_uri", "other://corpus"),
        ("source_id", "wrong-source"),
        ("version", "0" * 64),
    ],
)
def test_frozen_corpus_identity_rejects_manifest_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, field: str, wrong: str
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    shutil.copy2(ROOT / "datasets/evaluation/cases.jsonl", dataset / "cases.jsonl")
    shutil.copy2(
        ROOT / "datasets/corpus/payments-synthetic.md", corpus / "payments-synthetic.md"
    )
    manifest_path = dataset / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["corpus_references"][0][field] = wrong
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )

    with pytest.raises(ValueError, match="identity does not match"):
        evaluation_runner.frozen_corpus_identity()


def test_frozen_corpus_identity_rejects_path_escape(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    manifest_path = dataset / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["corpus_references"][0]["path"] = "../../outside.md"
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )

    with pytest.raises(ValueError, match="stay inside the repository"):
        evaluation_runner.frozen_corpus_identity()


def test_frozen_corpus_identity_rejects_absolute_path_escape(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    manifest_path = dataset / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["corpus_references"][0]["path"] = str(tmp_path.parent / "outside.md")
    manifest_path.write_text(json.dumps(manifest))
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )

    with pytest.raises(ValueError, match="stay inside the repository"):
        evaluation_runner.frozen_corpus_identity()


def test_artifact_helpers_use_the_validated_corpus_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus_dir = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus_dir.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    shutil.copy2(ROOT / "datasets/evaluation/cases.jsonl", dataset / "cases.jsonl")
    corpus_path = corpus_dir / "payments-synthetic.md"
    shutil.copy2(ROOT / "datasets/corpus/payments-synthetic.md", corpus_path)
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )
    case = next(case for case in load_cases(CASES) if case.split == "test")
    result = real_pair(case)
    validate_evaluation_contract()
    snapshot = corpus_path.read_text()
    corpus_path.write_text("edited after the run snapshot was validated")
    output = tmp_path / "results" / "run-snapshot"
    monkeypatch.setattr(
        evaluation_runner,
        "validate_evaluation_contract",
        lambda: pytest.fail("live corpus contract was re-read"),
    )

    write_run(
        output,
        [result],
        dataset_version="0.2.0",
        protocol_version="0.2.0",
        commit="reviewed-commit",
        corpus_version=CORPUS_VERSION,
        retrieval_config=RETRIEVAL_CONFIG,
        real_execution=True,
        frozen_corpus=snapshot,
    )
    key = json.loads((output / "human-review-key.json").read_text())
    finalize_human_review(
        output,
        [result],
        {review_id: True for review_id in key},
    )
    assert (output / "human-review-scores.json").exists()


def test_full_frozen_summary_keeps_the_validated_corpus_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus_dir = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus_dir.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    shutil.copy2(ROOT / "datasets/evaluation/cases.jsonl", dataset / "cases.jsonl")
    corpus_path = corpus_dir / "payments-synthetic.md"
    shutil.copy2(ROOT / "datasets/corpus/payments-synthetic.md", corpus_path)
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )
    results = [
        real_pair(case)
        for case in load_cases(dataset / "cases.jsonl")
        if case.split == "test"
    ]
    snapshot = corpus_path.read_text()
    validate_evaluation_contract()
    corpus_path.write_text("edited after the run snapshot was validated")
    monkeypatch.setattr(
        evaluation_runner,
        "validate_evaluation_contract",
        lambda: pytest.fail("live corpus contract was re-read"),
    )

    summary = summarize(results, frozen_corpus=snapshot)

    assert summary["frozen_test_complete"] is True


def test_human_review_finalization_uses_the_recorded_corpus_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus_dir = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus_dir.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    shutil.copy2(ROOT / "datasets/evaluation/cases.jsonl", dataset / "cases.jsonl")
    corpus_path = corpus_dir / "payments-synthetic.md"
    shutil.copy2(ROOT / "datasets/corpus/payments-synthetic.md", corpus_path)
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )
    results = [
        real_pair(case)
        for case in load_cases(dataset / "cases.jsonl")
        if case.split == "test"
    ]
    snapshot = corpus_path.read_text()
    validate_evaluation_contract()
    output = tmp_path / "results" / "complete-snapshot"
    write_run(
        output,
        results,
        dataset_version="0.2.0",
        protocol_version="0.2.0",
        commit="reviewed-commit",
        corpus_version=CORPUS_VERSION,
        retrieval_config=RETRIEVAL_CONFIG,
        real_execution=True,
        frozen_corpus=snapshot,
    )
    corpus_path.write_text("edited after the run snapshot was validated")
    key = json.loads((output / "human-review-key.json").read_text())
    monkeypatch.setattr(
        evaluation_runner,
        "validate_evaluation_contract",
        lambda: pytest.fail("live corpus contract was re-read"),
    )

    finalize_human_review(
        output,
        results,
        {review_id: True for review_id in key},
    )

    assert (output / "human-review-scores.json").exists()


def test_artifact_writer_rejects_caller_fabricated_corpus_references(
    tmp_path: Path,
) -> None:
    case = next(case for case in load_cases(CASES) if case.split == "test")
    fabricated = {
        "source_id": "fabricated",
        "version": "0" * 64,
        "locator": "lines:1-1",
    }
    rag = replace(
        real_output("rag"),
        retrieved_evidence=(fabricated,),
        report={
            "abstained": False,
            "hypotheses": [{"statement": "fabricated", "evidence": [fabricated]}],
        },
    )
    result = replace(real_pair(case), rag=rag)

    with pytest.raises(
        ValueError, match="RAG retrieved evidence is outside the frozen corpus"
    ):
        write_run(
            tmp_path / "results" / "run-fabricated",
            [result],
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="reviewed-commit",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
            real_execution=True,
            frozen_corpus=(ROOT / "datasets/corpus/payments-synthetic.md").read_text(),
        )


def test_validated_corpus_snapshot_is_unchanged_by_later_file_edit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evaluations = tmp_path / "evaluations"
    dataset = tmp_path / "datasets" / "evaluation"
    corpus_dir = tmp_path / "datasets" / "corpus"
    evaluations.mkdir()
    dataset.mkdir(parents=True)
    corpus_dir.mkdir(parents=True)
    shutil.copy2(evaluation_runner.PROTOCOL_PATH, evaluations / "protocol.json")
    shutil.copy2(ROOT / "datasets/evaluation/manifest.json", dataset / "manifest.json")
    shutil.copy2(ROOT / "datasets/evaluation/cases.jsonl", dataset / "cases.jsonl")
    corpus_path = corpus_dir / "payments-synthetic.md"
    shutil.copy2(ROOT / "datasets/corpus/payments-synthetic.md", corpus_path)
    monkeypatch.setattr(
        evaluation_runner, "PROTOCOL_PATH", evaluations / "protocol.json"
    )

    identity, validated_text, references = evaluation_runner._validated_frozen_corpus()
    corpus_path.write_text("changed after validation")

    assert validated_text != corpus_path.read_text()
    assert identity["source_id"] == RETRIEVAL_CONFIG["corpus_source_id"]
    assert all(reference[1] == identity["version"] for reference in references)


def test_conflicting_case_labels_are_derived_from_each_incident() -> None:
    cases = {case.case_id: case for case in load_cases(CASES)}
    expected = {
        "test-conflicting-signals-01-pool-vs-ready": {"lines:7-14", "lines:16-22"},
        "test-conflicting-signals-02-dependency-vs-db": {"lines:7-14", "lines:24-31"},
        "test-conflicting-signals-03-ready-vs-probe": {"lines:16-22"},
        "test-conflicting-signals-04-latency-vs-timeout": {"lines:24-31"},
        "test-conflicting-signals-05-pool-vs-db-limit": {"lines:7-14"},
        "test-conflicting-signals-06-release-vs-config": {"lines:16-22"},
        "test-conflicting-signals-07-regional-split": {"lines:24-31"},
        "test-conflicting-signals-08-two-errors": {"lines:16-22", "lines:24-31"},
        "test-conflicting-signals-09-recovery-disagreement": {"lines:16-22"},
        "test-conflicting-signals-10-healthy-vs-errors": {"lines:24-31"},
    }
    for case_id, locators in expected.items():
        assert {
            reference[2] for reference in cases[case_id].relevant_evidence
        } == locators


def test_protocol_pins_models_budget_and_paired_gate() -> None:
    protocol = PROTOCOL

    assert protocol["model"] == "gpt-6-luna"
    assert protocol["embedding_model"] == "text-embedding-3-small"
    assert protocol["primary_metric"]["minimum_rag_improvement_percentage_points"] == 10
    assert protocol["generation_parameters"] == {
        "reasoning_effort": "low",
        "max_output_tokens": 1024,
        "store": False,
    }
    assert protocol["prompt_versions"]["baseline"] == "report-v1"
    assert protocol["prompt_versions"]["rag"] == "report-v1"
    assert protocol["prompt_versions"]["sha256"] == (
        "f654ebbde9768b883e739fc240124222bf71b655458beb69e410923241c82bd5"
    )
    assert protocol["retrieval_config"]["top_k"] == 5
    assert protocol["retrieval_config"]["chunking_version"] == (
        "sections-400-40-complete-section-v3"
    )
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


def test_generation_parameters_are_consumed_from_response_headers() -> None:
    assert generation_parameters_from_headers(
        {
            "x-opspilot-reasoning-effort": "low",
            "X-OpsPilot-Max-Output-Tokens": "1024",
            "X-OpsPilot-Store": "false",
        }
    ) == {
        "reasoning_effort": "low",
        "max_output_tokens": 1024,
        "store": False,
    }
    with pytest.raises(ValueError, match="store header"):
        generation_parameters_from_headers(
            {
                "X-OpsPilot-Reasoning-Effort": "low",
                "X-OpsPilot-Max-Output-Tokens": "1024",
                "X-OpsPilot-Store": "sometimes",
            }
        )


def test_api_report_metadata_preserves_retrieved_evidence_and_usage() -> None:
    output = model_output_from_api(
        {"abstained": True, "hypotheses": []},
        {
            "X-OpsPilot-Provider": "openai",
            "X-OpsPilot-Model": "gpt-6-luna",
            "X-OpsPilot-Prompt-Version": "report-v1",
            "X-OpsPilot-Prompt-SHA256": PROTOCOL["prompt_versions"]["sha256"],
            "X-OpsPilot-Reasoning-Effort": "low",
            "X-OpsPilot-Max-Output-Tokens": "1024",
            "X-OpsPilot-Store": "false",
            "X-OpsPilot-Input-Tokens": "100",
            "X-OpsPilot-Output-Tokens": "20",
            "X-OpsPilot-Embedding-Tokens": "12",
            "X-OpsPilot-Elapsed-Ms": "5",
            "X-OpsPilot-Retrieved-Evidence": json.dumps(
                [{"source_id": "runbook", "version": "a" * 64, "locator": "lines:7-14"}]
            ),
        },
    )

    assert output.execution_mode == "real"
    assert output.embedding_tokens == 12
    assert output.generation_parameters == {
        "reasoning_effort": "low",
        "max_output_tokens": 1024,
        "store": False,
    }
    assert output.retrieved_evidence == (
        {"source_id": "runbook", "version": "a" * 64, "locator": "lines:7-14"},
    )


def test_dataset_rejects_family_overlap(tmp_path: Path) -> None:
    row = {
        "case_id": "dev-1",
        "split": "dev",
        "family": "same-family",
        "case_type": "answerable",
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
        "case_type": "answerable",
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
            report={
                "abstained": False,
                "hypotheses": [
                    {"statement": "cause", "evidence": [{"source_id": "secret"}]}
                ],
            }
        ),
    )[0]

    packets, key = create_blinded_review([result], seed=7)

    assert len(packets) == 2
    assert all(
        set(packet)
        == {
            "review_id",
            "incident",
            "reference_facts",
            "expected_abstention",
            "report",
        }
        for packet in packets
    )
    assert all(
        "evidence" not in hypothesis
        for packet in packets
        for hypothesis in packet["report"]["hypotheses"]
    )
    assert all(
        packet["reference_facts"] == list(case.reference_facts) for packet in packets
    )
    assert all(
        packet["expected_abstention"] == case.expected_abstention for packet in packets
    )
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
    summary = summarize([result])
    assert summary["complete"] is False
    assert summary["strategies"]["baseline"]["abstention"] == {
        "precision": None,
        "recall": None,
        "scored_reports": 0,
    }


def test_incomplete_run_cannot_meet_human_correctness_gate() -> None:
    result = PairResult(
        case_id="case-1",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=ModelOutput(report={"abstained": False, "hypotheses": []}),
        rag=None,
        failures=("rag: TimeoutError",),
    )
    summary = summarize([result], {("case-1", "baseline"): True})

    assert summary["complete"] is False
    assert summary["human_correctness"]["target_met"] is False
    assert summary["human_correctness"]["paired_difference_percentage_points"] is None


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


def test_recall_at_k_counts_unique_section_evidence_not_chunks() -> None:
    first = {"source_id": "runbook", "version": "hash", "locator": "lines:7-14"}
    second = {"source_id": "runbook", "version": "hash", "locator": "lines:16-22"}

    assert (
        recall_at_k([("runbook", "hash", "lines:16-22")], [first, first, second], k=2)
        == 1.0
    )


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


def test_citation_validity_deduplicates_repeated_section_references() -> None:
    valid = {"source_id": "runbook", "version": "hash", "locator": "lines:7-14"}
    report = {
        "hypotheses": [
            {"evidence": [valid, valid]},
            {"evidence": [valid]},
        ]
    }

    assert (
        citation_validity(report, [{**valid, "text": "one of several chunks"}]) == 1.0
    )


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
        "scored_reports": 2,
    }
    assert metrics["human_correctness"]["paired_difference_percentage_points"] == 50
    assert len(metrics["human_correctness"]["bootstrap_95_ci_percentage_points"]) == 2
    assert metrics["human_correctness"]["abstention_not_worse"] is True
    assert metrics["human_correctness"]["target_met"] is False
    assert metrics["frozen_test_complete"] is False
    assert metrics["by_split"]["test"]["strategies"]["baseline"]["abstention"] == {
        "precision": 0.5,
        "recall": 1.0,
        "scored_reports": 2,
    }
    assert metrics["by_family"]["unknown"]["case_count"] == 2
    assert metrics["by_case_type"]["answerable"]["case_count"] == 2


def test_only_complete_frozen_test_set_can_meet_human_correctness_target() -> None:
    test_cases = [case for case in load_cases(CASES) if case.split == "test"]
    results = [
        PairResult(
            case_id=case.case_id,
            expected_abstention=case.expected_abstention,
            relevant_evidence=case.relevant_evidence,
            baseline=ModelOutput(
                report={"abstained": case.expected_abstention, "hypotheses": []}
            ),
            rag=ModelOutput(
                report={"abstained": case.expected_abstention, "hypotheses": []}
            ),
            split=case.split,
            incident=case.incident,
            family=case.family,
            case_type=case.case_type,
            answerable=case.answerable,
            reference_facts=case.reference_facts,
        )
        for case in test_cases
    ]
    scores = {
        (result.case_id, strategy): strategy == "rag"
        for result in results
        for strategy in ("baseline", "rag")
    }

    full_test = summarize(results, scores)
    failed_test = summarize(
        [replace(results[0], failures=("rag: TimeoutError",)), *results[1:]], scores
    )
    dev_cases = [case for case in load_cases(CASES) if case.split == "dev"]
    dev_results = [
        PairResult(
            case_id=case.case_id,
            expected_abstention=case.expected_abstention,
            relevant_evidence=case.relevant_evidence,
            baseline=ModelOutput(
                report={"abstained": case.expected_abstention, "hypotheses": []}
            ),
            rag=ModelOutput(
                report={"abstained": case.expected_abstention, "hypotheses": []}
            ),
            split=case.split,
            incident=case.incident,
            family=case.family,
            case_type=case.case_type,
            answerable=case.answerable,
            reference_facts=case.reference_facts,
        )
        for case in dev_cases
    ]
    dev = summarize(
        dev_results,
        {
            (result.case_id, strategy): strategy == "rag"
            for result in dev_results
            for strategy in ("baseline", "rag")
        },
    )
    subset = summarize(
        results[:1],
        {
            (results[0].case_id, strategy): strategy == "rag"
            for strategy in ("baseline", "rag")
        },
    )

    assert len(test_cases) == 30
    assert full_test["frozen_test_complete"] is True
    assert full_test["human_correctness"]["target_met"] is True
    assert failed_test["complete"] is False
    assert failed_test["human_correctness"]["target_met"] is False
    assert len(dev_results) == 20
    assert dev["human_correctness"]["target_met"] is False
    assert dev["frozen_test_complete"] is False
    assert subset["human_correctness"]["target_met"] is False
    assert subset["frozen_test_complete"] is False


def test_summary_requires_complete_human_review() -> None:
    result = PairResult(
        case_id="case-1",
        expected_abstention=False,
        relevant_evidence=(),
        baseline=ModelOutput(report={"abstained": False, "hypotheses": []}),
        rag=ModelOutput(report={"abstained": False, "hypotheses": []}),
    )

    with pytest.raises(ValueError, match="scores do not match"):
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
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="fake",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
        )
    assert not output.exists()


def test_empty_run_cannot_create_real_result_artifacts(tmp_path: Path) -> None:
    output = tmp_path / "results" / "empty"

    with pytest.raises(ValueError, match="non-empty explicitly real run"):
        write_run(
            output,
            [],
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="test",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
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


def test_real_artifact_write_and_human_review_finalization_are_complete(
    tmp_path: Path,
) -> None:
    case = next(case for case in load_cases(CASES) if case.split == "test")
    result = real_pair(case)
    output = tmp_path / "results" / "run-1"

    write_run(
        output,
        [result],
        dataset_version="0.2.0",
        protocol_version="0.2.0",
        commit="reviewed-commit",
        corpus_version=CORPUS_VERSION,
        retrieval_config=RETRIEVAL_CONFIG,
        real_execution=True,
    )

    manifest = json.loads((output / "manifest.json").read_text())
    cases = [
        json.loads(line) for line in (output / "cases.jsonl").read_text().splitlines()
    ]
    packet = json.loads((output / "human-review.jsonl").read_text().splitlines()[0])
    key = json.loads((output / "human-review-key.json").read_text())
    assert (
        manifest["generation"]["baseline"]["prompt_sha256"]
        == PROTOCOL["prompt_versions"]["sha256"]
    )
    assert (
        manifest["generation"]["rag"]["prompt_sha256"]
        == PROTOCOL["prompt_versions"]["sha256"]
    )
    assert manifest["retrieval_config"]["chunking_version"] == (
        "sections-400-40-complete-section-v3"
    )
    assert cases[0]["reference_facts"] == list(case.reference_facts)
    assert "evidence" not in packet["report"]["hypotheses"][0]
    assert {
        (value["case_id"], value["strategy"], value["split"]) for value in key.values()
    } == {
        (case.case_id, "baseline", "test"),
        (case.case_id, "rag", "test"),
    }

    finalize_human_review(
        output,
        [result],
        {review_id: True for review_id in key},
    )

    finalized = json.loads((output / "manifest.json").read_text())
    assert finalized["metrics"]["complete"] is True
    assert finalized["metrics"]["human_correctness"]["target_met"] is False
    assert (output / "human-review-scores.json").exists()


def test_human_review_finalize_rejects_results_from_another_run(tmp_path: Path) -> None:
    case = next(case for case in load_cases(CASES) if case.split == "test")
    result = real_pair(case)
    output = tmp_path / "results" / "run-2"
    write_run(
        output,
        [result],
        dataset_version="0.2.0",
        protocol_version="0.2.0",
        commit="reviewed-commit",
        corpus_version=CORPUS_VERSION,
        retrieval_config=RETRIEVAL_CONFIG,
        real_execution=True,
    )
    key = json.loads((output / "human-review-key.json").read_text())
    other_case = next(
        case
        for case in load_cases(CASES)
        if case.split == "test" and case.case_id != result.case_id
    )
    other_run = real_pair(other_case)

    with pytest.raises(ValueError, match="recorded run cases and split"):
        finalize_human_review(
            output,
            [other_run],
            {review_id: True for review_id in key},
        )
    assert not (output / "human-review-scores.json").exists()


def test_real_run_rejects_prompt_hash_that_differs_from_protocol(
    tmp_path: Path,
) -> None:
    case = next(case for case in load_cases(CASES) if case.split == "test")
    result = replace(
        real_pair(case), rag=replace(real_output("rag"), prompt_sha256="b" * 64)
    )

    with pytest.raises(ValueError, match="prompt hash does not match the protocol"):
        write_run(
            tmp_path / "results" / "run-mismatch",
            [result],
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="reviewed-commit",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
            real_execution=True,
        )


def test_real_run_rejects_store_header_that_differs_from_protocol(
    tmp_path: Path,
) -> None:
    wrong_store = generation_parameters_from_headers(
        {
            "X-OpsPilot-Reasoning-Effort": "low",
            "X-OpsPilot-Max-Output-Tokens": "1024",
            "X-OpsPilot-Store": "true",
        }
    )
    case = next(case for case in load_cases(CASES) if case.split == "test")
    result = replace(
        real_pair(case),
        baseline=replace(real_output("baseline"), generation_parameters=wrong_store),
    )

    with pytest.raises(ValueError, match="generation parameters do not match"):
        write_run(
            tmp_path / "results" / "run-store-mismatch",
            [result],
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="reviewed-commit",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
            real_execution=True,
        )


def test_real_run_rejects_retrieved_evidence_outside_frozen_corpus(
    tmp_path: Path,
) -> None:
    case = next(case for case in load_cases(CASES) if case.split == "test")
    contaminated = replace(
        real_pair(case),
        rag=replace(
            real_output("rag"),
            retrieved_evidence=(
                {
                    "source_id": "unapproved-source",
                    "version": "b" * 64,
                    "locator": "lines:1-3",
                },
            ),
        ),
    )

    with pytest.raises(ValueError, match="outside the frozen corpus"):
        write_run(
            tmp_path / "results" / "contaminated-evidence",
            [contaminated],
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="reviewed-commit",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
            real_execution=True,
        )


def test_real_run_rejects_labels_substituted_for_the_canonical_dataset(
    tmp_path: Path,
) -> None:
    case = next(case for case in load_cases(CASES) if case.split == "test")
    result = PairResult(
        case_id=case.case_id,
        expected_abstention=not case.expected_abstention,
        relevant_evidence=case.relevant_evidence,
        baseline=real_output("baseline"),
        rag=real_output("rag"),
        split=case.split,
        incident=case.incident,
        family=case.family,
        case_type=case.case_type,
        answerable=case.answerable,
        reference_facts=case.reference_facts,
    )

    with pytest.raises(ValueError, match="does not match the canonical dataset"):
        write_run(
            tmp_path / "results" / "substituted-labels",
            [result],
            dataset_version="0.2.0",
            protocol_version="0.2.0",
            commit="reviewed-commit",
            corpus_version=CORPUS_VERSION,
            retrieval_config=RETRIEVAL_CONFIG,
            real_execution=True,
        )


def test_human_review_rejects_non_boolean_scores() -> None:
    with pytest.raises(TypeError, match="must be booleans"):
        human_scores_from_blind_review(
            {"review-001": {"case_id": "case-1", "strategy": "baseline"}},
            {"review-001": 1},  # type: ignore[dict-item]
        )
