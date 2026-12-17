# Evaluation preparation

`datasets/evaluation/cases.jsonl` is the versioned source for 20 development cases and 30 frozen test cases. Development has 7 answerable, 7 insufficient-evidence, and 6 conflicting-evidence cases; test families remain disjoint and frozen. `protocol.json` records the pinned models, generation parameters, prompt versions, corpus hash, retrieval configuration, metrics, threshold, review method, and paid-run gate. `rubric.md` is the human scoring guide.

The Python helpers in `runner.py` load cases, send only the `incident` object to an injected generator, require one split per paired run, and calculate deterministic retrieval, citation, abstention, usage, latency, and paired human-correctness summaries. Technical failures are reported separately; missing outputs never count as abstentions and an incomplete pair cannot meet the success gate. Correctness packets include reference facts and expected abstention, but omit evidence references; citation validity is calculated separately. The runner contains no provider client and performs no network calls. For a real run, `write_run` creates shuffled single-report correctness packets in `human-review.jsonl`; share only that file with a reviewer, not the private `human-review-key.json` that maps scores back to the baseline/RAG pair.

The run manifest embeds the validated frozen corpus snapshot and its derived evidence references, so later review finalization remains tied to the same content if the working-tree corpus changes.

Only call `write_run` after a real run has been explicitly authorized and executed. It refuses to overwrite an existing result directory and requires actual generation metadata for every successful output. Share only `human-review.jsonl` with the blinded reviewer; keep `human-review-key.json` private. After collecting one boolean score per generated report, `finalize_human_review` validates the scores and exact run cases before attaching the primary metric. Paired differences and confidence intervals are reported in percentage points. No result artifact is checked in by this issue; frozen test execution belongs to issue #14 and requires the owner's cost estimate approval.

`uv run python -m evaluations.run_frozen` prints a conservative estimate and makes no provider calls or database connections. Recheck current prices and obtain owner approval before using `--execute-real`. The real command requires `DATABASE_URL`, `OPSPILOT_API_TOKEN`, `OPSPILOT_SCOPE_ID`, and `OPENAI_API_KEY`; it performs one model-identity preflight, stops on a model mismatch before embedding or report generation, reuses cached corpus embeddings, and writes artifacts to the requested output directory. It refuses an approved estimate below its computed estimate or at/above USD 1. Keep the output directory outside the repository. Manifest costs use standard rates and reported token counts; they are estimates, not billing reconciliation. Rates were checked on 2026-12-15 against the [OpenAI API pricing page](https://developers.openai.com/api/docs/pricing): GPT-6 Luna input/output at $0.10/$0.50 and `text-embedding-3-small` input at $0.02 per million tokens.

Example after explicit approval of the printed estimate:

```sh
uv run --locked python -m evaluations.run_frozen \
  --execute-real \
  --approved-estimate-usd 0.2725 \
  --output-dir /tmp/opspilot-evaluation-run-001
```
