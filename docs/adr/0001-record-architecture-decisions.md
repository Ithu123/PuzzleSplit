# ADR-0001: Record architecture decisions

- Status: Accepted
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: [`AGENTS.md`](../../AGENTS.md)

## Context
PuzzleSplit is developed with heavy AI-agent support, and the owner deliberately switches
between agents and sessions. Each new agent starts without memory. Without written decisions,
agents re-derive, contradict or silently undo earlier choices.

## Decision
- Keep ADRs in `docs/adr/` (format: see [README](README.md)).
- Keep requirements in [`docs/SPEC.md`](../SPEC.md), milestones in
  [`docs/ROADMAP.md`](../ROADMAP.md), and the current state and blockers in
  [`docs/STATUS.md`](../STATUS.md).
- `AGENTS.md` is the single entry point for agents. `CLAUDE.md` only imports it.
- Every session ends by updating `STATUS.md`.

## Options considered
1. **ADRs + SPEC + STATUS in the repo** — versioned with the code, readable by any agent. Chosen.
2. **External wiki / issue tracker only** — not available offline or to sandboxed agents, and it
   drifts from the code.
3. **No formal docs** — fails as soon as the agent changes.

## Consequences
- There is a small overhead per decision.
- Agents must read `AGENTS.md` → `STATUS.md` → the relevant SPEC/ADR sections before coding.
