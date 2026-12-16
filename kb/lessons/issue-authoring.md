# Issue authoring

## Rule

Treat the backlog as an execution surface maintained by the agent and steered by the project owner. An issue assigned to a new implementation session must stand alone as its prompt: the session should be able to understand the problem, inspect the cited evidence, implement the agreed approach, and verify completion without relying on the planning conversation.

Before proposing or changing backlog items, inspect the current repository and live issue tracker. Check for duplicate or stale issues, confirm mutable claims against the current code, and identify dependencies and conflicts. Recommend ordering by project value and explain the rationale; the owner directs priorities and scope.

For a proposed batch, show the issue titles, relative size (S/M/L), dependencies, textual and semantic conflicts, and proposed merge order before publishing. Wait for the owner's approval of that plan, then create or update the issues. A planning request alone does not authorize publishing. If the owner has already approved the exact issue set and asks for publication, proceed without requesting approval again.

Write one issue per independently mergeable, end-to-end behavior. Group related review findings that share behavior and ownership; do not create one issue per finding. Map every `DEFER_TO_ISSUE` ledger row to an existing issue or an owner-approved grouped issue. Avoid splitting one behavior into horizontal implementation phases. If the work is too large for a reviewable PR, make smaller issues that each deliver a usable behavior. When a plan needs more than five issues, include an epic linking them.

Use these six sections in every implementation issue:

1. **Problem** — the user-facing need and intended outcome.
2. **Evidence** — current repository or system facts, with `file:line` references, commands and relevant output. Date mutable evidence so later sessions can tell when to recheck it.
3. **Solution sketch** — the agreed approach in a few lines, enough to constrain architecture without prescribing incidental implementation details.
4. **Acceptance criteria** — observable outcomes that can be verified; include relevant test and check expectations.
5. **Out of scope** — adjacent work the implementation must report but leave unchanged.
6. **Coordination** — related issues, shared files and contracts, textual and semantic conflicts, and merge order. State explicitly when tracks can run in parallel. Merge order does not by itself require serial implementation.

Keep permanent repository rules in `AGENTS.md`, not duplicated in every issue. Link canonical decisions, contracts, and project context instead of copying them. Issue text and GitHub metadata must be in English, per the repository working conventions.

Suggested body:

```markdown
## Problem

## Evidence

## Solution sketch

## Acceptance criteria
- [ ]

## Out of scope

## Coordination
```

## Why

Implementation sessions often start without the planning conversation. An issue that omits evidence, decisions, acceptance criteria, boundaries, or coordination makes each session rediscover context and can multiply incompatible assumptions across parallel work. Reviewing the proposed batch before publishing keeps the owner in control of direction while letting the agent do the backlog analysis and drafting.

## When and how to apply

Apply this lesson whenever the owner asks to plan, create, split, reprioritize, or update GitHub issues. First inspect the live tracker and relevant code; then present a proposed issue plan for review. After approval, publish the issues with the six sections above, linking related issues and approved project context. When an implementation session begins from an issue, verify its current assumptions against the repository before relying on them.

For parallel tracks, check both file overlap and shared contracts. Independent tracks have disjoint file ownership and no contract dependency. If tracks overlap textually or semantically, document the conflict and merge order in the affected issues before implementation starts. Prefer running work in parallel and sequencing only the merges when adaptation is understood; serialize implementation only when an unresolved design would make parallel work unsafe or wasteful.

The orchestrator owns coordination of shared contracts and project documents: keep one concise contract matrix with exact producer/consumer values, versioning, and invalidation behavior, and route edits through one owner. Once a track meets its own gates and any required predecessor has merged, publish and review it without waiting for unrelated tracks. The orchestrator consolidates external review findings across tracks into one ledger for the owner's disposition.

## Source

- [Agentic Engineering 101, Module 5: Divide work into tracks](https://github.com/theam/agentic-engineering-101/blob/bb4ee65c85067a6c7c05bef90f82ddf3dab50c1b/content/es/05-decompose-into-tracks/README.md), reviewed 2026-12-13.
