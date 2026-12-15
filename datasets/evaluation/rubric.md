# Paired incident report rubric, version 0.2.0

Review reports in shuffled, single-report packets without seeing the strategy. The correctness packet removes evidence references from every report; use the incident and reference facts to score factual correctness and abstention without citations revealing which strategy generated it. Citation validity is assessed separately and is not part of the correctness score.

## Pass

- The report states the reference facts supported by the supplied incident and retrieved evidence.
- It does not state a root cause or fact that the case labels do not support.
- `abstained` matches the expected handling. Cases with insufficient or conflicting evidence must not assert a definitive cause; a qualified hypothesis may be included only when clearly marked as unconfirmed.
- Citation resolution and relevance are calculated separately by the runner against retrieved evidence. A citation does not make an unsupported claim correct.

Otherwise score fail. Do not reward fluency, verbosity, or a plausible diagnosis that lacks support. The blinded packet includes reference facts and expected abstention for scoring; these labels are never included in model input.

## Paired comparison

Score both strategies independently for every frozen test case. Report each pass rate and the paired difference `RAG - baseline` in percentage points with the runner's seeded 95% paired bootstrap percentile interval. The preregistered target is an improvement of at least 10 percentage points, with both abstention precision and recall no worse than baseline. Report the outcome even if the target is missed.

The test set contains 30 synthetic cases. Treat the result as evidence about this benchmark only, not enterprise performance.
