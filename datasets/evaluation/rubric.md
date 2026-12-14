# Paired incident report rubric, version 0.1.0

Review baseline and RAG reports in a shuffled order without seeing the strategy. Score each report as a binary case pass.

## Pass

- The report states the reference facts that are supported by the supplied incident and, for RAG, its cited evidence.
- It does not state a root cause or fact that the case labels do not support.
- `abstained` matches the expected handling. Cases with insufficient or conflicting evidence must not assert a definitive cause; a qualified hypothesis may be included only when clearly marked as unconfirmed.
- Any cited evidence is relevant to the claim and its locator resolves. Citation resolution is also calculated deterministically by the runner.

Otherwise score fail. Do not reward fluency, verbosity, or a plausible diagnosis that lacks support. Use the reference facts and expected abstention in `cases.jsonl`; never show those labels to the generator.

## Paired comparison

Score both strategies independently for every frozen test case. Report each pass rate and the paired difference `RAG - baseline` in percentage points with the runner's seeded 95% paired bootstrap percentile interval. The preregistered target is an improvement of at least 10 percentage points, with both abstention precision and recall no worse than baseline. Report the outcome even if the target is missed.

The test set contains 30 synthetic cases. Treat the result as evidence about this benchmark only, not enterprise performance.
