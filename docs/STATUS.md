# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M3 — Parametric feature (not started). M2 is done.
**Last updated:** 2026-11-16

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

## M2 result (done)

- ADR-0014..0016 Accepted by the owner (2026-11-15); SPEC Q1 and Q3 resolved.
- Seams: lines, polylines, arcs, B-splines and mixed chains; several seams; X and T junctions
  (between sketches and inside one sketch); closed seams cut out islands (FR-03..05).
  New modules `core/path.py`, `heights.py`, `placement.py`, `intervals.py`.
- Placement *Auto* (default, by material height), *Even*, *Manual* (mm along the seam or
  points); per-seam placement/flip/positions via `SeamOptions` (FR-22..25).
- Warnings: `joint-hits-feature`, `joint-thin-material`, `joint-thin-wall` (FR-41),
  `piece-too-large` with rotation (FR-42), `butt-section` (FR-24), `joint-margin` (FR-25).
- Fixtures `cd_page_a4plus` (2 × 2 CDs, 20 mm ribs) and `sign` (pocket, 1 mm floor): 4 resp. 2
  valid pieces, joints only in ribs/frame, no warnings with a 250 × 210 bed.
- 103 tests green. Timings: 1 seam 0.4–0.6 s, CD page 2.1 s, sign (B-spline) 2.1 s, 3 × 3
  grid 1.5 s.
- Demo: `examples/demo_reference_parts.py` → `build/demo_reference_parts.FCStd`.
- Tried on the owner's real A4 CD page (2 mm rib at y = 0): *Auto* places no joints and warns
  `butt-section`; *Even* places 6 joints, each flagged `joint-thin-material` (1.0 mm). For
  joints the rib must be ≈ 18.4 mm wide (2 × (JointDepth + MinWall), ADR-0007).

## M2 review follow-up (2026-11-16)

- Fixed: a seam ending exactly on the outline (snapped in the Sketcher) was rejected as
  "inside the part". Ends are now judged by the continuation's section (ADR-0015).
- Rows: one boolean per row for the whole seam, not per segment (as ADR-0014 says). 50-segment
  polyline on the plate 6.3 → 3.5 s. A tighter crop band instead of the bounding box was
  measured and dropped (no gain, see `heights.corridor`).
- SPEC §5.4 warning-code table, checked against the code by `tests/test_warning_codes.py`.
- SPEC clarifications confirmed by the owner (2026-11-16): glossary *Even*, FR-03 (end on
  the outline counts as outside), FR-25 (gaps inside a seam are not seam ends), §5.4 table.
- New tests: seam ends on the outline, `seam-no-material`, `joint-dropped-no-material`,
  NFR-05 polyline, row heights on a polyline, FR-11 gap sampled along the whole seam
  (straight and arc). All test names carry a requirement/ADR ID. 112 tests green.
- `cd_seams()`/`sign_seam()` moved to `tests/fixtures.py`; the demo no longer imports a test
  module.

## Next steps

1. Optional for the owner: run `examples/demo_reference_parts.py`, open
   `build/demo_reference_parts.FCStd` and look at the pieces.
2. M3: `PuzzleSplit::Split` FeaturePython, pieces as child objects (resolve Q2), `make_split()`
   (FR-50..52, 70). Map `SeamOptions` to properties (seam index → placement/flip/positions).
3. M3: FR-14 stable piece names (today pieces are sorted by region centre).

## Known risks

- Jigsaw defaults (8 × 8 mm) give a very short neck (≈ 0.5 mm). It works, but the shape and the
  defaults should be calibrated with the coupon (FR-60) and test prints.
- Material-height rows are 1 mm apart across the seam; features narrower than that between
  two rows can be missed (ADR-0014). Exact along the seam.
- Junction zones (17 mm) are conservative for right angles; on acute crossings a knob may still
  come close to the other seam (ADR-0015). FR-40 would report a broken piece.
- Seams drawn exactly on vertical model faces → coincident faces in booleans (ADR-0005).
- Seam numbers follow the drawing order; redrawing a line can renumber seams and move
  per-seam settings to another seam (ADR-0016). M3 must handle this.
- Free-form (B-spline) seams cost ~2 s because their rows are polylines (ADR-0014).
- Row booleans cost grows with the number of faces a row crosses. On the CD page (fixture build
  excluded): diagonal seam ≈ 4 s, 50-segment polyline ≈ 5 s. NFR-05 holds for its reference
  cases, but detailed parts with long seams may exceed 5 s. Next levers if needed: fewer rows
  (sample the footprint borders first), or one boolean with all rows of a seam.
- 1 mm plates: joints only work in ribs/frames. The design guidance must be clear (ADR-0007).

## Session log

| Date | Agent | Summary |
|---|---|---|
| 2026-11-14 | Claude Opus 5.5 | Prior-art research, requirements interview, SPEC v0.1, ADR-0001..0012, roadmap, agent docs, push-blocker hook. |
| 2026-11-14 | Claude Opus 5.5 | ADR-0006/0010/0011 accepted, M0 done (owner confirmed the GUI), ADR-0006 context corrected, Q4 → FR-07. M0 code: skeleton, test runner, layering/package/fixture tests (10 green), offscreen GUI smoke test OK, dev install via symlink. |
| 2026-11-14 | Claude Opus 5.5 | License → MIT (ADR-0012), history rewritten so all commits carry MIT. Codeberg dropped → GitHub + AI disclosure in README (ADR-0013). |
| 2026-11-14 | Claude Opus 5.5 | M1: core split for straight seams, jigsaw/dovetail, Even placement, validation basics; 38 tests green; ADR-0005 accepted (0.2–0.3 s per split, gap exact); demo script. |
| 2026-11-15 | Claude Opus 5.5 | M2: curved/poly seams, junctions, closed seams, Auto/Manual placement, FR-41/42 warnings, CD page and sign fixtures; 103 tests green; ADR-0014..0016 proposed (Q1, Q3). Glossary extended (placement modes, seam direction, knob/socket, …), ADR-0014..0016 reworded for clarity. |
| 2026-11-15 | Claude Opus 5.5 | Owner accepted ADR-0014..0016; Q1/Q3 resolved; M2 closed and committed. |
| 2026-11-16 | Claude Opus 5.5 | M2 review fixes: seam ends on the outline accepted, one boolean per row (polyline 6.3 → 3.5 s), SPEC warning-code table + sync test, glossary/FR-03/FR-25 clarified, FR-11 gap sampled along the seam, test names with IDs, demo decoupled from tests; 112 tests green. Owner confirmed the SPEC clarifications. |
