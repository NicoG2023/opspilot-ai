"""Paired evaluation helpers. Provider calls are supplied by the caller."""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from statistics import mean
from typing import Any, Literal, cast

from opspilot.infrastructure.knowledge.chunking import CHUNKING_VERSION, chunk_document

type Strategy = Literal["baseline", "rag"]
type ExecutionMode = Literal["offline", "real"]
type CostBasis = Literal["actual", "estimated"]
type CaseType = Literal["answerable", "insufficient", "conflicting"]
type Reference = tuple[str, str, str]
type IncidentInput = dict[str, str]
PROTOCOL_PATH = Path(__file__).with_name("protocol.json")
MODEL_INPUT_USD_PER_MILLION = 0.10
MODEL_OUTPUT_USD_PER_MILLION = 0.50
EMBEDDING_INPUT_USD_PER_MILLION = 0.02
PRICING_CHECKED_AT = "2026-12-15"
PRICING_SOURCE_URL = "https://developers.openai.com/api/docs/pricing"


def _protocol() -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(PROTOCOL_PATH.read_text()))


def frozen_corpus_identity() -> dict[str, str]:
    """Load corpus identity from the frozen manifest and verify protocol agreement."""
    protocol = _protocol()
    dataset_root = PROTOCOL_PATH.parent.parent / "datasets" / "evaluation"
    manifest = cast(
        dict[str, Any], json.loads((dataset_root / "manifest.json").read_text())
    )
    corpus_ref = manifest["corpus_references"][0]
    path = corpus_ref["path"]
    corpus_path = (PROTOCOL_PATH.parent.parent / path).resolve()
    try:
        corpus_path.relative_to(PROTOCOL_PATH.parent.parent.resolve())
    except ValueError as exc:
        raise ValueError("frozen corpus path must stay inside the repository") from exc
    retrieval_config = protocol["retrieval_config"]
    identity = {
        "path": path,
        "source_uri": corpus_ref["source_uri"],
        "source_id": corpus_ref["source_id"],
        "version": corpus_ref["version"],
    }
    if (
        identity["path"] != retrieval_config["corpus_path"]
        or identity["source_uri"] != retrieval_config["corpus_uri"]
        or identity["source_id"] != retrieval_config["corpus_source_id"]
        or identity["version"] != retrieval_config["corpus_version"]
    ):
        raise ValueError(
            "frozen corpus identity does not match the evaluation protocol"
        )
    return identity


def _snapshot_references(corpus: str) -> frozenset[Reference]:
    protocol = _protocol()
    retrieval_config = protocol["retrieval_config"]
    version = hashlib.sha256(corpus.encode("utf-8")).hexdigest()
    if version != retrieval_config["corpus_version"]:
        raise ValueError("frozen corpus snapshot hash does not match the protocol")
    if CHUNKING_VERSION != retrieval_config["chunking_version"]:
        raise ValueError(
            "runtime chunking version does not match the evaluation protocol"
        )
    frozen_references = frozenset(
        (retrieval_config["corpus_source_id"], version, chunk.locator)
        for chunk in chunk_document(corpus)
    )
    locators = {reference[2] for reference in frozen_references}
    dataset_root = PROTOCOL_PATH.parent.parent / "datasets" / "evaluation"
    for case in load_cases(dataset_root / "cases.jsonl"):
        for source_id, source_version, locator in case.relevant_evidence:
            if (
                source_id != retrieval_config["corpus_source_id"]
                or source_version != version
                or locator not in locators
            ):
                raise ValueError(
                    f"evaluation evidence for {case.case_id} does not resolve to the frozen corpus"
                )
    return frozen_references


def _validated_frozen_corpus() -> tuple[dict[str, str], str, frozenset[Reference]]:
    """Return the exact corpus snapshot whose identity and evidence were validated."""
    identity = frozen_corpus_identity()
    corpus_path = (PROTOCOL_PATH.parent.parent / identity["path"]).resolve()
    corpus = corpus_path.read_text()
    version = hashlib.sha256(corpus.encode("utf-8")).hexdigest()
    if version != identity["version"]:
        raise ValueError("frozen corpus hash does not match its manifest and protocol")
    frozen_references = _snapshot_references(corpus)
    return identity, corpus, frozen_references


def validate_evaluation_contract() -> frozenset[Reference]:
    """Fail before generation if the frozen corpus and retrieval contract drift."""
    return _validated_frozen_corpus()[2]


def generation_parameters_from_headers(
    headers: Mapping[str, str],
) -> dict[str, str | int | bool]:
    """Read the pinned generation settings from API response metadata headers."""
    normalized = {name.lower(): value.strip() for name, value in headers.items()}
    prefix = "x-opspilot-"
    try:
        reasoning_effort = normalized[f"{prefix}reasoning-effort"]
        max_output_tokens = int(normalized[f"{prefix}max-output-tokens"])
        store_header = normalized[f"{prefix}store"].lower()
    except (KeyError, ValueError) as exc:
        raise ValueError("missing or invalid generation metadata headers") from exc
    if not reasoning_effort:
        raise ValueError("reasoning effort header must be non-empty")
    if max_output_tokens <= 0:
        raise ValueError("max output tokens header must be positive")
    if store_header not in {"true", "false"}:
        raise ValueError("store header must be 'true' or 'false'")
    return {
        "reasoning_effort": reasoning_effort,
        "max_output_tokens": max_output_tokens,
        "store": store_header == "true",
    }


def model_output_from_api(
    report: Mapping[str, object], headers: Mapping[str, str]
) -> ModelOutput:
    """Capture only declared API metadata needed for a real evaluation pair."""
    normalized = {name.lower(): value.strip() for name, value in headers.items()}
    prefix = "x-opspilot-"
    try:
        retrieved = json.loads(normalized[f"{prefix}retrieved-evidence"])
        if not isinstance(retrieved, list) or any(
            not isinstance(item, dict)
            or any(
                not isinstance(item.get(key), str) or not item[key]
                for key in ("source_id", "version", "locator")
            )
            for item in retrieved
        ):
            raise ValueError("invalid retrieved evidence header")
        input_tokens = int(normalized[f"{prefix}input-tokens"])
        output_tokens = int(normalized[f"{prefix}output-tokens"])
        embedding_tokens = int(normalized[f"{prefix}embedding-tokens"])
        elapsed_ms = int(normalized[f"{prefix}elapsed-ms"])
        provider = normalized[f"{prefix}provider"]
        model = normalized[f"{prefix}model"]
        prompt_version = normalized[f"{prefix}prompt-version"]
        prompt_sha256 = normalized[f"{prefix}prompt-sha256"]
    except (KeyError, TypeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("missing or invalid report response metadata") from exc
    if any(
        value < 0
        for value in (input_tokens, output_tokens, embedding_tokens, elapsed_ms)
    ):
        raise ValueError("report usage metadata must not be negative")
    return ModelOutput(
        report=report,
        retrieved_evidence=tuple(retrieved),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        embedding_tokens=embedding_tokens,
        cost_usd=(
            input_tokens * MODEL_INPUT_USD_PER_MILLION
            + output_tokens * MODEL_OUTPUT_USD_PER_MILLION
            + embedding_tokens * EMBEDDING_INPUT_USD_PER_MILLION
        )
        / 1_000_000,
        cost_basis="estimated",
        elapsed_ms=elapsed_ms,
        execution_mode="real",
        provider=provider,
        model=model,
        prompt_version=prompt_version,
        prompt_sha256=prompt_sha256,
        generation_parameters=generation_parameters_from_headers(headers),
    )


@cache
def _frozen_test_case_ids() -> frozenset[str]:
    dataset_root = PROTOCOL_PATH.parent.parent / "datasets" / "evaluation"
    manifest = cast(
        dict[str, Any], json.loads((dataset_root / "manifest.json").read_text())
    )
    if manifest.get("dataset_version") != _protocol().get("dataset_version"):
        raise ValueError("evaluation protocol and frozen dataset versions disagree")
    cases = load_cases(dataset_root / "cases.jsonl")
    test_ids = frozenset(case.case_id for case in cases if case.split == "test")
    if len(test_ids) != 30 or manifest.get("splits", {}).get("test") != 30:
        raise ValueError("frozen test split must contain exactly 30 cases")
    return test_ids


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    split: Literal["dev", "test"]
    family: str
    case_type: CaseType
    incident: IncidentInput
    answerable: bool
    expected_abstention: bool
    reference_facts: tuple[str, ...]
    relevant_evidence: tuple[Reference, ...]


@dataclass(frozen=True)
class ModelOutput:
    report: Mapping[str, object]
    retrieved_evidence: tuple[Mapping[str, str], ...] = ()
    input_tokens: int | None = None
    output_tokens: int | None = None
    embedding_tokens: int | None = None
    cost_usd: float | None = None
    cost_basis: CostBasis | None = None
    elapsed_ms: float | None = None
    execution_mode: ExecutionMode = "offline"
    provider: str | None = None
    model: str | None = None
    prompt_version: str | None = None
    prompt_sha256: str | None = None
    generation_parameters: Mapping[str, str | int | bool] = field(default_factory=dict)


@dataclass(frozen=True)
class PairResult:
    case_id: str
    expected_abstention: bool
    relevant_evidence: tuple[Reference, ...]
    baseline: ModelOutput | None
    rag: ModelOutput | None
    failures: tuple[str, ...] = ()
    split: Literal["dev", "test"] = "test"
    incident: IncidentInput | None = None
    family: str = "unknown"
    case_type: CaseType = "answerable"
    answerable: bool = True
    reference_facts: tuple[str, ...] = ()


def load_cases(path: Path) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    seen: set[str] = set()
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            case_id = row["case_id"]
            split = row["split"]
            family = row["family"]
            case_type = row["case_type"]
            incident = row["incident"]
            if (
                not isinstance(case_id, str)
                or not case_id.strip()
                or split not in {"dev", "test"}
            ):
                raise ValueError("invalid case_id or split")
            if not isinstance(family, str) or not family:
                raise ValueError("family must be non-empty text")
            if case_type not in {"answerable", "insufficient", "conflicting"}:
                raise ValueError("invalid case_type")
            if case_id in seen:
                raise ValueError(f"duplicate case_id {case_id!r}")
            if not isinstance(incident, dict) or not incident:
                raise ValueError("incident must be a non-empty object")
            if any(not isinstance(v, str) for v in incident.values()):
                raise ValueError("incident values must be strings")
            if not isinstance(row["answerable"], bool) or not isinstance(
                row["expected_abstention"], bool
            ):
                raise TypeError("answerable and expected_abstention must be booleans")
            if (case_type == "answerable") != row["answerable"]:
                raise ValueError("case_type and answerable label disagree")
            if (case_type != "answerable") != row["expected_abstention"]:
                raise ValueError("case_type and expected_abstention label disagree")
            if not isinstance(row["reference_facts"], list) or any(
                not isinstance(fact, str) for fact in row["reference_facts"]
            ):
                raise TypeError("reference_facts must be a list of strings")
            if not isinstance(row["relevant_evidence"], list):
                raise TypeError("relevant_evidence must be a list")
            references: list[Reference] = []
            for ref in row["relevant_evidence"]:
                if not isinstance(ref, dict) or any(
                    not isinstance(ref.get(key), str) or not ref[key]
                    for key in ("source_id", "version", "locator")
                ):
                    raise TypeError(
                        "evidence references require source, version, and locator"
                    )
                references.append((ref["source_id"], ref["version"], ref["locator"]))
            cases.append(
                EvaluationCase(
                    case_id=case_id,
                    split=split,
                    family=family,
                    case_type=case_type,
                    incident=incident,
                    answerable=row["answerable"],
                    expected_abstention=row["expected_abstention"],
                    reference_facts=tuple(row["reference_facts"]),
                    relevant_evidence=tuple(references),
                )
            )
            seen.add(case_id)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"invalid evaluation case at {path}:{line_number}: {exc}"
            ) from exc
    if not cases:
        raise ValueError(f"evaluation dataset is empty: {path}")
    if len({case.split for case in cases}) != 2:
        raise ValueError("dataset must include dev and test cases")
    families: dict[str, str] = {}
    for case in cases:
        previous = families.setdefault(case.family, case.split)
        if previous != case.split:
            raise ValueError(f"family {case.family!r} appears in both splits")
    return cases


def _validate_canonical_results(results: Sequence[PairResult]) -> None:
    cases_path = PROTOCOL_PATH.parent.parent / "datasets" / "evaluation" / "cases.jsonl"
    canonical = {case.case_id: case for case in load_cases(cases_path)}
    if len({result.case_id for result in results}) != len(results):
        raise ValueError("evaluation results contain duplicate case IDs")
    for result in results:
        case = canonical.get(result.case_id)
        if case is None or (
            result.split != case.split
            or result.family != case.family
            or result.case_type != case.case_type
            or result.incident != case.incident
            or result.answerable != case.answerable
            or result.expected_abstention != case.expected_abstention
            or result.reference_facts != case.reference_facts
            or set(result.relevant_evidence) != set(case.relevant_evidence)
            or len(result.relevant_evidence) != len(case.relevant_evidence)
        ):
            raise ValueError(
                f"evaluation result for {result.case_id} does not match the canonical dataset"
            )


def _report_references(report: Mapping[str, object]) -> set[Reference]:
    hypotheses = report.get("hypotheses")
    if not isinstance(hypotheses, list):
        raise TypeError("report hypotheses must be a list")
    references: set[Reference] = set()
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, Mapping):
            raise TypeError("report hypothesis must be an object")
        evidence = hypothesis.get("evidence")
        if not isinstance(evidence, list):
            raise TypeError("report evidence must be a list")
        for reference in evidence:
            if not isinstance(reference, Mapping) or any(
                not isinstance(reference.get(key), str) or not reference[key]
                for key in ("source_id", "version", "locator")
            ):
                raise ValueError("report contains a malformed evidence reference")
            references.add(
                (reference["source_id"], reference["version"], reference["locator"])
            )
    return references


def _validate_result_evidence(
    results: Sequence[PairResult], allowed_references: frozenset[Reference]
) -> None:
    for result in results:
        for strategy in ("baseline", "rag"):
            output = getattr(result, strategy)
            if output is None:
                continue
            try:
                retrieved = _references(output.retrieved_evidence)
                cited = _report_references(output.report)
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(
                    "evaluation result contains malformed evidence"
                ) from exc
            if strategy == "baseline":
                if retrieved or cited:
                    raise ValueError(
                        "baseline output cannot contain retrieved evidence or citations"
                    )
            else:
                if not retrieved.issubset(allowed_references):
                    raise ValueError(
                        "RAG retrieved evidence is outside the frozen corpus"
                    )
                if not cited.issubset(retrieved):
                    raise ValueError(
                        "RAG citation does not resolve to retrieved evidence"
                    )


def _model_input(case: EvaluationCase) -> IncidentInput:
    """Expose only incident fields; evaluation labels never enter generation."""
    return dict(case.incident)


def run_paired(
    cases: Iterable[EvaluationCase],
    generate: Callable[[IncidentInput, Strategy], ModelOutput],
) -> list[PairResult]:
    """Run both strategies with identical incident input and capture failures."""
    cases = list(cases)
    if len({case.split for case in cases}) > 1:
        raise ValueError("run exactly one dataset split at a time")
    results: list[PairResult] = []
    for case in cases:
        outputs: dict[str, ModelOutput | None] = {"baseline": None, "rag": None}
        failures: list[str] = []
        for strategy in ("baseline", "rag"):
            try:
                outputs[strategy] = generate(_model_input(case), strategy)
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{strategy}: {type(exc).__name__}")
        results.append(
            PairResult(
                case_id=case.case_id,
                family=case.family,
                case_type=case.case_type,
                answerable=case.answerable,
                expected_abstention=case.expected_abstention,
                reference_facts=case.reference_facts,
                relevant_evidence=case.relevant_evidence,
                baseline=outputs["baseline"],
                rag=outputs["rag"],
                failures=tuple(failures),
                split=case.split,
                incident=dict(case.incident),
            )
        )
    return results


def create_blinded_review(
    results: Sequence[PairResult], *, seed: int = 0
) -> tuple[list[dict[str, object]], dict[str, dict[str, str]]]:
    """Build shuffled correctness packets without citations and a private key."""
    packets: list[
        tuple[
            str,
            str,
            IncidentInput,
            tuple[str, ...],
            bool,
            Mapping[str, object],
            str,
        ]
    ] = []
    for result in results:
        if result.incident is None:
            raise ValueError(f"missing incident input for {result.case_id}")
        for strategy in ("baseline", "rag"):
            output = getattr(result, strategy)
            if output is None:
                continue
            report = dict(output.report)
            hypotheses = report.get("hypotheses", [])
            if isinstance(hypotheses, list):
                report["hypotheses"] = [
                    {
                        key: value
                        for key, value in hypothesis.items()
                        if key != "evidence"
                    }
                    if isinstance(hypothesis, dict)
                    else hypothesis
                    for hypothesis in hypotheses
                ]
            packets.append(
                (
                    result.case_id,
                    strategy,
                    result.incident,
                    result.reference_facts,
                    result.expected_abstention,
                    report,
                    result.split,
                )
            )
    random.Random(seed).shuffle(packets)
    review_rows: list[dict[str, object]] = []
    review_key: dict[str, dict[str, str]] = {}
    for index, (
        case_id,
        strategy,
        incident,
        reference_facts,
        expected_abstention,
        packet_report,
        split,
    ) in enumerate(packets, start=1):
        review_id = f"review-{index:03d}"
        review_rows.append(
            {
                "review_id": review_id,
                "incident": incident,
                "reference_facts": list(reference_facts),
                "expected_abstention": expected_abstention,
                "report": packet_report,
            }
        )
        review_key[review_id] = {
            "case_id": case_id,
            "strategy": strategy,
            "split": split,
        }
    return review_rows, review_key


def human_scores_from_blind_review(
    review_key: Mapping[str, Mapping[str, str]],
    review_scores: Mapping[str, bool],
) -> dict[tuple[str, Strategy], bool]:
    if review_key.keys() != review_scores.keys():
        raise ValueError("every blind review packet must have exactly one score")
    if any(type(score) is not bool for score in review_scores.values()):
        raise TypeError("human review scores must be booleans")
    return {
        (reference["case_id"], cast(Strategy, reference["strategy"])): review_scores[
            review_id
        ]
        for review_id, reference in review_key.items()
    }


def _references(values: Iterable[Mapping[str, str]]) -> set[Reference]:
    return {
        (value["source_id"], value["version"], value["locator"]) for value in values
    }


def recall_at_k(
    relevant: Sequence[Reference], retrieved: Sequence[Mapping[str, str]], k: int = 5
) -> float | None:
    if k < 1:
        raise ValueError("k must be positive")
    if not relevant:
        return None
    top_references: list[Reference] = []
    seen: set[Reference] = set()
    for item in retrieved:
        reference = (item["source_id"], item["version"], item["locator"])
        if reference not in seen:
            seen.add(reference)
            top_references.append(reference)
            if len(top_references) == k:
                break
    return len(set(relevant) & set(top_references)) / len(set(relevant))


def citation_validity(
    report: Mapping[str, object], retrieved: Sequence[Mapping[str, str]]
) -> float | None:
    hypotheses = report.get("hypotheses", [])
    if not isinstance(hypotheses, list):
        return 0.0
    citations: list[object] = []
    for hypothesis in hypotheses:
        if not isinstance(hypothesis, dict):
            return 0.0
        evidence = hypothesis.get("evidence", [])
        if not isinstance(evidence, list):
            return 0.0
        citations.extend(evidence)
    if not citations:
        return None
    valid = _references(retrieved)
    valid_citations: set[Reference] = set()
    invalid_citations: set[Reference] = set()
    malformed_count = 0
    for citation in citations:
        if isinstance(citation, dict) and all(
            isinstance(citation.get(key), str)
            for key in ("source_id", "version", "locator")
        ):
            reference = (
                citation["source_id"],
                citation["version"],
                citation["locator"],
            )
            if reference in valid:
                valid_citations.add(reference)
            else:
                invalid_citations.add(reference)
        else:
            malformed_count += 1
    unique_count = len(valid_citations) + len(invalid_citations) + malformed_count
    return len(valid_citations) / unique_count if unique_count else None


def _abstained(output: ModelOutput | None) -> bool | None:
    if output is None:
        return None
    value = output.report.get("abstained")
    if not isinstance(value, bool):
        raise TypeError("report must include a boolean 'abstained' field")
    return value


def _abstention_metrics(
    expected: Sequence[bool], predicted: Sequence[bool | None]
) -> dict[str, float | int | None]:
    valid = [
        (want, got)
        for want, got in zip(expected, predicted, strict=True)
        if got is not None
    ]
    if not valid:
        return {"precision": None, "recall": None, "scored_reports": 0}
    tp = sum(e and p for e, p in valid)
    fp = sum(not e and p for e, p in valid)
    fn = sum(e and not p for e, p in valid)
    return {
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "scored_reports": len(valid),
    }


def _percentile(values: Sequence[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = max(0.0, min(1.0, percentile)) * (len(ordered) - 1)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def _bootstrap_interval(
    deltas: Sequence[float], *, replicates: int = 2_000, seed: int = 0
) -> tuple[float, float] | None:
    if not deltas:
        return None
    rng = random.Random(seed)
    samples = sorted(
        mean(rng.choices(deltas, k=len(deltas))) for _ in range(replicates)
    )
    return samples[round(0.025 * (replicates - 1))], samples[
        round(0.975 * (replicates - 1))
    ]


def summarize(
    results: Sequence[PairResult],
    human_correctness: Mapping[tuple[str, Strategy], bool] | None = None,
    *,
    _include_splits: bool = True,
    frozen_corpus: str | None = None,
) -> dict[str, object]:
    complete = bool(results) and all(
        result.baseline is not None and result.rag is not None and not result.failures
        for result in results
    )
    frozen_test_ids = _frozen_test_case_ids()
    frozen_test_complete = (
        len(results) == len(frozen_test_ids)
        and {result.case_id for result in results} == frozen_test_ids
        and all(result.split == "test" for result in results)
    )
    if frozen_test_complete:
        _validate_canonical_results(results)
        _validate_result_evidence(
            results,
            _snapshot_references(frozen_corpus)
            if frozen_corpus is not None
            else validate_evaluation_contract(),
        )
    summary: dict[str, object] = {
        "case_count": len(results),
        "complete": complete,
        "frozen_test_complete": frozen_test_complete,
        "failures": sum(len(result.failures) for result in results),
        "strategies": {},
    }
    strategies: dict[str, dict[str, Any]] = {}
    for strategy in ("baseline", "rag"):
        outputs = [getattr(result, strategy) for result in results]
        predicted = [_abstained(output) for output in outputs]
        strategies[strategy] = {
            "abstention": _abstention_metrics(
                [r.expected_abstention for r in results], predicted
            ),
            "recall_at_5": _mean_optional(
                [
                    recall_at_k(r.relevant_evidence, output.retrieved_evidence)
                    for r, output in zip(results, outputs, strict=True)
                    if output is not None and strategy == "rag"
                ]
            ),
            "citation_validity": _mean_optional(
                [
                    citation_validity(output.report, output.retrieved_evidence)
                    for output in outputs
                    if output is not None
                ]
            ),
            "input_tokens": _sum_optional(
                [o.input_tokens for o in outputs if o is not None]
            ),
            "output_tokens": _sum_optional(
                [o.output_tokens for o in outputs if o is not None]
            ),
            "embedding_tokens": _sum_optional(
                [o.embedding_tokens for o in outputs if o is not None]
            ),
            "cost_usd": _sum_optional([o.cost_usd for o in outputs if o is not None]),
            "cost_basis": _cost_basis(outputs),
            "latency_ms": {
                "p50": _percentile(
                    [o.elapsed_ms for o in outputs if o and o.elapsed_ms is not None],
                    0.5,
                ),
                "p95": _percentile(
                    [o.elapsed_ms for o in outputs if o and o.elapsed_ms is not None],
                    0.95,
                ),
            },
        }
    summary["strategies"] = strategies
    if human_correctness is not None:
        expected_reviews = {
            (result.case_id, strategy)
            for result in results
            for strategy in ("baseline", "rag")
            if getattr(result, strategy) is not None
        }
        missing_reviews = expected_reviews - human_correctness.keys()
        extra_reviews = human_correctness.keys() - expected_reviews
        if missing_reviews or extra_reviews:
            raise ValueError(
                "human review scores do not match generated reports: "
                f"missing={sorted(missing_reviews)}, extra={sorted(extra_reviews)}"
            )
        paired_results = [
            r
            for r in results
            if r.baseline is not None
            and r.rag is not None
            and (r.case_id, "baseline") in human_correctness
            and (r.case_id, "rag") in human_correctness
        ]
        baseline = [
            float(human_correctness[(r.case_id, "baseline")]) for r in paired_results
        ]
        rag = [float(human_correctness[(r.case_id, "rag")]) for r in paired_results]
        deltas = [right - left for left, right in zip(baseline, rag, strict=True)]
        interval = _bootstrap_interval(deltas)
        baseline_abstention = strategies["baseline"]["abstention"]
        rag_abstention = strategies["rag"]["abstention"]
        abstention_not_worse = complete and all(
            baseline_abstention[metric] is not None
            and rag_abstention[metric] is not None
            and rag_abstention[metric] >= baseline_abstention[metric]
            for metric in ("precision", "recall")
        )
        paired_difference = mean(deltas) * 100 if deltas else None
        interval_pp = (
            [value * 100 for value in interval] if interval is not None else None
        )
        summary["human_correctness"] = {
            "baseline_pass_rate": mean(baseline) if baseline else None,
            "rag_pass_rate": mean(rag) if rag else None,
            "paired_difference_percentage_points": paired_difference,
            "bootstrap_95_ci_percentage_points": interval_pp,
            "minimum_improvement_percentage_points": 10,
            "abstention_not_worse": abstention_not_worse,
            "target_met": _include_splits
            and complete
            and frozen_test_complete
            and len(paired_results) == len(results)
            and paired_difference is not None
            and paired_difference >= 10
            and abstention_not_worse,
        }
    if _include_splits:
        splits = sorted({result.split for result in results})
        summary["by_split"] = {
            split: summarize(
                [result for result in results if result.split == split],
                {
                    key: value
                    for key, value in (human_correctness or {}).items()
                    if key[0] in {r.case_id for r in results if r.split == split}
                }
                if human_correctness is not None
                else None,
                _include_splits=False,
                frozen_corpus=frozen_corpus,
            )
            for split in splits
        }
        families = sorted({result.family for result in results})
        summary["by_family"] = {
            family: summarize(
                [result for result in results if result.family == family],
                _scores_for_results(human_correctness, results, family=family),
                _include_splits=False,
                frozen_corpus=frozen_corpus,
            )
            for family in families
        }
        case_types = sorted({result.case_type for result in results})
        summary["by_case_type"] = {
            case_type: summarize(
                [result for result in results if result.case_type == case_type],
                _scores_for_results(human_correctness, results, case_type=case_type),
                _include_splits=False,
                frozen_corpus=frozen_corpus,
            )
            for case_type in case_types
        }
    return summary


def _scores_for_results(
    scores: Mapping[tuple[str, Strategy], bool] | None,
    results: Sequence[PairResult],
    *,
    family: str | None = None,
    case_type: CaseType | None = None,
) -> dict[tuple[str, Strategy], bool] | None:
    if scores is None:
        return None
    ids = {
        result.case_id
        for result in results
        if (family is None or result.family == family)
        and (case_type is None or result.case_type == case_type)
    }
    return {key: value for key, value in scores.items() if key[0] in ids}


def _mean_optional(values: Sequence[float | None]) -> float | None:
    present = [value for value in values if value is not None]
    return mean(present) if present else None


def _sum_optional(values: Sequence[int | float | None]) -> int | float | None:
    present = [value for value in values if value is not None]
    return sum(present) if present else None


def _cost_basis(outputs: Sequence[ModelOutput | None]) -> str | None:
    bases = {
        output.cost_basis
        for output in outputs
        if output is not None and output.cost_usd is not None
    }
    return next(iter(bases)) if len(bases) == 1 else "mixed" if bases else None


def _validate_real_run(results: Sequence[PairResult], *, real_execution: bool) -> None:
    if not real_execution or not results:
        raise ValueError("result artifacts require a non-empty explicitly real run")
    for result in results:
        for strategy in ("baseline", "rag"):
            output = getattr(result, strategy)
            if output is None:
                if not any(
                    failure.startswith(f"{strategy}: ") for failure in result.failures
                ):
                    raise ValueError(
                        f"missing {strategy} output must be recorded as a failure"
                    )
            elif output.execution_mode != "real":
                raise ValueError("result artifacts cannot include offline outputs")
            elif not all(
                (
                    output.provider,
                    output.model,
                    output.prompt_version,
                    output.prompt_sha256,
                    output.generation_parameters,
                )
            ):
                raise ValueError("real outputs must include generation metadata")


def _generation_metadata(
    results: Sequence[PairResult], strategy: Strategy
) -> dict[str, object] | None:
    outputs = [
        output
        for result in results
        if (output := getattr(result, strategy)) is not None
    ]
    if not outputs:
        return None
    metadata = {
        "provider": outputs[0].provider,
        "model": outputs[0].model,
        "prompt_version": outputs[0].prompt_version,
        "prompt_sha256": outputs[0].prompt_sha256,
        "generation_parameters": dict(outputs[0].generation_parameters),
    }
    prompt_hash = str(metadata["prompt_sha256"])
    if len(prompt_hash) != 64 or any(
        char not in "0123456789abcdef" for char in prompt_hash
    ):
        raise ValueError("prompt_sha256 must be a lowercase SHA-256 digest")
    if any(
        output.provider != metadata["provider"]
        or output.model != metadata["model"]
        or output.prompt_version != metadata["prompt_version"]
        or output.prompt_sha256 != metadata["prompt_sha256"]
        or dict(output.generation_parameters) != metadata["generation_parameters"]
        for output in outputs[1:]
    ):
        raise ValueError(f"{strategy} generation metadata changed within the run")
    return metadata


def write_run(
    output_dir: Path,
    results: Sequence[PairResult],
    *,
    dataset_version: str,
    protocol_version: str,
    commit: str,
    corpus_version: str,
    retrieval_config: Mapping[str, object],
    embedding_usage: Mapping[str, int | float | str] | None = None,
    preflight_usage: Mapping[str, int] | None = None,
    real_execution: bool = False,
    frozen_corpus: str | None = None,
) -> None:
    """Write only real caller-supplied run outputs; never overwrite artifacts."""
    protocol = _protocol()
    if dataset_version != protocol["dataset_version"]:
        raise ValueError("dataset version does not match the frozen protocol")
    if protocol_version != protocol["protocol_version"]:
        raise ValueError("protocol version does not match the frozen protocol")
    if corpus_version != protocol["retrieval_config"]["corpus_version"]:
        raise ValueError("corpus version does not match the frozen protocol")
    if dict(retrieval_config) != protocol["retrieval_config"]:
        raise ValueError("retrieval config does not match the frozen protocol")
    _validate_real_run(results, real_execution=real_execution)
    if frozen_corpus is None:
        _, frozen_corpus, frozen_references = _validated_frozen_corpus()
    else:
        frozen_references = _snapshot_references(frozen_corpus)
    _validate_canonical_results(results)
    _validate_result_evidence(results, frozen_references)
    metrics = summarize(results, frozen_corpus=frozen_corpus)
    strategy_metrics = cast(dict[str, dict[str, object]], metrics["strategies"])
    report_costs = [
        float(cast(int | float, cost))
        for strategy in strategy_metrics.values()
        if (cost := strategy["cost_usd"]) is not None
    ]
    corpus_tokens = float((embedding_usage or {}).get("corpus_tokens", 0))
    preflight_input_tokens = float((preflight_usage or {}).get("input_tokens", 0))
    preflight_output_tokens = float((preflight_usage or {}).get("output_tokens", 0))
    review_rows, review_key = create_blinded_review(results)
    generation = {
        strategy: _generation_metadata(results, strategy)
        for strategy in ("baseline", "rag")
    }
    for strategy in ("baseline", "rag"):
        metadata = generation[strategy]
        if metadata is not None:
            if metadata["provider"] != protocol["provider"]:
                raise ValueError("generation provider does not match the protocol")
            if metadata["model"] != protocol["model"]:
                raise ValueError("generation model does not match the protocol")
            if metadata["prompt_version"] != protocol["prompt_versions"][strategy]:
                raise ValueError("prompt version does not match the protocol")
            if metadata["prompt_sha256"] != protocol["prompt_versions"]["sha256"]:
                raise ValueError("prompt hash does not match the protocol")
            if metadata["generation_parameters"] != protocol["generation_parameters"]:
                raise ValueError("generation parameters do not match the protocol")
    baseline_metadata = generation["baseline"]
    rag_metadata = generation["rag"]
    if baseline_metadata is not None and rag_metadata is not None:
        for name in (
            "provider",
            "model",
            "prompt_version",
            "prompt_sha256",
            "generation_parameters",
        ):
            if baseline_metadata[name] != rag_metadata[name]:
                raise ValueError(f"baseline and RAG differ in {name}")
    output_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run_id": output_dir.name,
        "dataset_version": dataset_version,
        "protocol_version": protocol_version,
        "executed_at": datetime.now(UTC).isoformat(),
        "commit": commit,
        "embedding_model": protocol["embedding_model"],
        "generation": generation,
        "corpus_version": corpus_version,
        "frozen_corpus_snapshot": frozen_corpus,
        "frozen_evidence_references": sorted(frozen_references),
        "retrieval_config": dict(retrieval_config),
        "embedding_usage": dict(embedding_usage or {}),
        "model_identity_preflight_usage": dict(preflight_usage or {}),
        "estimated_cost": {
            "pricing_checked_at": PRICING_CHECKED_AT,
            "pricing_source": PRICING_SOURCE_URL,
            "rates_usd_per_million_tokens": {
                "model_input": MODEL_INPUT_USD_PER_MILLION,
                "model_output": MODEL_OUTPUT_USD_PER_MILLION,
                "embedding_input": EMBEDDING_INPUT_USD_PER_MILLION,
            },
            "total_usd": sum(report_costs)
            + corpus_tokens * EMBEDDING_INPUT_USD_PER_MILLION / 1_000_000
            + (
                preflight_input_tokens * MODEL_INPUT_USD_PER_MILLION
                + preflight_output_tokens * MODEL_OUTPUT_USD_PER_MILLION
            )
            / 1_000_000,
            "basis": "estimated at standard rates; not a billing reconciliation",
        },
        "metrics": metrics,
        "failures": [
            {"case_id": result.case_id, "errors": result.failures}
            for result in results
            if result.failures
        ],
        "limitations": [
            "The frozen test set has 30 cases and does not establish enterprise generalization."
        ],
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    with (output_dir / "human-review.jsonl").open("w") as file:
        for row in review_rows:
            file.write(json.dumps(row, sort_keys=True) + "\n")
    (output_dir / "human-review-key.json").write_text(
        json.dumps(review_key, indent=2, sort_keys=True) + "\n"
    )
    rows = [asdict(result) for result in results]
    with (output_dir / "cases.jsonl").open("w") as file:
        for row in rows:
            file.write(json.dumps(row, sort_keys=True) + "\n")


def finalize_human_review(
    output_dir: Path,
    results: Sequence[PairResult],
    review_scores: Mapping[str, bool],
) -> None:
    """Attach completed blinded human scores to an existing real run."""
    _validate_canonical_results(results)
    manifest = json.loads((output_dir / "manifest.json").read_text())
    corpus_snapshot = manifest.get("frozen_corpus_snapshot")
    references = manifest.get("frozen_evidence_references")
    if (
        not isinstance(corpus_snapshot, str)
        or not isinstance(references, list)
        or any(
            not isinstance(reference, list)
            or len(reference) != 3
            or any(not isinstance(value, str) or not value for value in reference)
            for reference in references
        )
    ):
        raise ValueError("run manifest has an invalid frozen corpus snapshot")
    frozen_references = _snapshot_references(corpus_snapshot)
    if frozen_references != frozenset(tuple(reference) for reference in references):
        raise ValueError("run manifest evidence references do not match its snapshot")
    _validate_result_evidence(results, frozen_references)
    scores_path = output_dir / "human-review-scores.json"
    if scores_path.exists():
        raise FileExistsError(f"human review already finalized: {scores_path}")
    review_key = json.loads((output_dir / "human-review-key.json").read_text())
    case_rows = [
        json.loads(line)
        for line in (output_dir / "cases.jsonl").read_text().splitlines()
        if line.strip()
    ]
    expected_cases = {(row["case_id"], row["split"]) for row in case_rows}
    result_cases = {(result.case_id, result.split) for result in results}
    if result_cases != expected_cases or len(results) != len(case_rows):
        raise ValueError("results do not match the recorded run cases and split")
    result_by_id = {(result.case_id, result.split): result for result in results}
    review_records = [
        (value["case_id"], value["split"], value["strategy"])
        for value in review_key.values()
    ]
    expected_reviews = {
        (result.case_id, result.split, strategy)
        for result in results
        for strategy in ("baseline", "rag")
        if getattr(result, strategy) is not None
    }
    actual_reviews = set(review_records)
    if actual_reviews != expected_reviews or len(review_records) != len(actual_reviews):
        raise ValueError("review key does not match generated run outputs")
    if any(
        (value["case_id"], value["split"]) not in result_by_id
        for value in review_key.values()
    ):
        raise ValueError("review key references cases outside the recorded run")
    persisted_by_id = {(row["case_id"], row["split"]): row for row in case_rows}
    for result in results:
        key = (result.case_id, result.split)
        if json.loads(json.dumps(asdict(result))) != persisted_by_id[key]:
            raise ValueError("results differ from the recorded run outputs")
    correctness = human_scores_from_blind_review(review_key, review_scores)
    manifest_path = output_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["metrics"] = summarize(results, correctness, frozen_corpus=corpus_snapshot)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    scores_path.write_text(json.dumps(review_scores, indent=2, sort_keys=True) + "\n")
