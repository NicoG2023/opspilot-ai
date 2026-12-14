"""Paired evaluation helpers. Provider calls are supplied by the caller."""

from __future__ import annotations

import json
import random
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Literal

type Strategy = Literal["baseline", "rag"]
type ExecutionMode = Literal["offline", "real"]
type CostBasis = Literal["actual", "estimated"]
type Reference = tuple[str, str, str]
type IncidentInput = dict[str, str]


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    split: Literal["dev", "test"]
    family: str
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
    cost_usd: float | None = None
    cost_basis: CostBasis | None = None
    elapsed_ms: float | None = None
    execution_mode: ExecutionMode = "offline"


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
            incident = row["incident"]
            if (
                not isinstance(case_id, str)
                or not case_id.strip()
                or split not in {"dev", "test"}
            ):
                raise ValueError("invalid case_id or split")
            if not isinstance(family, str) or not family:
                raise ValueError("family must be non-empty text")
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
                expected_abstention=case.expected_abstention,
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
    """Build shuffled single-report packets and a separate private scoring key."""
    packets: list[tuple[str, str, IncidentInput, Mapping[str, object] | None]] = []
    for result in results:
        if result.incident is None:
            raise ValueError(f"missing incident input for {result.case_id}")
        for strategy in ("baseline", "rag"):
            output = getattr(result, strategy)
            packets.append(
                (
                    result.case_id,
                    strategy,
                    result.incident,
                    output.report if output is not None else None,
                )
            )
    random.Random(seed).shuffle(packets)
    review_rows: list[dict[str, object]] = []
    review_key: dict[str, dict[str, str]] = {}
    for index, (case_id, strategy, incident, report) in enumerate(packets, start=1):
        review_id = f"review-{index:03d}"
        review_rows.append(
            {"review_id": review_id, "incident": incident, "report": report}
        )
        review_key[review_id] = {"case_id": case_id, "strategy": strategy}
    return review_rows, review_key


def human_scores_from_blind_review(
    review_key: Mapping[str, Mapping[str, str]],
    review_scores: Mapping[str, bool],
) -> dict[tuple[str, Strategy], bool]:
    if review_key.keys() != review_scores.keys():
        raise ValueError("every blind review packet must have exactly one score")
    return {
        (reference["case_id"], reference["strategy"]): review_scores[review_id]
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
    return len(set(relevant) & _references(retrieved[:k])) / len(set(relevant))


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
    resolved = 0
    for citation in citations:
        if (
            isinstance(citation, dict)
            and all(
                isinstance(citation.get(key), str)
                for key in ("source_id", "version", "locator")
            )
            and _references([citation]).issubset(valid)
        ):
            resolved += 1
    return resolved / len(citations)


def _abstained(output: ModelOutput | None) -> bool:
    if output is None:
        return False
    value = output.report.get("abstained")
    if not isinstance(value, bool):
        raise TypeError("report must include a boolean 'abstained' field")
    return value


def _abstention_metrics(
    expected: Sequence[bool], predicted: Sequence[bool]
) -> dict[str, float | None]:
    tp = sum(e and p for e, p in zip(expected, predicted, strict=True))
    fp = sum(not e and p for e, p in zip(expected, predicted, strict=True))
    fn = sum(e and not p for e, p in zip(expected, predicted, strict=True))
    return {
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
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
) -> dict[str, object]:
    summary: dict[str, object] = {
        "case_count": len(results),
        "failures": sum(len(result.failures) for result in results),
        "strategies": {},
    }
    strategies: dict[str, object] = {}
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
        }
        missing_reviews = expected_reviews - human_correctness.keys()
        if missing_reviews:
            raise ValueError(f"missing human review scores: {sorted(missing_reviews)}")
        baseline = [float(human_correctness[(r.case_id, "baseline")]) for r in results]
        rag = [float(human_correctness[(r.case_id, "rag")]) for r in results]
        deltas = [right - left for left, right in zip(baseline, rag, strict=True)]
        interval = _bootstrap_interval(deltas)
        baseline_abstention = strategies["baseline"]["abstention"]
        rag_abstention = strategies["rag"]["abstention"]
        abstention_not_worse = all(
            baseline_abstention[metric] is not None
            and rag_abstention[metric] is not None
            and rag_abstention[metric] >= baseline_abstention[metric]
            for metric in ("precision", "recall")
        )
        paired_difference = mean(deltas) if deltas else None
        summary["human_correctness"] = {
            "baseline_pass_rate": mean(baseline) if baseline else None,
            "rag_pass_rate": mean(rag) if rag else None,
            "paired_difference": paired_difference,
            "bootstrap_95_ci": list(interval) if interval is not None else None,
            "minimum_improvement": 0.10,
            "abstention_not_worse": abstention_not_worse,
            "target_met": paired_difference is not None
            and paired_difference >= 0.10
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
            )
            for split in splits
        }
    return summary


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


def write_run(
    output_dir: Path,
    results: Sequence[PairResult],
    *,
    dataset_version: str,
    protocol_version: str,
    commit: str,
    prompt_version: str,
    corpus_version: str,
    retrieval_config: Mapping[str, object],
    embedding_usage: Mapping[str, int | float | str] | None = None,
    real_execution: bool = False,
) -> None:
    """Write only real caller-supplied run outputs; never overwrite artifacts."""
    _validate_real_run(results, real_execution=real_execution)
    metrics = summarize(results)
    review_rows, review_key = create_blinded_review(results)
    output_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run_id": output_dir.name,
        "dataset_version": dataset_version,
        "protocol_version": protocol_version,
        "executed_at": datetime.now(UTC).isoformat(),
        "commit": commit,
        "provider": "openai",
        "model": "gpt-6-luna",
        "embedding_model": "text-embedding-3-small",
        "prompt_version": prompt_version,
        "corpus_version": corpus_version,
        "retrieval_config": dict(retrieval_config),
        "embedding_usage": dict(embedding_usage or {}),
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
    scores_path = output_dir / "human-review-scores.json"
    if scores_path.exists():
        raise FileExistsError(f"human review already finalized: {scores_path}")
    review_key = json.loads((output_dir / "human-review-key.json").read_text())
    correctness = human_scores_from_blind_review(review_key, review_scores)
    manifest_path = output_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["metrics"] = summarize(results, correctness)
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    scores_path.write_text(json.dumps(review_scores, indent=2, sort_keys=True) + "\n")
