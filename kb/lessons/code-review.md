# Code review and triage

## Rule

Review in a fresh context, separate from the implementation session. Start from the PR's intent, issue, relevant contracts and decisions, then read the current diff and surrounding code. If the PR has no explicit intent, derive it from the issue and label that source. Record the product context that sets the risk bar: who can reach the system, what data it handles, and whether changes are reversible.

Review the shape of every diff: files, dependencies, configuration, and tests added, removed, or rewritten. Read migrations, authorization, data isolation, and irreversible operations line by line. For other code, follow changed behavior into its callers and tests. Treat reviewer comments as claims; verify them against the code and run a focused check when useful. Report findings with a concrete failing scenario and evidence, not speculation or style preferences. An empty review is valid.

## Triage

Keep one ledger row per finding:

| ID | Source | Priority | Finding and evidence | Verdict | Disposition |
|---|---|---|---|---|---|

- **P0** blocks merge; **P1** must be fixed in this PR; **P2** is follow-up.
- **FIX_NOW** when a finding breaks the stated intent or a required invariant, including security/data exposure, serious performance regression, missing behavior coverage, introduced duplication, or documented architecture deviation.
- **DEFER_TO_ISSUE** when the finding is real but outside this PR. Keep it visible and follow the issue-authoring process before publishing a follow-up issue.
- **DISCARD** incorrect findings, nits, and preferences; record the reason.
- **ASK** means the scope or truth is unclear; pause that finding for the owner. It is not a fourth verdict.

Do not edit code or post review comments during triage. Show the ledger for a human decision first. After the owner approves fixes, group FIX_NOW changes into one round, recheck adjacent paths and regressions, and re-review the changed behavior. Stop when no P0/P1 findings remain; do not keep expanding scope with low-priority observations. The owner decides integration.

## Source

- [Agentic Engineering 101, Module 7: Agents review agents](https://github.com/theam/agentic-engineering-101/blob/bb4ee65c85067a6c7c05bef90f82ddf3dab50c1b/content/es/07-agents-review-agents/README.md), reviewed 2026-12-14.
