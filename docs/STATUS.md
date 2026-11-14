# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M2 — Real seams (not started). M0 and M1 are done.
**Last updated:** 2026-11-14

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [x] **BLOCKER(push)** Decide the license → MIT, ADR-0012 Accepted (2026-11-14) — Paul —
  [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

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

## M1 result (done)

- `puzzlesplit.core.split_shape(shape, seam_shapes, placement, params)` works for straight
  seams (one or more, diagonal included), jigsaw/dovetail/none joints, *Even* placement
  (count or pitch), alternate/left/right sides, and warnings for FR-07 and FR-40. Seams must
  cross the whole part.
- 38 tests green. ADR-0005 is Accepted (the spike numbers are in the ADR).
- Demo: `examples/demo_straight_seam.py` → `build/demo_straight_seam.FCStd`.
- Interim GUI test until M3/M4: `examples/split_selection.py` (select solid + seam sketch, run it
  in the Python console). It was tried headless on the owner's A4 CD page
  (`~/Nextcloud/Werkstatt/3 D Druck/CD-Ordner_Test/CD-Ordnerseite.FCStd`, 4 CDs, PartDesign body)
  with one seam at y = 0: 2 valid pieces, 248.3 × 156.4 mm each (fit 250 × 210), 6 joints,
  ≈ 2 s. The rib at y = 0 is only 2 mm wide, so the joints sit mostly in the 1 mm plate. That is
  the M2 case.

## Next steps

1. M2: polylines, arcs, B-splines; X/T junctions; closed seams (FR-03..05). Today
   `core/seams.py` accepts only single straight lines (`straight_seam`).
2. M2: *Auto* placement by material height (FR-24, Q1), *Manual* placement, junction flip rules
   (Q3), FR-41/42 warnings.
3. Fixtures "CD page A4+" and "sign" for the M2 DoD.

## Known risks

- Jigsaw defaults (8 × 8 mm) give a very short neck (≈ 0.5 mm). It works, but the shape and the
  defaults should be calibrated with the coupon (FR-60) and test prints.
- *Even* placement only skips gaps where there is no material at all (e.g. a notch or a
  through-hole). Thin material under a joint (a pocket floor, a 1 mm plate beside a rib) is not
  detected yet. That is FR-24/FR-41 (M2).
- Seams drawn exactly on vertical model faces → coincident faces in booleans (ADR-0005).
- Speed of material-height sampling (ADR-0007, Q1).
- 1 mm plates: joints only work in ribs/frames. The design guidance must be clear (ADR-0007).

## Session log

| Date | Agent | Summary |
|---|---|---|
| 2026-11-14 | Claude Opus 5.5 | Prior-art research, requirements interview, SPEC v0.1, ADR-0001..0012, roadmap, agent docs, push-blocker hook. |
| 2026-11-14 | Claude Opus 5.5 | ADR-0006/0010/0011 accepted, M0 done (owner confirmed the GUI), ADR-0006 context corrected, Q4 → FR-07. M0 code: skeleton, test runner, layering/package/fixture tests (10 green), offscreen GUI smoke test OK, dev install via symlink. |
| 2026-11-14 | Claude Opus 5.5 | License → MIT (ADR-0012), history rewritten so all commits carry MIT. Codeberg dropped → GitHub + AI disclosure in README (ADR-0013). |
| 2026-11-14 | Claude Opus 5.5 | M1: core split for straight seams, jigsaw/dovetail, Even placement, validation basics; 38 tests green; ADR-0005 accepted (0.2–0.3 s per split, gap exact); demo script. |
