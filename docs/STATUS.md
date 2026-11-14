# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M0 — Foundation (docs done, code not started)
**Last updated:** 2026-11-14

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [ ] **BLOCKER(push)** Decide the license (LGPL-2.1-or-later proposed), then set ADR-0012 to
  Accepted — Paul — [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

- ADR-0006 layered architecture: context corrected (GUI is the primary use case). Waiting for
  the owner's confirmation.
- ADR-0005 geometry approach: the M1 spike decides, using the criteria in the ADR.

## Next steps

1. M0: test runner + layering test + fixtures (plain plate, plate with rib).
2. M0: addon skeleton (`package.xml`, `Init.py`, `InitGui.py`). The owner checks that the
   workbench loads.
3. M1: spike for ADR-0005 on a straight seam, with timing.

## Known risks

- Seams drawn exactly on vertical model faces → coincident faces in booleans (ADR-0005).
- Speed of material-height sampling (ADR-0007, Q1).
- 1 mm plates: joints only work in ribs/frames. The design guidance must be clear (ADR-0007).

## Session log

| Date | Agent | Summary |
|---|---|---|
| 2026-11-14 | Claude Opus 5.5 | Prior-art research, requirements interview, SPEC v0.1, ADR-0001..0012, roadmap, agent docs, push-blocker hook. No code yet. |
