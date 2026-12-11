# DR-0002 — Separate project context by purpose

Status: Accepted
Date: 2026-12-11
Decision owner: Project owner

## Context

New agent sessions need enough project context to resume work, while permanent instructions, current status, product goals, design proposals, and decision rationale change at different rates. Putting all of that in one always-loaded file would duplicate information and make stale state harder to spot.

## Decision drivers

- Keep the context loaded in every session small and useful.
- Give each kind of project knowledge one canonical home.
- Make it clear when a document records a proposal versus an accepted decision.
- Prefer live repository and system state over stale snapshots.

## Options considered

- Put all project knowledge and current status in `AGENTS.md`.
- Use the blueprint as the sole source for instructions, decisions, and current status.
- Separate permanent rules, current work, product mission/design, and decision rationale by purpose, with links between them.

## Decision

- `AGENTS.md` contains permanent agent working instructions and points to relevant context.
- `kb/ACTIVE.md` is the concise, current-work index; it is not a history log.
- `kb/mission/CHALLENGE.md` is the canonical source for the agreed mission, success criteria, and project boundaries.
- `docs/PROJECT_BLUEPRINT.md` contains proposed requirements, architecture, and roadmap; a proposal there is not automatically an accepted decision.
- `kb/decisions/` contains one Decision Record per durable decision, including its rationale and supersession links.
- When a snapshot conflicts with the live repository or systems, verify and follow the live state; update the snapshot if needed.

## Consequences / trade-offs

- Agents should link to canonical sources instead of copying their full content into `AGENTS.md` or `ACTIVE.md`.
- `AGENTS.md` directs sessions to read `kb/ACTIVE.md` first and consult Decision Records relevant to the task.
- Accepted Decision Records retain their original rationale. If a decision changes, mark the prior record superseded with a date and successor link; create a new record that links to its predecessor. Do not delete superseded records.
- This separation requires keeping the short current-work index updated as work changes.

## Evidence or references

- [Agent instructions](../../AGENTS.md)
- [Current work index](../ACTIVE.md)
- [Mission](../mission/CHALLENGE.md)
- [Project blueprint](../../docs/PROJECT_BLUEPRINT.md)

Supersedes: None
Superseded by: None
