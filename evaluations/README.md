# Evaluation preparation

`datasets/evaluation/cases.jsonl` is the versioned source for 20 development cases and 30 frozen test cases. `protocol.json` records the pinned model pair, controlled variables, metrics, threshold, review method, and paid-run gate. `rubric.md` is the human scoring guide.

The Python helpers in `runner.py` load cases, send only the `incident` object to an injected generator, require one split per paired run, and calculate deterministic retrieval, citation, abstention, usage, latency, and paired human-correctness summaries. They contain no provider client and perform no network calls. For a real run, `write_run` creates shuffled single-report packets in `human-review.jsonl`; share only that file with a reviewer, not the private `human-review-key.json` that maps scores back to the baseline/RAG pair.

Only call `write_run` after a real run has been explicitly authorized and executed. It refuses to overwrite an existing result directory. Share only `human-review.jsonl` with the blinded reviewer; keep `human-review-key.json` private. After collecting one boolean score per review ID, `finalize_human_review` maps scores to baseline/RAG and adds the primary metric to the manifest. No result artifact is checked in by this issue; frozen test execution belongs to issue #14 and requires the owner's cost estimate approval.
