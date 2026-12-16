# Code review and triage

## Rule

Review in a fresh context, separate from the implementation session. Start from the PR's intent, issue, relevant contracts and decisions, then read the current diff and surrounding code. If the PR has no explicit intent, derive it from the issue and label that source. Record the product context that sets the risk bar: who can reach the system, what data it handles, and whether changes are reversible.

Review the shape of every diff: files, dependencies, configuration, and tests added, removed, or rewritten. Read migrations, authorization, data isolation, and irreversible operations line by line. For other code, follow changed behavior into its callers and tests. Treat reviewer comments as claims; verify them against the code and run a focused check when useful. Report findings with a concrete failing scenario and evidence, not speculation or style preferences. An empty review is valid.

For changed contracts or derived data, trace effects through consumers and previously stored records; a clean database or producer-only test can hide stale data or a broken consumer. Independent review means a fresh context with no implementation-session assumptions; it does not require a different GitHub account.

## PR states and merge gate

- **Implementation complete:** the acceptance criteria are implemented and checks have evidence. The implementer has critically reviewed the diff. This is not independent review.
- **Ready for review:** the PR contains the complete proposed change, self-review and required checks are current, and an independent review is requested. It is not ready to merge.
- **Ready to merge:** an independent reviewer in a fresh context has reviewed the proposed integration snapshot. Record the PR head and base commits reviewed. No finding is unresolved: P0/P1 findings are fixed and re-reviewed; every other finding has an explicit final disposition, and no `ASK` remains. The owner then authorizes integration.

Before merging, confirm the PR head and base still match the reviewed snapshot. If either moved, or conflict resolution changes technical content in the resulting merge tree, review the changed integration diff before merging. Any technical change after review needs a focused independent review of that change and its regression risk; repeat the full review only when its scope or shared assumptions changed. A change only to commit metadata with identical content does not invalidate the review.

## Triage

Keep one canonical ledger per PR across snapshots. Give each finding a stable ID; retain earlier findings and dispositions as the head/base changes, update their status, and append new findings rather than replacing the ledger.

| ID | Source | Head/base | Priority | Finding and evidence | Verdict | Disposition/status |
|---|---|---|---|---|---|---|

- **P0** blocks merge; **P1** must be fixed in this PR; **P2** is follow-up.
- **FIX_NOW** when a finding breaks the stated intent or a required invariant, including security/data exposure, serious performance regression, missing behavior coverage, introduced duplication, or documented architecture deviation.
- **DEFER_TO_ISSUE** when the finding is real but outside this PR. Keep it visible and follow the issue-authoring process before publishing a follow-up issue.
- **DISCARD** incorrect findings, nits, and preferences; record the reason.
- **ASK** means the scope or truth is unclear; pause that finding for the owner. It is not a fourth verdict.

Do not edit code or post review comments during triage. Show the ledger for a human decision first. After the owner approves fixes, group FIX_NOW changes into one round, recheck adjacent paths and regressions, and re-review the changed behavior. Stop when no P0/P1 findings remain; do not keep expanding scope with low-priority observations. The owner decides integration.

Keep roles explicit: the independent reviewer reports findings against an exact head/base; the triage owner reconciles all review sources in the canonical ledger and proposes dispositions; the owner approves dispositions; the integrator synchronizes branches, checks the final merge tree and gates, and performs authorized merges. One person may hold multiple roles, but each responsibility stays explicit. Group related deferred findings into one follow-up issue and link every deferred ledger row to it before declaring the PR ready to merge.

## Source

- [Agentic Engineering 101, Module 7: Agents review agents](https://github.com/theam/agentic-engineering-101/blob/bb4ee65c85067a6c7c05bef90f82ddf3dab50c1b/content/es/07-agents-review-agents/README.md), reviewed 2026-12-13.
