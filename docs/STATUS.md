# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M1 — Core spike (not started). M0 is done.
**Last updated:** 2026-11-14

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [x] **BLOCKER(push)** Decide the license → MIT, ADR-0012 Accepted (2026-11-14) — Paul —
  [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

- ADR-0005 geometry approach: the M1 spike decides, using the criteria in the ADR.
- GitHub owner/organisation for the repository URL (`package.xml` holds the placeholder
  `OWNER`). Needed by M6.

## M0 checklist (done)

- [x] Package skeleton `puzzlesplit/{core,feature,gui}`, `Init.py`, `InitGui.py`, `package.xml`,
  icon
- [x] `tests/run_tests.py` (headless, exit code 0/1, filter via `PS_TESTS`) — 10 tests green
- [x] Layering test (incl. self-test of the checker), package-metadata tests, fixtures
  `plain_plate`, `plate_with_rib`
- [x] `tests/gui_smoke.py`: the workbench registers and activates in a real FreeCAD 1.1.4 GUI
  (offscreen)
- [x] Dev install: symlink `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/PuzzleSplit`
  → repo
- [x] Owner: the *PuzzleSplit* workbench appears in the FreeCAD GUI (confirmed 2026-11-14)

## Next steps

1. M1: spike for ADR-0005 — `core.split_shape` with one straight seam, clearance, Even-placed
   jigsaw/dovetail, validation basics, timing on `plain_plate` and `plate_with_rib`.

## Known risks

- Seams drawn exactly on vertical model faces → coincident faces in booleans (ADR-0005).
- Speed of material-height sampling (ADR-0007, Q1).
- 1 mm plates: joints only work in ribs/frames. The design guidance must be clear (ADR-0007).

## Session log

| Date | Agent | Summary |
|---|---|---|
| 2026-11-14 | Claude Opus 5.5 | Prior-art research, requirements interview, SPEC v0.1, ADR-0001..0012, roadmap, agent docs, push-blocker hook. |
| 2026-11-14 | Claude Opus 5.5 | ADR-0006/0010/0011 accepted, M0 done (owner confirmed the GUI), ADR-0006 context corrected, Q4 → FR-07. M0 code: skeleton, test runner, layering/package/fixture tests (10 green), offscreen GUI smoke test OK, dev install via symlink. |
| 2026-11-14 | Claude Opus 5.5 | License → MIT (ADR-0012), history rewritten so all commits carry MIT. Codeberg dropped → GitHub + AI disclosure in README (ADR-0013). |
