# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M0 — Foundation. Code and automated checks are done. Only the owner's
visual check in the GUI is missing.
**Last updated:** 2026-11-14

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [ ] **BLOCKER(push)** Decide the license (LGPL-2.1-or-later proposed), then set ADR-0012 to
  Accepted — Paul — [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

- ADR-0006 layered architecture: context corrected (GUI is the primary use case). Waiting for
  the owner's confirmation. M0 already uses this layout. Changing it now would cost minutes.
- ADR-0005 geometry approach: the M1 spike decides, using the criteria in the ADR.
- Codeberg owner/organisation for the repository URL (`package.xml` holds the placeholder
  `OWNER`). Needed by M6.

## M0 checklist

- [x] Package skeleton `puzzlesplit/{core,feature,gui}`, `Init.py`, `InitGui.py`, `package.xml`,
  icon
- [x] `tests/run_tests.py` (headless, exit code 0/1, filter via `PS_TESTS`) — 10 tests green
- [x] Layering test (incl. self-test of the checker), package-metadata tests, fixtures
  `plain_plate`, `plate_with_rib`
- [x] `tests/gui_smoke.py`: the workbench registers and activates in a real FreeCAD 1.1.4 GUI
  (offscreen)
- [x] Dev install: symlink `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/PuzzleSplit`
  → repo
- [ ] **Owner:** start FreeCAD, check that the *PuzzleSplit* workbench with its icon appears in
  the workbench selector (it is still empty)

## Next steps

1. Owner: the GUI check above, and a decision on ADR-0006.
2. M1: spike for ADR-0005 — `core.split_shape` with one straight seam, clearance, Even-placed
   jigsaw/dovetail, validation basics, timing on `plain_plate` and `plate_with_rib`.

## Known risks

- Seams drawn exactly on vertical model faces → coincident faces in booleans (ADR-0005).
- Speed of material-height sampling (ADR-0007, Q1).
- 1 mm plates: joints only work in ribs/frames. The design guidance must be clear (ADR-0007).

## Session log

| Date | Agent | Summary |
|---|---|---|
| 2026-11-14 | Claude Opus 5.5 | Prior-art research, requirements interview, SPEC v0.1, ADR-0001..0012, roadmap, agent docs, push-blocker hook. |
| 2026-11-14 | Claude Opus 5.5 | ADR-0010/0011 accepted, ADR-0006 context corrected, Q4 → FR-07. M0 code: skeleton, test runner, layering/package/fixture tests (10 green), offscreen GUI smoke test OK, dev install via symlink. |
